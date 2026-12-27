"""esc_luces.py — 55,3–71,4 s. La noche sube desde la orilla. Los que estaban son ahora cuatro luces, de dos en dos, en la vertiente norte. Dos trazos
blancos, lentos. Arriba no queda nada; abajo el agua sigue teniendo las cuatro, y cada una con su nombre.

La noche, las luces y por dónde suben son del cuadro, no de la crónica: van a la par porque aquí no se cuenta quién iba delante.
"""
import os

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import agua as AG
import capas as CA
import elenco as EL
import esc_alud as AL
import esc_dos as ED
import fondos as FO
import guion as GU
import montes as MT
import motor as MO
from base import F32, mix
from capas import OR, SS, c_, da, suave

T0, LUCES = 55.3, 56.55
#     por dónde sube cada pareja: a la par, a la misma altura
VIA = np.array([(1000, 530), (1046, 486), (1106, 428), (1150, 366), (1140, 300), (1106, 248), (1078, 212)], float)
APARTE = ((-46, 0), (76, 6))
#     lo que ha subido cada cordada después de cada nota (una nota para una, la siguiente para la otra)
PASOS = [[.08, .23, .38, .52, .66, .78, .89, .93], [.08, .23, .38, .52, .66, .78, .91]]
FILA = [(220, 748), (599, 748), (1082, 748), (1601, 748)]                        # y dónde se quedan al final, en el agua
CALIDO = c_(255, 214, 150)


def _via():
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(VIA, axis=0).T))])
    d /= d[-1]
    return PchipInterpolator(d, VIA[:, 0]), PchipInterpolator(d, VIA[:, 1])


FX, FY = _via()


def sube(j, t):
    """por dónde va la pareja j (0 o 1) en el instante t"""
    q = PASOS[j]
    s = q[0]
    for k, a in enumerate(GU.SUBEN[j::2][:len(q) - 1]):
        s += (q[k + 1] - q[k]) * float(suave(a, a + max(.40, 1.15 - .13 * k), t))
    return s


def lugares(t):
    """las cuatro luces, arriba: [(x, y)] en el orden de los nombres"""
    o = []
    for j in (0, 1):
        s = sube(j, min(t, GU.CORTE + .3))
        for d in (.066, -.066):
            u = np.clip(s + d, 0, 1)
            o.append((float(FX(u)) + APARTE[j][0], float(FY(u)) + APARTE[j][1] - 5))
    return o


# ---------------------------------------------------------------- los lienzos
def reflejo_norte():
    return FO.devuelve(CA.reducido(FO.cuadro('norte').astype(F32), 0, 540) * c_(.76, .79, .87), fondo=(10, 24, 70), hondo=.22, tinte=(.82, .88, .98))


def fondo_dos():
    """la cara sur vuelta a pintar sobre el blanco"""
    f = MO.CACHE + 'base_dos.npy'
    if not os.path.exists(f):
        R, c, d = AL.capas_cara()
        C = AL.fondo_anos()
        import esc_dos
        q = MO.Quieta(R, esc_dos.horas(R, c, d), .12)
        MO.seca([q], C, 99.0)
        AL.Alud.sombra(C, [float(np.median(EL.Figura(q, ED.ESC).en(T0, x)['P'][:, 0])) for q, x in zip(ED.CUAL, ED.XS)], T0)
        MO.guarda_base('dos', C)
    return MO.lee_base('dos')


