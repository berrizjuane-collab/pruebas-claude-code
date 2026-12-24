"""giros.py — siete maneras de pasar de un cuadro a otro sin fundir nada: los trazos de uno son los trazos del siguiente.

En todas, cada trazo del primer cuadro tiene un compañero en el segundo. Cambia quién se empareja con quién y por dónde viaja:

  1 cuarto     se rodea la escena un cuarto de vuelta (una anamorfosis: de frente un cuadro, de lado el otro)
  2 corro      no gira la escena, gira la gente: quien daba la espalda se vuelve, y al pasar arrastra el fondo
  3 rechazo    el giro empieza al revés, con las piedras a la izquierda, y una palma lo para; entonces se corren los paneles de una casa
  4 viento     una ráfaga se lo lleva todo menos la lámpara, que ya es un farol
  5 amanecer   nadie se mueve: cada trazo se da la vuelta en su sitio, y detrás de la noche estaba el día
  6 caída      se tumba el eje: el cielo se viene abajo y el sol cae hasta quedar en un frontal
  7 remolino   todo da vueltas alrededor de la única luz fija y se ordena

Los dos últimos pasos de la pieza (la niebla que se abre y la que vuelve) no son giros: están en pelicula.py.
"""
import numpy as np
from scipy.spatial import cKDTree

from base import F32

K = 6                                                      # puntos con los que se guarda cada curva
CAMPOS = ('w0', 'w1', 'c0', 'c1', 'seco', 'tipo', 'fase', 'sem', 'masc')


def ss(x, a=0.0, b=1.0):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def haz(z, sel=None):
    """un registro de pintor.py con cada curva remuestreada a K puntos → dict con Q (n, K, 2) y lo demás"""
    P, ini, cnt = z['P'], z['ini'], z['cnt']
    if sel is not None:
        ini, cnt = ini[sel], cnt[sel]
    out = np.empty((len(ini), K, 2), F32)
    for j, s in enumerate(np.linspace(0, 1, K)):
        q = s * (cnt - 1)
        a = np.minimum(q.astype(np.int64), np.maximum(cnt - 2, 0))
        f = (q - a)[:, None].astype(F32)
        out[:, j] = P[ini + a] * (1 - f) + P[ini + np.minimum(a + 1, cnt - 1)] * f
    return dict(Q=out, **{k: (z[k] if sel is None else z[k][sel]) for k in CAMPOS})


def junta(*hs):
    return {k: np.concatenate([h[k] for h in hs]) for k in hs[0]}


def registro(h, P=None, o=None):
    P = h['Q'] if P is None else P
    n = len(P)
    o = np.arange(n) if o is None else o
    return dict(P=P[o].reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32), **{k: h[k][o] for k in CAMPOS})


def dentro(h, m):
    c = h['Q'].mean(1)
    return m[np.clip(c[:, 1].astype(int), 0, m.shape[0] - 1), np.clip(c[:, 0].astype(int), 0, m.shape[1] - 1)].astype(bool)


