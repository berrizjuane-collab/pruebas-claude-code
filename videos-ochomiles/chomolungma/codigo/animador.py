"""animador.py — el movimiento. Todo lo que se ve son trazos: los de un cuadro viajan, giran y se tiñen hasta ser los del siguiente.

  Cuadro      un cuadro ya pintado: su registro de trazos, en el orden real, y su acabado
  reparte     cuándo cae cada trazo de un cuadro
  empareja    qué trazo de A se convierte en qué trazo de B: transporte de Knothe–Rosenblatt (por franjas de igual masa, y dentro por orden),
              que es la manera más sencilla de mover una muchedumbre sin que nadie se cruce de más
  Paso        la transformación de un cuadro en otro
"""
import os
import pickle

import cv2
import numpy as np
from numba import njit, prange

import acabado as AC
from base import F32, blur, smooth
from pintor import dibuja

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(AQUI, 'cache', 'cuadros')
FPS, W, H, SS, K = 30, 2112, 1188, 2, 10                       # el lienzo es un 10 % mayor que la pantalla: queda sitio para mover la cámara
CAMPOS = ('w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')


# ---------------------------------------------------------------- acabado, en una sola pasada
@njit(parallel=True, fastmath=True, cache=True)
def _acaba(a, claro, velo, hueco, poros, t0, t1, t2, diente, borde, vin, fondo, ctiza, q):
    H, W = a.shape[:2]
    out = np.empty_like(a)
    for y in prange(H):
        for x in range(W):
            r, g, b = a[y, x, 0], a[y, x, 1], a[y, x, 2]
            l = r * .299 + g * .587 + b * .114
            k = .20 * q
            r, g, b = r + (l - r) * k, g + (l - g) * k, b + (l - b) * k
            m = 1 + (claro[y, x] - 1) * q
            r, g, b = r * m, g * m, b * m
            v = velo[y, x] * q
            r, g, b = r + (96 - r) * v, g + (100 - g) * v, b + (118 - b) * v
            h = hueco[y, x] * q + poros[y, x] * q
            h = 0. if h < 0 else (1. if h > 1 else h)
            r, g, b = r + (fondo[0] - r) * h, g + (fondo[1] - g) * h, b + (fondo[2] - b) * h
            l = r * .299 + g * .587 + b * .114
            s = (l - 30) / 120
            s = 0. if s < 0 else (1. if s > 1 else s)
            s = .72 * (.5 + .5 * s * s * (3 - 2 * s)) * max(t0[y, x], t1[y, x], t2[y, x]) * q
            r, g, b = r + (ctiza[0] - r) * s, g + (ctiza[1] - g) * s, b + (ctiza[2] - b) * s
            d = diente[y, x]
            d = -2.5 if d < -2.5 else (2.5 if d > 2.5 else d)
            m = 1 + .045 * d * q
            r, g, b = r * m, g * m, b * m
            s = borde[y, x]
            r, g, b = r + (fondo[0] - r) * s, g + (fondo[1] - g) * s, b + (fondo[2] - b) * s
            m = 1 - vin[y, x]
            for c, z in ((0, r * m * 1.015), (1, g * m), (2, b * m * .965)):
                out[y, x, c] = 0. if z < 0 else (255. if z > 255 else z)
    return out


@njit(parallel=True, fastmath=True, cache=True)
def _enfoca(a, b, k):
    for y in prange(a.shape[0]):
        for x in range(a.shape[1]):
            for c in range(3):
                d = a[y, x, c] - b[y, x, c]
                if abs(d) > 2:
                    v = a[y, x, c] + k * d
                    a[y, x, c] = 0. if v < 0 else (255. if v > 255 else v)
    return a


@njit(parallel=True, fastmath=True, cache=True)
def _lerp(a, b, t, o):
    n = t.shape[0]
    for y in prange(a.shape[0]):
        for x in range(a.shape[1]):
            o[y, x] = a[y, x] + (b[y, x] - a[y, x]) * (t[y, x] if n > 1 else t[0, 0])
    return o


