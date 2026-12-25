"""esc_mano.py — 70,67–76 s. Silencio azul. Un guante rompe la nieve desde fuera y cada pasada trae un trozo de cielo: Moro. Después encuentra la cuerda, cierra la mano y tira."""
import json

import cv2
import numpy as np

import andar as AN
import arreglo as AR
import camaras as CM
import capas as CA
import esc_cordada as EC
import finales as FN
import fondos as FO
import guion as GU
import mirada as MI
import motor as MO
import piel as PI
import raster as RA
import tomas as TO
from base import F32, blur, lum, mix, smooth
from capas import SS, U, c_, suave
from esc_cordada import H0, cable
from tomas import TOMAS

J0, J1 = 106 * GU.PASO, GU.SUELTA                                              # 70,67 y 76,0
DX = 110.0                                                                     # el hueco se pinta un poco más a la derecha: a la izquierda queda nieve para leer
#        las pasadas, cada una en su golpe: de cuándo a cuándo, qué guante
PASADAS = [(70.60, 71.02, 'L'), (71.95, 72.34, 'R'), (72.32, 72.68, 'L'), (73.30, 73.72, 'L'), (73.30, 73.72, 'R')]
TODOS = 73.36                                                                  # con el golpe de todos se viene abajo lo que quedaba
MURO = np.array((668.0, 706.0))                                                # por dónde se hunde la cuerda en la nieve


def en(m, p):
    """lo que vale un mapa (a 1/4) en unos puntos de la pantalla"""
    H, W = m.shape
    return m[np.clip((p[:, 1] / 4).astype(int), 0, H - 1), np.clip((p[:, 0] / 4).astype(int), 0, W - 1)]


def partes(m0):
    """de cada cara de la malla, si es de un guante: cuánto tiene de manguito, de correa y de raya entre dedo y dedo"""
    G, F = np.load(MO.CACHE + 'guante_moro.npz'), m0['F']
    V = RA.cuerpo(np.load(f'{TOMAS}{TO.nom("mor", TO.MOR[0])}.npz')['V'])        # aquí tiene las manos abiertas
    at = np.zeros((len(V), 3), F32)
    for n, l in (('guante', 'L'), ('guante.001', 'R')):
        s = EC.trozo(m0, n)
        at[s] = np.stack(AR.partes_guante(V[s], G['raja' + l]), -1)
    return at[F].mean(1)


def cuero(col, at, hondo):
    """los colores de un guante de expedición: cuero ocre, manguito de loneta oscura y una correa naranja. at: partes; hondo: -1 saliente, 1 surco"""
    l = lum(col)[:, None]
    tono = lambda a, b, c: np.where(l < 96, mix(c_(*a), c_(*b), np.clip(l / 96, 0, 1) ** .85), mix(c_(*b), c_(*c), np.clip((l - 96) / 130, 0, 1)))
    d = col - l                                                                # lo que cada pincelada se aparta de su gris
    x = tono((44, 26, 24), (150, 100, 58), (252, 226, 178))
    x = mix(x, tono((12, 13, 26), (52, 55, 76), (206, 214, 236)), at[:, :1])
    x = mix(x, tono((92, 32, 18), (206, 92, 36), (255, 206, 150)), at[:, 1:2])
    q = np.clip(np.maximum(at[:, 2:3] * 1.05, .62 * np.maximum(hondo, 0)[:, None]), 0, 1)
    return np.clip((x + .30 * d) * (1 - .66 * q) * (1 + .14 * np.maximum(-hondo, 0)[:, None]) + c_(12, 6, 10) * q, 0, 255).astype(F32)