# ---------------------------------------------------------------- quién con quién
def _rango(ca, cb, wa, wb, r, tramos=14, ventana=90):
    """misma clase de grueso, misma coordenada (ca, cb), y al azar dentro de una franja estrecha"""
    n = max(len(ca), len(cb))
    ext = lambda m: np.sort(np.concatenate([np.arange(m), r.choice(m, n - m, replace=n - m > m)])) if m < n else np.arange(m)      # los que faltan se doblan en su sitio
    ia, ib = ext(len(ca)), ext(len(cb))
    def orden(c, w, i):
        cl = np.argsort(np.argsort(w[i] + 1e-4 * r.random(n), kind='stable'), kind='stable') * tramos // n
        return i[np.lexsort((c[i], cl))]
    ba = np.argsort(np.arange(n) // ventana + r.random(n), kind='stable')
    return orden(ca, wa, ia), orden(cb, wb, ib)[ba]


def _sitio(pa, pb, wa, wb, r, kw=9.0, ruido=3.0):
    """cada uno con el más cercano; nadie se queda sin compañero"""
    a, b = np.c_[pa, kw * np.sqrt(wa)], np.c_[pb, kw * np.sqrt(wb)]
    j = cKDTree(a).query(b + np.c_[r.normal(0, ruido, (len(b), pb.shape[1])), np.zeros(len(b))])[1]
    libres = np.setdiff1d(np.arange(len(a)), j)
    i = cKDTree(b).query(a[libres])[1] if len(libres) else np.zeros(0, int)
    return np.r_[j, libres], np.r_[np.arange(len(b)), i]


def _en(h, m, idx=None):
    """m: una máscara del cuadro, o ya qué trazos son (un booleano por trazo de todo el haz)"""
    return dentro(h, m) if m.ndim == 2 else m if idx is None else m[idx]


def _figura(ha, hb, ma, mb, r, ia=None):
    """de una figura a otra, por el sitio en el cuerpo: la cabeza va a la cabeza"""
    fa, fb = np.flatnonzero(_en(ha, ma, ia)), np.flatnonzero(_en(hb, mb))
    if not len(fa) or not len(fb):
        return fa[:0], fb[:0]
    def s(h, i):
        p = h['Q'][i].mean(1)
        a, b = np.percentile(p, 1, 0), np.percentile(p, 99, 0)
        return (p - a) / np.maximum(b - a, 1)
    a, b = _sitio(s(ha, fa), s(hb, fb), ha['w0'][fa] / 900, hb['w0'][fb] / 900, r, 1.0, .012)
    return fa[a], fb[b]


class Giro:
    """A y B: haces; hilos: [(máscara en A, máscara en B)]; coord: por qué coordenada se empareja lo demás.
    B llega solo con los trazos anchos y medianos: los finos se pintan después, uno a uno. Los finos de A se gastan al arrancar"""
    FINO = 5
    GASTA = (.02, .30)

    def __init__(self, A, B, W, H, hilos=(), coord=None, sitio=None, seed=7):
        r = np.random.default_rng(seed)
        self.W, self.H, self.r, self.q = W, H, r, 0.0
        ia, ib, ih, ix = [], [], [], []
        fino = A['fase'] >= self.FINO
        ua, ub = np.zeros(len(A['Q']), bool), np.zeros(len(B['Q']), bool)
        def mete(a, b, k, x):
            ia.append(a), ib.append(b), ih.append(np.full(len(a), k)), ix.append(np.full(len(a), x))
        parte = lambda h, m: {k: v[m] for k, v in h.items()}
        ga, gf = np.flatnonzero(~fino), np.flatnonzero(fino)
        Ag, Af = parte(A, ga), parte(A, gf)
        for k, (ma, mb) in enumerate(hilos):
            a, b = _figura(Ag, B, ma, mb, r, ga)
            if not len(a):
                continue
            mete(ga[a], b, k, False)
            ub[b] = True
            f = np.flatnonzero(_en(Af, ma, gf))
            ua[ga[_en(Ag, ma, ga)]] = True
            ua[gf[f]] = True
            if len(f):
                pa, pb = Af['Q'][f].mean(1), B['Q'][b].mean(1)
                n = lambda p: (p - np.percentile(p, 1, 0)) / np.maximum(np.ptp(np.percentile(p, (1, 99), 0), 0), 1)
                mete(gf[f], b[cKDTree(n(pb)).query(n(pa))[1]], k, True)
        ra, rb = ga[~ua[ga]], np.flatnonzero(~ub)
        ca, cb = A['Q'][ra].mean(1), B['Q'][rb].mean(1)
        rf = gf[~ua[gf]]
        cf = A['Q'][rf].mean(1)
        if sitio is not None:
            en = lambda c, k: sitio(c, k).reshape(len(c), -1)
            a, b = _sitio(en(ca, 0), en(cb, 1), A['w0'][ra], B['w0'][rb], r)
            if len(rf):
                mete(rf, rb[cKDTree(en(cb, 1)).query(en(cf, 0))[1]], -1, True)
        else:
            a, b = _rango(coord(ca), coord(cb), A['w0'][ra], B['w0'][rb], r)
            if len(rf):
                o = np.argsort(coord(cb))
                j = np.searchsorted(coord(cb)[o], coord(cf)) + r.integers(-150, 151, len(rf))
                mete(rf, rb[o[np.clip(j, 0, len(o) - 1)]], -1, True)
        mete(ra[a], rb[b], -1, False)
        a, b, self.h, self.x = (np.concatenate(k) for k in (ia, ib, ih, ix))
        o = np.argsort(self.x, kind='stable')                                            # los que se gastan, al final: así se cortan de una vez
        a, b, self.h, self.x = a[o], b[o], self.h[o], self.x[o]
        self.n, self.n0 = len(a), int((~self.x).sum())
        self.A, self.B = A['Q'][a], B['Q'][b]
        self.ma, self.mb = self.A.mean(1), self.B.mean(1)
        self.oa, self.ob = a / max(1, len(A['Q'])), b / max(1, len(B['Q']))
        self.k = {k: (A[k][a], B[k][b]) for k in CAMPOS}
        self.u = np.random.default_rng(3).random(self.n).astype(F32)
        self.g = np.random.default_rng(4).normal(size=(self.n, 2)).astype(F32)

    def registro(self, q, **k):
        self.q = q
        return self.en(q, **k)

    def reg(self, P, v, w=None, s=1.0, ancho=1.0, alza=None):
        """v: 0..1 qué cara enseña cada trazo; w: mezcla de gruesos y de orden; s: escala; alza: cuánto se adelanta en el orden"""
        v = np.clip(np.broadcast_to(np.asarray(v, F32), (self.n,)), 0, 1)
        w = v if w is None else np.broadcast_to(np.asarray(w, F32), (self.n,))
        o = (1 - w) * self.oa + w * self.ob + (0 if alza is None else alza)
        s = np.broadcast_to(np.asarray(s * ancho, F32), (self.n,))
        gas = float(1 - ss(self.q, *self.GASTA))
        if gas > .02:
            s = np.where(self.x, s * gas, s)
            o = np.argsort(o, kind='stable')
        else:
            o = np.argsort(o[:self.n0], kind='stable')
        n = len(o)
        R = dict(P=P[o].reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32))
        for k in ('w0', 'w1'):
            R[k] = ((self.k[k][0] * (1 - w) + self.k[k][1] * w) * s)[o].astype(F32)
        R['seco'] = (self.k['seco'][0] * (1 - w) + self.k['seco'][1] * w)[o].astype(F32)
        for k in ('c0', 'c1'):
            R[k] = (self.k[k][0] * (1 - v[:, None]) + self.k[k][1] * v[:, None])[o].astype(F32)
        t = v > .5
        for k in ('tipo', 'fase', 'sem', 'masc'):
            R[k] = np.where(t, self.k[k][1], self.k[k][0]).astype(self.k[k][0].dtype)[o]
        return R


