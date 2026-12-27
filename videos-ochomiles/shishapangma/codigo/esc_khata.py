"""esc_khata.py — 71,4–88,2 s. Las cuatro luces se estiran hasta ser cuatro hilos y los hilos se juntan en la orilla. Entonces unas manos cogen la línea:
era una seda. Una mujer la levanta, la ofrece y la deja más abajo. Es la misma que anda después por la orilla; y la montaña que el agua ha tenido del
revés desde el primer segundo se pone de pie, trazo a trazo, sobre su propio reflejo. Por primera vez, arriba y abajo se ve lo mismo.

La mujer es inventada. El macizo y sus lomas, no: salen del relieve, vistos desde la orilla norte del Paiku Tso.
"""
import os

import cv2
import numpy as np

import agua as AG
import capas as CA
import elenco as EL
import esc_luces as EU
import fondos as FO
import guion as GU
import lago as LA
import motor as MO
import noche as NO
import vista as V
from base import F32, Ctx, blur, lum, mix, smooth
from capas import KHATA, OR, SS, c_, da, suave

T0 = GU.HILOS
SH2, ANCHO = 684, 15.4                                                          # la orilla nueva, y cuánto abarca la vista (grados)
SEDA = 74.35                                                                    # desde aquí la línea pesa
DEJA = 79.92                                                                    # las manos pasan por la orilla nueva
JUNTA, ANDAN = 81.36, 81.40                                                     # ya están enteros; echan a andar
PXM, VEL = 105.0, .80 / 2.1                                                      # píxeles por metro y metros por segundo de quienes andan
SITIO = dict(ella=1140.0, yak=842.0, yak2=506.0)
CIMA = 304.0                                                                    # la fila del punto más alto


# ---------------------------------------------------------------- el último cuadro
def boceto_final():
    """el macizo desde la orilla norte, de día y derecho; delante, la llanura al sol"""
    def f():
        s = V.Sitio(**dict(V.SITIOS['lago'], ancho=ANCHO, H=SH2, hor=SH2))
        T, reg, ru = V.pinta_objetivo(s, LA.LUZ['dia'])
        g = Ctx(1920, SH2, 90)
        y = np.arange(SH2, dtype=F32)[:, None] * np.ones((1, 1920), F32)
        n = g.fbm(2.6, 4)[:SH2] - .5
        lar = blur(g.rng.standard_normal((SH2, 1920), dtype=F32), 70, 2.4)
        lar = lar / lar.std()
        lom = smooth(520, 600, y) * (reg > 0)
        T = T * (1 + .30 * lom * smooth(150, 60, lum(T)))[..., None]             # las lomas en sombra, un poco más abiertas
        k = smooth(616, 654, y + 34 * n + 3 * lar)
        oro = c_(204, 182, 120) * (1 + .34 * n + .085 * lar)[..., None]
        oro = mix(oro, c_(150, 144, 92) * (1 + .3 * n)[..., None], (.7 * smooth(662, 682, y + 10 * n))[..., None])
        T = mix(T, np.clip(oro, 0, 255), (.90 * k)[..., None])
        reg = np.where(k > .5, 5, reg).astype(np.uint8)
        ru = np.where(k > .5, .10 * n, ru).astype(F32)
        return dict(T=T.astype(F32), reg=reg, ru=ru, cresta=s.cresta())
    return LA._guarda('vis_final', f)


def pinta_final():
    if not os.path.exists(f'{MO.CACHE}v_final.npz'):
        q = boceto_final()
        fi = np.arange(SH2)[:, None] > q['cresta'][None] - 2
        FO.guarda('final', *FO.pinta(q['T'], q['reg'], q['ru'], seed=18, foco=fi, punta=((2.4, 32, 10),)))
    return FO.trazos('final')


def reflejo_final():
    pinta_final()
    U = cv2.resize(FO.cuadro('final').astype(F32), (1920, SH2), interpolation=cv2.INTER_AREA)
    return FO.devuelve(U, fondo=(18, 46, 108), hondo=.20, tinte=(.82, .88, .97), alto=440)