class Mano:
    nombre = 'mano'

    def __init__(self):
        self.co = EC.Cordada()
        b = self.b = self.co.pide('bajo')
        q = MO.Quieta(b['R'], b['nace'], .20)
        C = np.repeat(np.repeat(FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32)
        MO.dibuja(C, q.R, 0, len(q.t), MO.diente(), SS, U)
        z = J0 - 1 / 30 - (H0 + 2.0)                                           # la claridad se queda como estaba en el último instante
        C *= 1 + b['m'] * F32(.13 * np.sin(2 * np.pi * z / 1.9) * np.exp(-z / 6.0) - .16 * suave(0, 3.0, z))
        self.D = C
        # Moro
        MOR = [t for t in TO.MOR if TO.hecha(TO.nom('mor', t))]                     # (en las pruebas, las que ya haya)
        ca = {TO.nom('mor', t): AN.lee(TOMAS + TO.nom('mor', t)) for t in MOR}
        for m, z in ca.values():
            z['col'], z['w'] = MI.cara(m, z)
        fi = [(t, RA.cuerpo(np.load(f'{TOMAS}{TO.nom("mor", t)}.npz')['V']).astype(F32)) for t in sorted(TO.MOR + TO.MORm) if TO.hecha(TO.nom('mor', t))]
        self.M = AN.Banda(ca, [(t, TO.nom('mor', t)) for t in MOR], fi)
        m0 = ca[TO.nom('mor', MOR[0])][0]
        no = json.loads(str(m0['noms']))
        MI.suyos(self.M, no)
        self.esG = np.array([n[0].startswith('guante') for n in no])
        self.esL = np.array([n[0] == 'guante' for n in no])
        self.iA, self.iC = ([n[0] for n in no].index(q) for q in ('anorak', 'cuello'))
        self.at = partes(m0)
        self.sL, self.sR = EC.trozo(m0, 'guante'), EC.trozo(m0, 'guante.001')
        self.sA = EC.trozo(m0, 'anorak')
        self.T, self.reg, _, _ = FN.hueco()
        M_ = np.float32([[1, 0, DX], [0, 1, 0]])
        self.T = cv2.warpAffine(self.T, M_, (1920, 1080), borderMode=cv2.BORDER_REPLICATE)
        n1, n2, n3 = FN.campo(8, 160, 52, 17)
        y, x = np.mgrid[0:1080, 0:1920].astype(F32)
        d = FN.abierto(x, y, n2 * .9 + .7 * n1 + .28 * n3)
        self.d = cv2.warpAffine(d, M_, (1920, 1080), borderMode=cv2.BORDER_REPLICATE)[2::4, 2::4]
        self.d = np.where(np.mgrid[0:270, 0:480][1] * 4 > 1840, np.minimum(self.d, .9), self.d).astype(F32)       # a la derecha no hay borde
        self.abre()
        self.cielo()
        self.terrones()
        # la lona de la carga, que vuelve desde los bordes
        L = FO.trazos('lona')
        c, r = MO.centro(L), np.random.default_rng(5)
        de = np.clip(np.hypot((c[:, 0] - 985) / 1010, (c[:, 1] - 640) / 660), 0, 1.25)
        self.L, self.hL = L, 74.68 + (1.25 - de) / 1.25 * 1.02 + np.array([0, 0, .05, .09, .12])[np.minimum(L['fase'], 4)] + .07 * r.random(len(c))
        o = np.argsort(self.hL, kind='stable')
        self.L, self.hL = MO.toma(L, o), self.hL[o]

    # ------------------------------------------------ la cámara y las manos
    @staticmethod
    def camara(t):
        o, m, f, hor, cx = CM.bajo70(t)
        return CA.camara(o, f, hor, cx, o + m)

    def guante(self, t, l):
        """los puntos de un guante, en pantalla"""
        return self.camara(t).pon(self.M.malla(t)[2][self.sL if l == 'L' else self.sR])[:, :2]

    # ------------------------------------------------ cuándo se abre cada sitio
    def abre(self):
        r = np.random.default_rng(3)
        n = blur(r.standard_normal((270, 480)).astype(F32), 7)
        n = n / n.std() + .5 * (lambda q: q / q.std())(blur(r.standard_normal((270, 480)).astype(F32), 2.4))
        h = np.full((270, 480), 1e9, F32)
        cabe = self.d < .985
        self.pistas = []
        for a, b, l in PASADAS:
            pista = []
            for t in np.arange(a, b + 1e-6, 1 / 90):
                s = self.guante(t, l)
                pista.append((t, *s.mean(0), *(s.max(0) - s.min(0))))
                m = np.ones((270, 480), np.uint8)
                cv2.fillConvexPoly(m, np.round(cv2.convexHull((s / 4).astype(F32))).astype(np.int32), 0)
                q = (cv2.distanceTransform(m, cv2.DIST_L2, 5) + 3.6 * n < 5 + 7 * suave(a, a + .12, t)) & cabe & (h > t)
                h[q] = t
            self.pistas.append(np.array(pista))
        ya = (h < 1e8).astype(np.uint8)
        f = cv2.distanceTransform(1 - ya, cv2.DIST_L2, 5)
        q = cabe & (h > 1e8)
        h[q] = TODOS + .06 + .44 * np.clip(f[q] / 95 + .10 * n[q], 0, 1)
        self.h = h

    def cielo(self):
        """primero, los brochazos que deja la propia mano; encima, el cielo del cuadro"""
        r = np.random.default_rng(14)
        Rs, Ns = [], []
        for p in self.pistas:
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, 1:3], axis=0).T))]
            n = int(24 + s[-1] / 7)
            g = np.gradient(p[:, 1:3], axis=0)
            v = g.sum(0) / (np.hypot(*g.sum(0)) + 1e-6)
            no = np.array((-v[1], v[0]))
            s0 = r.random(n) * s[-1] - 40
            la = r.uniform(110, 270, n)
            of = r.uniform(-1, 1, n) * .60 * p[:, 3:].mean()
            u = s0[:, None] + la[:, None] * np.linspace(0, 1, 5)[None]
            X = np.stack([np.interp(u, s, p[:, i]) for i in (1, 2)], -1) + v * np.where(u < 0, u, np.where(u > s[-1], u - s[-1], 0))[..., None] + no * of[:, None, None] + r.normal(0, 5, (n, 1, 2))
            m = X[:, 2]
            col = self.T[np.clip(m[:, 1].astype(int), 0, 1079), np.clip(m[:, 0].astype(int), 0, 1919)] + r.normal(0, 7, (n, 1)) + r.normal(0, 4, (n, 3))
            q = en(self.d, m) < .97
            R = MO.registro(X[q], r.uniform(24, 56, q.sum()), np.clip(col[q], 0, 255), r.integers(0, 2 ** 31, q.sum()).astype(np.uint32), .5)
            Rs.append(R)
            Ns.append(np.maximum(np.interp(s0[q] + .6 * la[q], s, p[:, 0]), en(self.h, m[q])) + .02)
        V = FO.trazos('hueco')
        V['P'] = V['P'] + F32((DX, 0))
        c = MO.centro(V)
        ini, cnt = V['ini'], V['cnt']
        h = np.median(np.stack([en(self.h, V['P'][ini]), en(self.h, c), en(self.h, V['P'][ini + cnt - 1])]), 0)
        d = en(self.d, c)
        fa = np.array([0, 0, .05, .08, .11])[np.minimum(V['fase'], 4)]
        q = (d < .985) & (h < 1e8) & (c[:, 0] < 1960)
        Rs.append(MO.toma(V, q))
        Ns.append(h[q] + .05 + fa[q] + .05 * r.random(q.sum()))
        self.Q = MO.Quieta(MO.junta(*Rs), np.concatenate(Ns), .10)
        # el borde de la nieve, cuando ya está todo abierto
        q = (d >= .985) & (d < 1.42) & (c[:, 0] < 1960)
        self.B = MO.toma(V, q)
        self.hB = TODOS + .16 + .40 * np.clip((d[q] - .985) / .42, 0, 1) + fa[q] + .12 * r.random(q.sum())

    # ------------------------------------------------ la nieve que salta
    def terrones(self):
        r = np.random.default_rng(41)
        L = []

        def mete(t0, X, v, s, vi):
            L.append((t0, X, v, s, vi, r.random(len(t0)), r.normal(0, 9, len(t0))))
        talla = lambda n, a, b: a + (b - a) * r.random(n) ** 5.5                       # muchos granos, pocos pedazos
        for k, p in enumerate(self.pistas):
            n = 520
            t0 = p[0, 0] + (p[-1, 0] - p[0, 0]) * r.random(n) ** 1.2 * .92
            X = np.stack([np.interp(t0, p[:, 0], p[:, i]) for i in (1, 2)], -1)
            v = np.stack([np.interp(t0, p[:, 0], np.gradient(p[:, i], p[:, 0])) for i in (1, 2)], -1)
            w = np.stack([np.interp(t0, p[:, 0], p[:, i]) for i in (3, 4)], -1)
            e = v / (np.hypot(*v.T)[:, None] + 1e-6)
            no = np.stack([-e[:, 1], e[:, 0]], -1)
            X = X + e * (.40 * w[:, :1] + r.normal(0, 26, (n, 1))) + no * (r.uniform(-.62, .62, n)[:, None] * w[:, 1:])
            v = np.clip(v, -2300, 2300) * r.uniform(.15, .95, n)[:, None] + r.normal(0, 190, (n, 2)) - (0, 170)
            mete(t0, X, v, talla(n, 2.2, 46), r.uniform(.28, .62, n))
        n, g = 620, self.guante(J0, 'L')                                       # el puñetazo: estalla en redondo
        a, c, w = r.random(n) * 2 * np.pi, g.mean(0), .42 * np.ptp(g, axis=0)
        e = np.stack([np.cos(a), np.sin(a)], -1)
        mete(np.full(n, J0 - .03) + .05 * r.random(n), c + e * w * r.uniform(.5, 1.05, n)[:, None], e * (160 + 1500 * r.random(n) ** 1.9)[:, None] - (0, 140), talla(n, 2.2, 54), r.uniform(.30, .80, n))
        i, j = np.nonzero((self.h > TODOS + .04) & (self.h < 1e8))             # lo que se desploma
        n = min(1100, len(i))
        k = r.choice(len(i), n, replace=False)
        X = np.stack([j[k] * 4.0 + 2, i[k] * 4.0 + 2], -1)
        mete(self.h[i[k], j[k]] + .02 * r.random(n), X, np.stack([r.normal(0, 130, n), r.uniform(-90, 260, n)], -1), talla(n, 2.4, 60), r.uniform(.32, .72, n))
        self.te = [np.concatenate(q) for q in zip(*L)]

    def vuela(self, C, t):
        """cada pedazo es un bulto: panza en sombra, cara al sol y un canto encendido. Los granos, un solo toque"""
        t0, X, v, s, vi, az, gi = self.te
        z = t - t0
        q = np.nonzero((z > 0) & (z < vi))[0]
        if not len(q):
            return
        z, v, s, u, az, gi = z[q, None], v[q], s[q], z[q] / vi[q], az[q], gi[q]
        fr = (1 - np.exp(-2.2 * z)) / 2.2                                      # el aire las frena
        p = X[q] + v * fr + F32((0, 1500)) * z * z * .5
        ve = v * np.exp(-2.2 * z) + F32((0, 1500)) * z
        s = s * (1 - u ** 2.4)
        # los granos se alargan con la carrera; los pedazos dan vueltas
        m = s < 9
        if m.any():
            e = ve[m] / (np.hypot(*ve[m].T)[:, None] + 1e-6)
            la = (.55 * s[m] + np.minimum(np.hypot(*ve[m].T) * .0065, 13))[:, None]
            CA.da(C, MO.registro(np.stack([p[m] - e * la, p[m], p[m] + e * la], 1), np.maximum(s[m], 1.5), mix(c_(96, 124, 196), c_(240, 243, 250), np.clip(az[m] * 1.5 - .1, 0, 1)[:, None]), (q[m] * 13 + 5).astype(np.uint32), .30))
        i = np.nonzero(~m)[0]
        if len(i):
            i = i[np.argsort(s[i])]
            g = az[i] * 6.28 + gi[i] * z[i, 0]
            S = s[i]
            for of, an, la, al, c0, c1 in (((.10, .16), 1.02, .46, 0.0, (52, 76, 146), (82, 108, 180)), ((-.02, -.05), .86, .40, .5, (120, 148, 212), (176, 196, 234)), ((.13, -.17), .46, .30, 1.1, (206, 218, 242), (252, 249, 242))):
                a = g + al
                e = np.stack([np.cos(a), np.sin(a)], -1) * (la * S * (.75 + .5 * ((az[i] * 7.3) % 1)))[:, None]
                no = np.stack([-e[:, 1], e[:, 0]], -1) * (((az[i] * 3.7) % 1)[:, None] - .5) * .9
                c = p[i] + F32(of) * S[:, None]
                CA.da(C, MO.registro(np.stack([c - e, c + no, c + e], 1), np.maximum(an * S, 1.5), mix(c_(*c0), c_(*c1), ((az[i] * 5.1) % 1)[:, None]), (q[i] * 17 + int(al * 10)).astype(np.uint32), .34))

    # ------------------------------------------------ el canto de la nieve mientras se abre
    def canto(self, C, t):
        """un borde roto, no una línea: terrones que se apoyan unos en otros, encendidos donde les da el sol, azules donde no, y de grosor siempre distinto"""
        m = (self.h < t).astype(np.uint8)
        k = suave(TODOS + .10, TODOS + .55, t)
        m = cv2.copyMakeBorder(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), 1, 1, 1, 1, cv2.BORDER_CONSTANT)
        if not m.any() or k >= 1:
            return
        az = lambda p, a, b, f=0.0: .5 + .5 * np.sin(p[:, 0] * a + p[:, 1] * b + f + 1.7 * np.sin(p[:, 1] * a * .61 - p[:, 0] * b * .43))         # el azar de cada sitio, siempre el mismo
        for q in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            q = (q[:, 0].astype(float) - 1) * 4 + 2
            if len(q) < 24:
                continue
            q = np.stack([cv2.GaussianBlur(np.tile(q[:, i], 3).astype(F32)[None], (0, 0), 3.4)[0][len(q):2 * len(q)] for i in (0, 1)], -1)
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T))]
            f = lambda u: np.stack([np.interp(u % s[-1], s, np.r_[q[:, i], q[0, i]]) for i in (0, 1)], -1)
            n = max(12, int(s[-1] / 9))
            a = np.arange(n) * s[-1] / n
            p = f(a)
            g = f(a + 5) - f(a - 5)
            g = g / (np.hypot(*g.T)[:, None] + 1e-6)
            no = np.stack([-g[:, 1], g[:, 0]], -1)                             # hacia dónde queda la nieve
            no = np.where((en(self.h, p + no * 14) > en(self.h, p - no * 14))[:, None], no, -no)
            so = F32((1610 + DX, 30)) - p
            so /= np.hypot(*so.T)[:, None] + 1e-6
            l = smooth(-.15, .85, -(no * so).sum(1))                           # la pared que mira al sol
            gr = .25 + 1.25 * az(p, .011, .017) ** 2 + .35 * az(p, .061, -.047, 1.0)                                         # lo que asoma de grueso
            dentro = (p[:, 0] > 6) & (p[:, 0] < 1914) & (p[:, 1] > 6) & (p[:, 1] < 1074)
            if t > TODOS + .1:
                dentro &= en(self.d, p) < .95
            for c, (of, an, la, c0, c1, hay) in enumerate(((26, 27, 24, (44, 66, 136), (110, 140, 208), .0), (13, 19, 19, (74, 102, 176), (196, 210, 240), .12), (5, 12, 14, (112, 140, 206), (246, 244, 240), .34), (17, 7, 10, (128, 156, 218), (255, 251, 243), .62))):
                z, w = az(p, .137 + .02 * c, .191 - .03 * c, 2.0 * c), az(p, -.223, .117 + .03 * c, 1.0 + c)
                v = dentro & (z > hay) & (l + .35 * z > (.0, .10, .42, .72)[c])
                if not v.any():
                    continue
                th = (w[v] - .5) * 2.4
                e = (g[v] * np.cos(th)[:, None] + no[v] * np.sin(th)[:, None]) * (la * (.45 + .9 * z[v]))[:, None]
                x = p[v] + no[v] * (of * gr[v] * (.5 + 1.0 * w[v]))[:, None]
                cu = np.stack([-e[:, 1], e[:, 0]], -1) * (z[v] - .5)[:, None] * .6
                CA.da(C, MO.registro(np.stack([x - e, x + cu, x + e], 1), an * (.35 + .75 * w[v]) * (.55 + .5 * gr[v]) * (1 - k), np.clip(mix(c_(*c0), c_(*c1), l[v, None]) * (.90 + .16 * z[v, None]), 0, 255), (np.nonzero(v)[0] * 31 + c).astype(np.uint32), .36))

    # ------------------------------------------------ la cuerda
    def puno(self, t):
        """el centro del puño izquierdo, en pantalla"""
        V = self.guante(t, 'L')
        return V[: len(V)].mean(0)

    def soga(self, t, cam, V):
        if not hasattr(self, 'aro'):                                           # por dónde le rodea el pecho: puntos de su propia ropa
            c0, V0 = self.camara(74.42), self.M.malla(74.42)[2][self.sA]
            s = c0.pon(V0)
            x = np.linspace(838, 1342, 25)
            q = []
            for a, b in np.stack([x, 648 + 20 * (1 - ((x - 1080) / 274) ** 2)], -1):
                j = np.nonzero(np.hypot(s[:, 0] - a, s[:, 1] - b) < 9)[0]
                if len(j):
                    q.append(j[np.argmin(s[j, 2])])
            self.aro = self.sA.start + np.array(q)
            self.p0 = self.puno(75.2)
        R = cam.pon(V[self.aro])[:, :2]
        R = np.stack([np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(R)), blur(np.pad(R[:, i], 6, mode='reflect', reflect_type='odd')[None].astype(F32), 1.6)[0][6:-6]) for i in (0, 1)], -1)
        a = R[int(.60 * len(R))]
        k = suave(75.08, 75.26, t)
        b = self.p0 * (1 - k) + self.puno(t) * k
        u = np.linspace(0, 1, 16)[:, None]
        A = a + (b - a) * u + F32((0, 1)) * (26 * np.sin(np.pi * u))
        fl = 74 * (1 - suave(75.33, 75.60, t))
        z = max(t - 75.58, 0)
        B = b + (MURO - b) * u + F32((0, 1)) * ((fl + 11 * np.sin(2 * np.pi * 10.5 * z) * np.exp(-z / .15)) * np.sin(np.pi * u ** .9))
        return A, B, R

    @staticmethod
    def atado(C, R, A, k, encima=False):
        """con qué va atado: la gaza que le rodea el pecho por debajo de los brazos (R), y el nudo"""
        cl, os_ = (232, 220, 192), (112, 104, 116)
        if not encima:
            m = int(np.argmin(np.abs(R[:, 0] - A[0, 0])))
            for P, s in ((R[m::-1], 32), (R[m:], 31)):                          # a un lado y a otro, pegada a la ropa
                P = P[:max(2, int(len(P) * k))]
                cable(C, P + (2, 9), 21, (96, 42, 26), (70, 30, 24), seed=s + 4)
                cable(C, P, 20, cl, os_, seed=s)
                if k >= 1:                                                      # la manga, que la tapa donde se mete bajo el brazo
                    d = P[-1] - P[-4]
                    d /= np.hypot(*d) + 1e-6
                    no, r = np.array((-d[1], d[0])), np.random.default_rng(s)
                    n = 34
                    o = np.sort(r.uniform(-13, 24, n))
                    q = np.linspace(-1, 1, 5)[None, :, None]
                    ce = P[-1] + d * o[:, None] + no * r.normal(0, 9, (n, 1))
                    X = ce[:, None] + no * q * r.uniform(17, 32, (n, 1, 1)) + d * (q * q - .4) * 7 * r.uniform(.4, 1.3, (n, 1, 1))
                    co = mix(c_(92, 38, 26), c_(196, 98, 52), np.clip((o + 9) / 20, 0, 1)[:, None] * r.uniform(.72, 1.0, (n, 1)))
                    CA.da(C, MO.registro(X, r.uniform(4.5, 9.5, n), co + r.normal(0, 7, (n, 3)), r.integers(0, 2 ** 30, n).astype(np.uint32), .34))
            return
        a, b = A[0], A[3]
        u = np.linspace(0, 1, 9)[:, None]
        e = (b - a) / (np.hypot(*(b - a)) + 1e-6)
        n = np.array((-e[1], e[0]))
        z = np.linspace(-1, 1, 7)[:, None]
        for i, (of, gi) in enumerate(((2, .42), (17, .42), (31, .50))):               # tres vueltas apretadas sobre el propio cabo
            P = a + e * of + (n + e * gi) * z * 19 * k + e * 5 * (1 - z * z)
            cable(C, P + (3, 6), 17.5, (84, 44, 40), (60, 30, 32), seed=41 + i)
            cable(C, P, 17, cl, os_, seed=51 + i)
        P = a + e * 34 + F32((22, 66)) * u * k + F32((10, 0)) * np.sin(np.pi * u)       # y el cabo que sobra
        cable(C, P + (4, 5), 16, (96, 42, 26), (70, 30, 24), seed=61)
        cable(C, P, 15.5, cl, os_, seed=62)

    @staticmethod
    def labio(C):
        """la nieve que se cierra alrededor de la cuerda, donde se hunde"""
        r = np.random.default_rng(77)
        n = 46
        o = r.random(n)
        ce = MURO + np.stack([-16 + 26 * r.normal(0, .5, n), -30 + 62 * o], -1)
        an = np.radians(74 + r.normal(0, 24, n))
        e = np.stack([np.cos(an), np.sin(an)], -1) * r.uniform(9, 22, n)[:, None]
        l = np.clip(1.15 - .95 * o + r.normal(0, .16, n), 0, 1)[:, None]
        no = np.stack([-e[:, 1], e[:, 0]], -1) * r.uniform(-.25, .25, n)[:, None]
        CA.da(C, MO.registro(np.stack([ce - e, ce + no, ce + e], 1), r.uniform(6, 13, n), mix(c_(92, 120, 190), c_(238, 242, 250), l), r.integers(0, 2 ** 30, n).astype(np.uint32), .36))

    # ------------------------------------------------ el cuadro
    def moro(self, C, t, cam, pz=None, solo=None):
        A = self.M
        reg, V, Z = A.en(t, cam, pz)
        c = MO.centro(reg)
        g = self.esG[reg['pieza']]
        if g.any():
            m, T = A.debajo
            f = PI.pliegues(Z, m & self.esG[A.I[T]], 11.0, .011)
            f = f[np.clip((c[:, 1] / 2).astype(int), 0, 539), np.clip((c[:, 0] / 2).astype(int), 0, 959)]
            reg['c0'][g] = cuero(reg['c0'][g], self.at[reg['tri'][g]], f[g])
        # y en la pluma naranja, ni un blanco: la luz que la roza sigue siendo naranja
        l = lum(reg['c0'])
        k = np.where(reg['pieza'] == self.iA, smooth(120, 176, l), np.where(reg['pieza'] == self.iC, smooth(96, 140, l), 0))[:, None]
        reg['c0'] = np.clip(mix(reg['c0'], c_(232, 138, 80) * (.86 + .24 * CA.suerte(reg)[:, None]), k * .9), 0, 255).astype(F32)
        reg['c1'] = reg['c0']
        h = np.where(self.esG[reg['pieza']], en(self.h, c) - .10, en(self.h, c) + .03 + .05 * CA.suerte(reg))
        q = h < t
        if q.any():
            m, T = A.debajo
            A.debajo = m & (cv2.resize((self.h < t).astype(F32), (960, 540), interpolation=cv2.INTER_LINEAR) > .5), T
            reg = MO.toma(reg, q)
            A.mancha(C, reg, .62)
            p = np.clip((t - h[q]) / .10, 0, 1)
            CA.da(C, reg, None if (p >= 1).all() else (1 - (1 - p) ** 1.7).astype(F32))
        return V

    def lienzo(self, t):
        cam = self.camara(t)
        self.Q.fija(self.D, t)
        C = self.D.copy()
        self.Q.vivos(C, t)
        V = self.moro(C, t, cam)
        q = self.hB < t
        if q.any():
            p = np.clip((t - self.hB[q]) / .10, 0, 1)
            CA.da(C, MO.toma(self.B, q), None if (p >= 1).all() else (1 - (1 - p) ** 1.7).astype(F32))
        self.canto(C, t)
        A, B, R = self.soga(t, cam, V)
        v = suave(TODOS + .18, TODOS + .62, t)
        Q = np.vstack([A, B[1:]])
        tela = t > 74.68
        # primero la cuerda entera; el guante la tapa donde la agarra
        if v > .02:
            self.atado(C, R, A, min(v * 3, 1))
            cable(C, Q[:max(2, int(len(Q) * v))], 23, (232, 220, 192), (112, 104, 116), seed=8, t=t)
            self.atado(C, R, A, min(v * 3, 1), True)
            if v > .97:
                self.labio(C)
        if tela:
            n = int(np.searchsorted(self.hL, t, 'right'))
            p = np.clip((t - self.hL[:n]) / .11, 0, 1)
            MO.dibuja(C, self.L, 0, n, MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
            import esc_amarres as AM
            kr = suave(75.46, 75.97, t)                                        # en la lona, la cuerda resulta ser la que ataba la carga
            x0 = MURO[0] + (AM.NU[0] - MURO[0]) * suave(75.42, 75.70, t)
            W_ = B[B[:, 0] >= x0 - 1]
            if kr > .02:
                AM.amarre(C, t, B[0], crece=kr)
            if kr < .3 and len(W_) > 1:
                cable(C, W_, 23 + 4 * suave(75.4, 75.95, t), (232, 220, 192), (112, 104, 116), seed=8, t=t)
        if t > 72.7:
            self.moro(C, t, cam, self.esL if tela else self.esG)
        self.vuela(C, t)
        self.co.copos(C, self.b, t)
        return C

    @staticmethod
    def fuerza(t):
        k = suave(TODOS, TODOS + .5, t)
        q = suave(74.9, 75.9, t)
        return dict(tiza=tuple(np.array((.62, .50, .40)) * (.55 + .33 * k - .06 * q)), hueco=.52 + .16 * k - .04 * q)