def _perspectiva(P, s, W, H):
    return (P - (W / 2, H / 2)) * s[:, None, None] + (W / 2, H / 2)


# ---------------------------------------------------------------- por dónde viajan
class Cuarto(Giro):
    """1 · un cuarto de vuelta en el sentido de las agujas del reloj, con las piedras a la derecha"""
    eje = 0

    def __init__(self, A, B, W, H, hilos=()):
        super().__init__(A, B, W, H, hilos, coord=lambda c: c[:, 1 - self.eje])

    def en(self, q, fijo=False):
        e, L, c = self.eje, (self.W, self.H)[self.eje], (self.W, self.H)[self.eje] / 2
        th = q * np.pi / 2
        co, se = np.cos(th), np.sin(th)
        w, me = se * se, np.sin(2 * abs(th))
        fondo = (se * (self.ma[:, e] - c) - co * (self.mb[:, e] - c)) / L
        P = self.A * (1 - w) + self.B * w
        P[..., e] = co * (self.A[..., e] - c) + se * (self.B[..., e] - c) + c
        s = (1 - .03 * me) / (1 + .62 * me * fondo)
        h = self.h >= 0
        if fijo:                                                               # quien cierra el paso no se mueve
            P[h], s[h] = self.A[h], 1.0
        v = np.clip((w - .72 * self.u) / .28, 0, 1)                            # cada trazo tiene dos caras, y la enseña cuando le toca: así no se embarra el color
        if fijo:
            v = np.where(h, 0, v)
        P = _perspectiva(P, s, self.W, self.H)
        return self.reg(P, v, w, s, alza=np.where(h, 2 * ss(me, 0, .35), -.25 * me * fondo))