CAPAS = ('dx', 'dy', 'claro', 'velo', 'hueco', 'poros', 't0', 't1', 't2', 'diente', 'borde', 'vin')


def capas(ac):
    """los campos del acabado como diccionario, para poder mezclar los de dos cuadros"""
    d = {k: np.ascontiguousarray(getattr(ac, k), F32) for k in CAPAS if k[0] != 't'}
    d.update({f't{i}': np.ascontiguousarray(t, F32) for i, t in enumerate(ac.tiza)})
    d['fondo'], d['ctiza'] = np.asarray(ac.fondo, F32), np.asarray(ac.ctiza, F32)
    return d


def mezcla_capas(a, b, m):
    """m: número o mapa 0..1. El acabado también se transforma: no hay dos imágenes superpuestas, hay una con el grano a medio camino"""
    if np.ndim(m) == 0:
        if m <= 0 or a is b:
            return a
        if m >= 1:
            return b
    t = np.atleast_2d(np.asarray(m, F32))
    g = float(np.mean(t))
    o = {k: _lerp(a[k], b[k], t, np.empty_like(a[k])) for k in CAPAS}
    for k in ('fondo', 'ctiza'):
        o[k] = a[k] + (b[k] - a[k]) * F32(g)
    return o


_XX, _YY = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))


