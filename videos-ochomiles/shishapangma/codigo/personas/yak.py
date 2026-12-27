"""yak.py — el yak de los drokpa: cruz alta, grupa caída, cabeza baja y un faldón de pelo que casi barre el suelo. Pace, bebe y anda.

    python3 yak.py mira pace|bebe|anda [acimut] [distancia] [t]     una prueba a la luz de la escena

El cuerpo es una sola malla con sus huesos; el faldón, la barba y la cola son cortinas que cuelgan de ella y se mecen, y encima va el pelo, que nace de
la piel, cae y se junta en guedejas. Las cortinas no se ven, pero a ellas se pegan las pinceladas del pelo largo (ver ../piel.py). Medidas de una
hembra adulta: 1,27 m a la cruz.
"""
import json
import os
import sys
import time

from scipy.spatial import cKDTree

from cuerpo import rot
from ropa import *

CA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')) + '/'
ss = K.ss
HUESOS = ['tronco', 'cue1', 'cue2', 'cue3', 'cabeza'] + [f'{a}{l}{k}' for a in ('d', 't') for l in 'LR' for k in (1, 2, 3)]
IB = {h: i for i, h in enumerate(HUESOS)}
CUE = np.array([(0, .985, .60), (0, .975, .78), (0, .955, .94), (0, .945, 1.07)])        # las bisagras del cuello, de la cruz a la nuca
CAD = {'d': np.array([(.158, .70, .49), (.155, .42, .53), (.148, .13, .53)]), 't': np.array([(.158, .66, -.50), (.155, .40, -.655), (.148, .13, -.60)])}
rx = lambda g: rot(X, g)


def _elipsoide(c, r, g=0.0, n=20):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 2 * n + 1)[:-1], np.linspace(0, np.pi, n + 1))
    P = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1).reshape(-1, 3) * np.asarray(r)
    m = 2 * n
    F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n) for j in range(m)]
    return P @ rx(g).T + np.asarray(c, float), F


