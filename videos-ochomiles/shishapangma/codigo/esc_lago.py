"""esc_lago.py — 0–21 s. Una lista de catorce nombres y, debajo, en el agua, la montaña. El pincel tacha trece; el último nombre se queda y sus trazos
bajan a la orilla y son una pastora y su yak. Cuando el yak toca el agua, el lago ya no enseña lo que hay, sino lo que va a venir.
"""
import os

import cv2
import numpy as np

import agua as AG
import capas as CA
import fondos as FO
import guion as GU
import lago as LA
import letras as LE
import motor as MO
import noche as NO
from base import F32, blur, lum, mix, smooth
from capas import KHATA, OR, SS, c_, da, saca, suave

FILAS = [['Annapurna I', 'Everest', 'Nanga Parbat'], ['K2', 'Cho Oyu', 'Makalu', 'Kangchenjunga'], ['Manaslu', 'Lhotse', 'Gasherbrum II', 'Broad Peak'], ['Gasherbrum I', 'Dhaulagiri I', 'Shishapangma']]
CU, SALTO, X0 = 82, 62, 104
BASES = (128, 244, 360, 476)


def sitios():
    """[(nombre, x, y, ancho)] en el orden en que se subieron"""
    o = []
    for y, f in zip(BASES, FILAS):
        x = X0
        for s in f:
            w = LE.ancho(s, 'lista', CU)
            o.append((s, x, y, w))
            x += w + SALTO
    return o


def llega(x, t0=0.0, dura=.80):
    """cuándo pasa por x la mano que traza la orilla"""
    u = np.linspace(0, 1, 200)
    return np.interp(np.asarray(x) / 1920, .10 + .90 * (u * u * (3 - 2 * u)), t0 + dura * u)


BOCA = 1122.0                                                                   # dónde toca el morro


