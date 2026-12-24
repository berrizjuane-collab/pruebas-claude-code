"""esc_punta.py — la montaña que engaña. Detrás del hielo parece una punta; el hielo se parte, la cámara la rodea y la punta es una cresta.

Las pinceladas están clavadas en el relieve (mundo.py) y en el cielo; las del hielo viajan con su placa.
"""
import os
import sys

import cv2
import numpy as np

import apertura as AP
import guion as GU
import hielo as HI
import motor as MO
import mundo as M
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, ramp, smooth
from motor import CACHE, H, SALIDA, SS, U, W, c_

SOL = (283, 5)
AIRE = (86, 106, 158)
CIELO = [(-20, (44, 58, 104)), (-8, (56, 74, 124)), (0.0, (72, 92, 144)), (2.6, (96, 104, 154)), (4.6, (140, 122, 156)), (6.4, (152, 132, 162)), (8.6, (112, 124, 168)), (12.5, (62, 94, 148)), (22, (36, 66, 118)), (40, (24, 44, 88))]


def terreno():
    """los trazos de la montaña con sus dos colores: al sol y a la sombra"""
    f = CACHE + 'siembra_punta.npz'
    if os.path.exists(f):
        d = np.load(f)
        return {k: d[k] for k in d.files}
    m = S.malla_viva()
    l, g2 = S.luz(m, *SOL), S.luz(m, 265, 12)
    g = Ctx(S.NX, S.NY, 5)
    z, pe, br, ve = m['z'], m['pend'], m['brillo'], m['veta']
    luz = l['lam'] * (1 - .95 * l['sh'])
    lit = smooth(.05, .40, luz)
    fino, med = g.vnoise(700), g.fbm(160, 3)
    cos = np.clip((z - blur(z, 8.0)) / 11.0, -1, 1)
    rs = .66 * pe + .34 * cos + .06 * (.5 - med) + .10 * (.5 - fino) - .85 * br + .46 * np.clip(ve, -1.8, 1.8) + .25 * smooth(6200, 5000, z)
    ro = np.clip(smooth(1.02, 1.50, rs), 0, 1) * (1 - .75 * smooth(.60, .32, pe))
    # en la sombra también hay luz: el resplandor del poniente y el azul del cielo dibujan los volúmenes
    q = np.clip(.30 + 1.05 * g2['lam'] * (1 - .6 * g2['sh']) + .55 * (l['cie'] - .6) - .55 * l['ao'], 0, 1.15)
    fr = g.fbm(9, 3) - .5
    nv = ramp([(0, (18, 34, 76)), (.35, (38, 66, 118)), (.65, (68, 104, 156)), (1.1, (118, 152, 192))], q + .22 * fr)
    rc = ramp([(0, (13, 20, 42)), (.5, (28, 40, 74)), (1.1, (60, 72, 108))], q + .25 * (fino - .5))
    Cs = mix(nv, rc, ro[..., None])
    hon = smooth(6250, 7750, z)[..., None]                                    # hacia abajo la noche ya llegó
    Cs = Cs * (.40 + .60 * hon) + c_(9, 16, 40) * (1 - hon)
    q = np.clip(luz * 1.5, 0, 1) - .35 * l['ao'] + .12 * fr
    nl = ramp([(0, (196, 104, 92)), (.45, (238, 146, 104)), (.80, (252, 186, 140)), (1.05, (255, 214, 176))], q)
    rl = ramp([(0, (92, 44, 46)), (.6, (156, 78, 58)), (1.05, (204, 118, 82))], q + .25 * (fino - .5))
    Cl = mix(nl, rl, ro[..., None])
    a = lit[..., None] * smooth(7330, 7700, z + 260 * (g.fbm(18, 4) - .5))[..., None]
    h = M.siembra((Cs * (1 - a) + Cl * a).astype(F32), [(62, 0), (31, 9), (15, 9), (8.2, 10), (5.0, 13)], AP.CAJA)
    x, y = h['Q'][:, M.K // 2, 0], h['Q'][:, M.K // 2, 1]
    r = np.random.default_rng(6)
    n = len(x)
    j = r.normal(0, 8, (n, 1)) + np.clip(r.normal(0, 5, (n, 3)), -8, 8)
    for k, C in (('cs', Cs), ('cl', Cl)):
        c = M._muestra(C.astype(F32), x, y)
        h[k] = np.clip(c + j * np.clip(.40 + lum(c) / 130, 0, 1)[:, None], 0, 255).astype(F32)
    h['lit'] = M._muestra(lit.astype(F32), x, y)
    h['zz'] = (h['Q'][:, M.K // 2, 2] + 260 * (r.random(n) - .5)).astype(F32)
    h.pop('col')
    np.savez(f, **h)
    return h


def firmamento(seed=8, az=(60, 205), el=(-20, 34)):
    """trazos de cielo clavados en su rumbo: (n, K, 3) direcciones, ancho en radianes"""
    r = np.random.default_rng(seed)
    g = Ctx(1450, 400, seed)
    n1, n2 = g.fbm(3.0, 3, .5, 2.4), g.fbm(9, 3, .4, 2.0)
    o = []
    for nv, (w, L, cob) in enumerate(((.62, 7.0, 2.4), (.33, 4.6, 2.6), (.17, 2.8, 1.5)), 1):
        n = int(cob * (az[1] - az[0]) * (el[1] - el[0]) / (w * L))
        a, e = r.uniform(*az, n), r.uniform(*el, n)
        e = np.where(r.random(n) < .5, r.uniform(-7, 12, n), e)
        l = L * r.uniform(.55, 1.35, n)
        inc = np.radians(6 + 9 * np.sin(a / 11 + .4) + r.normal(0, 5, n))
        t = np.linspace(-.5, .5, M.K)[None]
        cu = r.normal(0, .25, n)[:, None]
        A = a[:, None] + t * l[:, None] * np.cos(inc)[:, None]
        E = e[:, None] + t * l[:, None] * np.sin(inc)[:, None] + cu * (t * t - .08) * w * 4
        i, k = np.clip(((e - el[0]) / (el[1] - el[0]) * 399).astype(int), 0, 399), np.clip(((a - az[0]) / (az[1] - az[0]) * 1449).astype(int), 0, 1449)
        q = e + 4.2 * (n1[i, k] - .5) + 2.2 * (n2[i, k] - .5) + r.normal(0, .35, n)
        c = ramp(CIELO, q)
        c = c * (1 + r.normal(0, .045, (n, 1))) + r.normal(0, 4.5, (n, 3))
        A, E = np.radians(A), np.radians(E)
        o.append(dict(D=np.stack([np.sin(A) * np.cos(E), np.cos(A) * np.cos(E), np.sin(E)], -1), w=np.radians(w * r.uniform(.8, 1.2, n)), c=np.clip(c, 0, 255).astype(F32), niv=np.full(n, nv, np.uint8), sem=r.integers(0, 2 ** 31, n).astype(np.uint32)))
    return {k: np.delete(np.concatenate([x[k] for x in o]), 39384, 0) for k in o[0]}      # menos una: salió torcida, y con el pincel enorme del final parecía un arañazo


def ve_cielo(ojo, s):
    c = s['D'] @ ojo.M
    z = np.maximum(c[..., 2], .05)
    P = np.stack([ojo.cx + ojo.f * c[..., 0] / z, ojo.cy - ojo.f * c[..., 1] / z], -1).astype(F32)
    m = 60
    ok = (c[..., 2].min(1) > .1) & (P[..., 0].max(1) > -m) & (P[..., 0].min(1) < ojo.W + m) & (P[..., 1].max(1) > -m) & (P[..., 1].min(1) < ojo.H + m)
    i = np.nonzero(ok)[0]
    n = len(i)
    w = (s['w'][i] * ojo.f).astype(F32)
    return dict(P=P[i].reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * M.K, cnt=np.full(n, M.K, np.int32), w0=w, w1=w, c0=s['c'][i], c1=s['c'][i], tipo=np.zeros(n, np.uint8), fase=s['niv'][i], sem=s['sem'][i],
                seco=np.array([0, .7, .55, .4], F32)[s['niv'][i]], masc=np.zeros(n, np.int8), id=i)


# ---------------------------------------------------------------- la cámara
PICO = (*R.utm(76.5661, 35.8118), 8051.0)
CRESTA = (*R.utm(76.5653, 35.8172), 7600.0)                # el medio de la montaña: de la cima Norte al hombro sur
LANZA = (10.30, 11.40)


def ojo(t, W=W, H=H):
    g = float(GU.giro(t))
    s = max(0.0, t - 3.2)
    az = GU.AZ0 - GU.GIRO * g - 2.6 * (1 - np.exp(-s / 5.0))
    ab = float(smooth(GU.ABRE[0] + .2, GU.ABRE[1] + .8, t))
    hf = 27.5 + 3.5 * ab
    ra = 8600.0 - 60 * t
    k2 = 1 - .33 * np.exp(-((az - 330) / 9.0) ** 2)                          # a 9,2 km y rumbo 329° está el K2: se pasa por delante, y el objetivo compensa
    hf = 2 * np.degrees(np.arctan(np.tan(np.radians(hf / 2)) / k2))
    ra *= k2
    c = np.array(PICO) * (1 - ab) + np.array(CRESTA) * ab
    # al principio la punta cae en lo alto de la esquirla; después, la cresta queda en el tercio de arriba
    dz = -520 * (1 - ab) - 60 * ab
    alto = 7450.0
    u = np.clip((t - LANZA[0]) / (LANZA[1] - LANZA[0]), 0, 1)
    if u > 0:                                                               # se tira hacia la arista: el pincel se hace enorme
        q = u * u * (1.6 - .6 * u)
        A = np.array((*R.utm(76.5657, 35.8127), 8050.0))
        ra = np.exp(np.log(ra) * (1 - q) + np.log(150.0) * q)
        c = c + (A + np.array((0, 0, -3.0)) - c) * smooth(0, .75, q)
        alto = alto + (8064 - alto) * (1 - (ra - 150) / (8600 - 150)) ** 1.0
        dz = dz * (1 - smooth(0, .75, q))
        dz = dz + ra * np.tan(np.radians(4.0 * smooth(10.92, LANZA[1], t)))       # y al final levanta la vista: la cumbre se cae del cuadro y queda el cielo
    a = np.radians(az)
    o = (c[0] + ra * np.sin(a), c[1] + ra * np.cos(a), alto)
    return M.Ojo(W, H, o, (c[0], c[1], c[2] + dz), hf, (-.013 * (1 - ab), 0))


ESQ = [(948, 40), (1016, 214), (1092, 420), (1172, 640), (1136, 872), (1030, 1036), (896, 1052), (806, 892), (778, 676), (848, 430), (898, 216)]


class Punta(MO.Escena):
    nombre = 'punta'

    def __init__(self):
        super().__init__()
        self.h, self.s = terreno(), firmamento()
        f = CACHE + 'hielo_punta.npz'
        if os.path.exists(f):
            z = np.load(f)
            self.I = {k: z[k] for k in z.files}
        else:
            hu = np.zeros((H, W), np.uint8)
            cv2.fillPoly(hu, [np.array(ESQ)], 1)
            y, x = np.mgrid[0:H, 0:W]
            lu = .46 * np.exp(-(((x - 950) / 560) ** 2 + ((y - 560) / 620) ** 2)) - .20
            T, P, ru, s = HI.lamina(W, H, 4, 34, 1.9, .56, lu.astype(F32), hu.astype(bool))
            self.I, _ = HI.pinta(T, P, ~hu.astype(bool), rumbo=ru)
            self.I['sitios'] = s
            np.savez(f, **self.I)
        s = self.I['sitios']
        k = {c: self.I[c] for c in self.I if c != 'sitios'}
        r = np.random.default_rng(5)
        pil = r.permutation(len(s) + 1)
        q = np.nonzero(k['placa'] >= 0)[0]
        k = self.I = MO.toma(k, q[np.lexsort((q, pil[k['placa'][q]]))])
        c = MO.centro(k)
        r = np.random.default_rng(12)
        d = np.hypot((c[:, 0] - W / 2) / 960, (c[:, 1] - H / 2) / 540)
        # de fuera hacia la esquirla, lo grueso primero
        self.ni = -.42 + .62 * (1.35 - np.clip(d, 0, 1.35)) / 1.35 + np.array([0, .0, .26, .50, .72])[k['fase']] + .16 * r.random(len(c))
        # cada placa: hacia dónde se va, cuándo arranca y cuánto gira
        dx = s[:, 0] - W / 2
        self.dir = np.sign(dx) + (dx == 0)
        lej = np.abs(dx) / (W / 2)
        self.t0 = GU.CRAC + .05 + .55 * lej ** 1.2 * r.uniform(.8, 1.2, len(s))
        self.vel = r.uniform(.85, 1.25, len(s))
        self.sal = np.stack([self.dir * r.uniform(3, 10, len(s)), r.uniform(-6, 6, len(s))], -1)
        self.gir = np.radians(r.uniform(-1, 1, len(s)) * 7)
        self.cai = r.uniform(-40, 60, len(s))
        self.sit = s

    def placas(self, t):
        """(desplazamiento, giro) de cada placa en t"""
        q = np.maximum(t - self.t0, 0)
        golpe = (1 - np.exp(-np.maximum(t - GU.CRAC, 0) / .035)) * (t >= GU.CRAC)
        x = self.dir * 420 * self.vel * q ** 2.1
        d = np.stack([x, self.cai * q ** 1.6], -1) + self.sal * golpe
        return d, self.gir * q ** 1.4 + self.gir * .10 * golpe

    def lienzo(self, t):
        C = np.ones((H * SS, W * SS, 3), F32) * (c_(70, 84, 136) if t > .8 else c_(34, 44, 82))
        o = ojo(t)
        # cielo y montaña
        s = ve_cielo(o, self.s)
        r = (s['sem'] % 9973) / 9973.0
        ya = (.05 + .30 * r + .14 * s['fase']) < t + .06
        s = MO.toma(s, ya) if t < 1.0 else s
        MO.dibuja(C, s, 0, len(s['cnt']), MO.diente(), SS, U)
        D = o.fondo(2)
        u = float(np.clip((t - LANZA[0]) / (LANZA[1] - LANZA[0]), 0, 1))
        h = self.h
        al = 7300 + 16 * t + 30 * max(0, t - 5.5)                                # el sol se va: la sombra sube por la pared
        k = (h['lit'] * smooth(al, al + 380, h['zz']))[:, None]
        h['col'] = h['cs'] * (1 - k) + h['cl'] * k
        reg = M.visibles(o, h, D, bruma=self.bruma, wmax=60 + 420 * u * u)
        if t < 1.7:
            c = MO.centro(reg)
            r = (reg['sem'] % 9973) / 9973.0
            nace = .02 + .85 * np.clip(np.hypot((c[:, 0] - 948) / 700, (c[:, 1] - 230) / 900), 0, 1) + np.array([0, 0, .16, .30, .42, .52])[reg['fase']] + .12 * r
            reg = MO.toma(reg, nace < t)
        if len(reg['cnt']):
            MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)
        self.hielo(C, t)
        return C

    def vista(self, t):
        """el tirón final acerca el cuadro hacia arriba a la derecha, justo hasta donde empieza a mirar el cruce"""
        z = 1 + .34 * float(smooth(10.75, LANZA[1], t))
        return (z - .5) / z, (.106 * (z - 1) + .5) / z, z

    @staticmethod
    def bruma(col, d, z):
        t = (1 - np.exp(-np.clip(d - 6500, 0, None) / 24000.0))[:, None]
        return col + (c_(*AIRE) - col) * t * .85

    def hielo(self, C, t):
        if t > 6.0:
            return
        k = self.I
        d, g = self.placas(t)
        p = np.maximum(k['placa'], 0)
        P = k['P']
        if t >= GU.CRAC:
            q = np.repeat(p, k['cnt'])
            v = P - self.sit[q]
            co, se = np.cos(g[q]), np.sin(g[q])
            P = (np.stack([v[:, 0] * co - v[:, 1] * se, v[:, 0] * se + v[:, 1] * co], -1) + self.sit[q] + d[q]).astype(F32)
        c = P[k['ini'] + k['cnt'] // 2]
        ok = (self.ni < t) & (c[:, 0] > -60) & (c[:, 0] < W + 60) & (c[:, 1] > -60) & (c[:, 1] < H + 60)
        if not ok.any():
            return
        # sombra que la lámina echa sobre lo que hay detrás
        if t >= .3:
            m = np.zeros((H // 4, W // 4), np.uint8)
            i = np.nonzero(ok & (k['fase'] == 1))[0]
            for a in i:
                q = P[k['ini'][a]:k['ini'][a] + k['cnt'][a]] / 4
                cv2.polylines(m, [np.round(q).astype(np.int32)], False, 255, max(2, int(k['w0'][a] / 4)))
            m = cv2.resize(cv2.GaussianBlur(m.astype(F32) / 255, (0, 0), 6), (W * SS, H * SS), interpolation=cv2.INTER_LINEAR)
            C *= (1 - .42 * m)[..., None]
        reg = MO.toma(dict(k, P=P), ok)
        MO.dibuja(C, reg, 0, len(reg['cnt']), MO.diente(), SS, U)


if __name__ == '__main__':
    import time
    i = time.time()
    e = Punta()
    print('lista', round(time.time() - i, 1), 's', len(e.h['w']), len(e.s['w']), len(e.I['cnt']), flush=True)
    for t in [float(x) for x in sys.argv[1:]]:
        i = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)))
        print(t, round(time.time() - i, 2), 's', flush=True)
        cv2.imwrite(f'{SALIDA}v_punta_{t:05.2f}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