def _curva(P, r, n=24, lados=16):
    """tubo por puntos de paso, redondeado"""
    P, r = np.asarray(P, float), np.asarray(r, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    from scipy.interpolate import PchipInterpolator as Pc
    q = np.linspace(0, s[-1], n)
    return K.tubo(np.stack([Pc(s, P[:, i])(q) for i in range(3)], 1), Pc(s, r)(q), lados)


def _cuerpo():
    p = [_elipsoide((0, .85, .38), (.262, .33, .40)), _elipsoide((0, .80, -.04), (.315, .315, .50)), _elipsoide((0, .88, -.50), (.240, .30, .30)), _elipsoide((0, .92, -.68), (.165, .20, .16)),
         _curva([(0, .98, .72), (0, 1.075, .46), (0, 1.045, .20), (0, 1.005, -.12), (0, .985, -.45), (0, .945, -.74)], (.13, .190, .180, .160, .165, .120), 40, 24), _elipsoide((0, .70, .60), (.13, .19, .15))]
    for s in (1, -1):
        p += [_elipsoide((s * .165, .83, .45), (.105, .27, .17)), _elipsoide((s * .155, .79, -.54), (.110, .27, .19))]
        p.append(_curva([(s * .165, .80, .47), (s * .160, .60, .50), (s * .155, .42, .53), (s * .150, .30, .525), (s * .148, .13, .53), (s * .148, .035, .555)], (.100, .085, .057, .040, .044, .047)))
        p.append(_curva([(s * .150, .80, -.56), (s * .165, .60, -.50), (s * .160, .47, -.60), (s * .155, .40, -.655), (s * .150, .27, -.625), (s * .148, .13, -.60), (s * .148, .035, -.572)], (.125, .100, .062, .053, .038, .044, .047)))
        p.append(_elipsoide((s * .066, .915, 1.205), (.036, .036, .045), 30))                       # el arco de la ceja
        p.append(_elipsoide((s * .040, .700, 1.462), (.042, .044, .036)))                           # los ollares
    p.append(_curva([(0, .97, .50), (0, .965, .72), (0, .945, .92), (0, .945, 1.08)], (.250, .225, .165, .118)))
    p.append(_elipsoide((0, .945, 1.115), (.112, .112, .120)))
    p.append(_curva([(0, .935, 1.12), (0, .845, 1.265), (0, .735, 1.405), (0, .700, 1.450)], (.110, .092, .078, .074)))
    p.append(_curva([(0, .850, 1.10), (0, .745, 1.25), (0, .665, 1.385)], (.072, .056, .046)))
    p.append(_elipsoide((0, .672, 1.436), (.078, .052, .050)))
    return p


def _pesos(P):
    x, y, z = P.T
    n = len(P)
    W = np.zeros((n, len(HUESOS)))
    alto = ss(.58, .80, y)
    c = [ss(.50, .74, z) * alto, ss(.68, .90, z), ss(.84, 1.02, z), ss(1.02, 1.13, z)]
    c = [np.maximum.reduce(c[k:]) for k in range(4)]
    W[:, 0] = 1 - c[0]
    for k in range(3):
        W[:, 1 + k] = c[k] - c[k + 1]
    W[:, 4] = c[3]
    for a, ys, zs in (('d', (0, .13, .30, .42, .60, .80), (.55, .53, .525, .53, .50, .47)), ('t', (0, .13, .27, .40, .47, .60, .80), (-.575, -.60, -.625, -.655, -.60, -.50, -.56))):
        rod = CAD[a][1][1]
        for l, sg in (('L', 1), ('R', -1)):
            d = np.hypot(x - sg * .155, z - np.interp(y, ys, zs))
            ce = ss(.27, .13, d) * ss(-.02, .05, x * sg) * (z > .2 if a == 'd' else z < -.2) * (1 - c[0])
            u1, u2, u3 = ss(.80, .54, y) * ce, ss(rod + .055, rod - .045, y) * ce, ss(.155, .105, y) * ce
            W *= (1 - u1)[:, None]
            W[:, IB[f'{a}{l}1']], W[:, IB[f'{a}{l}2']], W[:, IB[f'{a}{l}3']] = u1 - u2, u2 - u3, u3
    return np.clip(W, 0, 1) / np.clip(W, 0, 1).sum(1, keepdims=True)


class Yak:
    """seed cambia el pelo; talla, el tamaño; pelaje, los colores: (pardo oscuro, puntas quemadas por el sol, careto o no)"""

    def __init__(self, seed=1, talla=1.0, pelo=(.040, .029, .024), punta=(.115, .066, .038), careta=0.0, cuerno=1.0):
        f = CA + 'yak_malla.npz'
        if not os.path.exists(f):
            vacia()
            o = nueva('yak', *K.une(_cuerpo()))
            K.remalla(o, .017, 10, .5)
            V, F = K.puntos(o).astype(float), [list(p.vertices) for p in o.data.polygons]
            np.savez(f, V=V, F=np.array(F))
        d = np.load(f)
        self.V, self.F = d['V'], d['F'].tolist()
        self.W = _pesos(self.V)
        self.N = normales(self.V, self.F)
        self.seed, self.talla, self.pelo, self.punta, self.careta, self.cu = seed, talla, pelo, punta, careta, cuerno
        self.x0 = np.zeros(3)

    # ------------------------------------------------------------ postura
    def posa(self, p):
        """p: x, z, rumbo, sube (m), cabecea (grados), cuello (grados hacia abajo), cabeza (grados hacia abajo), giro (grados del cuello), pies {dL, dR, tL, tR: (adelante, alto, puntera)}, brisa"""
        g = lambda k, v=0.0: p.get(k, v)
        R = {'tronco': rx(g('cabecea'))}
        ce = np.array((0, .85, 0))
        T = {'tronco': ce - R['tronco'] @ ce + (0, g('sube'), 0)}
        ant = 'tronco'
        for k, (h, fc, fg) in enumerate((('cue1', .36, .30), ('cue2', .34, .35), ('cue3', .30, .35), ('cabeza', 0, 0))):
            loc = rx(g('cuello') * fc) @ rot(Y, g('giro') * fg) if h != 'cabeza' else rx(g('cabeza')) @ rot(Y, g('mira_', 0.0))
            R[h] = R[ant] @ loc
            b = R[ant] @ CUE[k] + T[ant]
            if k and g('estira'):
                b = b + R[ant] @ (CUE[k] - CUE[k - 1]) * g('estira')
            T[h] = b - R[h] @ CUE[k]
            ant = h
        pies = g('pies', {})
        for a in 'dt':
            for l, sg in (('L', 1), ('R', -1)):
                H0, K0, A0 = (q * (sg, 1, 1) for q in CAD[a])
                ad, al, pu = pies.get(a + l, (0, 0, 0))
                H = R['tronco'] @ H0 + T['tronco']
                A = A0 + (0, al, ad)
                l1, l2 = np.linalg.norm(K0 - H0), np.linalg.norm(A0 - K0)
                v = A - H
                D = min(np.linalg.norm(v), (l1 + l2) * .9995)
                u = v / np.linalg.norm(v)
                ca = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)
                s = np.cross(X, u) * (-1 if a == 'd' else 1)                       # la rodilla, hacia delante; el corvejón, hacia atrás
                s = s / np.linalg.norm(s)
                q = H + u * l1 * ca + s * l1 * np.sqrt(max(0, 1 - ca * ca))
                an = lambda w: np.degrees(np.arctan2(-w[1], w[2]))                 # ángulo en el plano del costado
                h1, h2, h3 = (f'{a}{l}{k}' for k in (1, 2, 3))
                R[h1] = rx(an(q - H) - an(K0 - H0))
                T[h1] = H - R[h1] @ H0
                R[h2] = rx(an(A - q) - an(A0 - K0))
                T[h2] = q - R[h2] @ K0
                R[h3] = rx(pu)
                T[h3] = A - R[h3] @ A0
        self.Rg, self.Tg = np.stack([R[h] for h in HUESOS]), np.stack([T[h] for h in HUESOS])
        self.br = g('brisa')
        self.Rw, self.Tw = rot(Y, g('rumbo')) * self.talla, np.array((g('x'), g('y'), g('z')), float)
        return self

    def lleva_(self, V, W, mundo=True):
        R, T = np.tensordot(W, self.Rg, (1, 0)), W @ self.Tg
        P = np.einsum('nij,nj->ni', R, V) + T
        return P @ self.Rw.T + self.Tw if mundo else P

    def rigido(self, V, h, mundo=True):
        P = np.asarray(V, float) @ self.Rg[IB[h]].T + self.Tg[IB[h]]
        return P @ self.Rw.T + self.Tw if mundo else P

    # ------------------------------------------------------------ pelo
    def _zonas(self, V, N):
        """largo del pelo (m) y hacia dónde se peina, en reposo"""
        x, y, z = V.T
        ax = np.abs(x)
        cab = ss(1.00, 1.10, z)
        L = .060 + .055 * ss(.95, .72, y) + .05 * ss(.10, .40, z) * ss(.70, .95, y)                       # el lomo, corto; los hombros, más largo
        fal = np.exp(-((y - .66) / .13) ** 4) * (z < .92) * (1 - cab) * ss(.05, .16, np.maximum(ax, .7 * np.abs(z - .1) - .25))
        L = np.maximum(L, .40 * fal)                                                                # el faldón
        L = np.maximum(L, .34 * ss(.62, .50, y) * (y > .42) * ss(.85, .60, np.abs(z)) * (ax < .40))       # la panza
        L = np.maximum(L, .20 * ss(.60, .75, z) * ss(1.05, .95, z) * ss(.95, .78, y))                     # la barba del cuello
        pata = ss(.52, .42, y) * (np.abs(np.abs(z) - .57) < .22)
        L = np.where(pata > .5, .10 * ss(.22, .46, y) + .020, L)
        ca = .020 + .150 * np.exp(-((y - 1.030) / .060) ** 2 - ((z - 1.130) / .070) ** 2)                      # el flequillo
        L = L * (1 - cab) + ca * cab
        L = L * (1 - ss(.80, .72, y) * ss(1.30, 1.38, z) * .8)
        d = np.stack([.25 * np.sign(x) * ss(.02, .1, ax), -np.ones_like(x), -.55 * ss(.75, 1.05, y) * (1 - cab)], 1)
        fr = np.array((0, -.62, .78))                                                                # en la cara, hacia el morro
        d = d * (1 - cab[:, None]) + fr * cab[:, None]
        return L, d

    def crece(self, p, n, v0, L, d0, m=10, g=None, r=None, gravedad=.34, capa=None, rizo=.10):
        """pelo a pelo, del cuerpo al suelo: sale hacia fuera, se dobla y resbala por la piel de debajo. Todo en ejes de la bestia, ya posada"""
        N_ = len(p)
        ar, Pn = self.ar, self.Nq
        capa = np.full(N_, .008) if capa is None else capa
        d = d0 - n * (d0 * n).sum(1, keepdims=True)
        d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) + .45 * n
        pasos = [p]
        fa = np.sin(v0 * (23, 31, 29) + self.seed).sum(1)
        for k in range(m):
            s = (k + 1) / m
            d = d / np.linalg.norm(d, axis=1, keepdims=True)
            vi = np.array((0, 0, -1.0)) * self.br * s * (.6 + .4 * np.sin(v0[:, 2] * 7 + fa))[:, None] if self.br else 0
            d = d * (1 - gravedad) + gravedad * np.array((0, -1.0, 0)) + vi
            d = d + rizo * np.stack([np.sin(fa * 5 + k * .8), 0 * fa, np.cos(fa * 7 + k * .7)], 1)
            if r is not None:
                d = d + .06 * r.normal(size=(N_, 3))
            p = p + d / np.linalg.norm(d, axis=1, keepdims=True) * (L / m)[:, None]
            di, i = ar.query(p, workers=-1)
            h = ((p - self.Pq[i]) * Pn[i]).sum(1)
            p = p + Pn[i] * (np.clip(capa - h, 0, .05) * (di < .10))[:, None]
            suelo = np.minimum(p[:, 1] - .035, 0)
            p[:, 1] -= suelo
            pasos.append(p)
        return np.stack(pasos, 1)

    def _raices(self, n):
        r = np.random.default_rng(self.seed)
        V, F = self.V, self.F
        T = np.array([(f[0], f[k], f[k + 1]) for f in F for k in range(1, len(f) - 1)])
        L, d = self._zonas(V, self.N)
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) * (.6 + 1.6 * np.clip(L[T].mean(1) / .3, 0, 1)) * (V[T[:, 1], 1] > .085)
        t = T[r.choice(len(T), n, p=a / a.sum())]
        u = r.dirichlet((1, 1, 1), n)[..., None]
        f = lambda q: (q[t] * u).sum(1)
        return dict(v=f(self.V), n=f(self.N), W=(self.W[t] * u).sum(1), L=(L[t] * u[..., 0]).sum(1) * r.uniform(.72, 1.10, n), d=f(d), a=r.random(n))

    def _dir(self, d, W):
        """el peinado gira con el hueso, pero la gravedad no"""
        return np.einsum('nij,nj->ni', np.tensordot(W, self.Rg, (1, 0)), d)

    def cortinas(self):
        """mallas que cuelgan: el faldón alrededor del tronco, la barba del cuello y la cola. → {nombre: (V, F)} en ejes de la bestia posada"""
        out = {}
        # el faldón: una línea cerrada alrededor del tronco, a media altura
        a = np.linspace(0, 2 * np.pi, 141)[:-1]
        P0 = np.stack([.42 * np.sin(a), np.full(140, .665) + .05 * np.cos(a), .02 + .95 * np.cos(a)], 1)
        ar = cKDTree(self.V[(self.V[:, 1] > .58) & (self.V[:, 1] < .80) & (self.V[:, 2] < .72)])
        i = np.nonzero((self.V[:, 1] > .58) & (self.V[:, 1] < .80) & (self.V[:, 2] < .72))[0][ar.query(P0)[1]]
        out['faldon'] = self._cuelga(i, .37, 12, True, .030)
        q = np.nonzero((np.abs(self.V[:, 0]) < .012) & (self.V[:, 1] < .90) & (self.V[:, 2] > .58) & (self.V[:, 2] < 1.12) & (self.N[:, 1] < -.1))[0]
        q = q[np.argsort(self.V[q, 2])][::max(1, len(q) // 24)]
        out['papada'] = self._cuelga(q, .17, 7, False, .006)          # «barba» no: revela no exporta lo que se llama así
        return out

    def _cuelga(self, i, largo, m, cierra, aire):
        v, W = self.V[i], self.W[i]
        p, n = self.lleva_(v, W, False), self._dir(self.N[i], W)
        L, d = self._zonas(v, self.N[i])
        Q = self.crece(p + n * .004, n, v, np.full(len(i), largo), self._dir(d, W), m, capa=np.full(len(i), aire), rizo=.03)
        if cierra:                                                                 # entre las patas la cortina no se pliega sobre sí misma
            for _ in range(3):
                Q[:, 1:] = .5 * Q[:, 1:] + .25 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0))[:, 1:]
        a, b = Q.shape[:2]
        k = a if cierra else a - 1
        F = [[i_ * b + j, ((i_ + 1) % a) * b + j, ((i_ + 1) % a) * b + j + 1, i_ * b + j + 1] for i_ in range(k) for j in range(b - 1)]
        return Q.reshape(-1, 3), F

    def cola(self, vaiven=0.0):
        s = np.linspace(0, 1, 16)
        P = np.stack([.10 * vaiven * s ** 1.6, np.interp(s, (0, .12, .3, .5, 1), (.965, .945, .84, .66, .30)), np.interp(s, (0, .12, .3, .5, 1), (-.70, -.800, -.890, -.930, -.90))], 1)
        r = np.interp(s, (0, .15, .35, .7, .92, 1), (.024, .030, .058, .085, .060, .015))
        W = np.zeros((1, len(HUESOS)))
        W[0, 0] = 1
        P = self.lleva_(P, np.repeat(W, 16, 0), False)
        return P, r

    # ------------------------------------------------------------ todo junto
    def viste(self, n=90000, vaiven=0.0, borla=(.42, .035, .10), ronzal=True, fino=1.0):
        """crea los objetos de Blender: cuerpo, cortinas, cuernos, orejas, ojos, pezuñas, pelo"""
        m_ = lambda P: P @ self.Rw.T + self.Tw
        r = np.random.default_rng(self.seed + 5)
        self.Pq = self.lleva_(self.V, self.W, False)
        self.Nq = normales(self.Pq, self.F)
        self.ar = cKDTree(self.Pq)
        os_ = tuple(.75 * x for x in self.pelo)
        o = nueva('yak', bl(m_(self.Pq)), self.F)
        mo = ss(1.375, 1.43, self.V[:, 2])[:, None]                                         # el morro, claro
        ca = (self.careta * ss(.045, .02, np.abs(self.V[:, 0])) * ss(1.06, 1.16, self.V[:, 2]))[:, None]
        C = np.array(os_) * (1 - mo) + np.array((.20, .175, .165)) * mo
        K.colorea(o, C * (1 - ca) + np.array((.55, .50, .45)) * ca)
        K.pon(o, K.material('cuero', os_, .6, atributo='tono', brillo=.3, relieve=((180, .003),), tinte=.2), 2, 1)
        for k, (nom, (Q, F)) in enumerate(self.cortinas().items()):
            q = nueva(nom, bl(m_(Q)), F)
            K.pon(q, K.material(nom, tuple(.55 * x for x in self.pelo), .9, brillo=.05), 3 + k)
            q.visible_camera = q.visible_shadow = False
        P, ra = self.cola(vaiven)
        V, F = K.tubo(P, ra * .55, 14)
        K.pon(nueva('cola', bl(m_(V)), F), K.material('cola', tuple(.55 * x for x in self.pelo), .9, brillo=.05), 5)
        self._cabeza(borla, ronzal)
        self._pezunas()
        if n:
            self._pelo(int(n), r, P, ra, m_, fino)
        return self

    def _pelo(self, n, r, Pc, rc, m_, fino=1.0):
        z = self._raices(n)
        p, no = self.lleva_(z['v'], z['W'], False), self._dir(z['n'], z['W'])
        no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-9
        largo = z['L'] > .14
        Q, w, col = [], [], []
        for sel, m in ((~largo, 6), (largo, 14)):
            q = np.nonzero(sel)[0]
            c = self.crece(p[q], no[q], z['v'][q], z['L'][q], self._dir(z['d'][q], z['W'][q]), m, r=r, capa=.004 + .030 * z['a'][q] ** 1.4 * np.clip(z['L'][q] / .16, .15, 1.2), gravedad=.30, rizo=.10)
            # las guedejas: cada pelo se arrima a su guía hacia la punta
            g = r.choice(len(q), max(60, len(q) // 42), replace=False)
            gi = cKDTree(z['v'][q][g]).query(z['v'][q] + r.normal(size=(len(q), 3)) * .006)[1]
            s = np.linspace(0, 1, m + 1)[None, :, None]
            G = c[g][gi]
            c = c + (G + (c[:, :1] - G[:, :1]) * (1 - .62 * s) - c) * (.70 * s ** .7)
            Q.append(c); w.append(np.where(z['L'][q] > .14, .00105, .00070) * fino)
            t = np.clip(z['L'][q] / .4, 0, 1) * .34 + .15
            co = np.array(self.pelo) * (1 - t[:, None]) + np.array(self.punta) * t[:, None]
            v = z['v'][q]
            k = (self.careta * ss(.055, .025, np.abs(v[:, 0])) * ss(1.06, 1.13, v[:, 2]))[:, None]
            col.append((co * (1 - k) + np.array((.60, .55, .48)) * k) * r.uniform(.65, 1.35, (len(q), 1)))
        # la cola: una escoba
        q = np.r_[.9, 1.1, 1.1, np.linspace(1, .5, 13)]
        k = r.choice(16, n // 12, p=q / q.sum())
        a = r.random(len(k)) * 6.283
        rr = rc[k] * np.sqrt(r.random(len(k)))
        p0 = Pc[np.minimum(k, 9)] + np.stack([np.cos(a) * rr * .35, 0 * a, np.sin(a) * rr * .35], 1)
        s = np.linspace(0, 1, 13)[None, :, None]
        la = r.uniform(.24, .46, len(k))
        fin = np.stack([np.cos(a) * rr * 1.25, -la, np.sin(a) * rr * 1.1], 1) + (Pc[-1] - Pc[8]) * (.35, 0, .35)
        q = p0[:, None] + fin[:, None] * s + .012 * np.sin(s * 9 + a[:, None, None] * 3) * np.stack([np.cos(a * 2), 0 * a, np.sin(a * 3)], 1)[:, None]
        q[..., 1] = np.maximum(q[..., 1], .05)
        Q.append(q); w.append(np.full(len(k), .00110 * fino)); col.append((np.array(self.pelo) * .5 + np.array(self.punta) * .5) * r.uniform(.6, 1.35, (len(k), 1)))
        self.hebras = [m_(q) for q in Q]                                          # para saber luego hacia dónde va el pelo en cada sitio del cuadro
        cu = bpy.data.hair_curves.new('pelo')
        cu.add_curves([q.shape[1] for q in Q for _ in range(len(q))])
        cu.position_data.foreach_set('vector', np.concatenate([bl(q.reshape(-1, 3)) for q in self.hebras]).astype(np.float32).ravel())
        cu.attributes.new('radius', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate([(w_[:, None] * np.linspace(1, .45, q.shape[1])[None]).ravel() for q, w_ in zip(Q, w)]).astype(np.float32))
        cu.attributes.new('tono', 'FLOAT_COLOR', 'CURVE').data.foreach_set('color', np.concatenate([np.c_[c, np.ones(len(c))] for c in col]).astype(np.float32).ravel())
        o = bpy.data.objects.new('pelo', cu)
        bpy.context.scene.collection.objects.link(o)
        K.pon(o, K.material('pelo', self.pelo, .40, atributo='tono', brillo=.62), 2)

    def _cabeza(self, borla, ronzal):
        cuerno = K.material('cuerno', (.075, .062, .052), .42, brillo=.55, relieve=((60, .003), (260, .001)), tinte=.35)
        for s in (1, -1):
            C = np.array([(.070, 1.010, 1.105), (.150, 1.035, 1.095), (.245, 1.060, 1.110), (.325, 1.120, 1.150), (.345, 1.215, 1.170), (.315, 1.315, 1.130)]) * (s, 1, 1)
            C = C[0] + (C - C[0]) * self.cu
            V, F = _curva(C, (.043, .039, .033, .025, .016, .004), 40, 14)
            K.pon(nueva('cuerno', bl(self.rigido(V, 'cabeza')), F), cuerno, 4, 1)
            # la oreja: una hoja que cae
            u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 7))
            an = .038 * np.sin(np.pi * np.clip(u * .93 + .07, 0, 1)) ** .7
            P = np.stack([s * (.100 + .135 * u), .945 - .055 * u - .025 * u ** 2 + .020 * v ** 2, 1.075 - .035 * u + an * v], -1).reshape(-1, 3)
            F = [[i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j] for i in range(6) for j in range(8)]
            o = nueva('oreja', bl(self.rigido(P, 'cabeza')), F)
            o.modifiers.new('g', 'SOLIDIFY').thickness = .010
            K.pon(o, K.material('oreja', tuple(1.2 * x for x in self.pelo), .8, brillo=.15), 2, 1)
            V, F = _elipsoide((s * .0905, .905, 1.198), (.016, .020, .022), 30, 10)
            K.pon(nueva('ojo', bl(self.rigido(V, 'cabeza')), F), K.material('ojo', (.012, .009, .008), .08, brillo=.9), 4)
            V, F = _elipsoide((s * .036, .700, 1.489), (.013, .011, .010), 30, 8)
            K.pon(nueva('ollar', bl(self.rigido(V, 'cabeza')), F), K.material('ollar', (.015, .010, .010), .5), 4)
            if borla:                                                           # la borla de lana teñida en la oreja: así sabe cada cual cuáles son los suyos
                r = np.random.default_rng(int(9 + s))
                p, pt = [], self.rigido(np.array([(s * .222, .880, 1.040)]), 'cabeza', False)[0]
                for _ in range(16):
                    q = pt + r.normal(size=3) * .006
                    p.append(_curva([q, q + (r.normal() * .010, -.045, r.normal() * .010), q + (r.normal() * .020, -.100 - .03 * r.random(), r.normal() * .020)], (.0045, .0060, .0035), 6, 6))
                V, F = K.une(p)
                K.pon(nueva('borla', bl(V @ self.Rw.T + self.Tw), F), K.material('borla', borla, .9, brillo=.1, tinte=.3, pelusa=.4), 4)
        if ronzal:                                                            # el ronzal de pelo trenzado, por detrás de los cuernos y alrededor del morro
            m = K.material('ronzal', (.40, .32, .22), .9, brillo=.1, relieve=((240, .002),), tinte=.3)
            a = np.linspace(0, 2 * np.pi, 41)
            for ce, rx_, ry_, g in (((0, .800, 1.325), .082, .084, 41), ((0, .905, 1.115), .124, .135, -8)):
                P = np.stack([rx_ * np.cos(a), ry_ * np.sin(a), 0 * a], 1) @ rx(g).T + ce
                V, F = K.tubo(P, .0075, 8, False)
                K.pon(nueva('ronzal', bl(self.rigido(V, 'cabeza')), F), m, 4)
            for s in (1, -1):
                V, F = _curva([(s * .083, .800, 1.325), (s * .108, .860, 1.215), (s * .124, .905, 1.115)], (.0075,) * 3, 12, 8)
                K.pon(nueva('ronzal', bl(self.rigido(V, 'cabeza')), F), m, 4)
        self.argolla = self.rigido(np.array([(0, .728, 1.268)]), 'cabeza')[0]                  # de donde sale la cuerda

    def _pezunas(self):
        m = K.material('pezuna', (.035, .030, .028), .45, brillo=.4)
        for a, z in (('d', .568), ('t', -.553)):
            for l, sg in (('L', 1), ('R', -1)):
                p = []
                for k in (1, -1):
                    P, F = _elipsoide((0, 0, 0), (1, 1, 1), 0, 12)
                    P = np.sign(P) * np.abs(P) ** .72                                  # casi un cuño: plano por abajo, inclinado por delante
                    h = P[:, 1] * .5 + .5
                    p.append((np.stack([sg * .148 + k * .0215 + P[:, 0] * (.0225 - .004 * h), .068 * h, z + .008 + P[:, 2] * (.053 - .013 * h) - .016 * h], 1), F))
                V, F = K.une(p)
                K.pon(nueva('pezuna', bl(self.rigido(V, f'{a}{l}3')), F), m, 4)


# ---------------------------------------------------------------- lo que hace
def paso(t, T=2.1, zancada=.80, apoyo=.64):
    """las cuatro patas en el instante t de un andar tranquilo: atrás izquierda, delante izquierda, atrás derecha, delante derecha. → pies, sube, cabeceo, avance"""
    pies = {}
    for k, f0 in (('tL', 0), ('dL', .25), ('tR', .5), ('dR', .75)):
        f = (t / T - f0) % 1.0
        am = zancada * apoyo
        if f < apoyo:
            pies[k] = (am * (.5 - f / apoyo), 0, 0)
        else:
            u = (f - apoyo) / (1 - apoyo)
            e = u * u * (3 - 2 * u)
            pies[k] = (am * (e - .5), .11 * np.sin(np.pi * u) ** 1.2, 38 * np.sin(np.pi * min(1, u * 1.5)) * (u < .67))
    w = 2 * np.pi * t / T
    return pies, -.012 + .009 * np.cos(2 * w + .6), .9 * np.sin(2 * w), zancada * t / T


def pace(t, fase=0.0):
    """la boca en la hierba: arranca un bocado, y otro"""
    a = np.sin(2 * np.pi * (t / 1.4 + fase))
    return dict(cuello=58 + 1.5 * a, cabeza=-14 + 5 * a, estira=.12, giro=9 * np.sin(2 * np.pi * (t / 5.6 + fase)), pies=dict(dL=(.13, 0, 0), dR=(-.10, 0, 0), tL=(-.08, 0, 0), tR=(.09, 0, 0)), sube=-.042, cabecea=5.0)


def bebe(t, fase=0.0, baja=1.0):
    """el morro en el agua. baja: 0 = de pie mirando, 1 = bebiendo; los sorbos mueven la quijada"""
    u = baja * baja * (3 - 2 * baja)
    a = np.sin(2 * np.pi * (t / .7 + fase)) * u
    return dict(cuello=6 + 53 * u + .8 * a, cabeza=2 - 20 * u + 1.2 * a, giro=(1 - u) * 6 * np.sin(2 * np.pi * (t / 7 + fase)), estira=.17 * u, cabecea=.5 + 5.5 * u, sube=-.045 * u,
                pies=dict(dL=(.15 * u, 0, 0), dR=(-.02 - .04 * u, 0, 0), tL=(-.09, 0, 0), tR=(.08, 0, 0)))


def anda(t, fase=0.0, **k):
    pies, su, ca, av = paso(t + fase * 2.1, **k)
    return dict(pies=pies, sube=su, cabecea=ca, cuello=17 + 4.5 * np.sin(4 * np.pi * (t / 2.1 + fase) + 1.2), cabeza=2 + 3 * np.sin(4 * np.pi * (t / 2.1 + fase) + .5), giro=2.5 * np.sin(2 * np.pi * (t / 2.1 + fase)), z=av)


SOL = dict(d=(-.55, -.42, -.52), fuerza=4.6, color=(1.0, .88, .72))

if __name__ == '__main__':
    import cv2
    import revela
    que, cual = sys.argv[1], sys.argv[2]
    az, D, t = (float(sys.argv[k]) if len(sys.argv) > k else v for k, v in ((3, 90), (4, 6.0), (5, 0.0)))
    t0 = time.time()
    y = Yak()
    y.posa(dict(pace=pace, anda=anda, bebe=bebe, alza=lambda t: bebe(t, 0, .35), quieto=lambda t: dict(cuello=8, cabeza=0))[cual](t))
    vacia()
    y.viste(n=float(os.environ.get('PELO', 90000)))
    print('vestido', round(time.time() - t0, 1), flush=True)
    a = np.radians(az)
    ce = np.array((0, .70, .22))
    camara(tuple(ce + np.array((np.sin(a) * D, .25, np.cos(a) * D))), tuple(ce), 62, 1200, 760)
    sol(np.array(SOL['d'], float), SOL['fuerza'], SOL['color'], .6)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.34, .50, .88, 1), .75
    f = f'{CA}yak_{cual}_{int(az)}.exr'
    pases(f, 10)
    C, I, Z_ = revela.lee(f)
    al = np.clip(C[..., 3:4], 0, 1)
    cv2.imwrite(sys.argv[6] if len(sys.argv) > 6 else f'{CA}../salida/yak_{cual}_{int(az)}.jpg', np.clip(revela.tono(np.where(al > .02, C[..., :3] / np.maximum(al, .02), 0), 1.15) * al + np.array((120, 138, 170)) * (1 - al), 0, 255)[..., ::-1].astype(np.uint8))
    print('hecho', round(time.time() - t0, 1), flush=True)
