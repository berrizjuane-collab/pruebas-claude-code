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
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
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
CARA = [(2.6, 30, 7.0, .10), (1.8, 20, 5.0, .06), (1.25, 13, 3.6, .04)]    # una cara pequeña: rasgos a punta de pincel
CERCA = [(27, 82, None, .72), (15.5, 68, 13, .60), (9.0, 56, 13, .44), (5.6, 48, 14, .32), (3.4, 42, 10.0, .20)]      # medio cuerpo: la ropa, a brochazos; lo fino, para la cara


def rasgos(T0, T, I, r=1.0, f=1.0):
    """una cara pequeña y en sombra: el pintor la levanta con un pardo caliente y recalca ojos, cejas y boca. f: cuánto aprieta (de más, envejece)"""
    k = blur((I == 1).astype(F32), 1.2 * r)[..., None]
    l = lum(T0)[..., None]
    q = T0 * np.clip((np.maximum(l, 5) / 92.0) ** (-.30 * f), .92, 1.75)                                  # la sombra, abierta
    h = smooth(44, 6, lum(q))[..., None]
    q = q + (np.array((66, 33, 26), F32) - q) * h * .72                                             # y caliente: ni ojos ni boca son agujeros
    l = np.maximum(lum(q), 3.0)
    q = q * np.clip((l + f * (.95 * (l - blur(l, 3.2 * r)) + .55 * (l - blur(l, 9 * r)))) / l, .42, 1.65)[..., None]
    return T + (np.clip(q, 0, 244) - T) * k


def objetivo(ruta, expo=1.0, planos=True, sat=1.12, cara=0.0, aprieta=1.0):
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
    T0 = T
    if planos:
        b = cv2.pyrMeanShiftFiltering(np.clip(T, 0, 255).astype(np.uint8), 5, 13).astype(F32)
        T = .72 * blur(b, .8) + .28 * T
    l = lum(T)[..., None]
    T = l + (T - l) * sat
    k = smooth(150, 40, l[..., 0])[..., None]
    T = T * (1 - k * (1 - np.array((.93, .97, 1.10), F32)))
    f = smooth(46, 4, lum(T))[..., None]                                       # ni un negro sin fondo: la sombra más honda es azul de noche
    T = T + (np.array((31, 31, 43), F32) - T) * f * .86
    if cara:
        T = rasgos(T0, T, np.round(I), cara, aprieta)
    return np.clip(T, 0, 255).astype(F32), m, np.round(I).astype(np.int16), Z


