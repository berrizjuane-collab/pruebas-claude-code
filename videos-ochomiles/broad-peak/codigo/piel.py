"""piel.py — pinceladas pegadas a un cuerpo que se mueve.

De cada instante clave hay un color (render) y una malla con los mismos puntos de siempre. Se pinta el color a pincel seco, como cualquier
cuadro, y cada pincelada se guarda no por su sitio en el lienzo sino por el sitio de la tela o de la piel donde cae (triángulo y coordenadas
baricéntricas). Entre clave y clave la malla se mueve por una curva suave y las pinceladas van con ella; las de una clave se tapan poco a
poco con las de la siguiente, como quien repinta encima.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy.spatial import cKDTree
from numba import njit, prange

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
import raster as RA
import revela
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import orientacion, pasada, dibuja

N = 5                                                      # puntos anclados de cada curva
PASES = [(17, 75, None, .70), (9.5, 60, 12, .55), (5.6, 50, 10.5, .38), (3.6, 44, 10.5, .22)]
PUNTA = [(2.3, 36, 7.5, .10), (1.55, 30, 6.5, .06)]
CERCA = [(27, 82, None, .72), (15.5, 68, 13, .60), (9.0, 56, 13, .44), (5.6, 48, 14, .32), (3.4, 42, 10.0, .20)]      # medio cuerpo: la ropa, a brochazos; lo fino, para la cara


def objetivo(ruta, expo=1.0, planos=True, sat=1.12):
    """el render, a la luz del cuadro: planos de color, sombras frías y luces calientes. → T, máscara, índice de pieza, profundidad"""
    C, I, Z = revela.lee(ruta)
    a = np.clip(C[..., 3], 0, 1)
    T = revela.tono(np.where(a[..., None] > .02, C[..., :3] / np.maximum(a, .02)[..., None], 0), expo)
    m = a > .5
    # fuera de la silueta se alarga el color del borde: el pincel no recoge fondo
    _, lab = cv2.distanceTransformWithLabels((~(a > .93)).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(a > .93)
    lut = np.zeros(lab.max() + 1, np.int64)
    lut[lab[ys, xs]] = np.arange(len(ys))
    q = lut[lab]
    T = np.where((a > .93)[..., None], T, T[ys[q], xs[q]]).astype(F32)
    if planos:
        b = cv2.pyrMeanShiftFiltering(np.clip(T, 0, 255).astype(np.uint8), 5, 13).astype(F32)
        T = .72 * blur(b, .8) + .28 * T
    l = lum(T)[..., None]
    T = l + (T - l) * sat
    k = smooth(150, 40, l[..., 0])[..., None]
    T = T * (1 - k * (1 - np.array((.93, .97, 1.10), F32)))
    return np.clip(T, 0, 255).astype(F32), m, np.round(I).astype(np.int16), Z


def pinta(T, m, seed=3, foco=None, esc=1.0, pases=PASES, punta=PUNTA, orden=None, fino=None, log=None):
    """las pasadas del pincel dentro de la silueta. → lista de trazos en píxeles, en su orden"""
    H, W = m.shape
    ctx = Ctx(W, H, seed)
    U = ctx.U
    e = esc / U                                              # los anchos se dan en píxeles, no en unidades del cuadro
    reg = np.full((H, W), 3, np.uint8)
    # donde la tela es lisa, el pincel hereda el rumbo de los pliegues y costuras de alrededor
    l_ = blur(lum(T), 1.6)
    gy, gx = np.gradient(l_)
    mf = blur(m.astype(F32), 2) > .97
    J = [blur(q * mf, 13 * esc) + 2.5 * blur(q * mf, 34 * esc) for q in (gx * gx, gy * gy, gx * gy)]
    ru = .5 * np.arctan2(2 * J[2], J[0] - J[1]) + np.pi / 2
    th = orientacion(ctx, T, reg, ru.astype(F32), None)
    # cerca de la orilla el pincel sigue el contorno: así la silueta tiembla, pero no se despeina
    D = blur(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5), 2.2 * esc)
    gy, gx = np.gradient(D)
    q = smooth(15 * esc, 7 * esc, D)
    a, b = np.arctan2(gx, -gy), th
    b = np.where(np.cos(a - b) < 0, b + np.pi, b)
    th = np.arctan2(np.sin(a) * q + np.sin(b) * (1 - q), np.cos(a) * q + np.cos(b) * (1 - q)).astype(F32)
    C = np.repeat(np.repeat(np.zeros((H, W, 3), F32) + T[m].mean(0) * .55, 2, 0), 2, 1)
    g = Ctx(W, H, 7)
    d = g.normal(.8)
    d /= d.std()
    out = []
    mm = m.astype(np.uint8)
    for k, (w, tol, thr, seco) in enumerate(pases + (punta if foco is not None else []), 1):
        r = max(1, int(round(.30 * w * esc)))
        dentro = cv2.erode(mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool) if k <= 3 else m
        if k > len(pases):
            dentro = dentro & (foco > .5)
        elif fino is not None and k == len(pases):
            dentro = dentro & (fino > .5)
        p = pasada(ctx, C, 2, T, reg, th, w * e, tol, thr, orden, dentro, None if k > 1 else 3.2)
        if p is None:
            continue
        n = len(p['cnt'])
        ini = np.concatenate([[0], np.cumsum(p['cnt'])[:-1]]).astype(np.int64)
        u = lambda x, t: np.full(n, x, t)
        cnt = recorta(p['P'], ini, p['cnt'], cv2.distanceTransform(mm, cv2.DIST_L2, 5), .34 * w * esc)
        z = dict(P=p['P'], ini=ini, cnt=cnt, w0=u(p['w'], F32), w1=u(p['w'], F32), c0=p['col'], c1=p['col'], tipo=u(0, np.uint8), sem=p['sem'], seco=u(seco, F32), masc=u(0, np.int8), fase=u(k, np.uint8))
        dibuja(C, z, 0, n, d, 2, U)
        out.append(z)
    if log:
        log('   trazos', [len(z['cnt']) for z in out])
    return out, C


@njit(cache=True)
def recorta(P, ini, cnt, D, r):
    """el trazo se levanta al llegar a la orilla de la figura"""
    H, W = D.shape
    out = cnt.copy()
    for i in range(len(ini)):
        for k in range(cnt[i]):
            x, y = int(P[ini[i] + k, 0]), int(P[ini[i] + k, 1])
            if not (0 <= x < W and 0 <= y < H) or D[y, x] < r:
                out[i] = max(k, 2) if k > 0 else 2
                if k > 0:
                    break
        else:
            out[i] = cnt[i]
    return out


def remuestrea(P, ini, cnt, n=N):
    out = np.empty((len(ini), n, 2), F32)
    for j, s in enumerate(np.linspace(0, 1, n)):
        q = s * (cnt - 1)
        a = np.minimum(q.astype(np.int64), np.maximum(cnt - 2, 0))
        f = (q - a)[:, None].astype(F32)
        out[:, j] = P[ini + a] * (1 - f) + P[ini + np.minimum(a + 1, cnt - 1)] * f
    return out


def ancla(trazos, cam, V, F, I=None):
    """de píxeles a sitios de la malla. Un trazo no pasa de una pieza a otra: el que cruzaría del pantalón al piolet se queda en el pantalón"""
    Z, T = RA.traza(cam, V, F)
    v = T >= 0
    _, lab = cv2.distanceTransformWithLabels((~v).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(v)
    lut = np.zeros(lab.max() + 1, np.int64)
    lut[lab[ys, xs]] = np.arange(len(ys))
    o = []
    for z in trazos:
        Q = remuestrea(z['P'], z['ini'], z['cnt'])
        i, j = np.clip(Q[..., 1].astype(int), 0, cam.H - 1), np.clip(Q[..., 0].astype(int), 0, cam.W - 1)
        q = lut[lab[i, j]]
        ij = np.stack([ys[q], xs[q]], -1).reshape(-1, 2)
        t, b = RA.baricentros(cam, V, F, T, ij)
        S = cam.pon(V)[F[t]]                                 # lo que el trazo se sale de la malla se guarda como desvío en píxeles
        p = (S[..., :2] * (b[..., None] * S[..., 2:3] / (b[..., None] * S[..., 2:3]).sum(1, keepdims=True))).sum(1)
        des = np.clip(Q.reshape(-1, 2) - p, -6, 6)
        n = len(Q)
        if I is not None:
            t, b, des, pz = t.reshape(n, N), b.reshape(n, N, 3), des.reshape(n, N, 2), I[t].reshape(n, N)
            m = pz[:, N // 2]
            for a, k in [(N // 2 + 1 + j, N // 2 + j) for j in range(N - N // 2 - 1)] + [(N // 2 - 1 - j, N // 2 - j) for j in range(N // 2)]:
                q = (pz[:, a] != m) | ((pz[:, k] == -1))
                t[q, a], b[q, a], des[q, a], pz[q, a] = t[q, k], b[q, k], des[q, k], -1
        o.append(dict(tri=t.reshape(n, N).astype(np.int32), bar=b.reshape(n, N, 3), des=des.reshape(n, N, 2).astype(F32), w=z['w0'], col=z['c0'], sem=z['sem'], seco=z['seco'], niv=z['fase'], ord=np.arange(n, dtype=np.int32)))
    r = {k: np.concatenate([x[k] for x in o]) for k in o[0]}
    r['z0'], r['f0'] = np.float32(Z[v].mean()), np.float32(cam.f)
    return r


class Actor:
    """una escena con gente: claves pintadas y mallas; `en(t, cam)` devuelve los trazos de ese instante"""

    def __init__(self, tiempos, mallas, trazos):
        self.t = np.asarray(tiempos, float)
        self.V = [RA.cuerpo(m['V']).astype(F32) for m in mallas]
        self.F, self.I = mallas[0]['F'], mallas[0]['I']
        self.noms = json.loads(str(mallas[0]['noms']))
        self.S = trazos
        # de quién es cada pieza: la primera persona se creó antes, así que sus objetos llevan el número más bajo. Lo que no va a pares, por cercanía
        base = [n[0].split('.')[0] for n in self.noms]
        o = np.array([base[:i].count(b) * 2 // base.count(b) if base.count(b) > 1 else 0 for i, b in enumerate(base)], np.int8)
        if base.count('piel') == 2:
            ce = np.array([self.V[0][np.unique(self.F[self.I == i])].mean(0)[[0, 2]] if (self.I == i).any() else (0, 0) for i in range(len(base))])
            c0, c1 = (ce[[i for i, b in enumerate(base) if b == 'piel' and o[i] == k][0]] for k in (0, 1))
            for i, b in enumerate(base):
                if b not in ('manopla', 'mango', 'cruz', 'bota', 'polaina', 'crampon', 'correa'):
                    o[i] = np.linalg.norm(ce[i] - c1) < np.linalg.norm(ce[i] - c0)
        self.Q = o[self.I]
        r = np.random.default_rng(4)
        self.r = [r.random(len(s['w'])).astype(F32) for s in trazos]
        # un trazo no salta de una pierna a la otra: donde dos puntos seguidos quedan lejos en el espacio, se acaba
        self.L = []
        for j, z in enumerate(trazos):
            d = np.linalg.norm(np.diff(_puntos3(self.V[j], self.F, z['tri'], z['bar']), axis=1), axis=2)
            ro = d > 2.2 * np.sort(d, 1)[:, 1:2] + .012
            for a, k, g in ((3, 2, 2), (4, 3, 3), (1, 2, 1), (0, 1, 0)):             # del centro hacia las puntas
                q = np.nonzero(ro[:, g])[0]
                for c in ('tri', 'bar', 'des'):
                    z[c][q, a] = z[c][q, k]
                if g in (1, 2):
                    ro[q, 0 if g == 1 else 3] = True                              # y lo que venía detrás, tampoco
            c = json.loads(str(mallas[j]['cam'])) if 'cam' in mallas[j] else None
            if c:
                ca_ = RA.CamaraB(c['W'], c['H'], c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))
                p = ca_.pon(_puntos3(self.V[j], self.F, z['tri'], z['bar']))[..., :2] + z['des']
                for a, k, b in ((3, 2, 1), (4, 3, 2), (1, 2, 3), (0, 1, 2)):         # y monta un poco sobre la costura donde se levantó
                    q = np.nonzero((z['tri'][:, a] == z['tri'][:, k]) & (np.abs(p[:, a] - p[:, k]).sum(1) < 1e-3))[0]
                    v = p[q, k] - p[q, b]
                    v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-3) * np.minimum(3.2, .35 * z['w'][q])[:, None]
                    z['des'][q, a] += v
                    p[q, a] += v
            self.L.append(np.linalg.norm(np.diff(_puntos3(self.V[j], self.F, z['tri'], z['bar']), axis=1), axis=2).astype(F32))
        self.vira()

    def vira(self, k=10):
        """de una clave a la siguiente la luz cambia. Para que no salte, cada pincelada sabe cuánto cambia el color en su sitio del cuerpo: la que llega nace con el de antes y la que se va se despide con el de después"""
        c = [_puntos3(self.V[0], self.F, z['tri'], z['bar'])[:, N // 2] + 50.0 * self.I[z['tri'][:, N // 2]][:, None] for z in self.S]      # el sitio, en la misma postura para todas; cada pieza, aparte
        ar = [cKDTree(q) if len(q) else None for q in c]

        def media(j, q):
            d, i = ar[j].query(q, k=min(k, len(c[j])), workers=-1)
            d, i = d.reshape(len(q), -1), i.reshape(len(q), -1)
            w = np.exp(-(d / .045) ** 2) + 1e-9
            return (self.S[j]['col'][i] * w[..., None]).sum(1) / w.sum(1)[:, None], np.exp(-(d[:, 0] / .05) ** 2)[:, None]
        self.va, self.vi = [], []                                              # lo que cambia hacia la clave siguiente y lo que ha cambiado desde la anterior
        for j in range(len(self.S)):
            for hacia, o in ((j + 1, self.va), (j - 1, self.vi)):
                if 0 <= hacia < len(self.S) and len(c[j]) and len(c[hacia]):
                    (x, p), (y, g) = media(hacia, c[j]), media(j, c[j])
                    o.append(((x - y) * p).astype(F32))
                else:
                    o.append(np.zeros((len(c[j]), 3), F32))

    def malla(self, t):
        T, V = self.t, self.V
        if len(T) == 1:
            return 0, 0.0, V[0]
        k = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
        u = float(np.clip((t - T[k]) / max(T[k + 1] - T[k], 1e-6), 0, 1))
        a, b, c, d = V[max(k - 1, 0)], V[k], V[k + 1], V[min(k + 2, len(T) - 1)]
        u2, u3 = u * u, u * u * u
        return k, u, a * (-.5 * u3 + u2 - .5 * u) + b * (1.5 * u3 - 2.5 * u2 + 1) + c * (-1.5 * u3 + 2 * u2 + .5 * u) + d * (.5 * u3 - .5 * u2)

    def en(self, t, cam, piezas=None, k_ancho=1.0, medio=2, cubre=(0.0, .62), quita=(.55, 1.0), nace=None, delante=None):
        """delante: por pieza, cuántos metros puede quedar por detrás de lo que la tapa y seguir viéndose (un palo que cruza por delante de la pierna)"""
        k, u, V = self.malla(t)
        c2 = RA.CamaraB(cam.W // medio, cam.H // medio, cam.o, cam.mira, cam.lente, cam.corr)
        Z, T = RA.traza(c2, V, self.F)
        m = T >= 0
        if piezas is not None:
            m &= piezas[self.I[T]]
        if nace is not None:
            i, j = np.nonzero(m)
            m[i, j] = nace(j.astype(F32) * medio, i.astype(F32) * medio, np.full(len(i), 2), np.ones(len(i), F32), self.Q[T[i, j]])
        self.debajo = (m, T)
        Zm = cv2.dilate(np.where(Z > 1e8, 0, Z).astype(F32), np.ones((3, 3), np.uint8))
        out = []
        for j in (k, k + 1):
            if j >= len(self.S):
                continue
            s, r = self.S[j], self.r[j]
            if j == k:
                viva = r > smooth(quita[0], quita[1], u) if u > quita[0] else np.ones(len(r), bool)
            else:
                viva = r < smooth(cubre[0], cubre[1], u)
                if u <= 0:
                    continue
            q = np.nonzero(viva)[0]
            if piezas is not None:
                q = q[piezas[self.I[s['tri'][q, 2]]]]
            d = np.linalg.norm(np.diff(_puntos3(V, self.F, s['tri'][q], s['bar'][q]), axis=1), axis=2)
            q = q[~(d > 1.6 * self.L[j][q] + .010).any(1)]                          # ni se estira como un chicle
            pz = self.I[s['tri'][q, N // 2]]
            tol = np.full(len(q), .028, F32) if delante is None else (.028 + delante[pz]).astype(F32)
            P, z, ve = _proyecta(V, self.F, s['tri'][q], s['bar'][q], cam.o, cam.M, cam.f, cam.cx, cam.cy, Zm, medio, tol)
            q, P, z = q[ve], P[ve], z[ve]
            esc = s['z0'] / z * (cam.f / float(s['f0']) if 'f0' in s else 1.0)
            P = P + s['des'][q] * esc[:, None, None]
            if nace is not None:                                    # la figura también se pinta: nace(x, y, nivel, azar) → ya está dado o no
                ok = nace(P[:, N // 2, 0], P[:, N // 2, 1], s['niv'][q], r[q], self.Q[s['tri'][q, 2]])
                q, P, z, esc = q[ok], P[ok], z[ok], esc[ok]
            col = np.clip(s['col'][q] + (self.va[j][q] * u if j == k else self.vi[j][q] * (1 - u)), 0, 255)
            out.append(dict(P=P, w=s['w'][q] * esc * k_ancho, col=col.astype(F32), sem=s['sem'][q], seco=s['seco'][q], niv=s['niv'][q], cap=np.full(len(q), j - k, np.int8), z=z, quien=self.Q[s['tri'][q, 2]], pieza=self.I[s['tri'][q, 2]]))
        o = {c: np.concatenate([x[c] for x in out]) for c in out[0]}
        n = len(o['w'])
        i = np.lexsort((np.arange(n), o['niv'], o['cap']) if delante is None else (np.arange(n), o['niv'], o['cap'], delante[o['pieza']] > 0))
        P = o['P'][i]
        return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * N, cnt=np.full(n, N, np.int32), w0=o['w'][i].astype(F32), w1=o['w'][i].astype(F32), c0=o['col'][i], c1=o['col'][i],
                    tipo=np.zeros(n, np.uint8), fase=o['niv'][i], sem=o['sem'][i], seco=o['seco'][i], masc=np.zeros(n, np.int8), quien=o['quien'][i], pieza=o['pieza'][i]), V, Z

    def mancha(self, C, reg, k=.62):
        """antes de las pinceladas, una mancha oscura del color de cada pieza: por las rendijas se ve ropa y no paisaje"""
        m, T = self.debajo
        if not len(reg['cnt']) or not m.any():
            return C
        n = int(self.I.max()) + 1
        ca = np.bincount(reg['pieza'], minlength=n)
        lut = np.stack([np.bincount(reg['pieza'], reg['c0'][:, c], minlength=n) for c in range(3)], -1) / np.maximum(ca, 1)[:, None]
        m = m & (ca[self.I[T]] > 0)
        ys, xs = np.nonzero(m)
        if not len(ys):
            return C
        y0, y1, x0, x1 = max(ys.min() - 3, 0), min(ys.max() + 4, m.shape[0]), max(xs.min() - 3, 0), min(xs.max() + 4, m.shape[1])
        e = C.shape[0] // m.shape[0]
        a = cv2.GaussianBlur(cv2.erode(m[y0:y1, x0:x1].astype(F32), np.ones((3, 3), np.uint8), borderType=cv2.BORDER_REPLICATE), (0, 0), .8)
        im = (lut[self.I[T[y0:y1, x0:x1]]] * k).astype(F32)
        t = ((x1 - x0) * e, (y1 - y0) * e)
        a, im = cv2.resize(a, t, interpolation=cv2.INTER_LINEAR)[..., None], cv2.resize(im, t, interpolation=cv2.INTER_LINEAR)
        d = C[y0 * e:y1 * e, x0 * e:x1 * e]
        d += (im - d) * a
        return C


def sombra(cam, V, F, sol, suelo, medio=2, salto=5):
    """la sombra que echa la malla sobre la nieve: máscara a 1/medio de tamaño. suelo(x, z) → altura (vectorial)"""
    V = V.astype(np.float64)
    s = np.array(sol, float)
    k = (V[:, 1] - suelo(V[:, 0], V[:, 2])) / -s[1]
    for _ in range(4):
        x, z = V[:, 0] + s[0] * k, V[:, 2] + s[2] * k
        k = np.maximum(0, k + (V[:, 1] + s[1] * k - suelo(x, z)) / -s[1])
    Q = np.stack([V[:, 0] + s[0] * k, suelo(V[:, 0] + s[0] * k, V[:, 2] + s[2] * k), V[:, 2] + s[2] * k], -1)
    c2 = RA.CamaraB(cam.W // medio, cam.H // medio, cam.o, cam.mira, cam.lente, cam.corr)
    Z, T = RA.traza(c2, Q, F[::salto])
    return cv2.morphologyEx((T >= 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)


@njit(parallel=True, fastmath=True, cache=True)
def _puntos3(V, F, tri, bar):
    """dónde está en el espacio cada punto anclado"""
    n, m = tri.shape
    X = np.zeros((n, m, 3), np.float32)
    for i in prange(n):
        for k in range(m):
            for c in range(3):
                q, b = F[tri[i, k], c], bar[i, k, c]
                for e in range(3):
                    X[i, k, e] += b * V[q, e]
    return X


@njit(parallel=True, fastmath=True, cache=True)
def _proyecta(V, F, tri, bar, o, M, f, cx, cy, Zm, med, tol):
    n, m = tri.shape
    P = np.empty((n, m, 2), np.float32)
    zc = np.empty(n, np.float32)
    ve = np.zeros(n, np.bool_)
    H, W = Zm.shape
    for i in prange(n):
        bien = 0
        for k in range(m):
            t = tri[i, k]
            x = y = z = 0.0
            for c in range(3):
                q, b = F[t, c], bar[i, k, c]
                x += b * V[q, 0]; y += b * V[q, 1]; z += b * V[q, 2]
            x -= o[0]; y -= o[1]; z -= o[2]
            a, b_, c_ = x * M[0, 0] + y * M[1, 0] + z * M[2, 0], x * M[0, 1] + y * M[1, 1] + z * M[2, 1], x * M[0, 2] + y * M[1, 2] + z * M[2, 2]
            c_ = max(c_, 0.05)
            P[i, k, 0], P[i, k, 1] = cx + f * a / c_, cy - f * b_ / c_
            if k == m // 2:
                zc[i] = c_
            u, w = int(P[i, k, 0] / med), int(P[i, k, 1] / med)
            if 0 <= u < W and 0 <= w < H and c_ < Zm[w, u] + tol[i]:
                bien += 1
        ve[i] = bien * 2 > m
    return P, zc, ve


def clave(ruta, esc=1.0, cerca=False, seed=3, expo=1.0, sin=(20,)):
    """pinta un instante clave y guarda sus trazos ya pegados a la malla: ruta.exr + ruta.npz → ruta_t.npz"""
    d = np.load(ruta + '.npz')
    c = json.loads(str(d['cam']))
    cam = RA.CamaraB(c['W'], c['H'], c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))
    T, m, I, Z = objetivo(ruta + '.exr', expo)
    for i in sin:
        m = m & (I != i)
    ca = (I == 1)
    k = {}
    if cerca:
        q = cv2.morphologyEx(ca.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        k = dict(pases=CERCA, fino=cv2.GaussianBlur(cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (91, 91))).astype(F32), (0, 0), 9))
    tr, C = pinta(T, m, seed, foco=ca.astype(F32) if ca.any() else None, esc=esc, log=print, **k)
    a = ancla(tr, cam, RA.cuerpo(d['V']).astype(F32), d['F'], d['I'])
    np.savez(ruta + '_t.npz', **a)
    print(ruta, len(a['w']), 'trazos')


def carga(rutas, tiempos):
    """los instantes clave de una escena, ya pintados → Actor"""
    ma, tr = [], []
    for k, r in enumerate(rutas):
        d = np.load(r + '.npz')
        ma.append({q: d[q] for q in (('V', 'F', 'I', 'noms', 'cam') if k == 0 else ('V', 'cam'))})
        t = np.load(r + '_t.npz')
        tr.append({q: t[q] for q in t.files})
    return Actor(tiempos, ma, tr)


if __name__ == '__main__':
    clave(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0, len(sys.argv) > 3)
