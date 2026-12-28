"""esc_fila.py — 30 de julio de 2026. La única escena que está fuera de los veintitrés compases, y la única que no ocurre dos veces.

El día empieza en las dos luces con las que acaba la noche de 2013 y baja por la montaña. De frente se ve a una persona que sube; la cámara gira los
mismos grados con los que se abrió la montaña al principio, y son diez, pequeños, en una ladera enorme. Después la nieve se ensancha hasta ocupar el
lienzo entero y queda el blanco: sobre él se escriben los diez nombres (nombres.py). No se ve la avalancha, ni una caída, ni una cara.

    python esc_fila.py 1.0 2.2 3.8        fotogramas sueltos, en segundos desde que empieza la escena → salida/v_fila_TT.TT.jpg
"""
import os
import sys

import cv2
import numpy as np

import fila as FI
import guion as GU
import ladera as LD
import motor as MO
import mundo as M
import pala as PA
import piel26 as PI
import raster as RA
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

GENTE = CACHE + 'gente26/'
CLA = 8 / 30
J0, J1 = [1] + [5] * 9, 19                                 # los mismos de personas26/viste26.py
NIEVA, BLANCO = (3.72, 5.40), 6.05                         # cuándo se ensancha la nieve, y cuándo el lienzo ya es solo nieve
SE_VAN = (4.06, 5.14)                                      # cuándo se pierden los diez en el blanco
DOS = ((1421.0, 340.0, .03), (598.0, 825.0, .12))          # las dos luces de la noche: la cima y el Rocky Summit. Por ahí empieza el día
IMPRIMA = (164, 184, 212)
AIRE = (112, 146, 192)
TOPE = 74.0                                                # px: el brochazo más ancho que se admite en lo lejano


# ---------------------------------------------------------------- lo lejano: el relieve de verdad, con el sol de las nueve
def ojo(cam):
    """la cámara de la fila, en metros UTM. Va unos metros más alta, para que la ladera de cerca (que aquí pinta pala.py) no estorbe"""
    o = M.Ojo.__new__(M.Ojo)
    o.W, o.H, o.f, o.cx, o.cy = W, H, cam.f, cam.cx, cam.cy
    o.o = LD.utm(cam.o) + (0, 0, 7.0)
    o.M = np.stack([cam.M[0], -cam.M[2], cam.M[1]], 0)
    return o