def pinta(T, m, seed=3, foco=None, esc=1.0, pases=PASES, punta=PUNTA, orden=None, fino=None, log=None, guia=None):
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
    if guia is not None:                                     # rumbo que manda la forma: la caída de la ladera, el peso de la lona
        a, q = guia
        th = (.5 * np.arctan2(np.sin(2 * a) * q + np.sin(2 * th) * (1 - q), np.cos(2 * a) * q + np.cos(2 * th) * (1 - q))).astype(F32)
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
        n = int(self.F.max()) + 1                                               # ni de una mano a la otra, aunque se estén tocando
        suelta = connected_components(coo_matrix((np.ones(2 * len(self.F), np.int8), (np.r_[self.F[:, 0], self.F[:, 1]], np.r_[self.F[:, 1], self.F[:, 2]])), (n, n)), directed=False)[1][self.F[:, 0]]
        for j, z in enumerate(trazos):
            d = np.linalg.norm(np.diff(_puntos3(self.V[j], self.F, z['tri'], z['bar']), axis=1), axis=2)
            ro = d > 2.2 * np.sort(d, 1)[:, 1:2] + .012
            a, b = z['tri'][:, :-1], z['tri'][:, 1:]
            ro |= (suelta[a] != suelta[b]) & (self.I[a] == self.I[b])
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

    por_dentro = False                                           # si sí: de una clave a otra llega primero lo más fino y lo ancho entra por debajo; así ningún rasgo queda tapado ni un instante

    def turno(self, j):
        """a qué altura del cambio llega cada pincelada de la clave j (0..1)"""
        if not self.por_dentro:
            return self.r[j]
        n = self.S[j]['niv']
        v = np.unique(n)
        return (len(v) - 1 - np.searchsorted(v, n) + self.r[j]) / len(v)

    filo = None                                                  # la pieza que pasa por delante de las demás y las corta; y (dedos) las que la cogen
    reparto = None                                               # (desde, hasta): entre esas dos horas el relevo va por superficie, no por niveles

    def estrena(self, j, cam, medio):
        """lo mismo, pero medido en cuadro: a cada pincelada le toca cuando le toca a la superficie que estrena, la que no había tapado ninguna antes que ella. Así
        en cada fotograma cambia la misma cantidad de pintura, y una figura quieta no da un latido en cada clave"""
        g = self.__dict__.setdefault('_estrena', {})
        if j not in g:
            s = self.S[j]
            Z, _ = RA.traza(RA.CamaraB(cam.W // medio, cam.H // medio, cam.o, cam.mira, cam.lente, cam.corr), self.V[j], self.F)
            Zm = cv2.dilate(np.where(Z > 1e8, 0, Z).astype(F32), np.ones((3, 3), np.uint8))
            P, z, ve = _proyecta(self.V[j], self.F, s['tri'], s['bar'], cam.o, cam.M, cam.f, cam.cx, cam.cy, Zm, medio, np.full(len(s['w']), .028, F32))
            e = s['z0'] / z * (cam.f / float(s['f0']) if 'f0' in s else 1.0)
            o = np.lexsort((self.r[j], -s['niv'].astype(int)))   # de lo fino a lo ancho, como llegan
            M = np.full((int(cam.H) // 2, int(cam.W) // 2), -1, np.int32)
            i = o[ve[o]][::-1]
            _estampa(M, i.astype(np.int32), (P + s['des'] * e[:, None, None])[i].astype(F32), (s['w'] * e)[i].astype(F32), 2.0)
            n = np.bincount(M[M >= 0], minlength=len(o))[o].astype(float)
            h = np.empty(len(o), F32)
            h[o] = (np.cumsum(n) - .5 * n) / max(n.sum(), 1)
            if self.filo is not None and j:                      # lo que en la postura anterior tapaba la seda (y la seda que iba de canto) no releva a nadie: aparece ya pintado
                Z, T = RA.traza(RA.CamaraB(cam.W // medio, cam.H // medio, cam.o, cam.mira, cam.lente, cam.corr), self.V[j - 1], self.F)
                t = s['tri'][:, N // 2]
                p = cam.pon((self.V[j - 1][self.F[t]] * s['bar'][:, N // 2][..., None]).sum(1))
                y, x = np.clip((p[:, 1] / medio).astype(int), 0, Z.shape[0] - 1), np.clip((p[:, 0] / medio).astype(int), 0, Z.shape[1] - 1)
                an, de = (cam.pon(self.V[k][self.F[t]].reshape(-1, 3))[:, :2].reshape(-1, 3, 2) for k in (j - 1, j))
                an, de = (np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])) for q in (an, de))
                seda = self.I[t] == self.filo
                h[np.where(seda, (p[:, 2] > Z[y, x] + .010) | (an < .4 * de), (T[y, x] >= 0) & (self.I[T[y, x]] == self.filo) & (p[:, 2] > Z[y, x] + .03))] = -1
            g[j] = h
        return g[j]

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
        if self.filo is not None:                                   # a cuántos píxeles está cada punto del filo de la seda, por dentro y por fuera, y del contorno de la figura (fuera, en negativo)
            d = lambda q: cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 3) * medio
            a = (T >= 0) & (self.I[T] == self.filo)
            self.hasta = d(a), d(~a), d(T >= 0) - d(T < 0)
        Zm = cv2.dilate(np.where(Z > 1e8, 0, Z).astype(F32), np.ones((3, 3), np.uint8))
        out = []
        reparte = self.reparto is not None and len(self.t) > 1 and self.reparto[0] <= self.t[k] and self.t[min(k + 1, len(self.t) - 1)] <= self.reparto[1]
        for j in (k, k + 1):
            if j >= len(self.S):
                continue
            s, r = self.S[j], self.r[j]
            if j == k:
                viva = r > smooth(quita[0], quita[1], u) if u > quita[0] and not self.por_dentro else np.ones(len(r), bool)
            else:
                viva = self.estrena(j, cam, medio) < u / .90 if reparte else self.turno(j) < smooth(cubre[0], cubre[1], u)
                if u <= 0:
                    continue
            q = np.nonzero(viva)[0]
            if piezas is not None:
                q = q[piezas[self.I[s['tri'][q, 2]]]]
            d = np.linalg.norm(np.diff(_puntos3(V, self.F, s['tri'][q], s['bar'][q]), axis=1), axis=2)
            q = q[~(d > self.chicle[0] * self.L[j][q] + self.chicle[1]).any(1)]                          # ni se estira como un chicle
            pz = self.I[s['tri'][q, N // 2]]
            tol = np.full(len(q), .028, F32) if delante is None else (.028 + delante[pz]).astype(F32)
            P, z, ve = _proyecta(V, self.F, s['tri'][q], s['bar'][q], cam.o, cam.M, cam.f, cam.cx, cam.cy, Zm, medio, tol)
            q, P, z = q[ve], P[ve], z[ve]
            esc = s['z0'] / z * (cam.f / float(s['f0']) if 'f0' in s else 1.0)
            P = P + s['des'][q] * esc[:, None, None]
            if self.filo is not None:                               # el pincel se levanta donde empieza la seda: ninguna pincelada de la ropa cuelga por encima
                aqui = lambda: (np.clip((P[..., 1] / medio).astype(int), 0, Z.shape[0] - 1), np.clip((P[..., 0] / medio).astype(int), 0, Z.shape[1] - 1))
                seda = self.I[s['tri'][q, N // 2]] == self.filo
                f = np.where(seda[:, None], self.hasta[1][aqui()] > 3, self.hasta[2][aqui()] < -4).any(1)      # la que al girar la tela se ha quedado en el aire vuelve a posarse en ella
                P[f] -= (s['des'][q] * esc[:, None, None])[f]
                y, x = aqui()
                h = (T[y, x] >= 0) & (self.I[T[y, x]] == self.filo) & (z[:, None] > Z[y, x] + .03) & ~seda[:, None]
                h |= (self.hasta[2][y, x] < -4) & (s['niv'][q] <= 3)[:, None]      # ni las anchas van más allá del contorno
                h[:, 0] |= h[:, 1]; h[:, 4] |= h[:, 3]
                for a, b in ((1, 2), (0, 1), (3, 2), (4, 3)):
                    P[h[:, a], a] = P[h[:, a], b]
                ok = ~h[:, 2]
                q, P, z, esc = q[ok], P[ok], z[ok], esc[ok]
            w = s['w'][q] * esc * k_ancho
            if self.filo is not None:
                w = self._cabe(P, w, self.I[s['tri'][q, N // 2]], s['niv'][q], medio)
            if nace is not None:                                    # la figura también se pinta: nace(x, y, nivel, azar) → ya está dado o no
                ok = nace(P[:, N // 2, 0], P[:, N // 2, 1], s['niv'][q], r[q], self.Q[s['tri'][q, 2]])
                q, P, z, w = q[ok], P[ok], z[ok], w[ok]
            col = np.clip(s['col'][q] + (self.va[j][q] * u if j == k else self.vi[j][q] * (1 - u)), 0, 255)
            out.append(dict(id=q + 10000000 * j, P=P, w=w, col=col.astype(F32), sem=s['sem'][q], seco=s['seco'][q], niv=s['niv'][q], cap=np.full(len(q), j - k, np.int8), z=z, quien=self.Q[s['tri'][q, 2]], pieza=self.I[s['tri'][q, 2]], tri=s['tri'][q, N // 2]))
        if self.por_dentro and u > quita[0] and len(out) == 2:       # las de antes se van yendo, pero ninguna mientras nadie la haya tapado: lo que en la clave siguiente ya no se ve (una pantorrilla que pasa por detrás), allí no lo pintó nadie
            e = 2.0 * medio
            ya = np.zeros((m.shape[0] // 2 + 1, m.shape[1] // 2 + 1), np.uint8)
            _cubre(ya, out[1]['P'].astype(F32), out[1]['w'].astype(F32), e)
            x = out[0]
            if reparte:                                          # y aquí ni una mota: solo se va si todo su ancho está ya tapado o cae fuera de la figura
                fu = (cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8))[::2, ::2] == 0).astype(np.uint8)
                ya[:fu.shape[0], :fu.shape[1]] |= fu
                d = np.gradient(x['P'], axis=1)
                d = np.stack([-d[..., 1], d[..., 0]], -1) / (np.hypot(d[..., 0], d[..., 1])[..., None] + 1e-6)
                Q = np.concatenate([x['P'] + a * x['w'][:, None, None] * d for a in (-.42, 0, .42)], 1)
                queda = .985
            else:
                ya, Q, queda = cv2.dilate(ya, np.ones((3, 3), np.uint8)), x['P'], .5
            i, l = np.clip((Q[..., 1] / e).astype(int), 0, ya.shape[0] - 1), np.clip((Q[..., 0] / e).astype(int), 0, ya.shape[1] - 1)
            ok = (self.r[k][x['id'] % 10000000] > smooth(quita[0], quita[1], u)) | (ya[i, l].mean(1) < queda)
            out[0] = {c: v[ok] for c, v in x.items()}
        if nace is None and out:
            self._huecos(out, V, m, Zm, cam, medio, k, u, piezas, k_ancho)
        o = {c: np.concatenate([x[c] for x in out]) for c in out[0]}
        n = len(o['w'])
        i = np.lexsort((np.arange(n), o['niv'], o['cap']) if delante is None else (np.arange(n), o['niv'], o['cap'], delante[o['pieza']] > 0))
        P = o['P'][i]
        return dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * N, cnt=np.full(n, N, np.int32), w0=o['w'][i].astype(F32), w1=o['w'][i].astype(F32), c0=o['col'][i], c1=o['col'][i],
                    tipo=np.zeros(n, np.uint8), fase=o['niv'][i], sem=o['sem'][i], seco=o['seco'][i], masc=np.zeros(n, np.int8), quien=o['quien'][i], pieza=o['pieza'][i], id=o['id'][i], tri=o['tri'][i]), V, Z

    def _cabe(self, P, w, pieza, niv, medio):
        """nadie cruza el filo de la seda: ni ella hacia fuera ni la ropa hacia dentro. Cada pincelada, tan ancha como quepa hasta él. Los dedos, que la cogen, no.
        Y por el contorno de la figura las brochas anchas asoman lo justo para que tiemble"""
        y, x = np.clip((P[..., 1] / medio).astype(int), 0, self.hasta[0].shape[0] - 1), np.clip((P[..., 0] / medio).astype(int), 0, self.hasta[0].shape[1] - 1)
        den, fue, con = (d[y, x] for d in self.hasta)
        w = np.where(self.dedos[pieza], w, np.minimum(w, 2 * np.where(pieza == self.filo, den[:, 1:4].min(1), fue[:, 1:4].min(1)) + 2.5))
        return np.where(niv <= 3, np.minimum(w, np.maximum(2 * con.min(1) + 12, 2)), w).astype(F32)

    def _huecos(self, out, V, m, Zm, cam, medio, k, u, piezas, k_ancho):
        """lo que una mano tapaba en las dos claves y ahora se ve: se busca en las demás quién lo pintó, y va debajo de todo"""
        e = 2 * medio
        h, w = m.shape[0] // 2, m.shape[1] // 2
        m4 = m[:2 * h, :2 * w].reshape(h, 2, w, 2).all((1, 3))
        if not m4.any():
            return
        ya = np.zeros((h, w), np.uint8)
        for x in out:
            _cubre(ya, x['P'].astype(F32), x['w'].astype(F32), float(e))
        vis, cand = {id(self.S[k]), id(self.S[min(k + 1, len(self.S) - 1)])}, []
        for j in sorted(range(len(self.S)), key=lambda j: abs(j - k - u)):
            if id(self.S[j]) not in vis:
                vis.add(id(self.S[j]))
                cand.append(j)
        for j in cand[:7]:
            hu = cv2.morphologyEx((m4 & (ya == 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
            if hu.sum() < 10:
                break
            hu = cv2.dilate(hu, np.ones((3, 3), np.uint8)) > 0
            s, r = self.S[j], self.r[j]
            c = cam.pon((V[self.F[s['tri'][:, N // 2]]] * s['bar'][:, N // 2][..., None]).sum(1))
            x, y = c[:, 0], c[:, 1]
            q = np.nonzero((x > 0) & (x < cam.W - 1) & (y > 0) & (y < cam.H - 1) & (c[:, 2] > .05))[0]
            i, l = np.minimum((y[q] / e).astype(int), h - 1), np.minimum((x[q] / e).astype(int), w - 1)
            q = q[hu[i, l] & (c[q, 2] < Zm[np.minimum((y[q] / medio).astype(int), m.shape[0] - 1), np.minimum((x[q] / medio).astype(int), m.shape[1] - 1)] + .02)]
            if piezas is not None:
                q = q[piezas[self.I[s['tri'][q, 2]]]]
            if not len(q):
                continue
            d = np.linalg.norm(np.diff(_puntos3(V, self.F, s['tri'][q], s['bar'][q]), axis=1), axis=2)
            q = q[~(d > self.chicle[0] * self.L[j][q] + self.chicle[1]).any(1)]
            if not len(q):
                continue
            P, z, ve = _proyecta(V, self.F, s['tri'][q], s['bar'][q], cam.o, cam.M, cam.f, cam.cx, cam.cy, Zm, medio, np.full(len(q), .028, F32))
            q, P, z = q[ve], P[ve], z[ve]
            if not len(q):
                continue
            esc = s['z0'] / z * (cam.f / float(s['f0']) if 'f0' in s else 1.0)
            P = P + s['des'][q] * esc[:, None, None]
            an = s['w'][q] * esc * k_ancho
            if self.filo is not None:
                an = self._cabe(P, an, self.I[s['tri'][q, N // 2]], s['niv'][q], medio)
            out.append(dict(id=q + 10000000 * j, P=P, w=an, col=s['col'][q].astype(F32), sem=s['sem'][q], seco=s['seco'][q], niv=s['niv'][q], cap=np.full(len(q), -1, np.int8), z=z, quien=self.Q[s['tri'][q, 2]], pieza=self.I[s['tri'][q, 2]], tri=s['tri'][q, N // 2]))
            _cubre(ya, P.astype(F32), out[-1]['w'].astype(F32), float(e))
        if not self.imprime:
            return
        s = self.fondo()                                              # y debajo de todo, la imprimación: entre cerda y cerda se ve tela y no paisaje
        c = cam.pon((V[self.F[s['tri'][:, N // 2]]] * s['bar'][:, N // 2][..., None]).sum(1))
        q = np.nonzero((c[:, 0] > -70) & (c[:, 0] < cam.W + 70) & (c[:, 1] > -70) & (c[:, 1] < cam.H + 70) & (c[:, 2] > .05))[0]      # también las que nacen un poco más allá del borde
        y, x = np.clip((c[q, 1] / medio).astype(int), 0, m.shape[0] - 1), np.clip((c[q, 0] / medio).astype(int), 0, m.shape[1] - 1)
        pz = self.I[s['tri'][q, N // 2]]
        q = q[m[y, x] & (self.I[self.debajo[1][y, x]] == pz) & (c[q, 2] < Zm[y, x] + .02)]
        if not len(q):
            return
        P, z, ve = _proyecta(V, self.F, s['tri'][q], s['bar'][q], cam.o, cam.M, cam.f, cam.cx, cam.cy, Zm, medio, np.full(len(q), .020, F32))
        w_ = s['w'][q] * cam.f / z * k_ancho                          # sin salirse de la silueta: esa la perfilan las demás
        x, y = np.clip((P[..., 0] / medio).astype(int), 0, m.shape[1] - 1), np.clip((P[..., 1] / medio).astype(int), 0, m.shape[0] - 1)
        ve &= (cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)[y, x] * medio).min(1) > .38 * w_
        q, P, z = q[ve], P[ve], z[ve]
        if len(q):
            w_ = w_[ve] if self.filo is None else self._cabe(P, w_[ve], self.I[s['tri'][q, N // 2]], s['niv'][q], medio)
            out.append(dict(id=q + 970000000, P=P, w=w_, col=s['col'][q].astype(F32), sem=s['sem'][q], seco=s['seco'][q], niv=s['niv'][q], cap=np.full(len(q), -2, np.int8), z=z,
                            quien=self.Q[s['tri'][q, 2]], pieza=self.I[s['tri'][q, 2]], tri=s['tri'][q, N // 2]))

    imprime = False                                              # si se imprima: una mano de fondo bajo toda la figura, también a pincel
    chicle = (1.6, .010)                                         # cuánto puede estirarse un trazo antes de soltarse: por su largo, y en metros

    def fondo(self):
        """pinceladas para toda la superficie, con el color y la dirección de las que tienen más cerca. Anchos en metros"""
        if getattr(self, '_fon', None) is not None:
            return self._fon
        V, F, I = self.malla(self.t[0])[2], self.F, self.I
        S = list({id(s): s for s in self.S}.values())
        p = np.concatenate([_puntos3(V, F, s['tri'], s['bar']) for s in S])
        pz = np.concatenate([I[s['tri'][:, N // 2]] for s in S])
        col = np.concatenate([s['col'] for s in S]).astype(F32)
        an = np.concatenate([s['w'] * float(s['z0']) / float(s['f0']) for s in S])
        ni = np.concatenate([s['niv'] for s in S])
        di = p[:, 3] - p[:, 1]
        la = np.linalg.norm(di, axis=1)
        ok = (la > 1e-3) & (la < .25)
        p, pz, col, an, ni, di = p[ok, N // 2], pz[ok], col[ok], an[ok], ni[ok], di[ok] / la[ok, None]
        ar = cKDTree(p + 50.0 * pz[:, None])
        hay = np.bincount(pz, minlength=int(I.max()) + 1) > 0
        g = V[F]
        no = np.cross(g[:, 1] - g[:, 0], g[:, 2] - g[:, 0])
        a = np.linalg.norm(no, axis=1) * .5 * hay[I]
        g = g.mean(1)
        r = np.random.default_rng(17)
        W, t = np.zeros(len(hay)), []
        fino = np.array([n[0].startswith(('cabo', 'cuerda', 'nudo', 'tirante', 'ojal')) for n in self.noms])
        for z in np.nonzero(hay)[0]:                               # a cada pieza, su pincel: la cuerda no se pinta con el de la lona
            y = an[(pz == z) & (ni == 1)]
            W[z] = np.median(y if len(y) > 20 else an[pz == z])
            f = np.nonzero(I == z)[0]
            A = a[f].sum()
            if A > 0:
                W[z] = min(W[z] * (.55 if fino[z] else 1), .5 * np.sqrt(A))
                t.append(r.choice(f, int(np.clip(A / (W[z] * 5 * W[z]) * 3.2, 12, 9000)), p=a[f] / A))
        t = np.concatenate(t)
        n = len(t)
        no = no[t] / np.maximum(np.linalg.norm(no[t], axis=1, keepdims=True), 1e-12)
        d, i = ar.query(g[t] + 50.0 * I[t][:, None], k=min(20, len(p)), workers=1)
        k = np.exp(-((d - d[:, :1]) / .035) ** 2) * (np.abs(pz[i] - I[t][:, None]) == 0) + 1e-9
        c = (col[i] * k[..., None]).sum(1) / k.sum(1)[:, None] * r.uniform(.84, .94, n)[:, None] + r.normal(0, 2.5, (n, 3))
        v = di[i] * np.where((di[i] * di[i[:, :1]]).sum(2, keepdims=True) < 0, -1, 1)      # la dirección de todas las vecinas, no la de una
        v = (v * k[..., None]).sum(1)
        for z in np.nonzero(hay)[0]:
            if fino[z]:                                             # una cuerda se pinta a lo largo
                q, f = np.nonzero(I[t] == z)[0], np.nonzero(I == z)[0]
                f = f[::max(1, len(f) // 6000)]
                x = g[f][cKDTree(g[f]).query(g[t[q]], k=min(40, len(f)), workers=1)[1]]
                x = x - x.mean(1, keepdims=True)
                v[q] = np.linalg.eigh(np.einsum('nki,nkj->nij', x, x))[1][..., -1]
        v = v - no * (v * no).sum(1)[:, None]
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
        w = W[I[t]] * r.uniform(.8, 1.15, n)
        ca = cKDTree(g + 50.0 * I[:, None])
        tri = np.repeat(t[:, None], N, 1)
        for j, u in enumerate((-.5, -.25, 0, .25, .5)):
            if u:
                q = g[t] + v * (u * 5.0 * w)[:, None]
                e, f = ca.query(q + 50.0 * I[t][:, None], workers=1)
                tri[:, j] = np.where((e < .012) & (np.abs(I[np.minimum(f, len(I) - 1)] - I[t]) == 0), np.minimum(f, len(I) - 1), tri[:, 2])
        for b, m_ in ((0, 1), (4, 3)):                              # donde se acaba la tela, la pincelada se queda corta
            tri[:, b] = np.where(tri[:, m_] == tri[:, 2], tri[:, 2], tri[:, b])
        self._fon = dict(tri=tri, bar=np.full((n, N, 3), 1 / 3, F32), w=w.astype(F32), col=np.clip(c, 0, 255).astype(F32), sem=r.integers(0, 2 ** 30, n).astype(np.uint32), seco=np.full(n, .22, F32), niv=fino[I[t]].astype(S[0]['niv'].dtype))      # lo fino, encima
        return self._fon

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


def pliegues(Z, m, r=9.0, hondo=.010):
    """dónde se hunde y dónde asoma la forma (entre dedo y dedo, junto al puño): de -1, saliente, a 1, surco. Z: profundidad; m: solo esas piezas"""
    a = m.astype(F32)
    z = np.where(m, Z, 0).astype(F32)
    p = cv2.GaussianBlur(a, (0, 0), r)
    d = np.where(m, z - cv2.GaussianBlur(z, (0, 0), r) / np.maximum(p, 1e-3), 0)
    return np.clip(d / hondo, -1, 1).astype(F32)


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
            u, w = int(P[i, k, 0] // med), int(P[i, k, 1] // med)
            u2, w2 = min(max(u, 0), W - 1), min(max(w, 0), H - 1)                # lo que asoma fuera del cuadro se juzga por el borde
            fuera = abs(u - u2) + abs(w - w2)
            if fuera == 0 and c_ < Zm[w, u] + tol[i] or 0 < fuera < 48 and c_ < Zm[w2, u2] + tol[i] + .0015 * fuera:
                bien += 1
        ve[i] = bien * 2 > m
    return P, zc, ve


@njit(cache=True)
def _cubre(M, P, w, e):
    """por dónde han pasado ya las pinceladas (M, a 1/e de la pantalla)"""
    H, W = M.shape
    for i in range(P.shape[0]):
        r = max(.5 * w[i] / e - .30, .5)
        for k in range(P.shape[1] - 1):
            x0, y0, x1, y1 = P[i, k, 0] / e, P[i, k, 1] / e, P[i, k + 1, 0] / e, P[i, k + 1, 1] / e
            n = min(int(max(abs(x1 - x0), abs(y1 - y0)) / max(.8 * r, .6)) + 1, 400)
            for s in range(n + 1):
                x, y = x0 + (x1 - x0) * s / n, y0 + (y1 - y0) * s / n
                for v in range(max(0, int(y - r)), min(H, int(y + r) + 1)):
                    for u in range(max(0, int(x - r)), min(W, int(x + r) + 1)):
                        if (u + .5 - x) ** 2 + (v + .5 - y) ** 2 <= r * r:
                            M[v, u] = 1


@njit(cache=True)
def _estampa(M, q, P, w, e):
    """como _cubre, pero cada pincelada deja su número (queda el de la última)"""
    H, W = M.shape
    for i in range(P.shape[0]):
        r = max(.5 * w[i] / e - .30, .5)
        for k in range(P.shape[1] - 1):
            x0, y0, x1, y1 = P[i, k, 0] / e, P[i, k, 1] / e, P[i, k + 1, 0] / e, P[i, k + 1, 1] / e
            n = min(int(max(abs(x1 - x0), abs(y1 - y0)) / max(.8 * r, .6)) + 1, 400)
            for s in range(n + 1):
                x, y = x0 + (x1 - x0) * s / n, y0 + (y1 - y0) * s / n
                for v in range(max(0, int(y - r)), min(H, int(y + r) + 1)):
                    for u in range(max(0, int(x - r)), min(W, int(x + r) + 1)):
                        if (u + .5 - x) ** 2 + (v + .5 - y) ** 2 <= r * r:
                            M[v, u] = q[i]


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
