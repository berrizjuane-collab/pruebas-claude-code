"""yak.py — un yak hecho de pelo. No hay dibujo del animal: hay un cuerpo que nadie ve y unas tres mil pinceladas que cuelgan de él, y el peso hace el resto.

Ejes: x, hacia delante; y, hacia arriba; z, hacia quien mira. Metros. El paso es el del yak: patas de un lado y luego del otro, cuatro tiempos, sin prisa.
"""
import numpy as np

import rio
from base import F32, smooth

c_ = lambda *a: np.array(a, F32)
#             x, alto del lomo, medio alto, medio ancho  — de la grupa al cuello
LOMO = np.array([[-1.02, 1.10, .17, .13], [-.92, 1.17, .27, .25], [-.70, 1.23, .32, .33], [-.40, 1.23, .335, .37], [-.10, 1.26, .345, .38], [.20, 1.37, .375, .37], [.45, 1.46, .41, .34], [.64, 1.40, .40, .29],
                 [.82, 1.25, .34, .24], [1.00, 1.10, .28, .20], [1.14, 1.00, .23, .17]], float)
#        pata: x de la cadera/hombro, z, desfase
PATAS = dict(TI=(-.66, .19, .0), DI=(.44, .17, .25), TD=(-.66, -.19, .5), DD=(.44, -.17, .75))
CICLO, ZANCADA, APOYO = 1.5, .95, .64

PELAJES = dict(negro=((17, 18, 22), (54, 46, 44), (134, 118, 104)), pardo=((40, 24, 18), (112, 66, 40), (196, 146, 98)), pio=((24, 21, 23), (78, 60, 50), (164, 142, 120)), rubio=((96, 66, 40), (168, 124, 80), (224, 190, 142)))


def _seg(x, col):
    return np.interp(x, LOMO[:, 0], LOMO[:, col])


def pie(f):
    """dónde está la pezuña respecto a su cadera, en la fase f (0..1): apoyada, retrocede; en el aire, avanza"""
    f = f % 1.0
    if f < APOYO:
        return ZANCADA * APOYO * (.5 - f / APOYO), 0.0
    u = (f - APOYO) / (1 - APOYO)
    s = u * u * (3 - 2 * u)
    return ZANCADA * APOYO * (-.5 + s), .15 * np.sin(np.pi * u) ** 1.3


def pata(cad, f, atras):
    """cadera, codillo, menudillo y pezuña"""
    dx, dy = pie(f)
    p = np.array((cad[0] + dx + (.04 if atras else .02), dy, cad[2]))
    tob = p + (-.045 - .05 * (dy > 0), .085 + .3 * dy, 0)
    L1, L2 = .42, .40
    d = tob - cad
    D = min(np.hypot(d[0], d[1]), L1 + L2 - 1e-3)
    a = np.arccos(np.clip((L1 ** 2 + D ** 2 - L2 ** 2) / (2 * L1 * D), -1, 1))
    b = np.arctan2(d[1], d[0])
    s = -1 if atras else 1                                   # el corvejón, hacia atrás; la rodilla, hacia delante
    ro = cad + L1 * np.array((np.cos(b + s * a), np.sin(b + s * a), 0))
    return np.array([cad, ro, tob, p])


def _suaviza(P, veces=2):
    """la misma línea sin esquinas"""
    P = np.asarray(P, float)
    for _ in range(veces):
        a, b = .75 * P[:-1] + .25 * P[1:], .25 * P[:-1] + .75 * P[1:]
        P = np.concatenate([P[:1], np.stack([a, b], 1).reshape(-1, P.shape[1]), P[-1:]])
    return P


