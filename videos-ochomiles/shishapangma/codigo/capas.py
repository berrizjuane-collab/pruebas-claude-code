"""capas.py — lo que comparten todas las escenas: la orilla, los brochazos, las letras hechas de pintura y los trazos que dejan de ser una cosa para ser otra."""
import functools
import os

import cv2
import numpy as np

import agua as AG
import fondos as FO
import motor as MO
from base import F32, blur, lum, mix, smooth
from pintor import dibuja

SS, U, OR = MO.SS, MO.U, 540
c_ = lambda *a: np.array(a, F32)
KHATA, KHATA2, TINTA = c_(242, 240, 234), c_(201, 204, 214), c_(19, 37, 77)


def suave(a, b, t):
    """de 0 a 1 sin arrancar ni frenar en seco"""
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


def saca(a, b, t, k=2.4):
    """arranca de golpe y se va posando: como la mano que suelta la brocha"""
    return 1 - (1 - np.clip((t - a) / (b - a), 0, 1)) ** k


def da(C, R, prog=None):
    if R is not None and len(R['cnt']):
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U, prog=prog)
    return C


def lee(C, x, y):
    """el color que hay ahora mismo en el lienzo, en píxeles de pantalla"""
    return AG.muestrea(C, np.asarray(x * SS, F32), np.asarray(y * SS, F32))


def a_mano(R, k=6):
    """las pinceladas de un registro, todas con los mismos puntos: (n, k, 2)"""
    n = len(R['cnt'])
    c = R['cnt'].astype(float)
    u = np.linspace(0, 1, k)[None] * (c - 1)[:, None]
    i = np.minimum(u.astype(int), (R['cnt'] - 2).clip(0)[:, None])
    f = (u - i)[..., None].astype(F32)
    b = R['ini'][:, None] + i
    return (R['P'][b] * (1 - f) + R['P'][np.minimum(b + 1, R['ini'][:, None] + R['cnt'][:, None] - 1)] * f).astype(F32)


def _curva(p, n=1024):
    """el sitio de cada punto a lo largo de una curva que recorre todo el plano (Hilbert): vecinos en el papel, vecinos en la lista"""
    a, b = np.percentile(p, .5, axis=0), np.percentile(p, 99.5, axis=0)
    q = np.clip((p - a) / np.maximum(b - a, 1e-3) * (n - 1), 0, n - 1).astype(np.int64)
    x, y, d, s = q[:, 0].copy(), q[:, 1].copy(), np.zeros(len(p), np.int64), n // 2
    while s:
        rx, ry = (x & s) > 0, (y & s) > 0
        d += s * s * ((3 * rx) ^ ry)
        g = ~ry
        f = g & rx
        x[f], y[f] = s - 1 - (x[f] & (s - 1)), s - 1 - (y[f] & (s - 1))
        x[g], y[g] = y[g].copy(), x[g].copy()
        x, y = x & (s - 1), y & (s - 1)
        s //= 2
    return d