def trazos_blancos():
    """los dos: cada uno pasa una sola vez y baja por donde bajaría de verdad, siguiendo la pendiente del relieve. Brocha ancha y casi sin pintura: al final
    ya no cubre → por trazo, el registro y a qué parte del recorrido pertenece cada pincelada"""
    import cv2
    q = MT.sitio('norte')
    cr = q['cresta']
    u = np.where(np.sin(q['ru']) < 0, q['ru'] + np.pi, q['ru'])
    cae = np.isfinite(u) & (np.arange(540)[:, None] > cr[None] + 1)
    X, Y = np.where(cae, np.cos(u), 0).astype(F32), np.where(cae, np.sin(u), 0).astype(F32)
    X, Y = cv2.GaussianBlur(X, (0, 0), 13), cv2.GaussianBlur(Y, (0, 0), 13)
    o = []
    for j, (x0, x1) in enumerate(((996, 1092), (1132, 1216))):
        r = np.random.default_rng(2023 + j)
        n, m, paso = 250, 128, 4.0
        l = np.sort(np.clip(r.normal(0, .52, n), -1.25, 1.25))                      # apretadas en medio, sueltas en las orillas
        x = (x0 + x1) / 2 + l * (x1 - x0) / 2
        p = np.stack([x, cr[np.clip(x, 0, 1919).astype(int)] + 13 + 16 * np.abs(l) + r.uniform(-9, 13, n)], 1)
        v = np.tile(np.array([-.25, .97]), (n, 1))
        T = [p.copy()]
        for _ in range(m):
            i = np.clip(p[:, 1], 0, 539).astype(int), np.clip(p[:, 0], 0, 1919).astype(int)
            g = np.stack([X[i], Y[i] + .22], 1)
            g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-6
            me = v.mean(0)
            v = .80 * v + .13 * g + .07 * me                                      # va con las de al lado: es una masa, no hilos
            v[:, 0] += .0125 * l * min(1, _ / 60)                                 # y abajo, donde afloja la pendiente, se abre
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            p = p + v * paso
            T.append(p.copy())
        T = np.stack(T, 1)                                                        # (n, m+1, 2)
        lar = np.clip(r.normal(.90, .12, n) - .22 * np.abs(l) ** 1.5, .35, 1.0)
        ban = np.interp(l, np.linspace(-1.25, 1.25, 16), r.uniform(0, 1, 16))           # mechones: unos con más pintura que otros
        P, w, co, se, tr = [], [], [], [], []
        K, k = 3, 16
        for h in range(K):
            a, b = h / K, (h + 1.03) / K
            e = np.clip(a + (b - a) * np.linspace(0, 1, k)[None] , 0, 1) * lar[:, None] * m
            i = np.clip(e.astype(int), 0, m - 1)
            f_ = (e - i)[..., None]
            q_ = np.take_along_axis(T, i[..., None], 1) * (1 - f_) + np.take_along_axis(T, i[..., None] + 1, 1) * f_
            P.append(q_)
            w.append(r.uniform(1.1, 2.9, n) * (1 + .35 * a))
            co.append((c_(138, 158, 214) * (1 - ban[:, None]) + c_(218, 227, 248) * ban[:, None]) * r.uniform(.80, 1.08, (n, 1)))
            se.append(np.clip(.44 + .36 * a + .20 * (1 - ban) + .08 * np.abs(l) + r.normal(0, .10, n), .2, .92))
            tr.append(np.full(n, h))
        P, w, co, se, tr = np.concatenate(P), np.concatenate(w), np.concatenate(co), np.concatenate(se), np.concatenate(tr)
        y = P[..., 1].max(1)
        z = np.argsort(tr + .9 * r.random(len(tr)), kind='stable')
        z = z[y[z] < 541]
        o.append((MO.registro(P[z].astype(F32), w[z], np.clip(co[z], 0, 250), seco=se[z], seed=2023 + j), tr[z] / K, 1 / K))
    return o


def fondo_luces():
    """la noche con las huellas y los dos trazos: lo que queda"""
    f = MO.CACHE + 'base_luces.npy'
    if not os.path.exists(f):
        C = fondo_dos()
        MO.seca([MO.Quieta(*noche(), .12)], C, 99.0)
        for q in pisadas(Luces.huellas(), 99.0):
            da(C, q)
        for q, _, _ in trazos_blancos():
            da(C, q)
        MO.guarda_base('luces', C)
    return MO.lee_base('luces')


def pisadas(H, t):
    """las huellas que ya están dejadas"""
    o = [MO.toma(R, np.nonzero(s < sube(j, min(t, GU.CORTE + .3)) - .03)[0]) for j, (R, s) in enumerate(H)]
    return [q for q in o if len(q['cnt'])]


