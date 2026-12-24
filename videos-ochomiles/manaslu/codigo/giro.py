"""giro.py — dos cuadros en una sola nube de trazos: de frente se ve uno; un cuarto de vuelta más allá, el otro.

Los trazos no se transforman: son curvas en el espacio y lo que se mueve es quien mira. Cada trazo del primer cuadro se empareja con
uno del segundo que esté a su misma altura y sea de su mismo grueso; (x del primero, altura, x del segundo) son sus tres coordenadas.
La cámara rodea la nube en el sentido de las agujas del reloj, con las piedras a la derecha. Es una anamorfosis.

Hay una excepción, la figura que lleva el relato (hilo): sus trazos se emparejan por su sitio en el cuerpo, no al azar. Mientras todo se
deshace, ella se conserva: el que rodeaba el muro crece hasta ser el lama que cierra el paso.
"""
import numpy as np

from base import F32

K = 6                                                      # puntos con los que se guarda cada curva


def _curvas(z):
    """remuestrea cada trazo a K puntos → (n, K, 2)"""
    P, ini, cnt = z['P'], z['ini'], z['cnt']
    n = len(ini)
    out = np.empty((n, K, 2), F32)
    for j, s in enumerate(np.linspace(0, 1, K)):
        q = s * (cnt - 1)
        a = np.minimum(q.astype(np.int64), np.maximum(cnt - 2, 0))
        f = (q - a)[:, None].astype(F32)
        out[:, j] = P[ini + a] * (1 - f) + P[ini + np.minimum(a + 1, cnt - 1)] * f
    return out


def _sitio(C, m):
    """dónde cae cada trazo dentro de la figura, 0..1 en ancho y alto"""
    p = C[m].mean(1)
    a, b = np.percentile(p, 1, 0), np.percentile(p, 99, 0)
    return (p - a) / (b - a)


def empareja(za, zb, hilo=None, seed=7, tramos=14, ventana=90):
    """→ (índices en A, índices en B): misma clase de grueso, misma altura, y al azar dentro de una franja estrecha"""
    r = np.random.default_rng(seed)
    CA, CB = _curvas(za), _curvas(zb)
    dentro = lambda C, m: m[np.clip(C.mean(1)[:, 1].astype(int), 0, m.shape[0] - 1), np.clip(C.mean(1)[:, 0].astype(int), 0, m.shape[1] - 1)]
    ha = dentro(CA, hilo[0]) if hilo else np.zeros(len(CA), bool)
    hb = dentro(CB, hilo[1]) if hilo else np.zeros(len(CB), bool)
    if hilo:
        from scipy.spatial import cKDTree
        sa, sb = _sitio(CA, ha), _sitio(CB, hb)
        gro = lambda z, m: np.argsort(np.argsort(z['w0'][m] + 1e-4 * r.random(m.sum()))) / m.sum()
        _, j = cKDTree(np.c_[sa, .15 * gro(za, ha)]).query(np.c_[sb + r.normal(0, .012, sb.shape), .15 * gro(zb, hb)], k=1)
        fa, fb = np.flatnonzero(ha)[j], np.flatnonzero(hb)
    else:
        fa = fb = np.zeros(0, np.int64)
    ra, rb = np.flatnonzero(~ha), np.flatnonzero(~hb)
    n = max(len(ra), len(rb))
    ext = lambda q: np.sort(np.concatenate([q, r.choice(q, n - len(q), replace=n - len(q) > len(q))])) if len(q) < n else q     # los que faltan se doblan en su sitio
    ia, ib = ext(ra), ext(rb)
    def orden(C, z, i):
        w = z['w0'][i] + 1e-4 * r.random(n)
        cl = np.argsort(np.argsort(w, kind='stable'), kind='stable') * tramos // n
        return i[np.lexsort((C[i].mean(1)[:, 1], cl))]
    ba = np.argsort(np.arange(n) // ventana + r.random(n), kind='stable')        # se baraja en ventanas de pocos trazos
    oa, ob = orden(CA, za, ia), orden(CB, zb, ib)[ba]
    return np.r_[oa, fa], np.r_[ob, fb], CA, CB, np.r_[np.zeros(n, bool), np.ones(len(fa), bool)]


class Nube:
    def __init__(self, za, zb, W, H, hilo=None):
        self.W, self.H = W, H
        a, b, CA, CB, self.hilo = empareja(za, zb, hilo)
        n = len(a)
        c = np.array((W / 2, H / 2), F32)
        self.A, self.B = CA[a] - c, CB[b] - c
        self.ma, self.mb = self.A.mean(1), self.B.mean(1)
        self.oa, self.ob = a / a.max(), b / b.max()
        g = lambda k, q, i: q[k][i]
        self.k = {k: (g(k, za, a), g(k, zb, b)) for k in ('w0', 'w1', 'c0', 'c1', 'seco', 'tipo', 'fase', 'sem', 'masc')}
        self.u = np.random.default_rng(3).random(n)

    def registro(self, q):
        """q: 0 → primer cuadro, 1 → segundo. → registro que entiende pintor.dibuja"""
        th = q * np.pi / 2
        co, se = np.cos(th), np.sin(th)
        w = se * se
        me = np.sin(2 * th)                                                      # 0 en los dos extremos: allí no hay perspectiva
        xa, xb = self.A[..., 0], self.B[..., 0]
        x = co * xa + se * xb
        fondo = (se * self.ma[:, 0] - co * self.mb[:, 0]) / self.W                                  # lejos, positivo
        y = (1 - w) * self.A[..., 1] + w * self.B[..., 1]
        s = (1 - .03 * me) / (1 + .62 * me * fondo)
        P = np.stack([x * s[:, None] + self.W / 2, y * s[:, None] + self.H / 2], -1).astype(F32)
        o = np.argsort((1 - w) * self.oa + w * self.ob - np.where(self.hilo, -2, .25 * me * fondo), kind='stable')
        mez = lambda k: (self.k[k][0] * (1 - w) + self.k[k][1] * w).astype(F32)
        t = self.u < w
        v = np.clip((w - .72 * self.u) / .28, 0, 1)[:, None]                          # cada trazo tiene dos caras, y la enseña cuando le toca: así no se embarra el color
        tinte = lambda k: (self.k[k][0] * (1 - v) + self.k[k][1] * v).astype(F32)
        cam = lambda k: np.where(t, self.k[k][1], self.k[k][0]).astype(self.k[k][0].dtype)
        R = dict(P=P[o].reshape(-1, 2), ini=np.arange(len(o), dtype=np.int64) * K, cnt=np.full(len(o), K, np.int32))
        for k in ('w0', 'w1'):
            R[k] = (mez(k) * s)[o].astype(F32)
        R['seco'] = mez('seco')[o]
        for k in ('c0', 'c1'):
            R[k] = tinte(k)[o]
        for k in ('tipo', 'fase', 'sem', 'masc'):
            R[k] = cam(k)[o]
        return R