class Yak:
    def __init__(self, seed=1, pelaje='negro', carga='sal', n=3300, gorda=1.0, fino=1):
        r = np.random.default_rng(seed)
        self.r, self.pel, self.carga = r, np.array(PELAJES[pelaje], F32), carga
        self.pio = pelaje == 'pio'
        # raíces repartidas por el cuerpo, más densas donde el pelo es corto
        x = r.uniform(-1.05, 1.16, n)
        a = r.uniform(-.98, 1.0, n) * np.pi / 2                      # 1, el lomo; −1, la barriga; solo el lado que se ve
        lej = r.random(n) < .10                                      # unas pocas, del lado de allá, para el contorno del lomo
        self.x, self.a, self.lej = x, a, lej
        self.f = r.random((n, 5))
        self.n = n
        self.gorda, self.fino = gorda, fino                                        # fino: cuántas veces más pinceladas en la cabeza, para verla de cerca
        self.seed = r.integers(0, 2 ** 31, 60000).astype(np.uint32)

    # ---- el cuerpo que no se ve
    def raiz(self, x, a, z_=1.0):
        al, me, an = _seg(x, 1), _seg(x, 2), _seg(x, 3)
        c, s = np.cos(a), np.sin(a)
        y = al - me + me * np.sign(s) * np.abs(s) ** .85
        z = an * np.abs(c) ** .8 * z_
        nx = np.gradient(LOMO[:, 1], LOMO[:, 0])
        N = np.stack([-.4 * np.interp(x, LOMO[:, 0], nx) * np.maximum(s, 0), s / me * .4, c / an * .4 * z_], -1)
        return np.stack([x, y, z], -1), N / np.linalg.norm(N, axis=1, keepdims=True)

    def pelos(self, t, fase, viento=.0):
        """→ hebras (n, 6, 3), normal, cota de orden, largo"""
        x, a, f = self.x, self.a, self.f
        P, N = self.raiz(x, a, np.where(self.lej, -.6, 1.0))
        s = np.sin(a)
        flan = smooth(.55, -.35, s)                                                # 0, lomo; 1, falda
        L = (.12 + .08 * f[:, 0]) + (.06 + .10 * f[:, 0]) * flan * np.interp(x, [-1.05, -.8, .0, .5, .9, 1.16], [.8, 1.05, .95, 1.10, .85, .45])
        L = L + .10 * np.exp(-((x - .45) / .22) ** 2) * (1 - flan)                 # la crin de la cruz
        # el pelo sale hacia fuera y hacia atrás, y enseguida cae
        d0 = N * .55 + np.stack([-.55 * np.ones_like(x), -.35 * np.ones_like(x), 0 * x], -1) + (f[:, 1:4] - .5) * .42
        d0 /= np.linalg.norm(d0, axis=1, keepdims=True)
        w = 2 * np.pi * (fase * 2)
        va = .055 * np.sin(w - 2.2 - 1.6 * x) + .020 * np.sin(2.3 * w + 9 * f[:, 4])                   # la falda se columpia con el paso, y llega tarde
        va = va + viento * (.10 + .10 * np.sin(5.1 * t + 3.0 * x + 5 * f[:, 4]))
        m = 7
        u = np.linspace(0, 1, m)[None, :, None]
        g = np.stack([va, -np.ones_like(va), .03 * np.sin(w + 4 * x)], -1)
        k = u ** 1.0
        caida = np.clip(.45 + .9 * flan, 0, 1.1)[:, None, None]
        Q = P[:, None] + L[:, None, None] * (d0[:, None] * (u - .5 * caida * u ** 2) + g[:, None] * (.5 * caida * u ** 2 + .25 * u ** 3 * flan[:, None, None]) * 1.25)
        return Q, N, s, L, flan

    # ---- la figura entera, en un instante
    def en(self, t, esc, X, Y, espejo=1, giro=.30, luz=(-.35, .75, .55), pinta=1.0, tono=None, viento=.3, cabeza=0.0, desf=0.0):
        """esc: px por metro; (X, Y): dónde pisa. → dict para dibujar. pinta: 0..1, cuánto lleva pintado. tono: función (P en pantalla, col, luz) → col"""
        fase = (t / CICLO + desf) % 1.0
        bob = .018 * np.cos(4 * np.pi * fase)
        ca, sa = np.cos(giro), np.sin(giro)
        l = np.array(luz, float) / np.linalg.norm(luz)
        S = []                                                                     # (hebras px (n, m, 2), w0, w1, c0, c1, seco)

        def proy(Q, by=True):
            Q = np.asarray(Q, float)
            x, y, z = Q[..., 0], Q[..., 1] + (bob if by else 0), Q[..., 2]
            u = x * ca + z * sa
            return np.stack([X + espejo * esc * u, Y - esc * (y + .10 * (z * ca - x * sa))], -1)

        def mete(Q, w0, w1, c0, c1, seco=.45, by=True, orden=None):
            Q = proy(Q, by)
            n = len(Q)
            b = lambda v, k: np.broadcast_to(np.asarray(v, F32), (n, k) if k > 1 else (n,)).copy()
            o = np.arange(n) if orden is None else np.argsort(orden, kind='stable')
            S.append((Q[o].astype(F32), (b(w0, 1) * esc)[o], (b(w1, 1) * esc)[o], b(c0, 3)[o], b(c1, 3)[o], b(seco, 1)[o]))
        r = np.random.default_rng(int(self.seed[0]))
        os_, me_, cl_ = self.pel

        def patas(ls, osc):
            for q in ls:
                x, z, f = PATAS[q]
                atras = q[0] == 'T'
                h = np.array((x, .70, z))
                J = pata(h, fase + f, atras)
                n = 46
                u = r.random(n)
                k = np.interp(u, [0, .45, .80, 1], [0, 1, 2, 3])
                i = np.minimum(k.astype(int), 2)
                B = J[i] + (J[i + 1] - J[i]) * (k - i)[:, None]
                an = np.interp(u, [0, .3, .5, .8, .93, 1], [.125, .092, .062, .048, .055, .062])
                th = r.uniform(-1, 1, n)
                T = (J[i + 1] - J[i])
                T /= np.linalg.norm(T, axis=1, keepdims=True)
                C = np.stack([T[:, 1], -T[:, 0], 0 * u], -1) * espejo
                O = B - (T[:, 1:2] * np.array([[-1, 0, 0]]) + T[:, 0:1] * np.array([[0, 1, 0]])) * (th * an)[:, None] * .82
                la = .075 + .05 * r.random(n)
                Q = np.stack([O - T * la[:, None], O - T * .3 * la[:, None], O + T * .4 * la[:, None], O + T * la[:, None]], 1)
                Q[..., 1] = np.maximum(Q[..., 1], .004)
                lz = np.clip(.32 - .42 * th * (1 if l[0] < 0 else -1) + .25 * r.random(n), 0, 1) * osc
                col = os_ + (cl_ * .8 - os_) * lz[:, None]
                pz = u > .93
                col[pz] = c_(34, 30, 30)
                mete(Q, .030 + .012 * r.random(n), .042, col, col, .30, by=False, orden=u + .3 * np.abs(th))
        # ---- lo de allá
        patas(('TD', 'DD'), .35)
        # la cola: un plumero que va y viene
        n = 90
        q = r.random((n, 4))
        ba = np.array((-1.03, 1.05, .02))
        sw = .16 * np.sin(2 * np.pi * (fase + .1) + .6)
        u = np.linspace(0, 1, 7)[None, :, None]
        la = .50 + .32 * q[:, 0]
        d = np.stack([-.20 - .26 * q[:, 1] + sw * .6, -.92 * np.ones(n), (q[:, 2] - .5) * .5], -1)
        Q = ba + (q[:, None, 1:4] - .5) * (.05, .10, .06) + la[:, None, None] * (d[:, None] * u + np.array((-.18, .12, 0)) * (u * (1 - u)) * 1.6 + np.array((sw, 0, 0)) * u ** 2 * .8)
        lz = (.25 + .65 * q[:, 3])[:, None]
        c = os_ + (cl_ - os_) * lz
        mete(Q, .030, .008, c * .8, c * 1.12, .55, orden=q[:, 3])
        # la masa: brochazos anchos por debajo del pelo
        n = 230
        x, a = r.uniform(-.94, 1.06, n), r.uniform(-.80, .36, n) * np.pi / 2
        P, N = self.raiz(x, a)
        tg = np.stack([np.ones(n) * .3, -np.ones(n), 0 * x], -1) * .11
        Q = np.stack([P - tg, P, P + tg * 1.2], 1)
        lz = np.clip(N @ l, 0, 1)[:, None]
        c = os_ * .82 + (me_ - os_) * lz * .75
        mete(Q, .115, .100, c, c * .9, .25, orden=x - .25 * a)                    # de la grupa a la cabeza: en el sentido en que cruza
        if self.fino == 1:
            self._bulto(mete, r, fase, cabeza)
        patas(('TI', 'DI'), .85)
        # ---- el pelo: primero la falda, luego el flanco, por último el lomo
        Q, N, s, L, flan = self.pelos(t, fase, viento * espejo)
        lz = np.clip(.02 + 1.18 * np.clip(N @ l, 0, 1) ** 1.5 + .30 * (self.f[:, 3] - .5) - .10 * flan, 0, 1)
        k = np.clip(lz * 1.5, 0, 1)[:, None], np.clip(lz * 1.7 - .75, 0, 1)[:, None]
        c = os_ + (me_ - os_) * k[0] + (cl_ - me_) * k[1]
        if self.pio:                                                              # manchas blancas
            bl = (np.sin(3.1 * self.x + 1.0) + .9 * np.sin(4.7 * self.a + 2.2 * self.x) + .25 * (self.f[:, 2] - .5)) > .62
            c = np.where(bl[:, None], c_(150, 146, 134) + (c_(240, 238, 222) - c_(150, 146, 134)) * lz[:, None], c)
        c = c * (.86 + .28 * self.f[:, 4:5])
        pu = c + (c_(226, 226, 206) - c) * (.10 + .16 * self.f[:, 1:2]) * flan[:, None]                      # polvo de sal en las puntas
        w = (.017 + .017 * self.f[:, 0] ** 2) * self.gorda
        mete(Q, w, w * .30, c, pu, .42, orden=s + .22 * (self.f[:, 2] - .5) - 9 * self.lej)
        # ---- la carga
        self._cabeza(mete, r, l, fase, t, cabeza)
        if self.carga:
            self._carga(mete, r, l, fase, t)
        # ---- todo junto
        cn = np.concatenate([np.full(len(q[0]), q[0].shape[1], np.int32) for q in S])
        P = np.concatenate([q[0].reshape(-1, 2) for q in S]).astype(F32)
        w0, w1 = np.concatenate([q[1] for q in S]).astype(F32), np.concatenate([q[2] for q in S]).astype(F32)
        c0, c1, se = np.concatenate([q[3] for q in S]), np.concatenate([q[4] for q in S]), np.concatenate([q[5] for q in S]).astype(F32)
        n = len(cn)
        ini = np.concatenate([[0], np.cumsum(cn)[:-1]]).astype(np.int64)
        if tono is not None:
            m = P[ini + cn // 2]
            c0, c1 = tono(m, c0), tono(m, c1)
        d = dict(P=P, ini=ini, cnt=cn, w0=np.maximum(w0, 1.3), w1=np.maximum(w1, .8), c0=np.clip(c0, 0, 255).astype(F32), c1=np.clip(c1, 0, 255).astype(F32), tipo=np.zeros(n, np.uint8),
                 sem=self.seed[:n].copy(), seco=se, masc=np.zeros(n, np.int8))
        if pinta < 1:
            # se pinta en su orden, y cada pelo sale de su raíz. Un brochazo ancho tarda más que un pelo: cuenta la pintura que lleva
            sg = np.hypot(*np.diff(P, axis=0, append=P[-1:]).T)
            sg[ini + cn - 1] = 0
            o = np.cumsum(np.add.reduceat(sg, ini) * (w0 + w1))
            o = np.concatenate([[0], o[:-1] / o[-1]])
            g = np.clip((pinta * 1.25 - o) / .25, 0, 1)
            m = ini + (g * (cn - 1)).astype(int)
            ok = g > .02
            q = np.repeat(np.arange(n), cn)
            j = np.arange(len(P)) - ini[q]
            f = np.minimum(1.0, (g[q] * (cn[q] - 1)) / np.maximum(j, 1e-6))
            P0 = P[ini[q]]
            d['P'] = np.where(((j > g[q] * (cn[q] - 1)) & (g[q] < 1))[:, None], P[m[q]], P).astype(F32)
            d = {k: (v[ok] if k != 'P' else v) for k, v in d.items()}
        return d

    def _carga(self, mete, r, l, fase, t):
        """dos sacos de lana a listas, atados a la montura de madera; dentro va la sal"""
        PAL = dict(sal=[(228, 220, 196), (150, 44, 34), (228, 220, 196), (30, 44, 50), (228, 220, 196), (150, 44, 34)], grano=[(196, 142, 62), (120, 54, 28), (214, 170, 88), (70, 84, 52), (196, 142, 62), (120, 54, 28)],
                   casa=[(120, 40, 46), (214, 178, 96), (40, 92, 92), (120, 40, 46), (206, 196, 170), (40, 92, 92)])[self.carga]
        va = .018 * np.sin(4 * np.pi * fase - .7)
        # la manta de debajo
        n = 120
        x, h = r.uniform(-.62, .30, n), r.uniform(-.1, 1, n)
        P, N = self.raiz(x, (.30 + .66 * h) * np.pi / 2)
        P = P + N * .05
        tg = np.array((.085, .0, 0))
        Q = np.stack([P - tg, P, P + tg], 1)
        cb = np.where((np.abs(h - .22) < .10)[:, None], c_(196, 150, 70), c_(104, 34, 32)) * (.55 + .6 * np.clip(N @ l, 0, 1))[:, None]
        mete(Q, .055, .05, cb, cb, .35, orden=h)
        for cx, cy, a, b, gi in ((-.36, .97, .235, .30, -.10), (.10, 1.02, .225, .31, .08)):
            n = 300
            u, v = r.uniform(-1, 1, n), r.uniform(-1, 1, n)
            ro = (np.abs(u) ** 3.2 + np.abs(v) ** 3.2) ** (1 / 3.2)
            ok = ro < 1
            u, v = u[ok], v[ok]
            n = len(u)
            ab = np.sqrt(np.clip(1 - np.maximum(np.abs(u), np.abs(v)) ** 2.6, 0, 1))
            ci = 1 - .10 * np.exp(-((v - .28) / .10) ** 2) - .10 * np.exp(-((v + .38) / .10) ** 2)
            X_, Y_ = u * a * ci, v * b
            Pc = np.stack([cx + X_ * np.cos(gi) - Y_ * np.sin(gi) + va * .6, cy + X_ * np.sin(gi) + Y_ * np.cos(gi) + va, .33 + .17 * ab], -1)
            N = np.stack([u * .9, v * .9, .35 + ab], -1)
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            k = np.clip(((v + 1) / 2 * len(PAL) * .999), 0, len(PAL) - 1).astype(int)
            fr = (v + 1) / 2 * len(PAL) - k
            c = np.array(PAL, F32)[k]
            c = np.where((np.abs(fr - .5) < .16)[:, None], c * .72 + c_(20, 16, 14) * .28, c)
            lz = np.clip(.26 + .92 * np.clip(N @ l, 0, 1) + .16 * (r.random(n) - .5), 0, 1.15)[:, None]
            c = c * (.20 + .86 * lz)
            tg = np.stack([np.cos(gi) * np.ones(n), np.sin(gi) * np.ones(n), -.25 * u], -1) * .062
            Q = np.stack([Pc - tg, Pc + (0, -.006, 0), Pc + tg], 1)
            mete(Q, .036, .030, c, c * .96, .34, orden=ab + .1 * r.random(n))
            for v0 in (.28, -.38):                                                 # las sogas
                th = np.linspace(-1, 1, 9)
                Xs, Ys = th * a * .94, np.full(9, v0 * b) - .02 * (1 - th ** 2)
                L_ = np.stack([cx + Xs * np.cos(gi) - Ys * np.sin(gi) + va * .6, cy + Xs * np.sin(gi) + Ys * np.cos(gi) + va, .345 + .17 * np.sqrt(np.clip(1 - np.abs(th) ** 2.6, 0, 1))], -1)
                for e, co in ((0, (58, 40, 26)), (.009, (206, 172, 116))):
                    mete(np.stack([L_[i:i + 3] + (0, e, .01) for i in range(0, 7, 2)]), .016 if not e else .010, .016 if not e else .010, co, co, .2)
        # la montura: dos cruces de madera
        for x0 in (-.44, .20):
            top = _seg(x0, 1) + .17
            Q = np.array([[(x0 - .03, top - .26, .20), (x0, top - .1, .13), (x0 + .02, top + .05, .02)], [(x0 + .05, top - .28, .22), (x0 + .02, top - .1, .12), (x0 - .01, top + .06, .0)]])
            mete(Q, .034, .030, (112, 74, 44), (164, 118, 74), .3)
        # la cincha
        L_, _ = self.raiz(np.full(9, .26), np.linspace(.55, -.95, 9) * np.pi / 2)
        L_ = L_ + (0, 0, .06)
        mete(np.stack([L_[i:i + 3] for i in range(0, 7, 2)]), .030, .030, (150, 44, 36), (110, 34, 30), .3)

    def _ejes(self, fase, sube):
        """la cabeza cabecea con el paso: dónde está y hacia dónde mira"""
        cab = .030 * np.sin(4 * np.pi * fase + .9)
        o = np.array((1.17, .99 + cab + sube, .02))
        a = np.radians(-52 + 26 * sube / .2 + 2.0 * np.sin(4 * np.pi * fase + .4))
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        return cab, o, R, lambda Q: 1.22 * np.asarray(Q, float) @ R.T + o

    def _bulto(self, mete, r, fase, sube):
        """la mancha del cuello, la cabeza y los cuernos: se ve qué animal es desde el primer brochazo"""
        cab, o, R, en = self._ejes(fase, sube)
        os_, me_, _ = self.pel
        n = 60
        q = r.random((n, 3))
        P = np.array((.80, 1.06, .0)) + (o - np.array((.80, 1.08, .0))) * q[:, :1] + np.stack([0 * q[:, 0], (q[:, 1] * 2 - 1) * (.22 - .10 * q[:, 0]) * (1.0 if self.fino == 1 else .62), 0 * q[:, 0]], -1)
        d = np.array((.03, -.10, 0))
        c = os_ * .9 + (me_ - os_) * .35 * q[:, 2:3]
        mete(np.stack([P - d, P, P + d], 1), .085, .07, c, c, .25)
        x = np.sort(r.random(34))
        P = np.stack([x * .43, (r.random(34) * 2 - 1) * np.interp(x, [0, .22, .5, .8, 1], [.10, .115, .085, .058, .042]), 0 * x], -1)
        d = np.array((.05, -.004, 0))
        c = os_ * .9 + (me_ - os_) * .35 * r.random((34, 1))
        mete(en(np.stack([P - d, P, P + d], 1)), .062, .052, c, c, .25)
        if self.fino == 1:
            for k in (-1, 1):
                self._cuerno(mete, en, k, None, .55)

    def _cabeza(self, mete, r, l, fase, t, sube):
        os_, me_, cl_ = self.pel
        cab, o, R, en = self._ejes(fase, sube)
        F = self.fino
        fw = F ** -.62                                                             # más pinceladas, más finas
        # el cuello: une la cruz con la cabeza
        n = 420 * F
        q = r.random((n, 5))
        x = q[:, 0]
        ej = np.array((.80, 1.08, .02)) + (o + (.02, .02, 0) - np.array((.80, 1.08, .02))) * x[:, None]
        an = (q[:, 1] * 2 - 1)
        P = ej + np.stack([0 * x, an * (.27 - .12 * x), .22 - .05 * x - .10 * an ** 2], -1)
        la = (.12 + .13 * q[:, 2] * (an < .2)) * (1.0 if F == 1 else 1.35)
        d = np.stack([-.55 + .45 * x + .3 * (q[:, 4] - .5), -np.ones(n), 0 * x], -1)
        Q = np.stack([P, P + d * .4 * la[:, None], P + d * .75 * la[:, None] + (.0, -.02, 0), P + d * la[:, None] + (.012 * np.sin(4 * np.pi * fase), -.05, 0)], 1)
        lz = np.clip(.02 + .62 * np.maximum(an, 0) ** 1.3 + .32 * q[:, 3], 0, 1)[:, None]
        c = os_ + (me_ - os_) * np.clip(lz * 1.6, 0, 1) + (cl_ - me_) * np.clip(lz * 1.6 - .8, 0, 1)
        mete(Q, .024 * fw, .008 * fw, c, c * 1.1, .4, orden=an + .2 * q[:, 4])
        # el cuerno y la oreja de allá
        self._cuerno(mete, en, -1, l)
        if F > 1:
            self._cara(mete, en, R, r, l)
        else:
            # el cráneo: una cuña, ancha en la frente y chata en el morro
            n = 520 * F
            q = r.random((n, 5))
            x = q[:, 0] ** .9                                                          # 0, nuca; 1, morro
            me = np.interp(x, [0, .22, .5, .8, 1], [.135, .150, .118, .088, .070])
            pr = np.interp(x, [0, .22, .5, .8, 1], [.12, .15, .115, .092, .070])
            an = q[:, 1] * 2 - 1
            ce = np.interp(x, [0, .4, .8, 1], [.0, .0, -.010, -.020])
            P = np.stack([x * .46, ce + an * me, pr * np.sqrt(np.clip(1 - an ** 2, 0, 1))], -1)
            N = np.stack([.25 * x - .1, an, np.sqrt(np.clip(1 - an ** 2, 0, 1)) + .05], -1)
            N = N / np.linalg.norm(N, axis=1, keepdims=True)
            lz = np.clip(.06 + 1.0 * np.clip((N @ R.T) @ l, 0, 1) ** 1.2 + .22 * (q[:, 2] - .5), 0, 1)[:, None]
            c = os_ + (me_ - os_) * np.clip(lz * 1.6, 0, 1) + (cl_ - me_) * np.clip(lz * 1.6 - .8, 0, 1)
            mo = smooth(.80, .90, x)[:, None]                                          # el morro, gris y claro
            c = c + (c_(150, 136, 128) * (.45 + .7 * lz) - c) * mo
            la = (.040 + .030 * q[:, 3]) * (1 - .4 * mo[:, 0])
            d = np.stack([np.ones(n), -.10 * np.ones(n) - .5 * (an < -.5), 0 * x], -1)
            Q = np.stack([P - d * la[:, None], P, P + d * la[:, None]], 1)
            mete(en(Q), .022 * fw, .011 * fw, c, c * 1.05, .30, orden=np.sqrt(np.clip(1 - an ** 2, 0, 1)) + .1 * q[:, 4])
        # el flequillo
        n = 130 if F == 1 else 300
        q = r.random((n, 4))
        P = np.stack([-.03 + .08 * q[:, 0], .085 + .06 * q[:, 1], -.10 + .24 * q[:, 2]], -1)
        d = np.stack([.10 + .13 * q[:, 3] * (1.0 if F == 1 else .45), .01 - .09 * q[:, 0] * (1.0 if F == 1 else .5), .03 * q[:, 1]], -1)
        c = me_ + (cl_ - me_) * q[:, 3:4] * .8
        mete(en(np.stack([P, P + d * .5 + (0, .012, 0), P + d], 1)), .020 * fw, .007 * fw, c, c * 1.1, .4)
        # ojo, ollar y boca
        if F > 1:
            self._ojo(mete, en)
        else:
            mete(en([[(.148, .034, .150), (.170, .036, .154), (.192, .032, .150)]]), .030, .028, (14, 11, 10), (14, 11, 10), .0)
            mete(en([[(.166, .046, .158), (.172, .046, .158)]]), .008, .008, (226, 232, 220), (226, 232, 220), .0)
            mete(en([[(.132, .058, .152), (.166, .066, .154), (.200, .056, .150)]]), .012, .007, me_ * 1.05, me_ * .9, .3)          # el párpado, tranquilo
            mete(en([[(.418, .018, .072), (.436, .010, .070), (.446, -.008, .066)]]), .022, .014, (22, 18, 18), (22, 18, 18), .0)
            mete(en([[(.452, -.058, .050), (.400, -.062, .078), (.340, -.060, .090)]]), .010, .006, (36, 28, 26), (50, 40, 36), .1)
        # la oreja, con su borla roja; el cuerno
        for k in range(16):
            q = r.random(3)
            P = np.array((.01 + .03 * q[0], .070 - .03 * q[1], .13))
            mete(en([[P, P + (-.05, -.03 - .02 * q[1], .07), P + (-.09, -.075 - .03 * q[2], .09)]]), .022, .008, me_ * (.7 + .5 * q[2]), me_ * (.8 + .5 * q[2]), .35)
        sw = .03 * np.sin(4 * np.pi * fase - 1.0)
        ba = en([(-.075, .0, .215)])[0]
        for k in range(26):
            q = r.random(3)
            P = ba + (q - .5) * (.03, .02, .02)
            mete([[P, P + (sw * .4 + (q[0] - .5) * .02, -.07, 0), P + (sw + (q[0] - .5) * .07, -.13 - .05 * q[1], 0)]], .012, .007, (206, 48, 34), (150, 26, 24), .3)
        self._cuerno(mete, en, 1, l)
        # el collar y el cencerro
        C = np.array((1.00, .82 + .5 * cab, .10))
        an = np.linspace(-1.2, 1.0, 9)
        L_ = np.stack([.99 + .06 * np.sin(an), .98 + .16 * np.sin(an * 1.3) + .4 * cab, .17 + .04 * np.cos(an)], -1)
        mete(np.stack([L_[i:i + 3] for i in range(0, 7, 2)]), .034, .034, (156, 44, 36), (196, 70, 44), .25)
        sw = .045 * np.sin(4 * np.pi * fase - .5)
        b = np.array((.98 + sw, .765 + .4 * cab, .22))
        for k in np.linspace(-1, 1, 7):
            mete([[b + (k * .030, .055, 0), b + (k * .045, .0, 0), b + (k * .058 + sw * .1, -.060, 0)]], .020, .022, np.array((236, 190, 96)) * (.62 + .38 * (k < .1)) * (1 - .35 * abs(k)), np.array((150, 104, 44)) * (.9 - .3 * abs(k)), .15)

    def _cara(self, mete, en, R, r, l):
        """la cara de cerca: frente ancha, quijada con barba, morro romo y pelado, ojo grande y manso"""
        os_, me_, cl_ = self.pel
        kx = [0, .12, .25, .45, .65, .82, .93, 1.0]
        arr = lambda x: np.interp(x, kx, [.125, .150, .150, .124, .106, .102, .092, .050])
        aba = lambda x: np.interp(x, [0, .15, .35, .60, .80, .93, 1.0], [-.13, -.158, -.142, -.116, -.108, -.104, -.062])
        LX = .485
        n = 3000
        q = r.random((n, 6))
        x = q[:, 0] ** .9 * .985
        an = q[:, 1] * 2 - 1
        ce, me = (arr(x) + aba(x)) / 2, (arr(x) - aba(x)) / 2
        h = np.sqrt(np.clip(1 - an ** 2, 0, 1))
        pr = np.interp(x, [0, .22, .5, .8, 1], [.12, .15, .118, .100, .070])
        P = np.stack([x * LX, ce + an * me * .97, pr * h], -1)
        N = np.stack([.25 * x - .1 + .9 * smooth(.90, 1.0, x), an * 1.05, h + .05], -1)
        N = N / np.linalg.norm(N, axis=1, keepdims=True)
        hueco = np.exp(-(((x * LX - .172) / .060) ** 2 + ((P[:, 1] - .034) / .046) ** 2)) + .45 * np.exp(-(((x - .62) / .10) ** 2 + ((an - .05) / .35) ** 2))       # la cuenca del ojo y el hoyo de la mejilla
        lz = np.clip(.05 + 1.0 * np.clip((N @ R.T) @ l, 0, 1) ** 1.15 - .30 * hueco + .26 * (q[:, 2] - .5), 0, 1)[:, None]
        c = os_ + (me_ - os_) * np.clip(lz * 1.6, 0, 1) + (cl_ - me_) * np.clip(lz * 1.6 - .8, 0, 1)
        mo = smooth(.77, .87, x + .03 * (q[:, 5] - .5) - .02 * np.abs(an))[:, None]
        piel = c_(70, 58, 58) + (c_(206, 190, 176) - c_(70, 58, 58)) * np.clip(lz * 1.25 + .08, 0, 1)
        c = c + (piel - c) * mo
        ba = smooth(-.35, -.85, an) * (1 - mo[:, 0])                                   # la barba cuelga
        la = (.034 + .030 * q[:, 3]) * (1 - .55 * mo[:, 0]) * (1 + 1.1 * ba)
        gi = -.10 + .55 * np.exp(-((x - .16) / .10) ** 2) * (an - .3) - 1.15 * ba - .9 * smooth(.88, 1.0, x) * an
        d = np.stack([np.cos(gi), np.sin(gi), 0 * x], -1)
        Q = np.stack([P - d * .6 * la[:, None], P, P + d * la[:, None]], 1)
        w = np.where(mo[:, 0] > .5, .0115, .0098) * (.7 + .6 * q[:, 4])
        mete(en(Q), w, w * .55, c, c * 1.05, .30, orden=h * .8 + .25 * q[:, 4] - .5 * ba)
        o = lambda P_, w0, w1, c0, c1, se=.1: mete(en([_suaviza(P_)]), w0, w1, c0, c1, se)
        # el ollar, con su borde de luz; la boca y el labio
        o([(.402, .050, .105), (.436, .058, .100), (.468, .034, .080)], .012, .009, (222, 206, 192), (190, 172, 160), .3)
        o([(.424, .036, .108), (.448, .030, .104), (.460, .008, .096), (.446, -.010, .094)], .024, .012, (20, 14, 14), (30, 20, 20))
        o([(.478, -.036, .060), (.440, -.048, .085), (.390, -.050, .100), (.326, -.036, .110)], .0085, .005, (32, 22, 22), (56, 40, 34))
        o([(.470, -.054, .060), (.430, -.066, .085), (.380, -.066, .098)], .013, .009, (176, 158, 146), (128, 108, 98), .35)

    def _ojo(self, mete, en):
        os_, me_, _ = self.pel
        o = lambda P_, w0, w1, c0, c1, se=.1: mete(en([_suaviza(P_)]), w0, w1, c0, c1, se)
        for P_, w0 in (([(.118, .030, .150), (.172, .066, .156), (.226, .026, .148)], .020), ([(.124, .006, .150), (.172, -.004, .156), (.222, .008, .148)], .018)):
            o(P_, w0, w0 * .8, os_ * 1.15, os_ * 1.3, .3)
        for v in np.linspace(-.92, .92, 9):
            a_ = .040 * np.sqrt(1 - v * v) + .004
            y = .031 + .0225 * v
            cc = c_(20, 13, 11) + (c_(120, 74, 40) - c_(20, 13, 11)) * np.clip(-v * 1.1 - .15, 0, 1)
            o([(.172 - a_, y - .003 * abs(v), .160), (.172, y, .165), (.172 + a_, y - .004 * abs(v), .160)], .0085, .0080, cc, cc, .0)
        o([(.158, .042, .168), (.167, .044, .168)], .0115, .010, (240, 244, 234), (240, 244, 234), .0)
        o([(.150, .030, .167), (.156, .034, .167)], .004, .004, (150, 200, 202), (150, 200, 202), .0)
        o([(.180, .020, .167), (.190, .024, .167)], .005, .004, (170, 116, 66), (170, 116, 66), .0)
        o([(.126, .034, .162), (.150, .056, .167), (.180, .060, .168), (.214, .034, .162)], .0105, .0075, me_ * .55, me_ * .5, .1)
        o([(.120, .050, .160), (.150, .070, .165), (.182, .073, .165), (.222, .046, .160)], .0125, .0085, me_ * 1.35, me_ * 1.15, .3)
        o([(.134, .018, .162), (.170, .002, .166), (.208, .016, .162)], .0085, .006, me_ * 1.15, me_, .25)
        k = np.linspace(.136, .212, 10)
        y = np.interp(k, [.126, .150, .180, .214], [.036, .055, .059, .036])
        mete(en(np.stack([np.stack([k, y, 0 * k + .170], -1), np.stack([k + (k - .165) * .30 + .004, y - .004, 0 * k + .176], -1), np.stack([k + (k - .165) * .62 + .010, y - .013, 0 * k + .180], -1)], 1)), .0040, .0015, (18, 13, 12), (18, 13, 12), .0)

    def _cuerno(self, mete, en, lado, l, os_=1.0):
        m = 13 if self.fino == 1 else 49
        e = (m - 1) // 6                                                            # puntos por pincelada
        u = np.linspace(0, 1, m)
        x = -.02 + .10 * np.sin(u * 1.9) - .34 * u ** 2.2                       # en los ejes de la cabeza: −x es arriba
        y = .085 + .15 * np.sin(u * 2.3) + .10 * u ** 2
        z = lado * (.10 + .27 * np.sin(u * 2.2) ** .9 * (1 - .18 * u))
        P = np.stack([x, y, z], -1)
        an = .036 * (1 - u) ** .75 + .005
        for i in range(m - e):
            f = i / (m - e)
            c = c_(58, 52, 50) + (c_(170, 158, 140) - c_(58, 52, 50)) * (.35 + .4 * f if lado > 0 else .2 + .2 * f)
            mete(en(P[i:i + e + 1][None]), an[i] * 1.9, an[i + e] * 1.9, c * .62 * os_, c * .62 * os_, .1)
        if os_ < 1:
            return
        if self.fino == 1:
            for i in range(0, 11):
                f = i / 11
                c = c_(120, 110, 100) + (c_(236, 226, 200) - c_(120, 110, 100)) * (.3 + .6 * f)
                mete(en(P[i:i + 3][None] + np.array((-.010, .012, .01))), an[i] * .75, an[min(i + 2, 12)] * .7, c * (1 if lado > 0 else .6), c * (1 if lado > 0 else .6), .35)
            return
        # de cerca: vetas a lo largo, con su lado de luz y su lado de sombra, y los anillos de la base
        r = np.random.default_rng(77 + lado)
        T = np.gradient(P, axis=0)
        N = np.stack([-T[:, 1], T[:, 0], 0 * u], -1)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        n = 240
        q, i0, du = r.uniform(-.92, .92, n), (r.random(n) ** 1.2 * (m - 8)).astype(int), r.integers(5, 15, n)
        for k in np.argsort(-np.abs(q)):
            i = np.linspace(i0[k], min(i0[k] + du[k], m - 1), 5)
            c_i = np.stack([np.interp(i, np.arange(m), P[:, j]) for j in range(3)], -1)
            n_i = np.stack([np.interp(i, np.arange(m), N[:, j]) for j in range(3)], -1)
            a_i = np.interp(i, np.arange(m), an)
            f = i.mean() / m
            lz = np.clip(.52 + .50 * q[k] + .55 * np.exp(-((q[k] - .42) / .20) ** 2) + r.normal(0, .12), 0, 1.15) * (1 if lado > 0 else .62)
            c = c_(44, 38, 38) + (c_(204, 190, 162) - c_(44, 38, 38)) * lz
            c = c + (c_(40, 34, 36) - c) * .55 * smooth(.72, 1.0, f) + (c_(150, 112, 78) - c) * .25 * smooth(.3, .0, f)
            mete(en((c_i + n_i * (q[k] * a_i)[:, None] * .92 + (0, 0, .012))[None]), a_i[0] * .30, a_i[-1] * .24, c, c, .35)
        for k in range(11):
            i = 1 + k * 1.9
            c_i, n_i, a_i = np.array([np.interp(i, np.arange(m), P[:, j]) for j in range(3)]), np.array([np.interp(i, np.arange(m), N[:, j]) for j in range(3)]), np.interp(i, np.arange(m), an)
            w = np.linspace(-.85, .8, 4)[:, None]
            mete(en((c_i + n_i * w * a_i + np.array((.004, 0, .016)) * (1 - w ** 2))[None]), .004, .003, (62, 52, 48), (96, 82, 70), .3)


if __name__ == '__main__':
    import sys
    import time
    import cv2
    import taller as T
    C = np.zeros((T.H, T.W, 3), F32) + c_(120, 170, 160) * .8
    t = float(sys.argv[1]) if len(sys.argv) > 1 else .3
    a = time.time()
    y = Yak(3, sys.argv[2] if len(sys.argv) > 2 else 'negro')
    d = y.en(t, 520, 900, 900)
    print(len(d['cnt']), 'pinceladas', time.time() - a)
    T.pon(C, d)
    y2 = Yak(8, 'pio', 'grano', 2600)
    T.pon(C, y2.en(t + .4, 190, 1690, 860, espejo=-1))
    f = T.alma(C)
    cv2.imwrite(T.CA + 'v.jpg', np.clip(f, 0, 255).astype(np.uint8)[..., ::-1], [1, 92])