def noche():
    """la vertiente norte: empapa desde la orilla hacia arriba → trazos y horas"""
    R = FO.trazos('norte')
    for k in ('c0', 'c1'):
        R[k] = R[k] * c_(.76, .79, .87)                                          # más noche que en el cuadro suelto: aquí mandan las luces
    c = MO.centro(R)
    r = np.random.default_rng(55)
    t = T0 + .05 + .95 * ((540 - c[:, 1]) / 540) ** .85 + .10 * np.sin(c[:, 0] / 170) * .5 + np.array((0, 0, .05, .12, .20, .29, .38))[R['fase']] + .10 * r.random(len(c))
    return R, t


# ---------------------------------------------------------------- una luz
class Farol:
    def __init__(self, R):
        """R: los trazos del monte; los que caen cerca de la luz se encienden"""
        q = np.nonzero(R['fase'] >= 4)[0]
        self.R = R
        self.q, self.c = q, MO.centro(R)[q]
        self.ar = cKDTree(self.c)

    def arriba(self, C, L):
        """L: (x, y, fuerza, semilla) de cada una. Primero el resplandor de todas sobre la nieve; luego, las luces"""
        if not L:
            return C
        g, i = {}, []
        for x, y, k, _ in L:
            q = np.array(self.ar.query_ball_point((x, y + 5), 70), int)
            v = np.exp(-(np.hypot(self.c[q, 0] - x, (self.c[q, 1] - y - 6) * 1.1) / 27.0) ** 2) * k * .92
            for a, b in zip(q, v):
                g[a] = max(g.get(a, 0.0), b)
        i = np.array(sorted(g), int)
        if len(i):
            S = MO.toma(self.R, self.q[i])
            v = np.array([g[a] for a in i], F32)[:, None]
            cl = np.clip((S['c0'] @ c_(.3, .59, .11)) / 105, .25, 1.25)[:, None]     # la nieve se enciende; la roca, poco
            for c in ('c0', 'c1'):
                S[c] = np.clip(S[c] * (1 - .8 * v) + c_(255, 188, 112) * cl * v, 0, 255).astype(F32)
            da(C, S)
        for x, y, k, seed in L:
            r = np.random.default_rng(seed)
            n = 16
            a = r.uniform(0, 2 * np.pi, n)
            d0 = r.uniform(3, 9, n)
            l = r.uniform(3, 8, n) * (.6 + .4 * k)
            e = np.linspace(0, 1, 4)[None]
            d = d0[:, None] + l[:, None] * e
            P = np.stack([x + np.cos(a)[:, None] * d, y + np.sin(a)[:, None] * d], -1)
            da(C, MO.registro(P, 1.9 * k, c_(255, 204, 132) * r.uniform(.85, 1.0, (n, 1)), seco=.52, seed=seed))
            P = np.stack([x + np.array([[-4.2, 0, 4.2], [-3.4, 0, 3.4], [-2.0, 0, 2.0]]), y + np.array([[1.0, .5, .8], [-1.8, -2.0, -1.5], [2.9, 3.1, 2.7]])], -1)
            da(C, MO.registro(P, 4.4 * k, (255, 246, 222), seco=.06, seed=seed + 1))
        return C

    @staticmethod
    def agua(C, x, y, t, k=1.0, seed=1):
        """la misma luz en el agua: una hilera de rayas tumbadas que la ola separa. y: fila de la pantalla"""
        r = np.random.default_rng(seed)
        n = 15
        i = np.arange(n) - 6
        d = (y - OR + i * 4.1 * k).astype(F32)
        ox, _, s = AG.onda(np.full(n, x, F32), np.maximum(d, 0), t, 1.0)
        g = np.exp(-(i / 4.0) ** 2)
        la = (1.8 + 9.5 * g) * k * (1 + .40 * np.sin(2.3 * t + i * 1.9 + seed)) * r.uniform(.75, 1.15, n)
        cx = x + ox * (1.2 + .22 * np.abs(i)) + .9 * np.sin(1.7 * t + i * 1.1) * np.abs(i) ** .5
        e = np.linspace(-1, 1, 5)[None]
        P = np.stack([cx[:, None] + la[:, None] * e, OR + d[:, None] + .5 * np.sin(e * 2 + i[:, None])], -1)
        co = mix(c_(150, 122, 128), c_(255, 208, 138), np.clip(g * 1.5, 0, 1)[:, None])
        o = np.argsort(g)
        o = o[(P[..., 1].mean(1) > OR + 2)[o]]
        if len(o):
            da(C, MO.registro(P[o], (2.5 * k * (.75 + .45 * g))[o], co[o], seco=np.clip(.52 - .42 * g, .08, .6)[o], seed=seed))
        if y > OR + 8:
            q = [5, 6, 7]
            P = np.stack([cx[q][:, None] + np.array([[-3.4, 0, 3.4], [-5.4, 0, 5.4], [-3, 0, 3]]) * k, OR + d[q][:, None] + np.zeros((3, 3))], -1)
            da(C, MO.registro(P, 3.2 * k, (255, 246, 222), seco=.06, seed=seed + 5))
        return C