# ---------------------------------------------------------------- los hilos
def hilos(C, t):
    """las rayas de cada luz se alargan, suben y son la orilla"""
    CX = (232, 716, 1204, 1690)
    for i, (x, y, k) in enumerate(EU.abajo(T0)):
        r = np.random.default_rng(30 + i)
        n = 15
        a = T0 + .05 * i
        e1 = float(suave(a, a + .95, t)) ** 1.25
        e2 = float(suave(a + .38, a + 1.22, t))
        j = np.arange(n) - 6
        d = (y - OR + j * 4.1 * k * (1 - .62 * e1) * (1 - .80 * e2)).astype(F32)
        ox, _, _ = AG.onda(np.full(n, x, F32), np.maximum(d, 0), t, 1.0)
        g = np.exp(-(j / 4.0) ** 2)
        la = (1.8 + 9.5 * g) * k * (1 + .40 * np.sin(2.3 * t + j * 1.9 + 30 + i)) * r.uniform(.75, 1.15, n)
        cx = x + ox * (1.2 + .22 * np.abs(j)) + .9 * np.sin(1.7 * t + j * 1.1) * np.abs(j) ** .5
        q = np.random.default_rng(900 + i)
        L = q.uniform(210, 420, n)
        prisa = np.clip(e1 * q.uniform(1.0, 1.5, n), 0, 1)                       # unas corren más que otras
        la = la * (1 - prisa) + L * prisa
        cx = cx * (1 - e1) + (CX[i] + q.normal(0, 70, n)) * e1
        s = np.linspace(-1, 1, 26)[None]
        P = np.zeros((n, 26, 2), F32)
        P[..., 0] = cx[:, None] + la[:, None] * s
        flota = np.sin(P[..., 0] / 150 + 2.1 * t + i) * 9 + np.sin(P[..., 0] / 61 - 1.7 * t + j[:, None]) * 3
        P[..., 1] = OR + d[:, None] * (1 - e2) + flota * np.sin(np.pi * np.clip(e1 * .5 + e2 * .5, 0, 1)) * (1 - .9 * e2) + (.5 * np.sin(s * 2 + j[:, None])) * (1 - e1) + q.uniform(-4.5, 4.5, (n, 1)) * e2
        co = mix(c_(150, 122, 128), c_(255, 208, 138), np.clip(g * 1.5, 0, 1)[:, None])
        co = mix(co, KHATA * q.uniform(.86, 1.02, (n, 1)), max(.55 * e1, e2))
        o = np.argsort(g)
        w = 2.5 * k * (.75 + .45 * g) * (1 - .45 * e1) + .9 * e2
        da(C, MO.registro(P[o], w[o], co[o], seco=np.clip(.52 - .42 * g, .08, .6)[o] * (1 - .4 * e2) + .12 * e1, seed=30 + i))
        if e1 < .8:                                                             # el grano de luz, hasta que no queda más que hilo
            z = [5, 6, 7]
            P = np.stack([cx[z][:, None] + np.array([[-3.4, 0, 3.4], [-5.4, 0, 5.4], [-3, 0, 3]]) * k * (1 + 9 * e1), OR + d[z][:, None] * (1 - e2) + np.zeros((3, 3))], -1)
            da(C, MO.registro(P, 3.2 * k * (1 - e1), (255, 246, 222), seco=.06, seed=35 + i))
    return C


# ---------------------------------------------------------------- la mujer
#        por qué orden se pinta: desde la línea hacia fuera; las manos lo primero, los ojos lo último
def _grupo(n):
    n = n.split('.')[0]
    return {'seda': 0, 'mano': 1, 'blusa': 2, 'cuello': 3, 'chuba': 2, 'vuelta': 3, 'faja': 4, 'pangden': 4, 'falda': 4, 'cuenta': 3, 'arete': 7, 'piel': 5, 'casquete': 6, 'ojo': 8, 'pestañas': 8}.get(n, 4)