class Muda:
    """los trazos de A se van a ser los trazos de B. nada aparece ni desaparece: cada pincelada cambia de sitio, de ancho y de color"""

    def __init__(self, A, B, nace, dura=.8, arco=.18, seed=3, k=6, pareja='curva', pos=None, pronto=0.0, bandada=.5):
        self.pronto = pronto                                                     # >1: salen disparadas y se posan despacio; 0: arrancan y frenan igual
        nA, nB = len(A['cnt']), len(B['cnt'])
        n = max(nA, nB)
        PA, PB = a_mano(A, k), a_mano(B, k)
        ma, mb = PA.mean(1), PB.mean(1)
        r = np.random.default_rng(seed)
        if isinstance(pareja, tuple):                                            # ya vienen ordenadas las dos: la primera con la primera…
            oa, ob = pareja
        elif pareja == 'x':
            oa, ob = np.argsort(ma[:, 0] + r.normal(0, 14, nA)), np.argsort(mb[:, 0] + r.normal(0, 14, nB))
        else:
            qa, qb = pos or (ma, mb)                                              # pos: en qué sitio se compara cada una, si no es el suyo
            oa, ob = np.argsort(_curva(qa), kind='stable'), np.argsort(_curva(qb), kind='stable')
        ia, ib = oa[(np.arange(n) * nA) // n], ob[(np.arange(n) * nB) // n]
        o = np.argsort(ib, kind='stable')                                       # se pintan en el orden de lo que van a ser
        ia, ib = ia[o], ib[o]
        self.ia, self.ib = ia, ib
        self.A, self.B = PA[ia], PB[ib]
        fl = ((self.A[:, -1] - self.A[:, 0]) * (self.B[:, -1] - self.B[:, 0])).sum(1) < 0
        self.A[fl] = self.A[fl][:, ::-1]                                         # por el lado que menos gire
        q = lambda R, c, i: R[c][i].astype(F32)
        self.w = q(A, 'w0', ia), q(B, 'w0', ib)
        self.c = q(A, 'c0', ia), q(B, 'c0', ib)
        self.s = q(A, 'seco', ia), q(B, 'seco', ib)
        self.sem = B['sem'][ib]
        m0, m1 = self.A.mean(1), self.B.mean(1)
        self.t = (nace(m0, m1, r.random(n)) if callable(nace) else np.full(n, float(nace))).astype(float)
        self.d = np.broadcast_to(np.asarray(dura(m0, m1, r.random(n)) if callable(dura) else dura, float), (n,))
        v = m1 - m0
        self.arco = np.stack([-v[:, 1], v[:, 0]], -1) * (arco * r.normal(.6, bandada, n))[:, None]
        self.fin = float((self.t + self.d).max())

    def en(self, t, vuelo=False, salidas=False):
        """vuelo: solo las que van por el aire; salidas: esas y las que ya han llegado"""
        u = np.clip((t - self.t) / self.d, 0, 1)
        q = np.nonzero((u > 0) & ((u < 1) | salidas))[0] if vuelo or salidas else slice(None)
        if (vuelo or salidas) and not len(q):
            return None
        u = u[q]
        u = (1 - (1 - u) ** self.pronto if self.pronto else u * u * (3 - 2 * u)).astype(F32)
        a = u[:, None, None]
        P = self.A[q] * (1 - a) + self.B[q] * a + (np.sin(np.pi * u)[:, None] * self.arco[q])[:, None].astype(F32)
        return MO.registro(P, self.w[0][q] * (1 - u) + self.w[1][q] * u, self.c[0][q] * (1 - u[:, None]) + self.c[1][q] * u[:, None], self.sem[q], self.s[0][q] * (1 - u) + self.s[1][q] * u)

    def esperan(self, t):
        """cuáles de A no han salido todavía, en el orden en que se pintaron"""
        return np.unique(self.ia[t <= self.t])

    def pasa(self, C, A, t):
        """pinta el cambio: cada pincelada de A sigue siendo de quien era hasta que sale"""
        i = self.esperan(t)
        if len(i):
            da(C, MO.toma(A, i))
        return da(C, self.en(t, salidas=True))

    def posada(self, n):
        """cuándo está en su sitio cada pincelada de B (n: cuántas son)"""
        f = np.full(n, 1e9)
        np.minimum.at(f, self.ib, self.t + self.d)
        return f


# ---------------------------------------------------------------- letras de pintura
def rotulo(nombre, cosas, fondo, col=KHATA, mano=((7.0, 46, None), (4.0, 34, 8.0)), punta=((2.5, 28, 8.0), (1.7, 20, 7.0), (1.2, 14, 6.5)), seed=4):
    """palabras escritas a pincel sobre un boceto. cosas: [(texto, estilo, cuerpo, x, y)]. → trazos (con su palabra en `masc`)"""
    f = f'{MO.CACHE}v_{nombre}.npz'
    if not os.path.exists(f):
        import letras as LE
        T = fondo.copy()
        H, W = T.shape[:2]
        cual = np.zeros((H, W), np.uint8)
        M = np.zeros((H, W), F32)
        for i, (s, est, cu, x, y) in enumerate(cosas, 1):
            fu, _, ej, esp, *_ = LE.ESTILOS[est]
            al, an, m = LE.linea(s, fu, cu, ej, esp, 4)
            X, Y = int(round(x - m)), int(round(y - 1.25 * cu))
            a = cv2.resize(al, (al.shape[1] // 4, al.shape[0] // 4), interpolation=cv2.INTER_AREA)
            y0, y1, x0, x1 = max(Y, 0), min(Y + a.shape[0], H), max(X, 0), min(X + a.shape[1], W)
            a = a[y0 - Y:y1 - Y, x0 - X:x1 - X]
            M[y0:y1, x0:x1] = np.maximum(M[y0:y1, x0:x1], a)
            cual[y0:y1, x0:x1] = np.where(a > .02, i, cual[y0:y1, x0:x1])
        T = mix(T, np.asarray(col, F32), M[..., None])
        solo = M > .45
        reg = np.where(solo, 3, 0).astype(np.uint8)
        b = np.repeat(np.repeat(fondo, SS, 0), SS, 1).astype(F32)
        R, C = FO.pinta(T, reg, None, seed=seed, mano=list(mano), base=b, solo=solo, foco=solo, punta=punta)
        c = MO.centro(R)
        R['masc'] = cual[np.clip(c[:, 1], 0, H - 1).astype(int), np.clip(c[:, 0], 0, W - 1).astype(int)].astype(np.int8)
        FO.guarda(nombre, R)
    return FO.trazos(nombre)


def brochazo(a, b, y, alto, seed=1, n=5, col=KHATA, seco=.42, cae=0.0, k=26, onda=.8):
    """un brochazo horizontal de varias cerdas, de a hasta b"""
    r = np.random.default_rng(seed)
    x = np.linspace(0, 1, k)[None]
    P = np.zeros((n, k, 2), F32)
    P[..., 0] = a + r.normal(0, 5, (n, 1)) + (b - a + r.normal(0, 14, (n, 1))) * x
    on = sum(np.sin(x * (2.2 + 3 * j) + r.uniform(0, 6.28, (n, 1))) / (1 + j) for j in range(3)) * onda
    P[..., 1] = y + (np.linspace(-.5, .5, n) * alto)[:, None] + on + cae * (x - .5)
    return MO.registro(P, r.uniform(.85, 1.35, n) * alto / n * 1.25, np.clip(np.asarray(col, F32) * r.uniform(.90, 1.03, (n, 1)), 0, 255), seco=np.clip(seco + r.normal(0, .08, n), .05, .9), seed=seed)


# ---------------------------------------------------------------- la orilla y el agua
_ORI = MO.registro


def orilla(C, a=0.0, b=1920.0, y=OR, t=0.0, col=(238, 240, 242), alto=5.0, k=1.0, seed=7, n=5):
    """la línea blanca. a, b: hasta dónde llega"""
    import lago as LA
    if b - a < 2 or k <= 0:
        return C
    R = LA.linea(a, b, y, seed=seed, n=n, col=col, alto=alto * k)
    R['P'][:, 1] += .6 * np.sin(R['P'][:, 0] / 210 + .7 * t)
    return da(C, R)


def tapa_borde(C, D, y0=OR - 24, y1=OR):
    """las pinceladas del agua asoman un poco por encima de la orilla: ahí se devuelve lo de arriba"""
    C[y0 * SS:y1 * SS] = D[y0 * SS:y1 * SS]
    return C


def reducido(C, y0=0, y1=OR):
    """una franja del lienzo, a tamaño de pantalla"""
    return cv2.resize(C[y0 * SS:y1 * SS], (C.shape[1] // SS, y1 - y0), interpolation=cv2.INTER_AREA)


@functools.lru_cache(maxsize=4)
def ruido(seed=5, sx=60, sy=6, W=1920, H=540):
    """manchas alargadas de 0 a 1: por dónde cambia antes el agua"""
    g = blur(np.random.default_rng(seed).standard_normal((H, W)).astype(F32), sx, sy)
    o = np.empty(g.size, F32)
    o[np.argsort(g.ravel())] = np.linspace(0, 1, g.size, dtype=F32)
    return o.reshape(H, W)


class Lamina:
    """un estado del lago: siempre las mismas pinceladas; cada una refleja lo que le toque. Las más anchas solo hacen falta la primera vez"""

    def __init__(self, nombre='agua_noche', A=None):
        """A: la imagen para la que se dieron estas pinceladas (donde hay detalle, las hay menudas)"""
        import lago as LA
        self.T = {}
        self.LA = LA
        A = LA.hundido('noche') if A is None else A
        R = LA.aguas(nombre, A)
        q = np.ones(len(R['cnt']), bool)
        self.ag = AG.Agua(R, A)
        n1 = np.nonzero(R['fase'] == 1)[0]
        q[n1[:max(0, len(n1) - 700)]] = False                                  # con las últimas basta para tapar
        self.fijas = np.nonzero(q)[0]
        self.m = self.ag.m
        self.az = self.ag.az

    def mac(self, luz):
        if luz not in self.T:
            self.T[luz] = self.LA.hundido(luz)
        return self.T[luz]

    def colores(self, t, T, viento=1.0, **k):
        return self.ag.color(T, t, viento, **k)

    def mezcla(self, u, X, Y):
        """u: 0..1 por pincelada"""
        u = np.asarray(u, F32)[:, None]
        return tuple(x * (1 - u) + y * u for x, y in zip(X, Y))

    def pinta(self, C, ab, prog=None, sel=None):
        s = self.fijas if sel is None else sel
        return self.ag.pinta(C, ab[0], ab[1], prog=prog, sel=s)

    def registro(self, ab, sel):
        """esas pinceladas, sueltas y en su sitio de la pantalla"""
        R = dict(self.ag.R)
        R['c0'], R['c1'] = ab
        R = MO.toma(R, sel)
        R['P'] = R['P'] + c_(0, OR)
        return R


def abajo(R):
    """todas las pinceladas, dadas de arriba abajo"""
    P = R['P'].copy()
    a, n = R['ini'], R['cnt']
    f = P[a, 1] > P[a + n - 1, 1]
    for i in np.nonzero(f)[0]:
        P[a[i]:a[i] + n[i]] = P[a[i]:a[i] + n[i]][::-1].copy()
    return dict(R, P=P)
