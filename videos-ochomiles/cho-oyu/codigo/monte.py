"""monte.py — el Cho Oyu desde el sur, el lado que la web no enseña: el paso a la izquierda, con el Tíbet asomando detrás, y la montaña a la derecha.

El relieve y la luz son reales; la paleta es la de la web («Meseta»): turquesa, nieve, caliza y sal.
"""
import os
import sys

import cv2
import numpy as np

import aire
import superficie as S
from base import F32, Ctx, blur, lum, mix, smooth

W, H = 1920, 1080
c_ = lambda *a: np.array(a, F32)
SUR = dict(ojo=(86.565, 28.000, 6800), mira=(86.6225, 28.10, 6720), hfov=50)


def _mezcla(a, b, t):
    return a + (b - a) * np.asarray(t, F32)[..., None]


def vista(q=SUR, w=W, h=H, **k):
    q = {**q, **k}
    return S.Vista(w, h, q['ojo'], q['mira'], q['hfov'], giro=q.get('giro', 0.0), desv=q.get('desv', (0.0, 0.0)))


PALETA = dict(nieve_luz=(238, 242, 220), nieve_media=(150, 205, 198), nieve_sombra=(44, 112, 126), roca_luz=(168, 154, 122), roca_sombra=(17, 48, 56),
              bruma=(134, 196, 186), cielo_alto=(9, 58, 80), cielo_medio=(26, 112, 122), cielo_bajo=(150, 208, 190), llano=(206, 196, 142))


def pinta_monte(v, az=268, el=15, pal=PALETA, seed=3, lejos=62000.0, bruma=.62):
    """lo que ve el pintor: color, regiones y rumbo del pincel"""
    h, w = v.H, v.W
    g = Ctx(w, h, seed)
    p = {k: c_(*x) for k, x in pal.items()}
    m, l = v.m, S.luz(v.m, az, el)
    lam, sh, ao = v.muestra(l['lam'], -1), v.muestra(l['sh']), v.muestra(l['ao'])
    far = v.lejos(az, el)
    dentro = v.dentro
    lam = np.where(dentro, lam, far)
    veta, pend = v.muestra(m['veta']), v.muestra(m['pend'], .3)
    ni = np.where(dentro, v.muestra(m['nieve'], 1), smooth(5300, 5900, v.z + 260 * (g.fbm(18, 3) - .5)))
    ni = smooth(.30, .72, ni + .11 * veta * smooth(.5, 1.2, pend))
    br = v.muestra(m['brillo'])
    luz = np.clip(1.30 * lam * (1 - .94 * sh), 0, 1.15)
    luz = np.clip(luz - .22 * ao * (1 - .5 * luz) + .05 * br, 0, 1.15)
    # nieve: tres tintas — sombra turquesa, media tinta, luz de caliza
    a = np.clip(luz + .04 * veta, 0, 1.1)
    n = _mezcla(_mezcla(p['nieve_sombra'], p['nieve_media'], smooth(.02, .42, a)), p['nieve_luz'], smooth(.38, .86, a))
    r = _mezcla(p['roca_sombra'], p['roca_luz'], np.clip(luz * .92 + .06 * veta, 0, 1) ** .9)
    # la roca no es de un solo color: vetas frías y calientes que siguen la caída, y verde de musgo en lo hondo
    t = np.clip(.5 + .22 * veta + 1.6 * (g.fbm(6, 4) - .5), 0, 1)
    r = r * _mezcla(np.broadcast_to(c_(.74, .92, 1.10), r.shape), c_(1.12, .98, .80), t)
    e = smooth(.55, .75, g.fbm(14, 3) + .10 * veta)                                    # manchas de esquisto, violáceas
    r = _mezcla(r, r * c_(.90, .84, 1.04), .8 * e)
    r = _mezcla(r, r * c_(.80, 1.02, .84), smooth(5500, 4900, v.z) * .8)
    amar = smooth(7700, 7950, v.z) * smooth(8160, 8040, v.z) * dentro                # la banda amarilla de la web
    r = _mezcla(r, r * c_(1.10, 1.04, .78) + c_(12, 9, 0), amar)
    T = _mezcla(r, n, ni)
    # el aire que hay en medio
    d = np.where(v.D > 0, v.D, 1e6)
    k = (1 - np.exp(-d / lejos)) * bruma
    k = np.clip(k + .20 * smooth(5600, 4900, v.z) * smooth(4000, 16000, d), 0, .86)
    T = _mezcla(T, p['bruma'], k)
    # detrás del paso, la meseta: ancha, clara, de caliza y sal
    ti = smooth(24000, 40000, d) * (v.D > 0)
    T = _mezcla(T, mix(p['llano'], p['bruma'], .30) * (.80 + .34 * np.clip(luz, 0, 1))[..., None], ti * .72)
    T = T.astype(F32)
    cielo = v.D <= 0
    psi = aire.corriente(~cielo, onda=.055)
    th_a = aire.rumbo(psi)
    # el cielo: franjas que siguen al viento; donde se aprieta contra el monte, más claro
    y = (np.arange(h, dtype=F32)[:, None] / h) * np.ones((1, w), F32)
    q = psi / max(float(psi.max()), 1e-3)
    e = 1 - np.clip(q, 0, 1)
    f = cv2.remap(g.fbm(2.2, 4, .22, 3.4), (np.arange(w, dtype=F32)[None] * np.ones((h, 1), F32)), np.clip(q * h * .96, 0, h - 1).astype(F32), cv2.INTER_LINEAR)
    s = _mezcla(_mezcla(p['cielo_alto'], p['cielo_medio'], smooth(.12, .62, e + .55 * (f - .5))), p['cielo_bajo'], smooth(.52, 1.06, e + .70 * (f - .5)))
    s = _mezcla(s, c_(222, 236, 222), .55 * smooth(.62, .80, f) * smooth(.12, .5, e))
    T = np.where(cielo[..., None], s, T)
    reg = np.where(cielo, 0, np.where(d > 22000, 4, np.where(ni > .5, 2, 3))).astype(np.uint8)
    reg = np.where(~cielo & (v.z < 5250) & (d < 22000), 5, reg).astype(np.uint8)
    # rumbo: el aire en el cielo; en el monte, la caída de la ladera; en el llano, tendido
    ca = v.caida()
    th = np.where(cielo, th_a, np.where(np.isfinite(ca), ca, -.10)).astype(F32)
    th = np.where((d > 24000) & ~cielo, -.02, th).astype(F32)
    return dict(T=np.clip(T, 0, 255).astype(F32), reg=reg, rumbo=th, cielo=cielo, psi=psi, aire=th_a, luz=luz, ni=ni)


if __name__ == '__main__':
    v = vista()
    q = pinta_monte(v)
    cv2.imwrite('../cache/monte_T.jpg', q['T'][..., ::-1])
    print('nangpa', v.pixel(86.5878, 28.1078, 5716), 'cima', v.pixel(86.6603, 28.0969, 8188))