def lejos():
    f = CACHE + 'siembra_26.npz'
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    m = S.malla_viva()
    l = S.luz(m, *LD.SOL)
    g = Ctx(S.NX, S.NY, 6)
    z, pe, br, ve = m['z'], m['pend'], m['brillo'], m['veta']
    luz = l['lam'] * (1 - .92 * l['sh'])
    fino, med, fr = g.vnoise(700), g.fbm(160, 3), g.fbm(9, 3) - .5
    cos = np.clip((z - blur(z, 8.0)) / 11.0, -1, 1)
    rs = .66 * pe + .34 * cos + .06 * (.5 - med) + .10 * (.5 - fino) - .85 * br + .46 * np.clip(ve, -1.8, 1.8) + .62 * smooth(6000, 4900, z)
    ro = np.clip(smooth(1.00, 1.46, rs), 0, 1) * (1 - .55 * smooth(.60, .32, pe) * smooth(4800, 5300, z))
    q = np.clip(.10 + 1.02 * luz + .18 * (l['cie'] - .6) - .45 * l['ao'], 0, 1.1) + .10 * fr
    nv = ramp([(0, (66, 98, 158)), (.30, (110, 142, 190)), (.60, (188, 204, 222)), (.85, (238, 238, 232)), (1.1, (255, 248, 232))], q)
    rc = ramp([(0, (36, 44, 78)), (.40, (72, 76, 106)), (.75, (120, 116, 128)), (1.1, (178, 166, 160))], q + .30 * (fino - .5))
    C = mix(nv, rc, ro[..., None])
    gl = smooth(.20, .10, blur(pe, 6)) * smooth(5250, 5080, z)                      # el glaciar Godwin-Austen: hielo y morrena, en bandas
    fr2 = smooth(.45, .62, g.fbm(26, 4, .8, 3.0))
    C = mix(C, mix(c_(220, 230, 238), c_(160, 166, 182), fr2[..., None]) * (.75 + .3 * luz)[..., None], gl[..., None])
    h = M.siembra(C.astype(F32), [(62, 0), (31, 9), (15, 9), (8.2, 10), (5.0, 13)], (631200.0, 3957500.0, 642500.0, 3974800.0), seed=26)
    x0, y0 = LD.origen()[:2]                                                        # y alrededor de la fila, donde el ojo ya está encima, pincel fino
    q = M.siembra(C.astype(F32), [(5.0, 0), (2.6, 3), (1.4, 4)], (x0 - 380, y0 - 380, x0 + 380, y0 + 380), seed=27)
    q2 = M.siembra(C.astype(F32), [(2.9, 5)], (x0 - 900, y0 - 200, x0 + 500, y0 + 1500), seed=28)       # el espolón vecino, más roto
    for z_, n_ in ((q, 3), (q2, 5)):
        z_['niv'] = np.minimum(z_['niv'] + n_, 6).astype(np.uint8)
    h = {k: np.concatenate([h[k], q[k], q2[k]]) for k in h}
    va = np.zeros(len(h['w']), bool)                                                # solo lo que alguna vez entra en cuadro
    for t in np.arange(0, 5.1, .15):
        o = ojo(FI.camino(t)[0])
        P, zc = o.pon(h['Q'][:, M.K // 2].astype(np.float64))
        va |= (zc > 25) & (P[:, 0] > -200) & (P[:, 0] < W + 200) & (P[:, 1] > -200) & (P[:, 1] < H + 200) & (h['w'] * o.f / np.maximum(zc, 1) > 1.1) & (h['w'] * o.f / np.maximum(zc, 1) < TOPE)
    h = {k: v[va] for k, v in h.items()}
    print('   lejos', len(h['w']), flush=True)
    np.savez(f, **h)
    return h


def bruma(col, d, z, vela=0.0):
    l = lum(col)                                                                    # lo que está cerca tiene la misma nieve que la ladera que se pisa
    v = ramp([(80, (84, 108, 158)), (140, (122, 148, 198)), (185, (184, 199, 224)), (212, (232, 230, 226)), (232, (250, 243, 224)), (255, (254, 247, 229))], l + (l - 200) * .25)
    col = col + (v + .5 * (col - l[:, None] * c_(1, 1, 1)) * .4 - col) * (.80 * smooth(1300, 420, d))[:, None]
    t = (1 - np.exp(-np.clip(d - 180, 0, None) / 1150.0))[:, None]
    k = .80 + .18 * vela * (smooth(1850, 2050, d) * smooth(3000, 2700, d) * smooth(5640, 5820, z))[:, None]      # las torres del espolón de enfrente: mientras se gira, metidas en la calima
    return col + (c_(*AIRE) - col) * t * k


# ---------------------------------------------------------------- la gente
def actores():
    a = []
    for k in range(FI.N):
        j = [j for j in range(J0[k], J1 + 1) if os.path.exists(f'{GENTE}fila_{k}_{j:02d}_t.npz')]
        A = PI.carga([f'{GENTE}fila_{k}_{i:02d}' for i in j], [i * CLA for i in j]) if j else None
        if A is not None:                                                           # la malla trae un trozo de nieve: esconde la suela hundida, pero ni se pinta ni da sombra
            A.nieve = np.array([n[1] == 20 for n in A.noms])[A.I]
            A.solo = A.F[~A.nieve]
            A.suyos = np.unique(A.solo)[::5]
            for n, z in enumerate(A.S):                                             # las pinceladas de la suela que se apoyaban en esa nieve, tampoco
                q = ~A.nieve[z['tri']].any(1)
                m_ = len(q)
                for lis in (A.r, A.L, A.va, A.vi):
                    if len(lis[n]) == m_:
                        lis[n] = lis[n][q]
                A.S[n] = {c: (v[q] if np.ndim(v) and len(v) == m_ else v) for c, v in z.items()}
        a.append(A)
    return a


def toma(reg, q):
    """como MO.toma, sin perder de quién es cada trazo"""
    return {**MO.toma(reg, q), **{k: v[q] for k, v in reg.items() if k in ('quien', 'pieza', 'id', 'tri')}}


FINAS = ('tubo', 'puno', 'roseta', 'punta', 'mango', 'cruz', 'crampon', 'correa', 'anillo', 'mosqueton', 'cierre', 'arnes', 'cristal', 'marco', 'goma')


def recorta(A, reg, zo):
    """al girar la cámara, un brochazo ancho se ve de canto y sobresale del cuerpo: se estrecha hasta caber. Al que asoma se le recorta la punta, y al que queda fuera no se le da"""
    T = A.debajo[1]
    cu = ((T >= 0) & ~A.nieve[T]).astype(np.uint8)
    P, w = reg['P'].reshape(len(reg['cnt']), -1, 2).copy(), reg['w0']
    j, i = np.clip((P[..., 0] / 2).astype(int), 0, T.shape[1] - 1), np.clip((P[..., 1] / 2).astype(int), 0, T.shape[0] - 1)
    fuera, dentro = (2 * cv2.distanceTransform(q, cv2.DIST_L2, 3)[i, j] for q in (1 - cu, cu))
    fina = np.array([str(n[0]).split('.')[0] in FINAS for n in A.noms])[reg['pieza']]
    m = P.shape[1] // 2
    for a in (1, -1):
        for k in range(m + a, P.shape[1] if a > 0 else -1, a):
            q = ~fina & (fuera[:, k] > .12 * w)
            P[q, k] = P[q, k - a] + .12 * (P[q, k] - P[q, k - a])
    reg['P'] = P.reshape(-1, 2).astype(F32)
    reg['w0'] = reg['w1'] = np.where(fina, w, np.minimum(w, 2 * np.median(dentro, 1) + 5 * zo + .12 * w)).astype(F32)
    return toma(reg, fina | (np.median(fuera, 1) <= .12 * w))


def retrata(A, tau, cam, nace=None, alto=430):
    """una persona vista desde cam. Si en el cuadro es pequeña, se mira con lupa y se vuelve a poner en su sitio → trazos, y dónde estaba la lupa"""
    V = A.malla(tau)[2]
    p = cam.pon(V[A.suyos])
    x0, y0, x1, y1 = p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()
    if p[:, 2].min() < .4 or x1 < -20 or y1 < -20 or x0 > W + 20 or y0 > H + 20:
        return None
    h = y1 - y0
    m = .05 * h + 5
    x0, y0, x1, y1 = max(x0 - m, -90), max(y0 - m, -90), min(x1 + m, W + 90), min(y1 + m, H + 90)
    zo = max(1.0, alto / h)
    w, a = int(np.ceil((x1 - x0) * zo / 4)) * 4, int(np.ceil((y1 - y0) * zo / 4)) * 4
    c = RA.CamaraB(w, a, cam.o, cam.o + cam.M[:, 2], cam.f * zo * 36 / w, ((w / 2 - (cam.cx - x0) * zo) / w, ((cam.cy - y0) * zo - a / 2) / w))
    n = None if nace is None else (lambda x, y, niv, r, q: nace(x / zo + x0, y / zo + y0, niv, r))
    reg, V, Z = A.en(tau, c, nace=n)
    if not len(reg['cnt']):
        return None
    reg = recorta(A, reg, zo)
    reg['P'] = (reg['P'] / zo + (x0, y0)).astype(F32)
    reg['w0'] = reg['w1'] = (reg['w0'] / zo).astype(F32)
    return reg, (x0, y0, zo)


def mancha(C, A, reg, lupa, k=.60):
    """debajo de las pinceladas, una mancha del color de cada pieza: por las rendijas se ve ropa y no nieve"""
    x0, y0, zo = lupa
    m, T = A.debajo
    n = int(A.I.max()) + 1
    ca = np.bincount(reg['pieza'], minlength=n)
    lut = np.stack([np.bincount(reg['pieza'], reg['c0'][:, c], minlength=n) for c in range(3)], -1) / np.maximum(ca, 1)[:, None]
    m = m & (ca[A.I[T]] > 0) & ~A.nieve[T]
    if not m.any():
        return
    s = 2 / zo * SS                                                                 # de la media lupa al lienzo
    a = cv2.GaussianBlur(cv2.erode(m.astype(F32), np.ones((3, 3), np.uint8), borderType=cv2.BORDER_REPLICATE), (0, 0), max(.8, .5 / s))
    im = (lut[A.I[T]] * k).astype(F32) * a[..., None]
    X, Y = int(np.floor(x0 * SS)), int(np.floor(y0 * SS))
    w, h = int(m.shape[1] * s) + 3, int(m.shape[0] * s) + 3
    Q = np.array([[s, 0, x0 * SS - X + (s - 1) / 2], [0, s, y0 * SS - Y + (s - 1) / 2]])
    a, im = (cv2.warpAffine(q, Q, (w, h), flags=cv2.INTER_LINEAR) for q in (a, im))
    a0, a1, b0, b1 = max(X, 0), min(X + w, W * SS), max(Y, 0), min(Y + h, H * SS)
    if a1 <= a0 or b1 <= b0:
        return
    q = (slice(b0 - Y, b1 - Y), slice(a0 - X, a1 - X))
    C[b0:b1, a0:a1] = C[b0:b1, a0:a1] * (1 - a[q][..., None]) + im[q]


# ---------------------------------------------------------------- lo que dejan en la nieve: la sombra y los pasos
class Sombra:
    """la sombra de verdad: se mira a la gente desde el sol, y las pinceladas azules clavadas en la nieve se encienden donde no llega"""

    def __init__(self):
        r = np.random.default_rng(99)
        o = []
        for w, a, s0, s1 in ((.21, .115, -23.5, 21.0), (.105, .058, -23.5, 21.0), (.050, .030, 14.0, 20.5), (.026, .017, 16.0, 19.6)):
            s, v = np.meshgrid(np.arange(s0, s1, a), np.arange(-3.2, 3.2, a))
            s, v = (q.ravel() + r.uniform(-.5, .5, q.size) * a for q in (s, v))
            n = len(s)
            h = -PA.AL_SOL * (1, 0, 1)
            g = np.arctan2(h @ LD.d_, h @ LD.l_) + r.normal(0, .30, n)                  # hacia donde cae la sombra
            L = w * r.uniform(2.6, 5.2, n)
            t = np.linspace(-.5, .5, PA.K)[None]
            ss, vv = s[:, None] + t * (L * np.sin(g))[:, None], v[:, None] + t * (L * np.cos(g))[:, None]
            X, Z = LD.d_[0] * ss + LD.l_[0] * vv, LD.d_[2] * ss + LD.l_[2] * vv
            P = np.stack([X, LD.suelo(X.ravel(), Z.ravel()).reshape(X.shape), Z], -1)
            c = c_(98, 122, 176) * (1 + r.normal(0, .05, (n, 1))) + np.clip(r.normal(0, 4, (n, 3)), -8, 8)
            o.append(dict(P=P, w=np.full(n, w) * r.uniform(.75, 1.2, n), c=c, sem=r.integers(0, 2 ** 31, n).astype(np.uint32), az=r.random(n)))
        self.h = {k: np.concatenate([q[k] for q in o]) for k in o[0]}

    def mira(self, mallas, cerca):
        """mallas: [(V, F)] → (cámara del sol, distancias)"""
        ce, an, n = (FI.en(FI.sitio(0, 1.0)), 9.0, 1500) if cerca else (FI.en(-.8), 50.0, 2400)
        c = RA.CamaraB(n, n, ce + PA.AL_SOL * 900.0, ce, 36 * 900.0 / an)
        Z = np.full((n, n), 1e9, F32)
        for V, F in mallas:
            z, T = RA.traza(c, V, F)
            Z = np.minimum(Z, np.where(T >= 0, z, 1e9))
        return c, Z

    @staticmethod
    def cae(sol, P):
        """qué puntos quedan en sombra"""
        c, Z = sol
        p = c.pon(P.reshape(-1, 3))
        x, y = np.clip(p[:, 0].astype(int), 0, c.W - 1), np.clip(p[:, 1].astype(int), 0, c.H - 1)
        return (Z[y, x] < p[:, 2] - .05).reshape(P.shape[:-1])

    def en(self, cam, sol):
        h = self.h
        p = cam.pon(h['P'][:, PA.K // 2])
        px = h['w'] * cam.f / np.maximum(p[:, 2], .1)
        q = (p[:, 2] > .4) & (p[:, 0] > -60) & (p[:, 0] < W + 60) & (p[:, 1] > -60) & (p[:, 1] < H + 60) & (px > 1.7) & (px < 46)
        i = np.nonzero(q)[0]
        f = self.cae(sol, h['P'][i]).mean(1)
        e = smooth(.35, .95, f) * smooth(1.7, 2.6, px[i]) * smooth(46, 34, px[i])
        i, e = i[e > .12], e[e > .12]
        if not len(i):
            return None
        i_ = np.argsort(-px[i], kind='stable')
        i, e = i[i_], e[i_]
        P = cam.pon(h['P'][i].reshape(-1, 3))[:, :2].reshape(len(i), PA.K, 2)
        R = MO.registro(P, np.maximum(px[i] * (.4 + .6 * e), 1.4), np.clip(h['c'][i], 0, 255), sem=h['sem'][i], seco=.34, fase=3)
        return R


class Pasos:
    """la huella: cada pisada, en su sitio y a su hora. El hoyo guarda sombra por arriba y tiene al sol el labio de abajo"""

    def __init__(self):
        r = np.random.default_rng(12)
        s, v, h = [], [], []
        for k in range(FI.N):
            ta, fa = FI.TALLA[k], FI.FASE[k] / 24 * FI.CICLO
            b = (FI.N - 1) / 2 * FI.HUECO - FI.HUECO * k - ta * FI.V_ * (2.4 + fa + FI.CICLO)
            j = np.arange(-190, 40)
            s.append(ta * FI.L * j + b + r.normal(0, .012, len(j)))
            v.append(ta * .105 * np.where(j % 2 == 0, 1, -1) + r.normal(0, .016, len(j)))
            h.append(FI.T * (j - .54) - FI.CICLO - fa + .12)
        s, v, h = (np.concatenate(q) for q in (s, v, h))
        q = s > -64
        self.s, self.v, self.h = s[q], v[q], h[q]
        n = len(self.s)
        self.r, self.sem = r.random(n), r.integers(0, 2 ** 31, (3, n)).astype(np.uint32)
        self.g = r.normal(0, .22, (3, n))

    def en(self, cam, tau, sol):
        q = np.nonzero(self.h < tau)[0]
        p = cam.pon(FI.en(0.0)[None] + LD.d_ * self.s[q][:, None] + LD.l_ * self.v[q][:, None] + np.array((0, 1.0, 0)) * (LD.rampa()[0] * self.s[q])[:, None])
        d = p[:, 2]
        ok = (d > 1.0) & (p[:, 0] > -40) & (p[:, 0] < W + 40) & (p[:, 1] > -40) & (p[:, 1] < H + 40)
        q, d = q[ok], d[ok]
        if not len(q):
            return None
        t = np.linspace(-.5, .5, PA.K)[None]
        out = []
        for i, (ds, lar, an, col, seco) in enumerate(((.040, .23, .170, (150, 168, 206), .55), (.085, .15, .070, (104, 126, 178), .45), (-.085, .13, .036, (252, 246, 232), .50))):
            g = self.g[i][q]
            u = ((self.sem[i][q] % 9973) / 9973.0)
            lar = lar * (.60 + .75 * u)
            ss = self.s[q][:, None] + ds + .05 * (u - .5)[:, None] + t * (lar * np.sin(g))[:, None] - (.045 * (4 * t * t - .5) if i < 2 else -.02 * (4 * t * t - .5))
            vv = self.v[q][:, None] + .04 * (self.r[q] - .5)[:, None] + t * (lar * np.cos(g))[:, None]
            m, h0 = LD.rampa()
            P = LD.d_ * ss[..., None] + LD.l_ * vv[..., None] + np.array((0, 1.0, 0)) * (h0 + m * ss + .004)[..., None]
            px = an * cam.f / d * (.55 + .9 * self.r[q])
            c = np.broadcast_to(c_(*col), (len(q), 3)) * (1 + .10 * (u[:, None] - .5))
            if i == 2 and sol is not None:
                c = np.where(Sombra.cae(sol, P[:, PA.K // 2])[:, None], c_(120, 142, 192), c)
            k = (px > 1.1) & (u < (1.0, .85, .60)[i])
            if k.any():
                out.append(MO.registro(cam.pon(P[k].reshape(-1, 3))[:, :2].reshape(-1, PA.K, 2), np.clip(px[k], 1.3, 40), c[k], sem=self.sem[i][q][k], seco=seco, fase=3))
        return MO.junta(*out)


# ---------------------------------------------------------------- la nieve que se ensancha
def cumbrera():
    """dónde acaba la ladera y empieza el aire en el plano ancho: la línea estrecha de la que nace el blanco"""
    f = CACHE + 'cumbrera26.npy'
    if not os.path.exists(f):
        D = PA.fondo(FI.camino(4.4)[0], 3)
        y = np.where((D > 0).any(0), np.argmax(D > 0, axis=0) * 3.0, H + 60.0)
        np.save(f, np.interp(np.arange(W), np.arange(D.shape[1]) * 3 + 1.5, cv2.GaussianBlur(y[None].astype(F32), (0, 0), 4)[0]))
    return np.load(f)


def ola(d):
    """cuánto tarda el blanco en llegar a d píxeles de la cresta: estrecho y lento al nacer, y luego se suelta"""
    return 1.55 * (np.abs(d) / 760) ** .60


def ensancha():
    """los brochazos blancos: finos y pegados a la cresta los primeros; cada vez más anchos según se alejan. Van paralelos a la fila"""
    r = np.random.default_rng(1030)
    y_ = cumbrera()
    u = np.array((1217.0, -593.0)) / np.hypot(1217, 593)
    n_ = np.array((-u[1], u[0]))                                                    # hacia abajo y a la derecha
    k = np.polyfit(np.arange(W)[y_ < H], y_[y_ < H], 1)                              # la cresta, como recta
    a0 = np.array((0.0, k[1]))
    uc = np.array((1.0, k[0])) / np.hypot(1, k[0])
    nc = np.array((-uc[1], uc[0]))
    rs, hs = [], []
    for w, cu, d0, d1, ha in ((13, 2.4, -20, 30, .00), (27, 2.4, -80, 120, .03), (54, 2.5, -330, 380, .05), (92, 2.6, -760, 980, .07), (128, 2.2, -760, 980, .15)):
        L = 7.5 * w
        n = int(cu * (d1 - d0) * 2300 / (w * L)) + 8
        s, d = r.uniform(-150, 2300, n), r.uniform(d0, d1, n)
        c = a0 + uc * s[:, None] + nc * d[:, None]
        q = (c[:, 0] > -200) & (c[:, 0] < W + 200) & (c[:, 1] > -120) & (c[:, 1] < H + 120)
        c, d = c[q], d[q]
        n = len(c)
        g = np.arctan2(u[1], u[0]) + r.normal(0, .085, n) + np.pi * (r.random(n) < .5)
        l = L * r.uniform(.6, 1.35, n)
        t = np.linspace(-.5, .5, 7)[None]
        cv = r.normal(0, .05, n)[:, None] * l[:, None] * (4 * t * t - .5)
        P = np.stack([c[:, :1] + t * (l * np.cos(g))[:, None] - cv * np.sin(g)[:, None], c[:, 1:] + t * (l * np.sin(g))[:, None] + cv * np.cos(g)[:, None]], -1)
        b = r.random(n)
        co = c_(251, 249, 243) + (c_(228, 236, 247) - c_(251, 249, 243)) * (.80 * b[:, None] ** 2.4) + r.normal(0, 1.2, (n, 1))
        rs.append(MO.registro(P, w * r.uniform(.75, 1.25, n), np.clip(co, 0, 254), seco=.40, fase=1, seed=int(w)))
        hs.append(NIEVA[0] + ha + ola(d) + .14 * r.random(n))
    return Mano(MO.junta(*rs), np.concatenate(hs), tarda=.17)


def palidece(tau):
    """cuánta nieve hay entre ellos y nosotros, 0..1: la misma para los diez. Nadie desaparece a trozos: palidecen enteros, andando, hasta ser blanco"""
    return float(smooth(SE_VAN[0], SE_VAN[1], tau))


def nevada():
    """los mismos trazos con los que se pintó la última arista, ahora de nieve: la montaña sigue ahí debajo, apenas. → registro, blanco de cada trazo"""
    import esc_arista2 as A2
    R, _, c = A2.anochecer()
    R = dict(R)
    d = A2.cuadro('arista13')
    # el claroscuro de día de esos mismos trazos, bajado hasta casi nada
    r = np.random.default_rng(5)
    l = lum(R['c0'])
    q = np.zeros(len(l))
    k = R['luz'] == 0
    ref = {int(s): v for s, v in zip(d['sem'], lum(d['c0']))}
    q[k] = [ref.get(int(s), 200.0) for s in R['sem'][k]]
    q[~k] = 235
    s = np.clip(1 - q / 235.0, 0, 1) * (1 - .7 * smooth(1500, 1640, c[:, 0]) * smooth(420, 560, c[:, 1]))
    s = s[:, None]
    b = c_(253, 251, 246) - s * c_(27, 19, 5) + r.normal(0, 1.4, (len(l), 1)) + r.normal(0, .8, (len(l), 3))
    return R, np.clip(b, 0, 254).astype(F32), c


# ---------------------------------------------------------------- la escena
class Mano(MO.Quieta):
    def vivos(self, C, t):
        """como la de siempre, salvo que un trazo que está solo también se da poco a poco (el pincel lo daba entero de golpe)"""
        n = int(np.searchsorted(self.t, t, 'right'))
        if n > self.i:
            p = np.clip((t - self.t[self.i:n]) / np.maximum(self.d[self.i:n], 1e-3), 0, 1)
            p = (1 - (1 - p) ** 1.7).astype(F32)
            MO.dibuja(C, self.R, self.i, n, MO.diente(), SS, U, prog=np.r_[p, p[-1:]])


def primera_luz(dia):
    """la primera mano: sale de las dos luces de 2013, con pinceladas pequeñas junto a cada una y cada vez más grandes"""
    r = np.random.default_rng(85)
    m = 1500
    j, q, a = r.integers(0, 2, m), 420 * r.random(m) ** .72, r.uniform(0, 2 * np.pi, m)
    ce = np.array([d[:2] for d in DOS])
    x = np.r_[ce[j, 0] + 1.25 * q * np.cos(a), r.uniform(-60, W + 60, 1500)]
    y = np.r_[ce[j, 1] + .80 * q * np.sin(a) - .22 * 1.25 * q * np.cos(a), r.uniform(-30, H + 30, 1500)]
    k = dia(x, y)
    v = (np.arange(3000) < m) | (k > .40)                                           # las grandes, solo lejos
    x, y, k = x[v], y[v], k[v]
    n, e = len(x), smooth(.06, .52, k)
    w, l = (8 + 50 * e) * r.uniform(.72, 1.25, n), (44 + 300 * e) * r.uniform(.70, 1.30, n)
    g, t = np.radians(r.normal(-20, 13, n)), np.linspace(-.5, .5, 5)[None]
    P = np.stack([x[:, None] + t * (l * np.cos(g))[:, None], y[:, None] + t * (l * np.sin(g))[:, None]], -1)
    c = ramp([(.06, (255, 226, 170)), (.20, (253, 198, 142)), (.34, (238, 168, 136)), (.50, (206, 156, 158)), (.66, (182, 166, 190)), (.80, IMPRIMA)], k) * (1 + r.normal(0, .035, (n, 1))) + r.normal(0, 4, (n, 3))
    return MO.registro(P, w, np.clip(c, 0, 255), seco=.34, seed=86), k + .04 * r.random(n) - .02


class Fila(MO.Escena):
    nombre = 'fila'

    def __init__(self):
        super().__init__()
        self.h, self.pala, self.gente = lejos(), PA.Pala(), actores()
        self.sombra, self.pasos = Sombra(), Pasos()
        r = np.random.default_rng(83)
        n = 1500                                                                    # la imprimación del día: por las rendijas ya no asoma la noche
        x, y, l = r.uniform(-60, W + 60, n), r.uniform(-30, H + 30, n), r.uniform(180, 420, n)
        g, t = np.radians(r.normal(-22, 14, n)), np.linspace(-.5, .5, 5)[None]
        P = np.stack([x[:, None] + t * (l * np.cos(g))[:, None], y[:, None] + t * (l * np.sin(g))[:, None]], -1)
        c = c_(*IMPRIMA) * (1 + r.normal(0, .035, (n, 1))) + r.normal(0, 4, (n, 3))
        R = MO.registro(P, r.uniform(34, 74, n), np.clip(c, 0, 255), seco=.34, seed=84)
        o = np.argsort(-R['w0'], kind='stable')
        R = MO.toma(R, o)
        cc = MO.centro(R)
        h = self.t0 + self.dia(cc[:, 0], cc[:, 1]) + .05 * r.random(n) - .02
        R['c0'] = R['c1'] = np.clip(c_(*IMPRIMA) * (1 + r.normal(0, .035, (n, 1))) + r.normal(0, 4, (n, 3)), 0, 255).astype(F32)
        R1, h1 = primera_luz(self.dia)                                              # lo primero es luz: oro, luego rosa; y enseguida otra mano, ya del azul de la mañana
        self.pri = Mano(MO.junta(R1, R), np.r_[self.t0 + h1, h + .15], tarda=.16)
        self.quietas = [self.pri]
        self.blanca = None

    @staticmethod
    def dia(x, y):
        """a qué hora llega el día a cada punto del cuadro: sale de las dos luces, despacio, y se va soltando"""
        x, y = np.asarray(x, float), np.asarray(y, float)
        h = np.minimum(*[a + .92 * (np.hypot(x - cx, y - cy) / 1020) ** .56 for cx, cy, a in DOS])
        return h + .26 * smooth(330, 190, y) * smooth(690, 790, x) * smooth(1640, 1540, x)          # donde aún se está leyendo 2013, un poco más tarde

    def alba(self, col, x, y, tau):
        """el color de lo recién encendido: primero arrebol, y en medio segundo, mañana"""
        k = np.clip(1 - (tau - self.dia(x, y)) / .62, 0, 1) * smooth(1.75, .9, tau)
        l = lum(col)[:, None] / 255
        a = ramp([(0, (70, 48, 92)), (.45, (176, 98, 104)), (.80, (240, 160, 118)), (1, (255, 206, 160))], l[:, 0])
        return (col + (a - col) * (.80 * k)[:, None]).astype(F32)

    def nace(self, reg, tau, mas=0.0, r=None):
        """de un registro, los trazos que ya han empezado, y cuánto llevan"""
        if tau > 1.75:
            return reg, None
        c = MO.centro(reg)
        r = (reg['sem'] % 9973) / 9973.0 if r is None else r
        h = self.dia(c[:, 0], c[:, 1]) + mas + .030 * reg['fase'] + .10 * r
        q = np.nonzero(h < tau)[0]
        reg = MO.toma(reg, q)
        reg['c0'] = reg['c1'] = self.alba(reg['c0'], c[q, 0], c[q, 1], tau)
        return reg, np.clip((tau - h[q]) / .12, .02, 1).astype(F32)

    def da(self, C, reg, tau, mas=0.0):
        if reg is None or not len(reg['cnt']):
            return
        reg, pr = self.nace(reg, tau, mas)
        n = len(reg['cnt'])
        if n:
            MO.dibuja(C, reg, 0, n, MO.diente(), SS, U, prog=pr if pr is None else np.r_[pr, pr[-1:]])

    def viva(self, C, tau):
        """la ladera, la luz y la huella en el instante tau"""
        cam, w = FI.camino(tau)
        o = ojo(cam)
        ve = float(smooth(3.25, 2.55, tau))
        reg = M.visibles(o, self.h, o.fondo(2), bruma=lambda c, d, z: bruma(c, d, z, ve), tope=TOPE)
        self.da(C, reg, tau, .02)
        reg, _ = self.pala.en(cam, PA.fondo(cam))
        self.da(C, reg, tau, .05)
        gente = self.quienes(tau)
        sol = self.sombra.mira([(A.malla(tau)[2], A.solo) for k, A in gente if k < 3 or tau > 1.55], tau < 1.55)
        self.da(C, self.pasos.en(cam, tau, sol), tau, .12)
        self.da(C, self.sombra.en(cam, sol), tau, .16)
        return C

    def quienes(self, tau):
        return [(k, A) for k, A in enumerate(self.gente) if A is not None and (k == 0 or tau > (J0[k] - .5) * CLA)]

    def andan(self, C, tau):
        """los diez, de lejos a cerca"""
        cam, _ = FI.camino(tau)
        pal = palidece(tau)
        if pal > .985:
            return C
        for k, A in sorted(self.quienes(tau), key=lambda q: -np.linalg.norm(FI.en(FI.sitio(q[0], tau), 1.0) - cam.o)):
            nace = None
            if tau < 1.75:
                nace = lambda x, y, niv, r: .78 + .16 * r + .05 * niv < tau         # la figura entera a la vez, de los brochazos al detalle: si se pintara de arriba abajo, por un instante parecería alguien hundido en la nieve
            q = retrata(A, tau, cam, nace)
            if q is None:
                continue
            reg, lupa = q
            if tau < 1.75:
                c = MO.centro(reg)
                reg['c0'] = reg['c1'] = self.alba(reg['c0'], c[:, 0], c[:, 1], tau)
            if pal > 0:                                                             # cada pincelada se va hacia el color de la nieve que tiene detrás
                c = np.clip((MO.centro(reg) * SS).astype(int), 0, (W * SS - 1, H * SS - 1))
                reg['c0'] = reg['c1'] = (reg['c0'] + (np.maximum(C[c[:, 1], c[:, 0]], c_(214, 220, 230)) - reg['c0']) * pal).astype(F32)
            mancha(C, A, reg, lupa, .60 + .40 * pal)
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        return C

    def blanco(self):
        """el lienzo de nieve, terminado"""
        if self.blanca is None:
            self.blanca = self.nieva(np.ones((H * SS, W * SS, 3), F32) * c_(*IMPRIMA), BLANCO)
        return self.blanca

    def nieva(self, C, tau):
        """la nieve se ensancha y pasa por detrás de los que andan; ellos siguen andando, y se van quedando del color de la nieve"""
        if not hasattr(self, 'W_'):
            self.W_ = ensancha()
            R, b, c = nevada()
            R['c0'] = R['c1'] = b
            r = np.random.default_rng(6).random(len(b))
            y_ = np.interp(c[:, 0], np.arange(W), cumbrera())
            h = NIEVA[0] + .40 + .88 * ola(np.clip(.8 * (c[:, 1] - y_), -760, 760)) + .030 * R['fase'] + .14 * r
            self.R_ = Mano(R, h, tarda=.14)
            assert max(q.fin[-1] for q in (self.W_, self.R_)) <= BLANCO, [q.fin[-1] for q in (self.W_, self.R_)]
        for q in (self.W_, self.R_):
            q.i = 0
            q.fija(C, tau)
            q.vivos(C, tau)
        return self.andan(C, tau)

    def lienzo(self, t):
        tau = t - self.t0
        if tau >= BLANCO:
            return self.blanco().copy()
        self.pri.fija(self.C, t)
        C = self.C.copy()
        self.pri.vivos(C, t)
        k = float(smooth(1.10, 1.50, tau))
        if k > 0:                                                                   # pasada la primera luz, por las rendijas ya no asoma rosa, sino el azul de la mañana
            C += (c_(*IMPRIMA) - C) * (k * np.clip((C[..., :1] - C[..., 2:] + 34) / 30, 0, 1))
        self.viva(C, min(tau, 5.3))
        return self.nieva(C, tau) if tau > NIEVA[0] else self.andan(C, tau)


if __name__ == '__main__':
    import time
    i = time.time()
    e = Fila()
    e.empieza(MO.lee_base('segunda'))
    print('lista', round(time.time() - i, 1), 's', flush=True)
    for t in [float(x) for x in sys.argv[1:]]:
        i = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(e.t0 + t)))
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_fila_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