class Mujer:
    def __init__(self):
        self.A, self.cam = EL.actor('khata', 100)
        n = [n[0].split('.')[0] for n in self.A.noms]
        self.A.filo, self.A.dedos = n.index('seda'), np.array([x == 'mano' for x in n])      # la seda pasa por delante y corta lo que tiene detrás
        self.A.reparto = (74.39, 79.81)                                          # y casi quieta: el relevo entre posturas, por superficie, para que no lata
        self.g = np.array([_grupo(n[0]) for n in self.A.noms])
        self.V = {}

    def sitio(self, R, t0):
        """de cada pincelada, en qué lugar del cuerpo cae: el centro de su triángulo tal como estaba en t0, en pantalla. No cambia aunque cambie la clave"""
        if t0 not in self.V:
            _, _, V_ = self.A.malla(t0)
            F_ = self.A.F
            self.V[t0] = self.cam.pon((V_[F_[:, 0]] + V_[F_[:, 1]] + V_[F_[:, 2]]).astype(F32) / 3)[..., :2]
        z = np.random.default_rng(12).random(1009)[R['tri'] % 1009]
        return self.V[t0][R['tri']], z

    def en(self, t):
        return self.A.en(float(t), self.cam)[0]

    def nace(self, R):
        """a qué hora se da cada una (71,9–74,2)"""
        p, z = self.sitio(R, 74.0)
        g = self.g[R['pieza']]
        d = np.abs(p[:, 1] - OR) / 540
        nv = np.minimum(R['fase'].astype(int), 7) * .040
        b = np.select([g == 0, g == 1, g == 2, g == 3, g == 4, g == 5, g == 6, g == 7],
                      [72.30 + .55 * np.abs(np.abs(p[:, 0] - 960) - 256) / 700, 72.24 + .30 * d, 72.42 + 1.10 * d, 72.60 + 1.10 * d, 72.66 + 1.05 * d, 72.72 + 1.15 * d, 73.02 + .65 * d, 73.55 + .2 * d], 73.84)
        return b + nv + .10 * z

    def pintandose(self, t):
        R = self.en(t)
        if t > 74.45:
            return R, None
        p = np.clip((t - self.nace(R)) / .11, 0, 1).astype(F32)
        i = np.nonzero(p > 0)[0]
        return (MO.toma(R, i), p[i]) if len(i) else (None, None)

    def marcha(self, R):
        """y a qué hora se va cada una (79,92–80,40): la seda se queda en la orilla y la ropa se suelta de abajo arriba. La cabeza no se va: a la cara no se le
        toca un trazo. Se queda mirando lo que deja, y el cuadro siguiente se pinta encima, como en un arrepentimiento"""
        p, z = self.sitio(R, DEJA)
        g = self.g[R['pieza']]
        b = DEJA + .07 + .34 * np.clip((1000 - p[:, 1]) / 600, 0, 1) + .05 * z
        b = np.where((g >= 5) & (p[:, 1] < 446), 1e9, b)
        return np.where(g == 0, DEJA + .16 * np.abs(p[:, 0] - 957) / 430 + .07 * z, b)

    def vuelos(self):
        """todas las pinceladas de la mujer, cada una en el sitio donde estaba al irse → registro, hora y grupo (0 seda, 1 yaks, 2 pastora, 3 hierba)"""
        f = MO.CACHE + 'deja.npz'
        if not os.path.exists(f):
            o, h, q = [], [], []
            de = np.array([0, 2, 2, 2, 2, 2, 2, 2, 2])
            no = [n[0].split('.')[0] for n in self.A.noms]
            gr = de[self.g]
            gr[[k for k, n in enumerate(no) if n in ('chuba', 'falda')]] = 1
            gr[[k for k, n in enumerate(self.A.noms) if n[0] == 'vuelta']] = 3
            ant = -1.0
            for k in range(25):
                t = DEJA + k / 30
                R = self.en(t)
                b = self.marcha(R)
                i = np.nonzero((b <= t) & (b > ant) & (R['id'] < 970000000))[0]    # la imprimación no vuela: se queda debajo
                ant = t
                if len(i):
                    S = MO.toma(R, i)
                    o.append(EL.limpio(S)); h.append(np.maximum(b[i], t - 1 / 30)); q.append(gr[S['pieza']])
            np.savez(f, h=np.concatenate(h), q=np.concatenate(q), **MO.junta(*o))
        d = np.load(f)
        return {k: d[k] for k in d.files if k not in 'hq'}, d['h'], d['q']


def tupido(R):
    """debajo del pelo, el mismo pelo más ancho, más oscuro y sin grano: que no se vea la pradera a través del yak"""
    q = dict(R, w0=(R['w0'] * 1.3).astype(F32), w1=(R['w1'] * 1.3).astype(F32), c0=(R['c0'] * .72).astype(F32), c1=(R['c1'] * .72).astype(F32), seco=np.zeros_like(R['seco']))
    L = lum(R['c0'])
    return MO.junta(MO.toma(q, np.nonzero(L < 50)[0]), R)


def apaga(R, tope=54.0):
    """de lejos, la luz fría de la cara de los yaks llama demasiado: se baja lo que pasa del tope"""
    o = dict(tupido(R))
    R = o
    for k in ('c0', 'c1'):
        L = lum(R[k]) + 1e-3
        o[k] = (R[k] * np.where(L > tope, (tope + (L - tope) * .55) / L, 1)[:, None]).astype(F32)
    return o