class Corro(Giro):
    """2 · las figuras se dan la vuelta sobre sí mismas y cambian de sitio; el fondo cambia donde ellas pasan"""

    def __init__(self, A, B, W, H, hilos):
        super().__init__(A, B, W, H, hilos, sitio=lambda c, k: c)
        self.cen = []
        for k in range(len(hilos)):
            m = self.h == k
            a, b = self.ma[m], self.mb[m]
            self.cen.append((np.median(a, 0), np.median(b, 0), np.ptp(np.percentile(a[:, 0], (2, 98))), np.ptp(np.percentile(b[:, 0], (2, 98)))))
        # el fondo del cuerpo a cada altura: de perfil, una cabeza sigue siendo más estrecha que unos hombros
        self.gr = np.zeros(self.n, F32)
        for k in range(len(hilos)):
            m = np.flatnonzero(self.h == k)
            an = []
            for p, c in ((self.ma[m], self.cen[k][0]), (self.mb[m], self.cen[k][1])):
                y0, y1 = np.percentile(p[:, 1], (.5, 99.5))
                b = np.clip(((p[:, 1] - y0) / (y1 - y0) * 26).astype(int), 0, 25)
                w = np.array([np.ptp(np.percentile(p[b == j, 0], (6, 94))) / 2 if (b == j).sum() > 8 else 0 for j in range(26)])
                an.append(np.convolve(np.pad(w, 1, 'edge'), (.25, .5, .25), 'valid')[b])
            self.gr[m] = np.minimum(an[0], an[1]) * .62 + np.maximum(an[0], an[1]) * .12
        # a qué hora pasa alguien por cada trazo del fondo
        f = self.h < 0
        qs = np.linspace(.10, .90, 81)
        d = np.full((f.sum(), len(qs)), 1e9, F32)
        for k in range(len(hilos)):
            cx = np.array([self.centro(k, x)[0] for x in qs])
            ex = self.cen[k][2] * .25 + self.cen[k][3] * .25
            d = np.minimum(d, np.maximum(np.abs(self.ma[f][:, :1] - cx[None]) - ex, 0) + 40 * np.abs(qs - .5)[None])
        self.t = np.zeros(self.n, F32)
        self.t[f] = qs[d.argmin(1)] + .035 * self.g[f, 0]

    def centro(self, k, q):
        a, b = self.cen[k][:2]
        e = ss(q, .06, .94)
        return a[0] + (b[0] - a[0]) * e, np.sign(b[0] - a[0]) * np.sin(np.pi * e)                 # y cuánto se acerca al cruzarse

    def en(self, q):
        w = ss(q, 0, 1)
        P = self.A * (1 - w) + self.B * w
        s, v, al = np.ones(self.n, F32), np.zeros(self.n, F32), np.zeros(self.n, F32)
        for k in range(len(self.cen)):
            m = self.h == k
            x, cer = self.centro(k, q)
            re = .05 * (k - 1)
            th = np.pi * ss(q, .10 + re, .90 + re)
            a, b, la, lb = self.cen[k]
            grueso = self.gr[m] * np.sin(np.pi * (self.u[m] - .5))     # el cuerpo tiene fondo: de perfil no es una raya
            xa, xb = self.A[m][..., 0] - a[0], self.B[m][..., 0] - b[0]
            c = np.cos(th)
            P[m, :, 0] = x + (xa * (1 - w) - xb * w) * c + grueso[:, None] * np.sin(th)
            s_ = 1 + .12 * cer * np.sin(np.pi * w)
            cy = self.H * .62
            P[m] = (P[m] - (x, cy)) * s_ + (x, cy)
            s[m] = s_
            v[m] = np.clip((ss(q, .10 + re, .90 + re) - .38 - .20 * self.u[m]) / .05, 0, 1)
            al[m] = 2 * ss(np.sin(np.pi * min(max(q, 0), 1)), 0, .3) * (1 + .1 * cer) + 0
        f = self.h < 0
        k = q - self.t[f]
        v[f] = ss(k, -.03, .03)
        e = ss(k, -.14, .14)[:, None, None]
        P[f] = self.A[f] * (1 - e) + self.B[f] * e
        P[f, :, 0] += (70 * np.exp(-(k / .09) ** 2) * (.4 + self.u[f]))[:, None]
        P[f, :, 1] += (26 * np.exp(-(k / .09) ** 2) * self.g[f, 1])[:, None]
        o = np.full(self.n, w, F32)
        o[f] = ss(k, -.14, .14)
        return self.reg(P, v, o, s, alza=al)