def acaba(C, cap, q=1.0):
    """del lienzo grande a la imagen con su acabado"""
    a = np.clip(cv2.resize(C, (W, H), interpolation=cv2.INTER_AREA), 0, 255) if C.shape[1] != W else np.clip(C, 0, 255)
    a = cv2.remap(a, _XX + cap['dx'] * F32(q), _YY + cap['dy'] * F32(q), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = _acaba(a, *(cap[k] for k in CAPAS[2:]), cap['fondo'], cap['ctiza'], F32(q))
    return _enfoca(a, blur(a, 1.2 * U), F32(.35))


U = float(np.sqrt(W * H)) / 1946.0


# ---------------------------------------------------------------- trazos
@njit(parallel=True, fastmath=True, cache=True)
def _remuestrea(P, ini, cnt, K):
    n = len(cnt)
    out = np.empty((n, K, 2), np.float32)
    for i in prange(n):
        a, m = ini[i], cnt[i]
        if m == 1:
            out[i, :, 0], out[i, :, 1] = P[a, 0], P[a, 1]
            continue
        s = np.zeros(m)
        for j in range(1, m):
            s[j] = s[j - 1] + ((P[a + j, 0] - P[a + j - 1, 0]) ** 2 + (P[a + j, 1] - P[a + j - 1, 1]) ** 2) ** .5
        j = 1
        for k in range(K):
            x = s[m - 1] * k / (K - 1)
            while j < m - 1 and s[j] < x:
                j += 1
            d = s[j] - s[j - 1]
            t = (x - s[j - 1]) / d if d > 1e-9 else 0.
            t = 0. if t < 0 else (1. if t > 1 else t)
            out[i, k, 0] = P[a + j - 1, 0] + (P[a + j, 0] - P[a + j - 1, 0]) * t
            out[i, k, 1] = P[a + j - 1, 1] + (P[a + j, 1] - P[a + j - 1, 1]) * t
    return out


class Trazos:
    """un grupo de trazos con el mismo número de puntos: fácil de mover"""

    def __init__(self, P, **k):
        self.P = np.asarray(P, F32)
        for c in CAMPOS:
            setattr(self, c, k[c])

    @classmethod
    def de(cls, R, ids=None):
        ids = np.arange(len(R['cnt'])) if ids is None else np.asarray(ids)
        return cls(_remuestrea(R['P'], R['ini'][ids], R['cnt'][ids], K), **{c: R[c][ids] for c in CAMPOS})

    def __len__(self):
        return len(self.P)

    def __getitem__(self, i):
        return Trazos(self.P[i], **{c: getattr(self, c)[i] for c in CAMPOS})

    def copia(self, **k):
        d = {c: getattr(self, c) for c in CAMPOS}
        P = k.pop('P', self.P)
        d.update(k)
        return Trazos(P, **d)

    def centro(self):
        return self.P.mean(1)

    def reg(self):
        n = len(self)
        return dict(P=self.P.reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * self.P.shape[1], cnt=np.full(n, self.P.shape[1], np.int32),
                    **{c: getattr(self, c) for c in CAMPOS})

    def pinta(self, C, diente, prog=None):
        if len(self) == 0:
            return
        q = np.ones(len(self), F32) if prog is None else np.asarray(prog, F32)
        m = 60 + self.w0.max() if len(self) else 0
        x, y = self.P[..., 0], self.P[..., 1]
        ve = (q > .004) & (x.max(1) > -m) & (x.min(1) < W + m) & (y.max(1) > -m) & (y.min(1) < H + m) & (np.maximum(self.w0, self.w1) > .15)
        if not ve.all():
            return self[ve].pinta(C, diente, q[ve]) if ve.any() else None
        dibuja(C, self.reg(), 0, len(self), diente, SS, U, prog=q if len(q) > 1 else None)


def junta(*g):
    g = [t for t in g if len(t)]
    return Trazos(np.concatenate([t.P for t in g]), **{c: np.concatenate([getattr(t, c) for t in g]) for c in CAMPOS})


class Cuadro:
    def __init__(self, nombre):
        r = os.path.join(CACHE, nombre)
        z = np.load(r + '.npz')
        self.nombre, self.R = nombre, {k: z[k] for k in ('P', 'ini', 'cnt') + CAMPOS}
        self.cap = pickle.load(open(r + '.acabado', 'rb'))
        self.diente = self.cap['diente']
        f = self.R['fase']
        self.n = len(f)
        self.fin = {int(p): int(np.nonzero(f == p)[0].max()) + 1 for p in np.unique(f)}
        self.base = z['base'].astype(F32)                      # el lienzo antes de empezar

    def lienzo(self):
        return np.repeat(np.repeat(self.base, SS, 0), SS, 1)

    def hasta(self, C, i0, i1, prog=None):
        dibuja(C, self.R, int(i0), int(i1), self.diente, SS, U, prog=prog)
        return C

    def trazos(self, fases=None, ids=None):
        if ids is None:
            ids = np.nonzero(np.isin(self.R['fase'], fases))[0] if fases is not None else None
        return Trazos.de(self.R, ids)


def guarda(nombre, T, reg, tono, seed=1, rumbo=None, detalle=None, protege=None, orden=None, desnudo=None, log=print, **k):
    """pinta un cuadro y guarda lo que hace falta para animarlo"""
    import lienzo as L
    from base import Ctx
    os.makedirs(CACHE, exist_ok=True)
    r = os.path.join(CACHE, nombre)
    img = L.pinta(T, reg, seed, SS=SS, rumbo=rumbo, detalle=detalle, protege=protege, orden=orden, tono=tono, desnudo=desnudo, registro=r + '.npz', acabado=r + '.acabado', log=log, **k)
    return img


def reparte(fase, plan, pulso=(), empuje=.6):
    """fase de cada trazo → (t0, dur). plan = {fase: (desde, hasta, lo que tarda un trazo, cuánto se frena)}; el caudal nunca es constante"""
    t0, du = np.zeros(len(fase)), np.full(len(fase), .1)
    ult = -1e9
    for f, (a, b, d, freno) in plan.items():
        q = np.nonzero(fase == f)[0]
        if len(q) == 0:
            continue
        a = max(a, ult)                                                          # una pasada empieza cuando acaba la anterior, sin soltar de golpe lo atrasado
        b = max(b - d, a + .02)
        t = np.linspace(a, b, 1200)
        u = (t - a) / (b - a)
        r = smooth(-.02, .10, u) * (1 - freno * smooth(.25, 1, u)) + .02
        for c in pulso:
            r = r * (1 + empuje * np.where(t >= c, np.exp(-np.maximum(t - c, 0) / .30), 0))
        F = np.concatenate([[0], np.cumsum(.5 * (r[1:] + r[:-1]))])
        t0[q] = np.maximum(np.interp((np.arange(len(q)) + .5) / len(q), F / F[-1], t), ult)
        du[q] = d
        ult = t0[q[-1]]
    return t0, du


class Pintando:
    """un cuadro que se pinta encima de lo que haya en C, en su orden. Solo avanza"""

    def __init__(self, cuadro, C, t0, du, desde=0):
        self.q, self.C, self.t0, self.du = cuadro, C, t0, du
        self.fin = np.maximum.accumulate(t0 + du)
        self.i = desde

    def en(self, t):
        a = max(self.i, int(np.searchsorted(self.fin, t, 'right')))
        b = int(np.searchsorted(self.t0, t, 'right'))
        if a > self.i:
            self.q.hasta(self.C, self.i, a)
            self.i = a
        if b <= a:
            return self.C
        u = np.clip((t - self.t0[a:b]) / self.du[a:b], 0, 1)
        return self.q.hasta(self.C.copy(), a, b, (1 - (1 - u) ** 1.8).astype(F32))


# ---------------------------------------------------------------- de un cuadro a otro
def empareja(ca, cb, franjas=48, eje=0, seed=0):
    """para cada centro de cb, el índice de ca que lo engendra"""
    rng = np.random.default_rng(seed)
    n = min(franjas, max(1, int(np.sqrt(min(len(ca), len(cb))))))
    def orden(c):
        o1 = np.argsort(c[:, eje] + rng.normal(0, 1e-3, len(c)))
        fr = np.array_split(o1, n)
        return [f[np.argsort(c[f, 1 - eje])] for f in fr]
    out = np.empty(len(cb), int)
    for fa, fb in zip(orden(ca), orden(cb)):
        out[fb] = fa[np.minimum((np.arange(len(fb)) + .5) / max(len(fb), 1) * len(fa), len(fa) - 1).astype(int)]
    return out


@njit(parallel=True, fastmath=True, cache=True)
def _viaja(ca, cb, ra, rb, tha, dth, s, desp, giro):
    """centro, forma (en ejes propios) y ángulo por separado: un trazo que gira no se encoge"""
    n, K = ra.shape[0], ra.shape[1]
    P = np.empty((n, K, 2), np.float32)
    for i in prange(n):
        u = s[i]
        an = tha[i] + dth[i] * u + giro[i]
        co, se = np.cos(an), np.sin(an)
        cx = ca[i, 0] + (cb[i, 0] - ca[i, 0]) * u + desp[i, 0]
        cy = ca[i, 1] + (cb[i, 1] - ca[i, 1]) * u + desp[i, 1]
        for k in range(K):
            x, y = ra[i, k, 0] + (rb[i, k, 0] - ra[i, k, 0]) * u, ra[i, k, 1] + (rb[i, k, 1] - ra[i, k, 1]) * u
            P[i, k, 0], P[i, k, 1] = cx + co * x - se * y, cy + se * x + co * y
    return P


def _propios(P):
    c = P.mean(1)
    d = P[:, -1] - P[:, 0]
    th = np.arctan2(d[:, 1], d[:, 0])
    co, se = np.cos(th)[:, None], np.sin(th)[:, None]
    x, y = P[..., 0] - c[:, None, 0], P[..., 1] - c[:, None, 1]
    return c, np.stack([co * x + se * y, -se * x + co * y], -1).astype(F32), th


class Paso:
    """los trazos gruesos de A se convierten en los gruesos de B (fases `gb`); los finos de A se recogen.
    sale(u, v) → cuándo empieza a moverse cada trazo (0..1 del paso); dura: fracción del paso que tarda cada uno;
    vuelo(c0, c1, s, rnd) → (desplazamiento (n, 2), giro (n,)) mientras viaja"""

    def __init__(self, A, B, sale, dura=.45, vuelo=None, franjas=48, eje=0, pareja=None, seed=0, retira=.35, color=None, sujeta=True):
        self.A, self.B, self.vuelo, self.dura, self.color, self.sujeta = A, B, vuelo, dura, color, sujeta
        fa, fb = A.fase, B.fase
        ia, ib, solos = [], [], np.ones(len(A), bool)
        ca, cb = A.centro(), B.centro()
        cf = np.unique(fb)
        for f in cf:                                                            # por capas: los grandes con los grandes
            ja, jb = np.nonzero(fa == f)[0], np.nonzero(fb == f)[0]
            if len(ja) == 0:
                ja = np.nonzero(fa <= max(cf))[0]
            q = ja[(pareja or empareja)(ca[ja], cb[jb], franjas, eje, seed)] if pareja is None else pareja(ja, jb)
            ia.append(q)
            ib.append(jb)
            solos[q] = False
        self.ia, self.ib = np.concatenate(ia), np.concatenate(ib)
        a, b = A[self.ia], B[self.ib]
        Pa = a.P.copy()
        d = ((Pa[:, -1] - Pa[:, 0]) * (b.P[:, -1] - b.P[:, 0])).sum(1) < 0
        Pa[d] = Pa[d, ::-1]
        self.ca, self.ra, self.tha = _propios(Pa)
        self.cb, self.rb, thb = _propios(b.P)
        self.dth = (thb - self.tha + np.pi) % (2 * np.pi) - np.pi
        self.a, self.b = a, b
        rng = np.random.default_rng(seed)
        self.rnd = rng.random((len(a), 3)).astype(F32)
        e = np.asarray(sale(self.ca[:, 0] / W, self.ca[:, 1] / H, self.cb[:, 0] / W, self.cb[:, 1] / H), F32)
        self.t0 = np.clip(e + .06 * (self.rnd[:, 0] - .5), 0, 1) * (1 - dura)
        # repetidos: si un trazo de A engendra varios, solo el primero estaba allí; los demás nacen de él en cuanto se mueve
        _, pri = np.unique(self.ia, return_index=True)
        self.nuevo = np.ones(len(a), bool)
        self.nuevo[pri] = False
        self.s = A[solos]                                                       # los que se recogen
        cs = self.s.centro()
        rs = rng.random(len(cs)).astype(F32)
        es = np.asarray(sale(cs[:, 0] / W, cs[:, 1] / H, cs[:, 0] / W, cs[:, 1] / H), F32)
        self.ts = np.clip(es + .10 * (rs - .5), 0, 1) * (1 - dura) - .02
        self.rs, self.cs, self.retira = rs, cs, retira
        self.oa = np.concatenate([self.ia, np.nonzero(solos)[0]]).astype(F32) / len(A)
        self.ob = np.concatenate([self.ib / len(B), np.nonzero(solos)[0] / len(A)]).astype(F32)

    def mueve(self, t):
        """solo los que viajan: → (trazos en el orden de self.ib, avance, s)"""
        u = np.clip((t - self.t0) / self.dura, 0, 1)
        s = (u * u * (3 - 2 * u)).astype(F32)
        dz, gi = self.vuelo(self.ca, self.cb, s, self.rnd) if self.vuelo else (None, None)
        n = len(s)
        dz = np.zeros((n, 2), F32) if dz is None else np.asarray(dz, F32)
        gi = np.zeros(n, F32) if gi is None else np.asarray(gi, F32)
        if self.sujeta:                                                         # junto a los bordes casi no se apartan: si no, asoma el lienzo
            c = self.ca + (self.cb - self.ca) * s[:, None]
            m = np.minimum(np.minimum(c[:, 0], W - c[:, 0]), np.minimum(c[:, 1], H - c[:, 1])) / H
            dz = dz * smooth(0, .16, m)[:, None]
        P = _viaja(self.ca, self.cb, self.ra, self.rb, self.tha.astype(F32), self.dth.astype(F32), s, dz, gi)
        a, b = self.a, self.b
        kc = s if self.color is None else np.asarray(self.color(s), F32)
        kc = kc[:, None]
        mv = Trazos(P, w0=a.w0 + (b.w0 - a.w0) * s, w1=a.w1 + (b.w1 - a.w1) * s, c0=a.c0 + (b.c0 - a.c0) * kc, c1=a.c1 + (b.c1 - a.c1) * kc,
                    tipo=b.tipo, fase=b.fase, sem=np.where(s < .5, a.sem, b.sem), seco=a.seco + (b.seco - a.seco) * s, masc=b.masc)
        return mv, np.where(self.nuevo, np.clip(s * 6, 0, 1), 1).astype(F32), s

    def en(self, t):
        """t en 0..1 → trazos y su avance, en el orden en que se pintan"""
        mv, pm, s = self.mueve(t)
        q = np.clip((t - self.ts) / self.retira, 0, 1).astype(F32)               # los finos: se recogen siguiendo a los grandes
        Ps, z = self.s.P, len(self.s)
        if z:
            dz2, _ = self.vuelo(self.cs, self.cs, q * .6, np.stack([self.rs] * 3, -1)) if self.vuelo else (0, 0)
            Ps = Ps + np.asarray(dz2, F32).reshape(-1, 1, 2) if np.ndim(dz2) else Ps
        so = self.s.copia(P=Ps)
        o = self.oa + (self.ob - self.oa) * np.concatenate([s, np.zeros(z, F32)])
        todo = junta(mv, so) if z else mv
        i = np.argsort(o, kind='stable')
        return todo[i], np.concatenate([pm, 1 - q])[i]


class Serie:
    """unos trazos sueltos que se comportan como un cuadro: para pintarlos encima en su orden"""

    def __init__(self, T, diente):
        self.T, self.diente, self.R, self.n = T, diente, T.reg(), len(T)

    def hasta(self, C, i0, i1, prog=None):
        if i1 > i0:
            dibuja(C, self.R, int(i0), int(i1), self.diente, SS, U, prog=prog)
        return C


def ventana(T, a, b):
    """cada trazo, solo entre las fracciones a y b de su recorrido: así corren el humo y la nieve"""
    n, K_ = len(T), T.P.shape[1]
    q = (a[:, None] + (b - a)[:, None] * np.linspace(0, 1, K_)[None]) * (K_ - 1)
    q = np.clip(q, 0, K_ - 1 - 1e-4)
    i = q.astype(int)
    f = (q - i)[..., None]
    r = np.arange(n)[:, None]
    return T.copia(P=(T.P[r, i] * (1 - f) + T.P[r, i + 1] * f).astype(F32))


ORILLA = 32                                                                      # el pintor deja ralo el filo del lienzo: la cámara no llega hasta él


def ventana_de(z, cx, cy, sal=(1920, 1080)):
    """escala y esquina de la ventana sobre el lienzo. z=1: lo más abierto; z=1,1: un punto por punto"""
    k = sal[0] / W * (W / (W - 2 * ORILLA) + (z - 1) * .69)
    ox, oy = ORILLA, ORILLA * sal[1] / sal[0]
    # cx y cy reparten el margen que haya: así nunca se topa con el borde, que sería pararse y arrancar de golpe
    f = lambda c: .5 + .5 * np.tanh((c - .5) * 11)
    return k, ox + (W - 2 * ox - sal[0] / k) * f(cx), oy + (H - 2 * oy - sal[1] / k) * f(cy)


def camara(img, z=1.0, cx=.5, cy=.5, sal=(1920, 1080)):
    """la ventana de 1920 sobre el lienzo de 2112"""
    k, x0, y0 = ventana_de(z, cx, cy, sal)
    Mx = np.float32([[k, 0, -x0 * k + (k - 1) / 2], [0, k, -y0 * k + (k - 1) / 2]])
    return np.clip(cv2.warpAffine(img, Mx, sal, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255)