class Khata(MO.Escena):
    nombre = 'khata'

    def __init__(self):
        super().__init__()
        self.empieza(EU.fondo_luces())
        self.rn = EU.reflejo_norte()
        self.ln = CA.Lamina('agua_norte', self.rn)
        self.mujer = Mujer()
        # ---------------------------------------- la noche entera: sale de la línea, hacia arriba y hacia abajo
        a, _ = NO.pinta()
        c = MO.centro(a)
        r = np.random.default_rng(71)
        nv = np.array((0, 0, .09, .18, .27))
        self.noche = MO.Quieta(a, T0 + .16 + 1.02 * (np.abs(OR - c[:, 1]) / 540) ** .9 + nv[a['fase']] + .10 * r.random(len(c)), .12)
        self.lb = CA.Lamina('noche_b', NO.boceto(seed=32))
        m = self.lb.m
        self.tb = T0 + .16 + 1.02 * (m[:, 1] / 540) ** .9 + nv[self.lb.ag.R['fase'].astype(int)] + .10 * self.lb.az
        self.tn = NO.boceto(seed=32)
        self.est = NO.estrellas()
        self.te = 72.7 + 1.6 * np.random.default_rng(9).random(len(self.est[0]))
        self.dia = None

    @staticmethod
    def asoma(R, cr):
        """cuánto se mete cada pincelada, con su ancho, por encima y por debajo del filo"""
        n = len(R['cnt'])
        q = np.repeat(np.arange(n), R['cnt'])
        P = R['P'][np.concatenate([np.arange(a, a + k) for a, k in zip(R['ini'], R['cnt'])])] if n else R['P']
        v = P[np.minimum(np.arange(len(P)) + 1, len(P) - 1)] - P
        fin = np.cumsum(R['cnt']) - 1
        v[fin] = v[np.maximum(fin - 1, 0)]
        an = .5 * R['w0'][q] * np.abs(v[:, 0]) / (np.hypot(v[:, 0], v[:, 1]) + 1e-6)
        y = cr[np.clip(P[:, 0], 0, 1919).astype(int)]
        o = np.full((2, n), -1e9)
        np.maximum.at(o[0], q, y - P[:, 1] + an)
        np.maximum.at(o[1], q, P[:, 1] + an - y)
        return o

    @staticmethod
    def remiendos(R, cie, mon):
        """toques cortos, del color que ahí tiene el cuadro terminado, donde al quitar pinceladas se vería la noche"""
        f = MO.CACHE + 'remiendos.npz'
        if not os.path.exists(f):
            C = np.zeros((SH2 * SS, 1920 * SS, 3), F32) + c_(10, 28, 78)
            D = C + 90
            for q in (cie, mon):
                for X in (C, D):                                                 # sobre dos fondos distintos: donde salga distinto, no hay pintura
                    da(X, MO.toma(R, q))
            mitad = lambda X: cv2.resize(X.astype(F32), (1920, SH2), interpolation=cv2.INTER_AREA)
            hu, T = mitad(np.abs(D - C).mean(2) / 90), mitad(FO.cuadro('final'))
            cr = boceto_final()['cresta']
            g = 5
            r = np.random.default_rng(12)
            y, x = np.mgrid[300:640:g, 0:1920:g].reshape(2, -1)
            m = cv2.blur(hu, (g, g))[y, x] > .16
            x, y = x[m] + r.uniform(-1, 1, m.sum()), y[m] + r.uniform(-1, 1, m.sum())
            dy = np.gradient(cv2.GaussianBlur(cr[None].astype(F32), (0, 0), 9)[0])[np.clip(x, 0, 1919).astype(int)]
            a = np.where(y < cr[np.clip(x, 0, 1919).astype(int)] + 6, np.arctan(dy), np.pi / 2 - .25) + r.normal(0, .12, len(x))
            l = r.uniform(5, 9, len(x))[:, None] * np.linspace(-1, 1, 5)[None]
            P = np.stack([x[:, None] + l * np.cos(a)[:, None], y[:, None] + l * np.sin(a)[:, None]], -1)
            B = cv2.GaussianBlur(T, (0, 0), 1.2)
            np.savez(f, P=P.astype(F32), w=r.uniform(6, 8.5, len(x)), c=B[np.clip(y, 0, SH2 - 1).astype(int), np.clip(x, 0, 1919).astype(int)])
            print('remiendos:', len(x), flush=True)
        d = np.load(f)
        return MO.registro(d['P'], d['w'], d['c'], seco=.12, seed=12)

    # -------------------------------------------------------------- lo que viene cuando deja la seda
    def amanece(self):
        """todo lo del último cuadro se prepara de una vez"""
        if self.dia is not None:
            return
        self.dia = True
        R = pinta_final()
        cr = boceto_final()['cresta']
        c = MO.centro(R)
        x, y, f = c[:, 0], c[:, 1], R['fase'].astype(int)
        d = y - cr[np.clip(x, 0, 1919).astype(int)]
        r = np.random.default_rng(80)
        z = r.random(len(y))
        nv = np.array((0, 0, .06, .13, .20, .27, .33))[f]
        pasto = y > 640
        mon = (d > -4) & ~pasto
        cie = ~mon & ~pasto
        t = 79.98 + .92 * ((SH2 - y) / SH2) ** .9 + .10 * np.abs(x - 960) / 960 + nv + .08 * z
        cie &= ~((d > -70) & (R['c0'][:, 0] > .93 * R['c0'][:, 2]))              # las que se habían llevado al cielo el color de la nieve
        sube, baja = self.asoma(R, cr)                                           # y las anchas que pisan el filo por el otro lado: aquí el cielo y el monte no llegan a la vez
        cie &= baja < 16
        mon &= sube < np.array((9, 0, 1, 3, 6, 9, 9, 9))[f]                      # cuanto más ancha, menos se le consiente: por la punta aún se abren las cerdas
        self.cielo = MO.Quieta(MO.toma(R, cie), t[cie], .12)
        # lo que tapa la cabeza: hasta el filo, la misma noche de antes; por encima, el cielo de día. De la orilla hacia arriba, a la vez que en todo el cuadro
        a, _ = NO.pinta()
        ca = MO.centro(a)
        cerca = lambda q, w: (np.abs(q[:, 0] - 957) < w) & (q[:, 1] > 70) & (q[:, 1] < 480)
        i = np.nonzero(cerca(ca, 150) & (ca[:, 1] > cr[np.clip(ca[:, 0], 0, 1919).astype(int)] - 6) & (a['fase'] <= 3))[0]
        j = np.nonzero(cie & cerca(c, 330))[0]                                   # el cielo, más ancho: vuelve a perfilar el filo donde la noche lo haya pisado
        tn = 79.90 + .92 * ((SH2 - ca[i, 1]) / SH2) ** .9 + np.array((0, 0, .04, .08))[a['fase'][i]] + .03 * r.random(len(i))
        self.tapa = MO.Quieta(MO.junta(EL.limpio(MO.toma(a, i)), EL.limpio(MO.toma(R, j))), np.concatenate([tn, t[j]]), .10)
        self.tapada = float(self.tapa.fin.max()) + .02
        # el monte: cada pincelada sale de su propio reflejo y sube a su sitio. Lo de abajo, primero; la cima, con la nota
        h = np.clip((SH2 - y) / (SH2 - CIMA), 0, 1)
        posa = 80.98 + 2.20 * h ** 1.08 + np.array((0, -.10, 0, .035, .07, .10, .13))[f] + .05 * z
        vue = np.nonzero(mon & (f >= 2) & (f <= 4))[0]
        fij = np.nonzero(mon & ((f == 1) | (f >= 5)))[0]
        B = MO.toma(R, vue)
        A = dict(B, P=(B['P'] * c_(1, -1) + c_(0, 2 * SH2)).astype(F32))
        q = (.20 * (.35 + .9 * (SH2 - y[vue]) / 540))[:, None]
        for k in ('c0', 'c1'):
            A[k] = np.clip(B[k] * c_(.82, .88, .97) * (1 - q) + c_(18, 46, 108) * q, 0, 255).astype(F32)
        pb = c[vue]
        self.sube = CA.Muda(A, B, 0.0, .85, arco=.02, pos=(pb, pb), seed=5)
        ii = self.sube.ib
        self.sube.d = .62 + .26 * z[vue][ii] + .22 * h[vue][ii]
        self.sube.t = posa[vue][ii] - self.sube.d
        llega = np.full(len(vue), 0.0)
        llega[ii] = posa[vue][ii]
        t = posa.copy()
        Q = self.remiendos(R, cie, mon)                                          # los huecos que dejan las que se han quitado
        yq = MO.centro(Q)[:, 1]
        tq = 80.98 + 2.20 * np.clip((SH2 - yq) / (SH2 - CIMA), 0, 1) ** 1.08 + .10
        self.monte = MO.Quieta(MO.junta(*[EL.limpio(q) for q in (MO.toma(R, vue), Q, MO.toma(R, fij))]), np.concatenate([llega, tq, t[fij]]), np.concatenate([np.full(len(vue), 1e-3), np.full(len(yq) + len(fij), .10)]))
        # el orden de la mano: lo grueso debajo. Como lo que ya está posado no espera a lo demás, se vuelve a ordenar por hora y por nivel
        # ---------------------------------------- el agua del último cuadro
        self.rf = reflejo_final()
        self.lf = CA.Lamina('agua_final', self.rf)
        m = self.lf.m
        self.tf = DEJA + .05 + .62 * (m[:, 1] / 396) ** .85 + np.array((0, 0, .06, .13, .20, .26, .30))[self.lf.ag.R['fase'].astype(int)] + .10 * self.lf.az
        self.sf = np.nonzero((m[:, 1] < 420) & np.isin(np.arange(len(m)), self.lf.fijas))[0]
        # ---------------------------------------- los que andan
        self.fi = dict(ella=EL.Figura('camina', PXM / 190.0, ciclo=1.75), yak=EL.Figura('yak_anda', PXM / 150.0, ciclo=2.1), yak2=EL.Figura('yak_anda2', PXM / 150.0, ciclo=2.1))
        W = self.mujer
        S, hs, g = W.vuelos()
        H = MO.toma(R, np.nonzero(pasto)[0])
        L = self.tramos_linea()
        gente = self.andan(0.0)
        met = {0: L, 1: MO.junta(gente['yak2'], gente['yak']), 2: gente['ella'], 3: H}
        self.mu = {}
        rojo = lambda R, s: np.argsort((R['c0'] * c_(1, -.5, -.5)).sum(1) + 26 * np.random.default_rng(s).standard_normal(len(R['cnt'])))
        for k, D in met.items():
            i = np.nonzero(g == k)[0]
            A = MO.toma(S, i)
            D = EL.limpio(D)
            u = CA.Muda(A, D, 0.0, .5, arco=(.05, .20, .24, .16)[k], seed=90 + k, pronto=(0, 2.3, 2.6, 2.0)[k], bandada=(.5, .22, .22, .35)[k],
                        pareja=(rojo(A, 1), rojo(D, 2)) if k == 2 else 'curva')        # la pastora, color a color: la blusa a la blusa, la piel a la piel
            u.t = hs[i][u.ia]
            zz = np.random.default_rng(k).random(len(u.t))
            yb = MO.centro(D)[u.ib, 1]
            alto = np.clip((SH2 - yb) / 165, 0, 1)                               # se posan de los pies a la cabeza
            u.d = {0: .34 + .10 * zz, 1: np.maximum(80.80 + .32 * alto + .18 * zz - u.t, .35), 2: np.maximum(80.86 + .34 * alto + .13 * zz - u.t, .35), 3: .55 + .30 * zz}[k]
            self.mu[k] = u
        self.hierba = MO.Quieta(EL.limpio(H), self.mu[3].posada(len(H['cnt'])), 1e-3)
        self.br = self.briznas()

    @staticmethod
    def tramos_linea():
        """la orilla nueva, partida en trechos: donde se posa la seda"""
        r = np.random.default_rng(44)
        n = 1500
        x, l = r.uniform(-40, 1960, n), r.uniform(26, 120, n)
        e = np.linspace(-1, 1, 6)[None]
        P = np.stack([x[:, None] + l[:, None] * e, SH2 + r.normal(0, 1.5, (n, 1)) + .6 * np.sin((x[:, None] + l[:, None] * e) / 210)], -1)
        return MO.registro(P.astype(F32), r.uniform(1.6, 2.8, n), np.clip(c_(238, 240, 242) * r.uniform(.88, 1.03, (n, 1)), 0, 255), seco=.34, seed=44)

    @staticmethod
    def briznas():
        """la hierba del borde, por delante de los pies"""
        r = np.random.default_rng(21)
        n = 620
        x = np.sort(r.uniform(-10, 1930, n))
        k = r.random(n) < .35 + .65 * (np.sin(x / 74) * np.sin(x / 31 + 2) > .05)
        x = x[k]
        n = len(x)
        a = r.uniform(4, 11, n)
        v = r.normal(.18, .35, n)
        e = np.linspace(0, 1, 4)[None]
        P = np.stack([x[:, None] + (a * v)[:, None] * e ** 1.6, SH2 - 1 + r.uniform(-3, 1, (n, 1)) - a[:, None] * e], -1)
        return MO.registro(P.astype(F32), r.uniform(1.2, 2.2, n), mix(c_(122, 116, 70), c_(214, 194, 132), r.random((n, 1))), seco=.30, seed=21)

    # -------------------------------------------------------------- la gente de la orilla
    @staticmethod
    def fase(t):
        """segundos de andar: arrancan sin tirón"""
        q = np.maximum(t - ANDAN, 0.0)
        return float(np.where(q < .7, q * q / 1.4, q - .35))

    def andan(self, f):
        """f: segundos andados → registros en pantalla"""
        av = VEL * np.cos(np.radians(12.0)) * PXM * f
        return dict(yak2=apaga(self.fi['yak2'].en((f + 1.05) % 2.1, SITIO['yak2'] + av, SH2 - 13)), yak=apaga(self.fi['yak'].en((f + .2) % 2.1, SITIO['yak'] + av, SH2 - 8)),
                    ella=self.fi['ella'].en(1.75 + (f + .30) % 1.75, SITIO['ella'] + av, SH2 - 5))

    def ronzal(self, C, f, k=1.0):
        """de la mano al morro, flojo"""
        av = VEL * np.cos(np.radians(12.0)) * PXM * f
        a = c_(SITIO['ella'] + av + 30, SH2 - 5 - 101)
        b = c_(SITIO['yak'] + av + 128, SH2 - 8 - 78 + 2.0 * np.sin(4 * np.pi * (f + .2) / 2.1))
        e = np.linspace(0, 1, 12)[:, None]
        P = a * (1 - e) + b * e
        P[:, 1] += 26 * 4 * (e * (1 - e))[:, 0] + 2 * np.sin(2.2 * f)
        return da(C, MO.registro(P[None].astype(F32), 1.9, (206, 190, 158), seco=.22, seed=3), np.array([k], F32))

    def sombra(self, C, xs, k=1.0):
        """larga y hacia la izquierda, sobre la hierba: el sol está bajo y a la derecha. Cada pata da la suya y todas se juntan en la del cuerpo"""
        for j, (x, pies, l, h) in enumerate(xs):
            r = np.random.default_rng(60 + j)
            o = []
            for p in pies:                                                       # la raya fina de cada pata, desde donde pisa
                n = 3
                e = np.linspace(0, 1, 7)[None]
                L = l * r.uniform(.34, .52, (n, 1)) * k
                P = np.stack([x + p - L * e, SH2 - h + r.uniform(-1.5, 2.0, (n, 1)) - 5.5 * e + .8 * np.sin(5 * e + r.uniform(0, 6, (n, 1)))], -1)
                o.append(MO.registro(P.astype(F32), r.uniform(1.8, 3.4, n), c_(112, 106, 84) * r.uniform(.9, 1.12, (n, 1)), seco=.40, seed=70 + j))
            n = 16                                                              # y la del cuerpo, más allá, que se deshilacha
            e = np.linspace(0, 1, 7)[None]
            u = r.random((n, 1))
            a, b = x + min(pies) - l * (.10 + .20 * u) * k, x + min(pies) - l * (.62 + .50 * r.random((n, 1))) * k
            P = np.stack([a + (b - a) * e, SH2 - h - 6.5 + 7.5 * (r.random((n, 1)) - .5) * (1 - .3 * e) - 3.0 * e + .9 * np.sin(4 * e + r.uniform(0, 6, (n, 1)))], -1)
            o.append(MO.registro(P.astype(F32), r.uniform(1.6, 3.8, n), c_(116, 108, 86) * r.uniform(.88, 1.12, (n, 1)), seco=.46, seed=80 + j))
            da(C, MO.junta(*o))
        return C

    # -------------------------------------------------------------- pintar
    def lienzo(self, t):
        self.noche.fija(self.C, t)
        if t < DEJA:
            C = self.C.copy()
            self.noche.vivos(C, t)
            return self.de_noche(C, t)
        self.amanece()
        if not hasattr(self, 'sellada'):                                        # el agua de noche se queda como estaba: encima viene el día
            self.sellada = True
            self.lb.pinta(self.C, self.lb.colores(DEJA, self.tn, .8))
        if t >= self.tapada and self.tapa is not None:                          # ya no se ve nada de ella: debajo sigue
            MO.seca([self.cielo], self.C, self.tapada)
            da(self.C, self.tapa.R)
            self.tapa = None
        MO.seca([self.cielo], self.C, t)
        C = self.C.copy()
        self.cielo.vivos(C, t)
        return self.de_dia(C, t)

    def estrellas(self, C, t):
        k = np.clip((t - self.te) / .5, 0, 1)
        if t > DEJA:                                                            # hasta que la mano del día llega a cada una
            k = k * np.clip((79.98 + .92 * ((SH2 - self.est[1]) / SH2) ** .9 - t) / .12, 0, 1)
        if k.max() > 0:
            i = np.nonzero(k > 0)[0]
            NO.pon_estrellas(C, tuple(q[i] for q in self.est), t, k[i])
        return C

    def de_noche(self, C, t):
        lb = self.lb
        if t < self.tb.max() + .14:
            D = C[:OR * SS].copy()
            self.ln.pinta(C, self.ln.colores(t, self.rn, .9))
            p = np.clip((t - self.tb) / .12, 0, 1)
            j = np.nonzero(p > 0)[0]
            if len(j):
                lb.pinta(C, lb.colores(t, self.tn, .8), prog=p.astype(F32), sel=j)
            CA.tapa_borde(C, D)
        else:
            lb.pinta(C, lb.colores(t, self.tn, .8))
        self.estrellas(C, t)
        if t < SEDA:                                                            # la línea, hasta que toda ella es seda
            CA.orilla(C, t=t, k=1 + .5 * float(suave(72.1, 72.7, t)))
            if t < 74.1:
                hilos(C, t)
        if t > 72.2:
            R, p = self.mujer.pintandose(t)
            if R is not None:
                da(C, R, p)
        return C

    def de_dia(self, C, t):
        W, mu = self.mujer, self.mu
        self.estrellas(C, t) if t < 81.2 else None
        # ---------------------------------------- el agua nueva, y el monte que sale de ella
        lf = self.lf
        X = lf.colores(t, self.rf, .75)
        D = C[(SH2 - 24) * SS:SH2 * SS].copy()
        if t < self.tf.max() + .12:
            p = np.clip((t - self.tf) / .10, 0, 1)
            j = self.sf[p[self.sf] > 0]
            if len(j):
                lf.ag.pinta(C, X[0], X[1], prog=p.astype(F32), sel=j, dy=SH2)
        else:
            lf.ag.pinta(C, X[0], X[1], sel=self.sf, dy=SH2)
        C[(SH2 - 24) * SS:SH2 * SS] = D
        if t < self.monte.fin[-1] + .05:
            self.monte.i = 0
            self.monte.vivos(C, t)
            da(C, self.sube.en(t, True))
        else:
            self.monte.i = 0
            self.monte.vivos(C, t)
        # ---------------------------------------- la hierba y los que andan
        self.hierba.i = 0
        self.hierba.vivos(C, t)
        k = float(suave(JUNTA - .3, JUNTA + .5, t))
        f = self.fase(t)
        av = VEL * np.cos(np.radians(12.0)) * PXM * f
        if k > 0:
            self.sombra(C, [(SITIO['yak2'] + av, (-78, -40, 42, 66), 230, 12), (SITIO['yak'] + av, (-80, -42, 44, 68), 240, 8), (SITIO['ella'] + av, (-14, 12), 210, 6)], k)
        if t >= JUNTA:
            G = self.andan(f)
            L = [G['yak2'], G['yak'], G['ella']]
            da(C, L[0]); da(C, L[1])
            self.ronzal(C, f, float(suave(JUNTA, JUNTA + .5, t)))
            da(C, L[2])
        else:                                                                    # las que ya han llegado, quietas y en su orden
            for q in (1, 2):
                R = mu[q].en(t)
                i = np.nonzero(t >= mu[q].t + mu[q].d)[0]
                da(C, MO.toma(R, i)) if len(i) else None
        if t > JUNTA - .4:
            q = np.clip((t - JUNTA + .4 - .5 * np.arange(len(self.br['cnt'])) / len(self.br['cnt'])) / .2, 0, 1).astype(F32)
            i = np.nonzero(q > 0)[0]
            da(C, MO.toma(self.br, i), q[i]) if len(i) else None
        # ---------------------------------------- y en el agua, lo mismo
        if t >= JUNTA:
            for R in L:
                q = EL.al_agua(R, t, y0=float(SH2), viento=.75, azul=(22, 48, 104), k=.30)
                u = float(suave(JUNTA, JUNTA + .6, t))
                if u < 1:
                    q, p = EL.crece(q, u)
                    da(C, q, p) if len(p) else None
                else:
                    da(C, q)
        self.linea(C, t)
        # ---------------------------------------- la mujer, mientras queda algo de ella
        if self.tapa is not None:
            R = W.en(t)
            i = np.nonzero(W.marcha(R) > t)[0]
            if len(i):
                da(C, MO.toma(R, i))
            self.tapa.i = 0
            self.tapa.vivos(C, t)
        for q in (3, 1, 2, 0):
            da(C, mu[q].en(t, True))
        return C

    def linea(self, C, t):
        """la seda ya es la orilla"""
        u = self.mu[0]
        if t < u.fin + .02 or t < DEJA + .75:
            R = u.en(t)
            i = np.nonzero(t >= u.t + u.d)[0]
            if len(i):
                da(C, MO.toma(R, i))
        if t > DEJA + .60:
            CA.orilla(C, t=t, y=SH2, k=float(suave(DEJA + .60, DEJA + .9, t)))
        return C