def abajo(t):
    """dónde está cada luz en el agua: debajo de la suya mientras la hay; luego, sin prisa, en fila → [(x, y, tamaño)]"""
    o = []
    for i, ((x, y), (fx, fy)) in enumerate(zip(lugares(t), FILA)):
        a = 65.35 + .22 * i
        u = float(suave(a, a + 2.1, t))
        ya = 2 * OR - y
        o.append((x + (fx - x) * u, ya + (fy - ya) * u + 16 * np.sin(np.pi * u) * (1 if i % 2 else -1), 1 + .50 * u))
    return o


class Luces(MO.Escena):
    nombre = 'luces'

    def __init__(self):
        super().__init__()
        self.empieza(fondo_dos())
        R, t = noche()
        self.quietas = [MO.Quieta(R, t, .12)]
        self.fa = Farol(R)
        self.ra, self.la = AL.lago_cara()
        self.rn = reflejo_norte()
        self.lam = CA.Lamina('agua_norte', self.rn)
        m = self.lam.m
        self.moja = T0 + .05 + .95 * (m[:, 1] / 540) ** .85 + .16 * self.lam.az + np.array((0, 0, .04, .10, .16, .22, .26))[self.lam.ag.R['fase'].astype(int)]
        # ---------------------------------------- los dos de arriba y los dos de abajo se recogen en cuatro luces
        dos = [EL.Figura(q, ED.ESC) for q in ED.CUAL]
        self.dos = MO.junta(*[f.en(T0, x) for f, x in zip(dos, ED.XS)])
        ab = [EL.Figura(n, ED.ESC, ciclo=3.8) for n in ('e99a', 'e99b')]
        self.ab = MO.junta(*[f.en(T0 % 3.8, x) for f, x in zip(ab, AL.XS)])
        self.m1 = self.recoge(self.dos, [(x, y) for x, y in lugares(LUCES)], 61)
        self.m2 = self.recoge(self.mojados(T0), [(x, 2 * OR - y) for x, y in lugares(LUCES)], 62)
        self.bl = trazos_blancos()
        self.hu = self.huellas()

    def mojados(self, t, cuales=None):
        """los dos que guarda el agua"""
        q = EL.al_agua(self.ab if cuales is None else MO.toma(self.ab, cuales), t, viento=.8)
        q['P'] = q['P'] + c_(AL.deriva(T0), 0)
        return q

    @staticmethod
    def recoge(A, L, seed):
        r = np.random.default_rng(seed)
        n = 40
        o = []
        for x, y in L:
            a = r.uniform(0, 6.283, (n, 1))
            d = np.abs(r.normal(0, 4, (n, 1)))
            e = np.linspace(-3, 3, 4)[None]
            P = np.stack([x + np.cos(a) * d + e * r.uniform(.5, 1.2, (n, 1)), y + np.sin(a) * d * .7 + 0 * e], -1)
            o.append(MO.registro(P, 2.2, mix(CALIDO, c_(255, 244, 218), r.random((n, 1))), seco=.3, seed=seed))
        m = CA.Muda(A, MO.junta(*o), lambda a, b, z: T0 + .04 + .28 * z + .22 * (540 - np.abs(a[:, 1] - 540)) / 540, lambda a, b, z: .72 + .10 * z, arco=.34, seed=seed)
        _, i = np.unique(m.ib, return_index=True)                                # casi todas se apagan al llegar: una luz cabe en pocas
        w = np.full(len(m.ib), .15, F32)
        w[i] = 1
        m.w = m.w[0], m.w[1] * w
        return m

    @staticmethod
    def huellas():
        """por donde han pasado: una hilera de puntos hundidos en la nieve → por pareja, trazos y a qué altura de la vía cae cada uno"""
        o = []
        for j in (0, 1):
            s = np.arange(.0, .96, .0088)
            r = np.random.default_rng(3 + j)
            x, y = FX(s) + APARTE[j][0], FY(s) + APARTE[j][1]
            dx, dy = np.gradient(x), np.gradient(y)
            n = np.hypot(dx, dy)
            l = np.where(np.arange(len(s)) % 2, 2.4, -2.4)
            P = np.stack([np.stack([x - dy / n * l + dx / n * e, y + dx / n * l + dy / n * e], -1) for e in (-2.0, 0, 2.0)], 1)
            o.append((MO.registro(P.astype(F32), r.uniform(2.0, 2.9, len(s)), (22, 34, 84), seco=.30, seed=8), s))
        return o

    def arriba(self, C, t):
        if t > 56.0:
            for q in pisadas(self.hu, t):
                da(C, q)
        if t < LUCES:
            self.m1.pasa(C, self.dos, t)
        if t > LUCES - .25:
            L = []
            for i, (x, y) in enumerate(lugares(t)):
                if t < GU.ALUDES[i // 2] + .45:                                    # después, el blanco ya ha pasado por ahí
                    L.append((x, y, float(suave(LUCES - .25, LUCES, t)) * (1 + .07 * np.sin(7 * t + 2 * i) * np.sin(3.1 * t + i)), 10 + i))
            self.fa.arriba(C, L)
        for j, (q, a, l) in enumerate(self.bl):                                  # los dos trazos: despacio, y no se quitan
            u = (t - GU.ALUDES[j]) / 1.7
            if u > 0:
                u = 1 - (1 - min(u, 1)) ** 1.7                                     # arranca deprisa y se va parando
                p = np.clip((u * (1 + l) - a) / l, 0, 1).astype(F32)
                i = np.nonzero(p > 0)[0]
                da(C, MO.toma(q, i), p[i])
        return C

    def agua(self, C, t):
        lam = self.lam
        if t < self.moja.max() + .1:
            self.la.pinta(C, self.la.colores(t, self.ra, .72))
            p = np.clip((t - self.moja) / .10, 0, 1)
            j = np.nonzero(p > 0)[0]
            if len(j):
                lam.pinta(C, lam.colores(t, self.rn, .8), prog=p.astype(F32), sel=j)
        else:
            lam.pinta(C, lam.colores(t, self.rn, .8 + .1 * float(suave(64, 68, t))))
        if t < LUCES:
            i = self.m2.esperan(t)
            if len(i):
                da(C, self.mojados(t, i))
            da(C, self.m2.en(t, salidas=True))
        if t > LUCES - .25:
            k = float(suave(LUCES - .25, LUCES, t))
            for i, (x, y, g) in enumerate(abajo(t)):
                Farol.agua(C, x, y, t, k * g, seed=30 + i)
        return C

    def encima(self, C, t):
        C = self.arriba(C, t)
        D = C[:OR * SS].copy()
        C = self.agua(C, t)
        CA.tapa_borde(C, D)
        return CA.orilla(C, t=t)