class Paneles(Giro):
    """3 (después del rechazo) · el cuadro se parte en paneles corredizos, como los de una casa, y al cruzarse son ya la casa"""
    N, VA = 6, (2, 4, 0, 5, 1, 3)

    def __init__(self, A, B, W, H, hilos=()):
        L = W / self.N
        def sitio(c, k):
            p = np.clip((c[:, 0] // L).astype(int), 0, self.N - 1)
            d = p if k else np.array(self.VA)[p]
            return np.c_[d * 5e4 + c[:, 0] - p * L, c[:, 1]]
        super().__init__(A, B, W, H, hilos, sitio=sitio)
        self.pa = np.clip((self.ma[:, 0] // L).astype(int), 0, self.N - 1)
        self.va = np.array(self.VA)

    def en(self, q):
        L = self.W / self.N
        t0 = np.array((.00, .16, .06, .22, .10, .30))
        e = np.array([ss(q, t, t + .70) for t in t0])                                    # arrancan escalonados y se posan con peso
        e = .35 * e + .65 * np.array([1 - (1 - np.clip((q - t) / .70, 0, 1)) ** 3 for t in t0]) * (e > 0)
        w = e[self.pa]
        c = (self.pa + .5) * L
        d = (self.va[self.pa] + .5) * L
        x = c + (d - c) * w
        P = self.A * (1 - w[:, None, None]) + self.B * w[:, None, None]
        P[..., 0] = x[:, None] + (self.A[..., 0] - c[:, None]) * (1 - w[:, None]) + (self.B[..., 0] - d[:, None]) * w[:, None]
        # al cruzarse, unos pasan por delante y otros por detrás; el que pasa por detrás sale siendo otro
        me = np.sin(np.pi * np.clip(w, 0, 1))
        cer = np.where(self.pa % 2 == 0, 1, -1)
        s = 1 + .035 * cer * me
        P = _perspectiva(P, s, self.W, self.H)
        rel = (self.ma[:, 0] - c) / L + .5
        rel = np.where(self.va[self.pa] > self.pa, 1 - rel, rel)
        v = np.clip((w - .22 - .50 * rel) / .035, 0, 1)                             # cambia por el canto que va delante, de lado a lado del panel
        return self.reg(P, v, w, s, alza=1.5 * cer * ss(me, 0, .25) * (self.pa + 1) / 6)


class Viento(Giro):
    """4 · una ráfaga que cruza el cuadro: lo de más lejos de la luz se va primero; la luz no se mueve"""

    def __init__(self, A, B, W, H, hilos, luz, ang=20.0):
        a = np.radians(ang)
        self.d, self.p = np.array((np.cos(a), np.sin(a)), F32), np.array((-np.sin(a), np.cos(a)), F32)
        super().__init__(A, B, W, H, hilos, coord=lambda c: c @ self.p)
        self.L = np.hypot(W, H) * 1.30
        c = np.array((luz[0] * W, luz[1] * H), F32)
        self.t0 = (.34 * np.exp(-np.hypot(*(self.ma - c).T) / (.36 * W)) + .05 * self.u).astype(F32)
        ca, cb = (self.ma - (W / 2, H / 2)) @ self.d, (self.mb - (W / 2, H / 2)) @ self.d
        self.ca = ca
        x = cb - ca
        self.via = x + self.L * np.ceil((.55 * self.L - x) / self.L)                          # siempre a favor del viento
        self.vb = np.random.default_rng(9).normal(0, 1, self.n).astype(F32)

    def en(self, q):
        x = np.clip((q - self.t0) / (1 - .39 + .0), 0, 1)
        e = ss(x) * .5 + .5 * x ** 2 * (3 - 2 * x)
        vel = 6 * x * (1 - x) / 1.5
        r = self.ca + self.via * e
        r = (r + self.L / 2) % self.L - self.L / 2
        ini = (self.ca + self.L / 2) % self.L - self.L / 2
        r = r + (self.ca - ini) * (1 - e)
        w = e[:, None, None]
        cA, cB = self.A - self.ma[:, None], self.B - self.mb[:, None]
        fo = cA * (1 - w) + cB * w
        pe = ((self.ma - (self.W / 2, self.H / 2)) @ self.p) * (1 - e) + ((self.mb - (self.W / 2, self.H / 2)) @ self.p) * e
        pe = pe + 46 * vel * np.sin(r / 260 + 3 * self.vb) + 16 * vel * self.vb
        lar = (30 + 150 * self.u) * vel ** 1.5                                               # el que corre se alarga
        ej = np.linspace(-.5, .5, K, dtype=F32)[None, :, None] * self.d[None, None] * lar[:, None, None]
        fo = fo * (1 - .55 * np.clip(vel, 0, 1))[:, None, None] + ej
        P = (self.W / 2, self.H / 2) + r[:, None, None] * self.d + pe[:, None, None] * self.p + fo
        v = np.clip((e - .30 - .40 * self.u) / .04, 0, 1)
        s = 1 - .38 * np.clip(vel, 0, 1) * (self.u < .8)
        h = self.h >= 0
        if h.any():
            wh = ss(q, .30, .78)
            P[h] = self.A[h] * (1 - wh) + self.B[h] * wh
            v[h] = np.clip((wh - .25 - .5 * self.u[h]) / .08, 0, 1)
            s[h] = 1.0
            e = np.where(h, wh, e)
        return self.reg(P, v, e, s, alza=np.where(h, 2 * ss(np.sin(np.pi * q), 0, .3), 0))


class Amanecer(Giro):
    """5 · una onda sale del farol; cada trazo que alcanza se da la vuelta en su sitio"""

    def __init__(self, A, B, W, H, hilos, luz):
        super().__init__(A, B, W, H, hilos, sitio=lambda c, k: c)
        c = np.array((luz[0] * W, luz[1] * H), F32)
        d = .5 * (self.ma + self.mb) - c
        self.r = np.hypot(*d.T)
        self.dir = d / np.maximum(self.r, 1)[:, None]
        self.t = (.70 * (self.r / self.r.max()) ** .80 + .030 * self.g[:, 0]).astype(F32)

    def onda(self, q):
        """a qué distancia del farol va la onda, en píxeles"""
        return self.r.max() * np.clip((q - .13) / .70, 0, 1.4) ** (1 / .80)

    def en(self, q):
        x = np.clip((q - np.maximum(self.t, 0)) / .27, 0, 1)
        fi = np.pi * ss(x)
        w = ss(x)[:, None, None]
        cA, cB = self.A - self.ma[:, None], self.B - self.mb[:, None]
        cen = self.ma * (1 - w[:, 0]) + self.mb * w[:, 0]
        al = np.sin(fi)
        cen = cen + self.dir * (54 * al * (.5 + self.u))[:, None]
        gi = (1.1 * (self.u - .5) * al)[:, None]
        fo = cA * (1 - w) + cB * w
        fo = np.stack([fo[..., 0] * np.cos(gi) - fo[..., 1] * np.sin(gi), fo[..., 0] * np.sin(gi) + fo[..., 1] * np.cos(gi)], -1)
        s = 1 + .30 * al
        P = cen[:, None] + fo * s[:, None, None]
        return self.reg(P, np.clip((x - .47) / .06, 0, 1), w[:, 0, 0], s, np.maximum(np.abs(np.cos(fi)), .10), alza=.5 * al)


class Caida(Giro):
    """6 · el estruendo: la mirada sube de golpe, el cuadro entero se queda abajo, y de la noche de arriba caen bloques de nieve que tapan el
    suelo de abajo arriba. El hilo es el sol: se queda solo en lo oscuro y acaba en un frontal"""
    GASTA = (.50, .66)
    G, V = 9800.0, 5200.0

    def __init__(self, A, B, W, H, hilos=()):
        super().__init__(A, B, W, H, hilos, coord=lambda c: c[:, 1])
        r = np.random.default_rng(12)
        c = np.c_[r.uniform(-60, W + 60, 90), r.uniform(-60, H + 60, 90)]
        k = cKDTree(c * (1, 1.9)).query((self.mb + 9 * self.g) * (1, 1.9))[1]
        z = lambda f: f(90).astype(F32)[k]
        self.pb = c.astype(F32)[k]
        self.wb, self.xb, self.zb = z(lambda n: r.normal(0, 3.2, n)), z(lambda n: r.normal(-160, 420, n)), z(r.random)
        self.sale = .02 + np.sqrt(np.maximum(H + 90 - self.ma[:, 1], 60) / self.G)
        self.cae = .60 + .26 * (1 - self.pb[:, 1] / H) + .04 * z(r.random)
        self.entra = self.cae - (self.pb[:, 1] + 260) / self.V
        self.va = np.maximum(self.sale, self.entra)                                               # cuándo cambia de cuadro

    def en(self, q):
        x = max(q - .02, 0)
        P = self.A.copy()
        P[..., 1] += self.G * x * x
        # el borde de arriba del cielo no es una regla: los trazos se quedan un poco atrás, deshilachados
        cola = np.clip(1 - self.ma[:, 1] / 150, 0, 1) * (.25 + self.u) * 520 * ss(np.full(1, x), 0, .25)[0]
        P[..., 1] -= (cola * .55)[:, None]
        y = np.maximum(self.cae - q, 0)
        rb = np.exp(-np.maximum(q - self.cae, 0) / .035) * np.sin(np.clip((q - self.cae) / .10, 0, 1) * np.pi) * (q > self.cae)
        a = self.wb * y * 1.2 + .02 * rb * self.wb
        c, co, se = self.pb, np.cos(a)[:, None], np.sin(a)[:, None]
        X, Y = self.B[..., 0] - c[:, None, 0], self.B[..., 1] - c[:, None, 1]
        R = c[:, None] + np.stack([X * co - Y * se, X * se + Y * co], -1)
        R[..., 0] += (self.xb * y)[:, None]
        R[..., 1] -= (self.V * y + 26 * rb * self.zb)[:, None]
        b = q > self.va
        P = np.where(b[:, None, None], R, P)
        s = np.where(b & (self.x | (q < self.entra)), 0, 1).astype(F32)
        v = b.astype(F32)
        al = np.where(b & (y > 0), 3 + self.zb, 0)
        h = self.h >= 0
        if h.any():
            z = ss(np.full(1, q), .30, .86)[0]
            S = self.A[h] * (1 - z) + self.B[h] * z
            c = np.median(S.reshape(-1, 2), 0)                                                    # fuera del cielo, el sol tiene que ser redondo
            d = np.linalg.norm(S - c, axis=-1, keepdims=True)
            k = ss(np.full(1, q), .0, .14)[0] * (1 - ss(np.full(1, q), .72, .95)[0])
            P[h] = S + (c + (S - c) * np.minimum(1, 33 / np.maximum(d, 1)) - S) * k
            s[h] = 1 - .35 * k
            v[h] = np.clip((q - .80 - .08 * self.u[h]) / .07, 0, 1)                                 # hasta que se posa sigue siendo sol: es lo único que no se apaga
            al = np.where(h, 9, al) if .02 < q < .98 else al
        return self.reg(P, v, v, s, alza=al)


class Remolino(Giro):
    """7 · todo gira alrededor de la luz que no se mueve, y se ordena"""

    def __init__(self, A, B, W, H, luz):
        self.c = np.array((luz[0] * W, luz[1] * H), F32)
        super().__init__(A, B, W, H, (), coord=lambda c: np.hypot(*(c - self.c).T))
        a, b = self.ma - self.c, self.mb - self.c
        ta, tb = np.arctan2(a[:, 1], a[:, 0]), np.arctan2(b[:, 1], b[:, 0])
        ra = np.hypot(*a.T)
        self.R = ra.max()
        self.tot = ((tb - ta) % (2 * np.pi)) + 2 * np.pi * (ra < .55 * self.R) + 0.0                # hacia la derecha siempre; lo de dentro da una vuelta más
        self.rr = ra / self.R

    def en(self, q):
        re = .16 * self.rr                                                          # lo de fuera llega más tarde
        x = np.clip((q - re * .6) / (1 - .16 * .6 - .04 * self.u), 0, 1)
        e = .5 * ss(x) + .5 * (6 * x ** 5 - 15 * x ** 4 + 10 * x ** 3)
        me = np.sin(np.pi * np.clip(x, 0, 1))
        def gira(Q, a):
            co, se = np.cos(a)[:, None], np.sin(a)[:, None]
            return np.stack([Q[..., 0] * co - Q[..., 1] * se, Q[..., 0] * se + Q[..., 1] * co], -1)
        w = e[:, None, None]
        Q = (self.A - self.c) * (1 - w) + gira(self.B - self.c, -self.tot) * w
        P = gira(Q, self.tot * e)
        P = P * (1 + (.10 * self.g[:, 0] + .05) * me)[:, None, None]
        P[..., 1] *= (1 - .16 * np.sin(np.pi * q) ** 2)                                  # visto un poco de lado, como un camino alrededor
        v = np.clip((e - .22 - .52 * self.u) / .05, 0, 1)
        s = 1 + .10 * me * self.g[:, 1].clip(-1.5, 1.5)
        return self.reg(P + self.c, v, e, s)