class Lago(MO.Escena):
    nombre = 'lista'

    def __init__(self):
        super().__init__()
        self.lam = CA.Lamina()
        self.empieza(np.repeat(np.repeat(FO.lienzo(1920, 1080, (12, 26, 66)), SS, 0), SS, 1))
        r = np.random.default_rng(4)
        # ------------------------------------------------ la noche y la lista
        a, _ = NO.pinta()
        ca = MO.centro(a)
        t = llega(ca[:, 0]) + .03 + .46 * ((OR - ca[:, 1]) / OR) + np.array((0, 0, .08, .16, .24))[a['fase']] + .07 * r.random(len(ca))
        cielo = MO.Quieta(a, t, .12)
        self.sit = sitios()
        fondo = NO.boceto(seed=31)[::-1].copy()                                  # la fila 0, arriba
        nom = CA.rotulo('nombres', [(s, 'lista', CU, x, y) for s, x, y, w in self.sit], fondo)
        cn = MO.centro(nom)
        X_, Y_, W_ = (np.array([s[k] for s in self.sit], float) for k in (1, 2, 3))
        dx = np.maximum(np.maximum(X_ - cn[:, :1], cn[:, :1] - X_ - W_), 0) + 6 * np.maximum(np.abs(cn[:, 1:] - Y_ + .3 * CU) - .6 * CU, 0)
        j = dx.argmin(1)                                                         # a qué palabra pertenece cada pincelada
        x0 = X_[j]
        orden = np.unique(nom['fase'])
        nv = np.searchsorted(orden, nom['fase'])
        t = .30 + .030 * j + .40 * (cn[:, 0] - x0) / 500 + .035 * nv + .04 * r.random(len(j))
        P, T_, D_ = [nom], [t], [np.full(len(j), .07)]
        for i, (s, x, y, w) in enumerate(self.sit[:13]):
            T0 = GU.TACHA[i]
            q = CA.brochazo(x - 12, x + w + (10 if i < 12 else SALTO - 20), y - .27 * CU, 15, seed=40 + i, n=4, seco=.40, cae=r.uniform(-5, 5), onda=1.4)
            if i == 12:
                q['P'][:, 0] = np.minimum(q['P'][:, 0], x + w + SALTO - 22)                # llega al último nombre y se para
            P.append(q)
            T_.append(np.full(4, T0) + np.arange(4) * .012)
            D_.append(np.full(4, .17 if i < 12 else .24))
            q = self.tapa(fondo, x - 34, x + w + 34, y - .92 * CU, y + .36 * CU, 70 + i)
            c = MO.centro(q)
            espera = .52 if i < 8 else .60
            P.append(q)
            T_.append(T0 + espera + .20 * (c[:, 0] - x) / max(w, 1) + .06 * (q['fase'] - 1) + .05 * r.random(len(c)))
            D_.append(np.full(len(c), .13))
        lista = MO.Quieta(MO.junta(*[{k: v for k, v in p.items()} for p in P]), np.concatenate(T_), np.concatenate(D_))
        self.quietas = [cielo, lista]
        self.ultimo = MO.toma(nom, np.nonzero(j == 13)[0])                      # los trazos del último nombre: con ellos se hace lo que viene
        self.est = NO.estrellas()
        self.te = 5.2 + 3.0 * np.random.default_rng(8).random(len(self.est[0]))
        # ------------------------------------------------ el alba y la orilla
        pl = LA.orilla_t()['pl']
        R = FO.trazos('orilla')
        c = MO.centro(R)
        x, y = c[:, 0], np.clip(c[:, 1], 0, 539)
        q = pl[y.astype(int), np.clip(x, 0, 1919).astype(int)]
        lej, nv = np.abs(x - 1470) / 1470, np.array((0, 0, .06, .13, .20, .27, .34, .34))[R['fase']]
        cielo_ = y < LA.HOR - 60
        calor = R['c0'][:, 0] - R['c0'][:, 2]
        # el resplandor del hogar no puede estar antes que la tienda; ni los palos, antes que lo que sujetan
        hueco = cv2.dilate((pl == 3).astype(np.uint8), np.ones((7, 7), np.uint8))[y.astype(int), np.clip(x, 0, 1919).astype(int)] > 0
        brasa = (np.abs(x - 484) < 165) & (y > 404) & (q >= 2) & (calor > 54)
        lumbre = MO.toma(R, np.nonzero(brasa & (q == 2))[0])
        raro = brasa | (hueco & (y > 340) & (x < 900))
        cerca_ = np.nonzero(((q == 2) | (q == 1)) & ~hueco & (np.abs(x - 484) > 175) & (x < 1000) & ((calor < 50) | (q == 1)) & (y > 330))[0]
        cerca_ = cerca_[np.argsort(y[cerca_])]
        k_ = np.clip(np.searchsorted(y[cerca_], y[raro]) + r.integers(-40, 40, int(raro.sum())), 0, len(cerca_) - 1)
        for k in ('c0', 'c1'):
            R[k][raro] = R[k][cerca_[k_]]
        t = np.where(q == 2, 9.36 + .42 * lej + .42 * (OR - y) / 136, np.where((q == 1) & ~cielo_, 9.85 + .45 * lej + .2 * (LA.HOR - y) / 100, 9.95 + 1.0 * (LA.HOR - y) / LA.HOR + .55 * lej))
        t = t + nv + .10 * r.random(len(t))
        self.quietas.append(MO.Quieta(R, t, .14))
        self.quietas.append(MO.Quieta(lumbre, 14.93 + .25 * r.random(len(lumbre['cnt'])), .12))
        R = FO.trazos('tienda')
        c = MO.centro(R)
        x, y = c[:, 0], np.clip(c[:, 1], 0, 539)
        q = pl[y.astype(int), np.clip(x, 0, 1919).astype(int)]
        pa_ = cv2.dilate((pl == 3).astype(np.uint8), np.ones((9, 9), np.uint8))[y.astype(int), np.clip(x, 0, 1919).astype(int)] > 0
        carpa = (q != 4) & pa_
        nv = np.array((0, 0, .16, .30, .42, .52, .60, .66))[R['fase']]
        t = np.where(carpa, 14.95 + .45 * (450 - y) / 200 + .22 * np.abs(x - 510) / 600 + nv, 11.9 + .5 * (x / 1920) + .7 * nv) + .08 * r.random(len(x))
        self.quietas.append(MO.Quieta(R, t, .12))
        # ------------------------------------------------ el agua
        m = self.lam.m
        n = self.lam.ag.R['fase'].astype(int)
        self.ta = llega(m[:, 0]) + .05 + .62 * (m[:, 1] / OR) ** .9 + np.array((0, 0, .08, .17, .27, .36, .46))[n] + .08 * self.lam.az
        self.tl = 10.1 + .9 * (1 - m[:, 0] / 1920) + 1.0 * (m[:, 1] / OR) + .55 * self.lam.az          # y cuándo le llega el alba
        # pero la primera luz toca antes lo más alto, que en el agua es lo más hondo, y va bajando por el monte
        self.t1 = 6.75 + 3.3 * (1 - np.clip((m[:, 1] - 215) / 240, 0, 1)) ** .8 + .45 * self.lam.az
        nieve = blur((lum(self.lam.mac('noche')) > 75).astype(F32), 8)
        self.nieve = smooth(.30, .60, nieve[np.clip(m[:, 1], 0, OR - 1).astype(int), np.clip(m[:, 0], 0, 1919).astype(int)])

    @staticmethod
    def tapa(fondo, x0, x1, y0, y1, seed):
        """noche encima de un nombre: el mismo pincel tumbado, en tres manos"""
        r = np.random.default_rng(seed)
        o = []
        for k, (w, la, seco) in enumerate(((24, 190, .06), (15, 150, .16), (8.0, 110, .30)), 1):
            ys = np.arange(y0 + w * .35, y1, w * (.62 if k < 3 else .9))
            for y in ys:
                n = max(1, int(np.ceil((x1 - x0) / (la * .8))))
                xs = np.linspace(x0, x1, n + 1)
                a, b = xs[:-1] - 10 - r.uniform(0, 14, n), xs[1:] + 10 + r.uniform(0, 14, n)
                e = np.linspace(0, 1, 7)[None]
                Q = np.zeros((n, 7, 2), F32)
                Q[..., 0] = a[:, None] + (b - a)[:, None] * e
                Q[..., 1] = y + r.normal(0, w * .12, (n, 1)) + r.normal(0, 1.6, (n, 1)) * (e - .5) * 2
                q = MO.registro(Q, w * r.uniform(.85, 1.15, n), (0, 0, 0), seco=seco, fase=k, seed=int(r.integers(1 << 30)))
                for c, i in (('c0', 1), ('c1', 5)):
                    X, Y = np.clip(Q[:, i, 0], 0, 1919).astype(int), np.clip(Q[:, i, 1], 0, 539).astype(int)
                    q[c] = np.clip(fondo[Y, X] * r.uniform(.90, 1.09, (n, 1)), 0, 255).astype(F32)
                o.append(q)
        return MO.junta(*o)

    def diez(self):
        if not hasattr(self, 'd10'):
            import esc_diez
            self.d10 = esc_diez.Diez(self.lam)
        return self.d10

    def lienzo(self, t):
        if t < GU.VUELCO:
            return super().lienzo(t)
        if not hasattr(self, 'vu'):
            import vuelco
            self.vu = vuelco.Vuelco(self)
        return self.vu.en(t)

    def colores_agua(self, t):
        lam = self.lam
        X = lam.colores(t, lam.mac('noche'), .55 + .45 * suave(.4, 2.2, t))
        if t > self.t1.min():
            Y = lam.colores(t, lam.mac('alba'))
            if t < self.tl.max() + .35:                                         # la primera luz: solo en la nieve que el alba encenderá, y tanto como la encienda
                u = np.clip((t - self.t1) / .6, 0, 1).astype(F32)
                sol = lambda x, y: (u * smooth(.78, 1.10, y[:, 0] / (y[:, 2] + 1)) * smooth(92, 160, lum(y)) * smooth(64, 112, lum(x)) * self.nieve)[:, None]
                X = tuple(mix(x, np.minimum(y * c_(1.10, .93, .85), 255), sol(x, y)) for x, y in zip(X, Y))
            X = lam.mezcla(np.clip((t - self.tl) / .35, 0, 1), X, Y)
        if t > GU.ANILLO:                                                       # el yak toca el agua: por donde pasa la onda, el lago ya enseña otra cosa
            dx, dy, fr = AG.anillo(self.lam.ag.m[:, 0], self.lam.ag.m[:, 1], t, BOCA, GU.ANILLO, cd=3.0, vel=300.0, freno=.62, alto=30.0)
            dentro = fr + 16 * (lam.az - .5) < 0
            if dentro.any():
                dz = self.diez()
                Z = lam.colores(t, dz.reflejo(), .8, dxa=dx, dya=dy, dxb=dx, dyb=dy)
                X = lam.colores(t, lam.mac('alba'), 1.0, dxa=dx, dya=dy, dxb=dx, dyb=dy)
                X = lam.mezcla(dentro.astype(F32), X, Z)
                b = (np.exp(-(fr / 22.0) ** 2) * np.exp(-.42 * (t - GU.ANILLO)))[:, None].astype(F32)      # el lomo de la onda, encendido
                X = tuple(mix(x, c_(238, 232, 236), .85 * b) for x in X)
        return X

    def agua(self, C, t):
        lam, X = self.lam, self.colores_agua(t)
        if t > self.ta.max() + .3:
            lam.pinta(C, X)
            if t > GU.ANILLO + .3:                                              # y ya se los ve venir
                import elenco as EL
                for R in self.diez().piezas(t):
                    m = MO.centro(R)
                    _, _, fr = AG.anillo(m[:, 0], OR - m[:, 1], t, BOCA, GU.ANILLO, cd=3.0, vel=300.0, freno=.62, alto=30.0)
                    q = np.nonzero(fr < -14)[0]
                    if len(q):
                        da(C, EL.al_agua(MO.toma(R, q), t, viento=.8))
            return C
        p = np.clip((t - self.ta) / .22, 0, 1)
        s = np.nonzero(p > 0)[0]
        return lam.pinta(C, X, prog=(1 - (1 - p) ** 1.7).astype(F32), sel=s) if len(s) else C

    # -------------------------------------------------------------- la gente de la orilla
    T1 = (9.55, 11.25)                                                          # el nombre se hace gente

    def gente(self):
        if not hasattr(self, 'yak'):
            import elenco as EL
            self.yak, self.cam = EL.actor('yak_orilla')
            ma, co = EL.prepara('orilla', 100)
            cl = sorted(co)
            self.ella, self.cam2 = EL.actor('orilla', 100, fila=[(9.6, cl[0]), (15.75, cl[0]), (16.55, cl[1]), (18.3, cl[1]), (19.2, cl[0]), (22.0, cl[0])])
            from numpy import cos, radians, sin
            dz, dy = .17, -.012                                                # un paso más hacia el agua: el morro tiene que llegar
            self.yak.finas = self.yak.finas[0], [v + c_(0, dy, dz) for v in self.yak.finas[1]]
            g = radians(14.0)
            self.V0 = [v + c_(dz * sin(g), dy, dz * cos(g)) for v in self.ella.finas[1]]
            y0 = self.V0[0][:, 1]
            self.vuela = (smooth(.95, .15, y0) * np.isin(np.arange(len(y0)), np.unique(self.ella.F[np.isin(self.ella.I, self._piezas(('falda', 'manga', 'vuelta', 'pangden')))]))).astype(F32)
        return self.yak, self.ella

    def _piezas(self, n):
        return [i for i, q in enumerate(self.ella.noms) if q[0].split('.')[0] in n]

    def trazos_gente(self, t):
        """yak y pastora, en sus trazos → [(actor, registro)]"""
        yak, ella = self.gente()
        a, _, _ = yak.en(t, self.cam, k_ancho=1.0)
        br = .010 * np.sin(1.9 * t) + .006 * np.sin(3.1 * t + 1)                  # el aire del lago le mueve la falda
        ella.finas = ella.finas[0], [v + self.vuela[:, None] * c_(br, 0, .4 * br) for v in self.V0]
        b, _, _ = ella.en(t, self.cam2, k_ancho=1.0, quita=(.48, .78))
        return [(yak, a), (ella, b)]

    @staticmethod
    def sombras(k=1.0):
        """la sombra larga del alba, hacia la izquierda, sobre la grava"""
        r = np.random.default_rng(5)
        o = []
        for x0, x1, y, w in ((1140, 1395, 524, 9), (1100, 1330, 529, 7), (1395, 1520, 527, 8), (1330, 1500, 531, 6), (1180, 1380, 519, 6)):
            n = 5
            e = np.linspace(0, 1, 9)[None]
            P = np.zeros((n, 9, 2), F32)
            P[..., 0] = x1 - (x1 - x0) * e * r.uniform(.75, 1.05, (n, 1)) * k
            P[..., 1] = y + r.normal(0, 2.2, (n, 1)) + 1.2 * np.sin(e * 5 + r.uniform(0, 6, (n, 1)))
            o.append(MO.registro(P, w * r.uniform(.6, 1.1, n), c_(58, 58, 84) * r.uniform(.85, 1.15, (n, 1)), seco=.45, seed=int(x0)))
        return MO.junta(*o)

    def muda(self):
        if not hasattr(self, 'mu'):
            B = MO.junta(*[{k: v for k, v in q.items() if k in self.ultimo} for _, q in self.trazos_gente(self.T1[1])])
            r = np.random.default_rng(2)
            self.mu = CA.Muda(self.ultimo, B, lambda a, b, z: self.T1[0] + .42 * (1 - (a[:, 0] - a[:, 0].min()) / 600) + .28 * z, lambda a, b, z: .78 + .22 * z, arco=.26)
        return self.mu

    def arriba(self, C, t):
        if t < self.T1[0]:
            return C
        if t < self.T1[1]:
            m = self.muda()
            if t > 10.6:
                da(C, self.sombras(suave(10.6, 11.2, t)))
            return m.pasa(C, self.ultimo, t)
        da(C, self.sombras())
        for A, R in self.trazos_gente(t):
            A.mancha(C, R)
            da(C, R)
        if t > 16.0:
            k = float(suave(16.0, 17.2, t) * (1 - suave(18.7, 19.5, t)))
            da(C, LA.humo(C, 500, 268, t, fuerza=.42 * k))
        return C

    def encima(self, C, t):
        k = np.clip((t - self.te) / .5, 0, 1)
        if t > self.te.min() and t < 11.6:                                          # las estrellas, hasta que la mano del alba llega a cada una
            x, y, s_, l = self.est
            cae = 9.95 + 1.0 * (LA.HOR - y) / LA.HOR + .55 * np.abs(x - 1470) / 1470
            C = NO.pon_estrellas(C, self.est, t, k * np.clip((cae - t) / .15, 0, 1))
        C = self.arriba(C, t)
        D = C[:OR * SS].copy()
        C = self.agua(C, t)
        CA.tapa_borde(C, D)
        u = np.clip(t / .80 + .02, 0, 1)
        return CA.orilla(C, -8, 1920 * (.10 + .90 * (u * u * (3 - 2 * u))) + 8 * (u >= 1), t=t)


def recuerda(f):
    """la orilla tal como está a los 19,4 s: el cuadro y los trazos de la pastora y el yak. Es lo que el agua guarda mientras arriba pasan los diez"""
    e = Lago()
    MO.seca(e.quietas, e.C, 19.4)
    C = e.arriba(e.C.copy(), 19.4)
    G = MO.junta(*[{k: v for k, v in q.items() if k in e.ultimo} for _, q in e.trazos_gente(19.4)])
    np.savez(f, U=CA.reducido(C).astype(np.float32), **{'g_' + k: v for k, v in G.items()})
    np.save(f.replace('.npz', '.npy'), np.clip(C[:OR * SS] + .5, 0, 255).astype(np.uint8))
