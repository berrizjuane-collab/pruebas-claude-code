"""esc_noche.py — 25,3–45,3 s. Un solo plano: el bidón cae boca abajo y suena; cada golpe enciende a alguien; las chispas suben y son estrellas; y la
montaña que descansaba detrás amanece a hombros del mismo hombre.
"""
import os

import cv2
import numpy as np

import andar as AN
import arreglo as AR
import camaras as CM
import capas as CA
import fondos as FO
import guion as GU
import motor as MO
import muneco as MU
import piel as PI
import raster as RA
from base import F32, blur, lum, mix, smooth
from capas import SS, Suelo, Tela, c_, camara, figura, suave
from pintor import dibuja
from tomas import TOMAS

P = GU.PASO
s_ = lambda n: n * P                                         # la hora del paso n
A = s_(38)
#        los golpes de la partitura: (paso, cuál): hondo, canto, seco
G1 = [(0, 'h'), (.5, 'c'), (.75, 'c'), (1, 's'), (1.5, 'h'), (2, 'h'), (2.5, 'c'), (3, 's'), (3.25, 'c'), (3.5, 'c'), (3.75, 'c')]
GOLPES = [(38, 'h'), (39, 'h'), (39.5, 'c'), (39.75, 'c')] + [(40 + 4 * c + u, m) for c in range(3) for u, m in G1] + [(52, 'h')]
DER = np.array([s_(u) for u, m in GOLPES if m != 'c'])
IZQ = np.array([s_(u) for u, m in GOLPES if m == 'c'] + [s_(52)])
PALMAS = np.array([s_(40 + k) for k in range(1, 12)] + [s_(48 + u) for u in (.5, 1.5, 2.5, 3.5)] + [s_(52)])
PALMAS.sort()
#        cuándo se ilumina cada uno
ENTRA = dict(toca=A, canta=s_(40), joven=s_(41), ancho=s_(42), quinto=s_(43))
FUERZA = {'h': 1.0, 's': .75, 'c': .35}


def llama(t):
    """cuánta lumbre hay: cada golpe la aviva, y después del último se va apagando"""
    e = sum(FUERZA[m] * np.exp(-(t - s_(u)) / .16) for u, m in GOLPES if 0 <= t - s_(u) < 1.0)
    b = .80 + .07 * np.sin(t * 9.1) + .05 * np.sin(t * 15.7 + 1) + .04 * np.sin(t * 23.3 + 2)
    fin = 1 - .97 * suave(CM.D0 + .15, CM.D0 + 1.75, t)
    return float((b * suave(A - .06, A + .16, t) * (.62 + .38 * suave(A, s_(40), t)) + .30 * min(e, 1.4)) * fin)


def vacio():
    """el campamento antes del primer golpe, sin nadie → lienzo"""
    n = object.__new__(Noche)
    n.tela, n.suelo = Tela(n.cW, n.cH, MO.registro(np.zeros((1, 2, 2), F32), 1.0, c_(0, 0, 0)), np.array([1e9]), base=n.fondo_noche(n.cW, n.cH)), Suelo(sol='t')
    cam = Noche.cam_(A)[0]
    C = n.lejos(cam, A)
    n.lumbre(C, cam, A, 0.0, None)
    return C.astype(F32)


def enlace():
    """la última noche de la caravana es ya la primera del corro: el mismo cielo y el mismo suelo, a pinceladas → registro"""
    if not os.path.exists(MO.CACHE + 'v_enlace.npz'):
        cam = Noche.cam_(A)[0]
        T = MO.reduce2(vacio()).astype(F32)
        R, L = FO.pinta(T, np.where(np.arange(1080)[:, None] < cam.cy, 0, 5).astype(np.uint8) * np.ones((1, 1920), np.uint8), np.zeros((1080, 1920), F32) + .03, seed=77, mano=[(44, 60, None), (24, 46, 7), (11, 38, 9)], base=T * .8)
        FO.guarda('enlace', R, L)
    return FO.trazos('enlace')


class Vuelo:
    """el bidón que salta de una espalda, crece, da media vuelta y cae boca abajo justo en el primer golpe"""
    SALE = s_(37)

    def __init__(self):
        f = TOMAS + 'tambor'
        self.ok = os.path.exists(f + '_t.npz')
        if not self.ok:
            return
        self.A = AN.Rigida([(0, *AN.lee(f), (np.eye(3), np.zeros(3)))])
        self.A.T = lambda t: (np.eye(3), np.zeros(3))
        o, m, f_, hor, cx = CM.noche(A)
        oo, mm = CM.desde('toca', o, m)
        self.cam = camara(oo, f_, hor, cx, oo + mm)
        self.reg = self.A.en(0.0, self.cam)[0]
        p = self.cam.pon(self.A.malla(0.0)[2][::7])
        self.c = .5 * (p[:, :2].min(0) + p[:, :2].max(0))
        self.h = np.ptp(p[:, 1])

    def pon(self, C, c0, h0, t, dia):
        """c0, h0: dónde va en la espalda y cuánto mide; dia: el color que lleva allí"""
        u = float(np.clip((t - self.SALE) / (A - self.SALE), 0, 1))
        c = c0 + (self.c - c0) * u + (0, -430 * 4 * u * (1 - u))
        k = np.exp(np.log(h0 / self.h) * (1 - u ** 1.7))
        g = np.pi * (1 - u ** .85)
        R = np.array(((np.cos(g), -np.sin(g)), (np.sin(g), np.cos(g))), F32)
        q = self.reg['w0'] * k > .85
        r = MO.toma(self.reg, q)
        r['P'] = ((r['P'] - self.c) @ R.T * k + c).astype(F32)
        r['w0'] = r['w1'] = np.maximum(r['w0'] * k, 1.4).astype(F32)
        l = (.24 + .80 * llama(max(t, A)))
        r['c0'] = r['c1'] = np.clip(r['c0'] * mix(c_(*dia) * c_(.62, .90, 1.7), c_(1, 1, 1) * .42, smooth(.0, .8, u)), 0, 255).astype(F32)
        CA.da(C, r)


CUESTA = np.tan(np.radians(33))                                               # la ladera en la que se posó a los de 1956


class Cuesta(AN.Banda):
    """quien sube, con los pies y el piolet en la pendiente que de verdad tiene debajo"""
    pend = CUESTA

    def malla(self, t):
        k, u, V = super().malla(t)
        V = V.copy()
        h = V[:, 1] + V[:, 0] * CUESTA                                            # altura sobre la ladera
        V[:, 1] += V[:, 0] * (CUESTA - self.pend) * np.clip(1.25 - h / .95, 0, 1)
        return k, u, V


class Noche:
    nombre = 'bidones'

    def __init__(self):
        self.tela, self.gente = self.cielo(), {}
        self.suelo = Suelo(sol='t')
        self.monta_()
        self.siembra()
        self.vuelo = Vuelo()
        for q in CM.SITIOS:
            fa = dict(toca=('aa', 'ab', 'ba', 'aac', 'aa_c', 'ab_c'), canta=('calla', 'canta', 'calla_c')).get(q, ('abre', 'cierra', 'abre_c'))
            if all(os.path.exists(f'{TOMAS}cor_{q}_{p}_t.npz') for p in fa) and q[0] in os.environ.get('G2_SOLO', 'tcjaq'):
                self.gente[q] = self.uno(q)

    # ---------------------------------------------------------------- lo de lejos
    cW, cH, chor = 2300, 2150, 1640                                            # el lienzo del cielo y dónde cae en él el horizonte

    def mira_(self, alba):
        """lo que el pintor mira: abajo, las montañas del último campamento; arriba, el cielo. De noche o al amanecer → T, regiones"""
        f = f'{MO.CACHE}T_campamento{"_alba" if alba else ""}.npz'
        W, H = self.cW, self.cH
        if not os.path.exists(f):
            import valle as VA
            T, reg, ru, D = VA.vista('d8a' if alba else 'd8')
            N = T if alba else FO.de_noche(T, reg)
            k = .34
            n = cv2.resize(N, None, fx=W / N.shape[1], fy=k * 1.15, interpolation=cv2.INTER_AREA)
            g = cv2.resize(reg, (n.shape[1], n.shape[0]), interpolation=cv2.INTER_NEAREST)
            y0 = self.chor - int(690 * k * 1.15)
            y = np.arange(H, dtype=F32)[:, None] / self.chor
            r = np.random.default_rng(3)
            nube = blur(r.standard_normal((H, W), F32), 60, 26)
            nube /= nube.std()
            xx = np.arange(W, dtype=F32)[None] / W
            if alba:
                c = np.clip(y, 0, 1)
                C = np.stack([np.interp(c, (0, .30, .58, .78, .90, 1), q) for q in ((44, 74, 132, 214, 250, 255), (70, 104, 154, 180, 194, 206), (160, 186, 210, 194, 158, 150))], -1).astype(F32) * np.ones((H, W, 1), F32)
                C = C + (np.array((26, 6, -20), F32) * (xx[..., None] - .5) * 1.6) * np.clip(y * 1.5 - .4, 0, 1)[..., None]
                be = np.clip(blur(r.standard_normal((H, W), F32), 170, 9) * 9 - .30, 0, 1) * np.exp(-((y - .70) / .17) ** 2)
                C = mix(C, c_(255, 206, 178) * np.ones_like(C), np.clip(be, 0, .85)[..., None])       # cuatro nubes de hilo, ya con sol
            else:
                via = np.exp(-(((y - .52) + .55 * (xx - .55)) / .13) ** 2) * (1 + .28 * nube)              # la Vía Láctea, de sesgo
                C = mix(c_(8, 11, 33), c_(24, 34, 80), (np.clip(y, 0, 1) ** 1.7)[..., None]) * np.ones((H, W, 1), F32) + c_(26, 30, 48) * np.clip(via, 0, 1.4)[..., None] * .75 + c_(4, 5, 10) * nube[..., None]
            R_ = np.zeros((H, W), np.uint8)
            m = min(n.shape[0], H - y0)
            tierra = blur((g[:m] > 1).astype(F32), 1.0)[..., None]
            C[y0:y0 + m] = C[y0:y0 + m] * (1 - tierra) + n[:m] * tierra
            R_[y0:y0 + m] = np.where(g[:m] > 1, g[:m], 0)
            C[y0 + m:], R_[y0 + m:] = (c_(120, 104, 122) if alba else c_(13, 17, 40)), 5
            np.savez(f, T=np.clip(C, 0, 255).astype(np.uint8), R=R_)
        d = np.load(f)
        return d['T'].astype(F32), d['R']

    def cielo(self):
        W, H = self.cW, self.cH
        T, R_ = self.mira_(False)
        if not os.path.exists(MO.CACHE + 'v_campamento.npz'):
            R, L = FO.pinta(T, R_, np.zeros((H, W), F32) + .22, seed=41, mano=[(30, 60, None), (15, 46, 5), (8, 38, 4.5), (4.6, 32, 4)], base=FO.lienzo(W, H, (16, 21, 50)))
            FO.guarda('campamento', R, L)
        self.R = FO.trazos('campamento')
        c = MO.centro(self.R)
        r = np.random.default_rng(8)
        fa = np.array([0, 0, .05, .12, .2])[np.minimum(self.R['fase'], 4)]
        # abajo se pinta cuando contestan todos, de la lumbre hacia fuera; el cielo alto, cuando la mirada sube
        d = np.hypot(c[:, 0] - 1000, (c[:, 1] - self.chor) * 1.3)
        h = s_(43.4) + d / 2300 + fa + r.random(len(d)) * .10
        # el amanecer: las mismas pinceladas, otra vez, con el color de la mañana. La luz sale por la derecha y sube
        A_, _ = self.mira_(True)
        i, j = np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)
        Ra = dict(self.R)
        Ra['c0'] = np.clip(A_[i, j] + (self.R['c0'] - T[i, j]) * 1.5, 0, 255).astype(F32)
        Ra['c1'] = Ra['c0']
        ha = 37.4 + np.abs(self.chor - 60 - c[:, 1]) / 1640 * 5.2 + (1 - c[:, 0] / W) * 1.5 + 2.2 * fa + r.random(len(d)) * .9
        return Tela(W, H, MO.junta(self.R, Ra), np.r_[h, ha].astype(float), np.r_[np.full(len(h), .12), np.full(len(h), .20)], base=self.fondo_noche(W, H))

    @staticmethod
    def fondo_noche(W, H):
        """lo que deja la última noche de la caravana: brochazos oscuros"""
        return FO.lienzo(W, H, (13, 17, 40), 23)

    def corre(self, cam):
        """qué trozo del lienzo del cielo se ve desde esta cámara: su esquina"""
        a = np.arctan2(cam.M[0, 2], -cam.M[2, 2])                       # al girar, el cielo se desliza
        return self.cW / 2 - cam.cx + np.clip(a * 1850 * .35, -60, 180), self.chor - cam.cy

    def lejos(self, cam, t):
        D = self.tela.en(t)
        x0, y0 = (q * SS for q in self.corre(cam))
        M = np.array([[1, 0, x0], [0, 1, y0]], np.float64)
        return cv2.warpAffine(D, M, (1920 * SS, 1080 * SS), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(F32)

    # ---------------------------------------------------------------- la gente
    def uno(self, q):
        L = lambda n: AN.lee(f'{TOMAS}cor_{q}_{n}')
        V = lambda n: MU.V_(f'{TOMAS}cor_{q}_{n}')
        I = MU.injerta
        if q == 'toca':
            aa, ab, ba, ac = (L(n) for n in ('aa', 'ab', 'ba', 'aac'))
            ca = {'aa': aa, 'ab': I(aa, ab), 'ba': I(aa, ba), 'dos': I(aa, ab, ba), 'aac': I(aa, ac), 'abc': I(aa, ab, ac), 'bac': I(aa, ba, ac), 'dosc': I(aa, ab, ba, ac)}
            cer = I(L('aa_c'), aa)
            ca.update(aa_c=cer, ab_c=I(cer, L('ab_c'), ab))
            po = {n: V(n) for n in ('aa', 'ab', 'ba', 'aac')}
            # de cerca, los dos primeros golpes; luego, cada golpe trae su mano
            fi = [(A - .3, 'ab_c'), (A + .16, 'aa_c'), (s_(39) - .11, 'aa_c'), (s_(39), 'ab_c')]
            fi += self.golpes_([(u, 'ab' if u in DER else 'ba') for u in np.union1d(DER, IZQ) if u > s_(39.2)], s_(52.9))
            mz = lambda t: dict(ab=MU.golpea(t, DER), ba=MU.golpea(t, IZQ, .10, .13, .92), aac=self.boca(t, 'coro'))
        elif q == 'canta':
            ca = {n: self.mayor(*L(n)) for n in ('calla', 'canta', 'calla_c')}
            ca['calla_c'] = I(ca['calla'], ca['calla_c'], umbral=.012)
            po = {n: V(n) for n in ('calla', 'canta', 'calla_c')}
            fi = [(s_(39.4), 'canta'), (s_(44.4), 'canta'), (s_(44.9), 'calla_c'), (s_(51.6), 'calla_c'), (s_(52.4), 'calla')]
            alza = lambda t: suave(s_(39.2), s_(40.0), t) * (1 - suave(s_(43.9), s_(45.0), t))
            mz = lambda t: dict(canta=alza(t), calla_c=max(0.0, self.boca(t, 'coro') if t > s_(43.9) else self.boca(t, 'solo') - alza(t)))
        else:
            ab, ci, ac = (L(n) for n in ('abre', 'cierra', 'abre_c'))
            if q == 'ancho':                                                    # va sentado en una caja
                ab, ci, ac = (AR.tabla_lisa(*x) for x in (ab, ci, ac))
            ca = {'abre': ab, 'cierra': I(ab, ci), 'abre_c': I(ab, ac), 'cierra_c': I(ab, ci, ac)}
            po = {n: V(n) for n in ('abre', 'cierra', 'abre_c')}
            r = np.random.default_rng(len(q))
            pal = PALMAS + r.normal(0, .010, len(PALMAS))
            fi = self.golpes_([(u, 'cierra') for u in pal if u > ENTRA[q] - .1], s_(52.9), 'abre')
            mz = lambda t: dict(cierra=MU.golpea(t, pal, .15, .20), abre_c=self.boca(t, 'coro'))
        M = MU.Muneco(ca, fi, po, mz)
        M.imprime = True
        R, p = CM.sitio(q)
        c0 = (M.B0.mean(0) @ R.T) + p
        return dict(M=M, R=R, p=p, z=c0[2])

    @staticmethod
    def golpes_(g, fin, base='aa'):
        """la fila de claves: en cada golpe, la mano abajo; entre golpe y golpe, arriba. Mientras cantan todos, con la boca abierta"""
        co = lambda t, n: n + 'c' if base == 'aa' and s_(43.95) < t < s_(52.7) and n != 'dos' or base == 'aa' and n == 'dos' else n + '_c' if s_(43.95) < t < s_(52.7) else n
        g = sorted(g)
        o = [(g[0][0] - .25, co(g[0][0] - .25, base))]
        for k, (u, n) in enumerate(g):
            if base == 'aa' and abs(u - s_(52)) < .01:
                n = 'dos'
            if o[-1][0] < u - .001:
                o.append((u, co(u, n)))
            sig = g[k + 1][0] if k + 1 < len(g) else fin
            if sig - u > .22:
                o.append(((u + sig) / 2 if sig - u < .7 else u + .24, co((u + sig) / 2, base)))
                if sig - u >= .7:
                    o.append((sig - .2, co(sig - .2, base)))
        return o

    @staticmethod
    def mayor(m, z):
        """el que canta es el mayor: barba blanca, y la bufanda de otro color para que no se confundan"""
        de = MU.de_quien(m, z)
        c = z['col'].copy()
        b = np.char.startswith(de, 'piel') & (c[:, 0] - c[:, 2] < .52 * c[:, 0] + 4)
        c[b] = np.clip(c[b] * 1.42 + 14, 0, 255)
        q = de == 'bufanda'
        c[q] = c[q] * c_(.66, .30, .30)
        return m, dict(z, col=c)

    @staticmethod
    def boca(t, quien):
        """cuánto se abre: con cada nota de la partitura"""
        from musica import A_, B_, FA3, canta
        if quien == 'solo':
            n = [(a, d) for a, d, m in canta(B_[:5], 40)]
        else:
            n = [(a, d) for a, d, m in canta(B_[5:8] + [(FA3, 2)], 44)] + [(s_(48 + u), d * P) for u, d in ((0, 1), (1, .5), (1.5, .5), (2, 1), (3, 1), (4, 1.6))]
        w = 0.0
        for a, d in n:
            w = max(w, float(np.clip((t - a + .05) / .09, 0, 1) * np.clip((a + d + .02 - t) / .12, 0, 1)) * (.72 + .28 * min(d / P, 1)))
        return w

    # ---------------------------------------------------------------- la lumbre
    def fuego(self, C, cam, t, L):
        """lenguas de fuego: cada una nace en la leña, sube, se estrecha y se rompe"""
        if L < .03:
            return
        s = cam.pon(CM.FUEGO[None] + (0, .02, 0))[0]
        if s[2] < .25:
            return
        k = cam.f / s[2]
        r = np.random.default_rng(17)
        n = 330
        T0, vi, fa, x0 = r.random(n), r.uniform(.26, .55, n), r.random(n) * 6.28, np.clip(r.normal(0, .50, n), -1.15, 1.15)
        e = (t / vi + T0) % 1.0
        ci = np.floor(t / vi + T0)
        h = np.modf(np.sin((np.arange(n) + 1) * 12.9898 + ci * 78.233) * 43758.5453)[0]
        x = (x0 * .80 + .30 * h) * .20                                         # de qué rama sale
        lengua = .60 + .40 * np.sin(x * 34 + t * 2.3) * np.cos(x * 13 - t * 1.7)         # el fuego se parte en lenguas que se van corriendo
        alto = (.10 + .36 * np.abs(h) ** 1.4) * np.clip(1.05 - .62 * np.abs(x0), .2, 1) * (.42 + .70 * min(L, 1.3)) * lengua
        u = np.linspace(0, 1, 6)[None]
        la = (.050 + .110 * r.random(n))[:, None] * (.60 + .55 * L) * (1 - .45 * e[:, None])
        y = e[:, None] * alto[:, None] + u * la
        on = .034 * np.sin(y * 15 - t * 13 + fa[:, None] * .35 + x[:, None] * 9) * np.clip(y / .22, 0, 1.4)
        Q = np.stack([s[0] + (x[:, None] * (1 - .60 * np.clip(y / .42, 0, 1)) + on) * k, s[1] - y * k], -1)
        w = .030 * k * (1 - .72 * e) * (.62 + .45 * L) * r.uniform(.35, 1.10, n)
        ca = np.clip(1.10 - 1.20 * e - .42 * np.abs(x0) + .22 * h, 0, 1)[:, None]
        pa = lambda ca: mix(mix(c_(122, 30, 20), c_(236, 112, 30), np.clip(ca * 2, 0, 1)), c_(255, 222, 140), np.clip(ca * 2 - 1, 0, 1))
        i = np.argsort(ca[:, 0])
        g = MO.registro(Q[i], np.clip(w[i], 1.6, 60), pa(ca[i]), (r.integers(0, 2 ** 30, n)[i] + ci[i].astype(int) * 7919).astype(np.uint32), .42)
        g['w1'] = np.clip(g['w0'] * .16, .8, 9).astype(F32)                     # acaban en punta, y la punta es más roja
        g['c1'] = pa(np.clip(ca[i] - .42, 0, 1)).astype(F32)
        CA.da(C, g)
        # la leña
        for j, (a, b, c) in enumerate(((-.20, .06, .035), (-.02, -.05, .030), (.14, .05, .034))):
            q = np.linspace(-1, 1, 5)
            co, si = np.cos(.5 * (j - 1)), np.sin(.5 * (j - 1))
            for g in range(5):
                o = (g - 2) * .012
                X = CM.FUEGO + np.stack([a * .5 + q * .20 * co, .035 + o + .03 * q * (j - 1), b + q * .10 * si], -1)
                Z = cam.pon(X)[None, :, :2]
                CA.da(C, MO.registro(Z, max(1.5, .016 * k), mix(c_(34, 22, 24), c_(214, 84, 26), np.clip(.25 + .5 * L * (g < 2), 0, 1)), np.array([900 + j * 9 + g], np.uint32), .4))

    def lumbre(self, C, cam, t, L, sombra):
        """el suelo: la luz se va perdiendo con la distancia, y la gente echa su sombra hacia fuera"""
        su, F = self.suelo, CM.FUEGO
        out = []
        for b in su.b[:3][::-1]:
            Lb, (d0, d1) = b['L'], b['d']
            for i, j in su._copias(Lb, 0.0, cam, d1):
                x, z = b['x'] + i, b['z'] + j
                d = np.hypot(x - cam.o[0], z - cam.o[2])
                s = cam.pon(np.stack([x, np.full(len(x), su.y), z], -1))
                k = np.nonzero((d > d0) & (d < d1) & (s[:, 2] > .3) & (s[:, 0] > -160) & (s[:, 0] < 2080) & (s[:, 1] > cam.cy) & (s[:, 1] < 1170))[0]
                if not len(k):
                    continue
                th = b['a'][k]
                co, se, e, cu = np.cos(th)[:, None], np.sin(th)[:, None], b['e'][k], b['cu'][k]
                Q = cam.pon(np.stack([x[k][:, None] + e * co - cu * se, np.full(e.shape, su.y), z[k][:, None] + e * se + cu * co], -1))
                inc = np.clip((cam.o[1] - su.y) / s[k, 2], .08, 1.0)
                w = np.clip(b['w'][k] * cam.f / s[k, 2] * (.26 + .74 * inc), 1.5, 70)
                out.append(dict(P=Q[..., :2], w=w, z=s[k, 2], r=np.hypot(x[k] - F[0], z[k] - F[2]), gx=x[k], gz=z[k], va=b['va'][k], hi=smooth(.2, .9, b['hi'][k]), sem=b['sem'][k], x=s[k, 0], y=s[k, 1]))
        if not out:
            return
        o = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
        so = su._en(sombra, o['x'], o['y'], 2) if sombra is not None else 0
        li = L * .62 / (o['r'] ** 2 + .42) * (1 - .86 * so)
        for (px, pz), e in getattr(self, 'pisan', []):                          # donde alguien se sienta, el suelo se oscurece
            d2 = ((o['gx'] - px) ** 2 + (o['gz'] - pz) ** 2) / e ** 2
            li = li * (1 - .80 * np.exp(-d2 * d2))
        li = np.clip(li * (1 + .30 * o['va']), 0, 1.15)[:, None]
        fr = mix(c_(17, 21, 44), c_(38, 47, 84), o['hi'][:, None]) * (1 + .16 * o['va'][:, None])
        ca = mix(mix(c_(120, 58, 30), c_(214, 132, 66), li), c_(250, 206, 142), o['hi'][:, None] * .35 * li)
        col = mix(fr, ca, np.clip(li * 1.35, 0, 1))
        if t > 40.5:                                                          # la mañana llega también al suelo
            v = smooth(41.3, 43.6, t + .5 * o['va'] * .4 + (o['x'] / 1920 - .5) * .6)[:, None]
            di = mix(mix(c_(96, 88, 112), c_(168, 150, 164), np.clip(.5 + .28 * o['va'], 0, 1)[:, None]), c_(236, 214, 206), o['hi'][:, None] * .8)
            di = mix(di, c_(236, 196, 172), (1 - np.exp(-o['z'] / 60.0))[:, None])
            col = mix(col, di, v)
        i = np.argsort(-o['z'], kind='stable')
        CA.da(C, MO.registro(o['P'][i], o['w'][i], np.clip(col[i], 0, 255), o['sem'][i], .55))

    @staticmethod
    def sombra(cam, V, F, luz, y=-.832, salto=6, lejos=7.0):
        """la sombra que echa alguien con la luz en un punto"""
        V = V.astype(np.float64)
        d = V - luz
        k = np.where(d[:, 1] < -.02, (y - luz[1]) / np.minimum(d[:, 1], -.02), 1e3)
        k = np.minimum(k, lejos / np.maximum(np.hypot(d[:, 0], d[:, 2]), .05))
        Q = luz + d * np.maximum(k, 1.0)[:, None]
        Q[:, 1] = y
        c2 = RA.CamaraB(cam.W // 2, cam.H // 2, cam.o, cam.mira, cam.lente, cam.corr)
        Z, T = RA.traza(c2, Q, F[::salto])
        return cv2.morphologyEx((T >= 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool)

    # ---------------------------------------------------------------- de la chispa a la estrella
    def siembra(self):
        """cada golpe suelta sus chispas, y cada chispa tiene ya su sitio en el cielo"""
        r = np.random.default_rng(23)
        n = np.array([{'h': 9, 's': 6, 'c': 3}[m] for _, m in GOLPES])
        n[-1] = 46                                                             # el último golpe
        self.sT = np.repeat([s_(u) for u, _ in GOLPES], n) + r.random(n.sum()) * .10
        N = len(self.sT)
        # sitios bien repartidos: de cada puñado de candidatos, el más lejano de los que ya están. Más, donde pasa la Vía Láctea; ninguno donde estará la montaña
        cam = self.cam_(38.6)[0]
        x0, y0 = self.corre(cam)
        tapa = None
        if 'noche' in self.monte:
            oo, mm = CM.de_carga(cam.o, cam.mira - cam.o) if hasattr(cam, 'mira') else (None, None)
            o, m, f, hor, cx = CM.noche(38.6)
            oo, mm = CM.de_carga(o, m)
            c2 = camara(oo, f, hor, cx, oo + mm)
            Z, T = RA.traza(RA.CamaraB(960, 540, c2.o, c2.mira, c2.lente, c2.corr), self.monte['noche'].malla(0)[2], self.monte['noche'].F)
            tapa = cv2.dilate((T >= 0).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        P = []
        for k in range(N):
            q = np.stack([r.uniform(x0 - 60, x0 + 1980, 26), r.uniform(330, 1440, 26)], 1)
            via = np.exp(-(((q[:, 1] / self.chor - .52) + .55 * (q[:, 0] / self.cW - .55)) / .15) ** 2)
            if tapa is not None:
                u, v = ((q[:, 0] - x0) / 2).astype(int), ((q[:, 1] - y0) / 2).astype(int)
                de = (u >= 0) & (u < 960) & (v >= 0) & (v < 540)
                fu = np.zeros(len(q), bool)
                fu[de] = tapa[v[de], u[de]]
                q, via = q[~fu], via[~fu]
            if not len(q):
                continue
            d = np.min(np.hypot(*(q[:, None] - np.array(P)[None]).transpose(2, 0, 1)), 1) if P else np.ones(len(q))
            P.append(q[np.argmax(d * (.55 + .9 * via))])
        self.sP = np.array(P)
        self.sT = self.sT[:len(P)]
        N = len(P)
        self.sD = r.uniform(2.3, 3.7, N)
        self.sM = np.clip(1.3 + 2.1 * r.power(.55, N) ** 3 * 1.4, 1.2, 4.6)                     # su brillo
        self.sF, self.sA = r.random(N) * 6.28, r.uniform(-1, 1, N)
        self.sK = np.array([(214, 224, 255), (255, 236, 206), (190, 208, 255), (255, 214, 176)], F32)[r.choice(4, N, p=(.5, .22, .2, .08))]

    def chispas(self, C, cam, t, alto):
        """alto=False: las que ya son estrellas, detrás de todo. alto=True: las que van de camino, delante"""
        e = (t - self.sT) / self.sD
        q = np.nonzero((e > 0) & ((e < .80) if alto else (e >= .80)))[0]
        if not len(q):
            return
        x0, y0 = self.corre(cam)
        S = self.sP[q] - (x0, y0)

        def donde(e_, t_):
            e_ = np.clip(e_, 0, 1)
            F = cam.pon((CM.FUEGO + (0, .30, 0))[None])[0]
            F = F[:2] if F[2] > .3 else np.array((960.0, 1300.0))
            sy, sx = 1 - (1 - e_) ** 1.9, e_ * e_ * (3 - 2 * e_)
            w = (1 - e_) * np.clip(e_ * 6, 0, 1)
            x = F[0] + self.sA[q] * 26 + (S[:, 0] - F[0]) * sx + w * (34 * np.sin(e_ * 11 + self.sF[q]) + 16 * np.sin(e_ * 27 + 2 * self.sF[q]))
            return np.stack([x, F[1] + (S[:, 1] - F[1]) * sy], -1)
        apaga = 1 - np.clip((t - (39.2 + 3.0 * (1 - self.sP[q, 1] / self.chor)) - .8 * self.sA[q]) / .7, 0, 1)          # con el día se van
        q, S, apaga, e = q[apaga > .02], S[apaga > .02], apaga[apaga > .02], e[q][apaga > .02]
        if not len(q):
            return
        a = donde(e, t)
        b = donde(e - (.016 + .016 * self.sF[q] / 6.28) / self.sD[q] * (1.0 if alto else 0), t)
        br = 1 + .22 * np.sin(t * (3.1 + 2.2 * self.sA[q]) + self.sF[q] * 3)
        u = np.clip((e - .45) / .40, 0, 1)[:, None]
        if alto:
            l = np.hypot(*(a - b).T)[:, None]
            b = a + (b - a) * np.clip(4 / np.maximum(l, .1), 1, 2.4)
            col = mix(mix(c_(255, 214, 128), c_(244, 128, 48), np.clip(e[:, None] * 3.4 - .3, 0, 1)), self.sK[q], u)
            w = (3.3 + 1.7 * self.sA[q]) * (1 - u[:, 0]) + self.sM[q] * u[:, 0]
            col = col * (.72 + .28 * np.sin(t * 21 + self.sF[q] * 5))[:, None]
            CA.da(C, MO.registro(np.stack([a, .5 * (a + b), b], 1), np.clip(w, 1.4, 6), col, (q * 77 + 5).astype(np.uint32), .15))
            return
        w = self.sM[q] * br * apaga
        th = self.sF[q]
        d = np.stack([np.cos(th), np.sin(th)], -1) * (w * .55)[:, None]
        col = self.sK[q] * (.62 + .38 * np.clip(self.sM[q] / 3, .3, 1))[:, None] * apaga[:, None] + c_(30, 40, 84) * (1 - apaga[:, None])
        CA.da(C, MO.registro(np.stack([a - d, a, a + d], 1), np.clip(w, 1.0, 6), col, (q * 77 + 5).astype(np.uint32), .10))
        g = np.nonzero(self.sM[q] > 3.0)[0]                                      # las más vivas, con su destello
        for v in ((1, 0), (0, 1)):
            z = np.array(v, F32) * (w[g] * 2.0)[:, None]
            CA.da(C, MO.registro(np.stack([a[g] - z, a[g], a[g] + z], 1), 1.1, col[g] * .85, (g * 7 + 3).astype(np.uint32), .3))

    # ---------------------------------------------------------------- la montaña que descansaba detrás
    PASEA = 43.98                                                            # echa a andar

    def monta_(self):
        """la montaña a la luz de la lumbre, de las estrellas y del sol; y quien la lleva"""
        I = (np.eye(3), np.zeros(3))
        self.monte = {}
        for l in ('f', 'noche', 'alba'):
            f = f'{TOMAS}lum_monte_{l}'
            if os.path.exists(f + '_t.npz'):
                self.monte[l] = AN.Rigida([(0, *AN.lee(f), AN.bulto(0.0))])
                self.monte[l].T = lambda t: AN.bulto(max(0.0, t - self.PASEA))
                self.monte[l].imprime = l == 'alba'                         # lo que en la toma quedó fuera del encuadre también se pinta
        if os.path.exists(TOMAS + 'lum_pila_t.npz'):
            self.pila = AN.Rigida([(0, *AN.lee(TOMAS + 'lum_pila'), I)])
            self.pila.T = lambda t: I
        else:
            self.pila = None
        self.mozo = None
        if all(os.path.exists(f'{TOMAS}lum_gente{k}_t.npz') for k in range(4)):
            self.mozo = AN.Banda({str(k): AN.lee(f'{TOMAS}lum_gente{k}') for k in range(4)}, [(0.0, '0'), (self.PASEA, '0')] + [(self.PASEA + k * AN.TC / 4, str(k % 4)) for k in range(1, 9)])
            self.mozo.imprime = True
        self.ini = None
        if all(os.path.exists(f'{TOMAS}ini_{k}_t.npz') for k in range(4)):
            self.ini = {str(k): AN.lee(f'{TOMAS}ini_{k}') for k in range(4)}
            for k in range(4):                                                  # se pintaron subiendo: se les quita lo andado
                m = self.ini[str(k)][0]
                s = .36 * (1 + k / 2)
                m['V'] = m['V'] - np.array((-s, 0, s * CUESTA), m['V'].dtype)      # en ejes de Blender: x, -z, y

    @staticmethod
    def cam_(t):
        o, m, f, hor, cx = CM.noche(t)
        w = camara(o, f, hor, cx, o + m)
        oo, mm = CM.de_carga(o, m)
        return w, camara(oo, f, hor, cx, oo + mm)

    def linea(self, c, t):
        """por qué altura de la pantalla va la luz del sol: baja de la cima a los hombros"""
        a, b = c.pon(np.array([[0, 1.70, -.60], [0, .42, -.10]]))[:, 1]
        return a, b

    def sol_(self, c, t, t0=37.75, t1=43.3):
        a, b = self.linea(c, t)

        def h(reg):
            q = MO.centro(reg)
            u = (q[:, 1] - a) / (b - a)
            return t0 + (t1 - t0) * np.clip(u, 0, 1.3) ** .82 + .36 * CA.suerte(reg) + .03 * reg['fase'] + .10 * np.sin(q[:, 0] / 61.0)
        return h

    def montana(self, C, c, t, L):
        M = self.monte
        if 'f' in M and s_(44) - .1 < t < 36.4:
            fo = c.pon(np.array([[-.5, .55, .1]]))[0]
            fin = suave(CM.D0 + .15, CM.D0 + 1.5, t)
            tin = lambda reg: reg['c0'] * (np.clip(.20 + .84 * L, 0, 1.15) * (1 - .6 * fin)) + c_(3, 4, 11)
            figura(C, M['f'], t, c, tinte=tin, hora=self.desde_(fo, s_(44.1), 1500) if t < s_(46) else None, dur=.10)
        if 'noche' in M and 34.8 < t < 44.2:
            def h(reg):
                return 34.85 + 1.35 * CA.suerte(reg) + .05 * reg['fase']
            figura(C, M['noche'], t, c, hora=h if t < 36.7 else None, dur=.16, tinte=lambda reg: reg['c0'] * 1.12 + c_(2, 3, 8))
        if 'alba' in M and t > 37.7:
            figura(C, M['alba'], t, c, hora=self.sol_(c, t) if t < 43.9 else None, dur=.16)
        if self.mozo is not None and t > 41.0:
            figura(C, self.mozo, t, c, hora=self.sol_(c, t) if t < 45.2 else None, dur=.16)

    # ---------------------------------------------------------------- 1956
    def perfil(self, c, t):
        """el filo derecho de la montaña, visto desde aquí: puntos de la cima hacia abajo, en píxeles"""
        if not hasattr(self, 'filo'):
            m = self.monte.get('noche') or self.monte.get('f')
            r = self.cam_(41.0)[1]
            c2 = RA.CamaraB(960, 540, r.o, r.mira, r.lente, r.corr)
            V, F = m.malla(41.0)[2], m.F[m.I == [n[0] for n in m.noms].index('monte')]
            Z, T = RA.traza(c2, V, F)
            a = T >= 0
            y = np.where(a.any(0), a.argmax(0), 10 ** 6).astype(float)
            i = int(np.argmin(np.where(y < 10 ** 5, y, 10 ** 5)))
            j = np.arange(i, min(i + 260, len(y)))
            j = j[y[j] < 10 ** 5]
            yy = np.clip(y[j].astype(int) + 1, 0, 539)
            t_, w = RA.baricentros(c2, V, F, T, np.stack([yy, j], -1))
            self.filo = (w[..., None] * m.V0[F[t_]]).sum(1)
        g, q = AN.bulto(max(0.0, t - self.PASEA))
        p = c.pon(self.filo @ g.T + q)[:, :2]
        p[:, 1] = blur(p[:, 1].astype(F32)[None], 1.6)[0]
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        return p, s

    ALTO = 84.0                                                              # lo que mide cada uno en la pantalla
    ARRIBA = GU.p(62)                                                       # llegan con la llegada de la melodía

    def tres(self, C, c, t):
        """tres hombres por la arista, un paso por pulso, atados a la misma cuerda"""
        if self.ini is None or t < 36.6:
            return
        p, s = self.perfil(c, t)
        x_ = lambda u: np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], -1)
        paso = .36 / 1.70 * self.ALTO
        falta = max(0.0, (self.ARRIBA - t) / P) * paso
        fr = min(t, self.ARRIBA - .02)
        nudos = []
        T3 = (c_(1.0, 1.0, 1.0), c_(.56, .74, 1.12), c_(1.18, .62, .50))
        for k in (2, 1, 0):
            u = 4 + falta + k * 50.0
            if u > s[-1] - 4:
                continue
            q = x_(np.array([u]))[0]
            g = x_(np.array([u + 12.0, max(u - 12.0, 0)]))
            pe = np.arctan2(g[0, 1] - g[1, 1], g[0, 0] - g[1, 0])                 # lo empinado que está ahí
            f_ = 3.0 * self.ALTO / 1.70 * 2.3333
            ce = np.array((0.0, -.832, 0.0))
            cam = CA.camara((0, .06, 7.0), self.ALTO / 1.70 * 7.0, q[1] + 2 - .06 * self.ALTO / 1.70, q[0], (0, .06, 6.0))              # pisan en y = 0
            ba = getattr(self, 'b56', None)
            if ba is None:
                self.b56 = ba = [Cuesta(self.ini, AN.ciclo(['0', '1', '2', '3'], 36.0, 46.0, 2 * P, desde=s_(55) + d * P)) for d in (0.0, 1.0, .5)]
            nace = 36.75 + .16 * k
            hora = (lambda reg, n=nace: n + .35 * CA.suerte(reg)) if t < nace + .6 else None
            ba[k].pend = np.tan(np.clip(pe, .15, 1.0))
            luz = suave(37.9, 39.6, t)
            tin = lambda reg, c3=T3[k]: reg['c0'] * mix(c_(.16, .20, .36), c3, luz) + c_(6, 8, 18) * (1 - luz)
            figura(C, ba[k], fr + 1e-4, cam, tinte=tin, hora=hora, ahora=t, dur=.12, k_ancho=1.25)
            nudos.append(q + (0, -.55 * self.ALTO))
        if len(nudos) == 3:
            for a, b in zip(nudos, nudos[1:]):
                v = np.linspace(0, 1, 7)[:, None]
                Q = a + (b - a) * v + np.stack([np.zeros(7), 9.0 * np.sin(np.pi * v[:, 0])], -1)
                CA.da(C, MO.registro(Q[None], 1.7, mix(c_(70, 80, 120), c_(236, 214, 178), suave(37.9, 39.6, t)), np.array([4], np.uint32), .1))

    def vivac(self, C, c, t):
        """una luz pequeña en la arista: la noche que pasaron arriba"""
        a = suave(35.9, 36.5, t) * (1 - suave(37.3, 38.0, t))
        if a < .02 or not self.monte:
            return
        p, s = self.perfil(c, t)
        u = 4 + (self.ARRIBA - s_(55)) / P * .36 / 1.70 * self.ALTO + 50.0
        q = np.array([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1]) - 5])
        r = np.random.default_rng(5)
        n = 46
        th, ra = r.random(n) * 6.28, np.sort(r.random(n) ** .8)[::-1] * 34 * (1 + .08 * np.sin(t * 9))
        o = np.stack([np.cos(th), np.sin(th) * .8], -1) * ra[:, None] + q
        d = np.stack([-np.sin(th), np.cos(th)], -1) * (2 + ra * .30)[:, None]
        k = (1 - ra / 36)[:, None]
        col = mix(c_(40, 38, 70), mix(c_(222, 120, 52), c_(255, 226, 158), np.clip(k * 1.6 - .5, 0, 1)), np.clip(k * 1.5, 0, 1) * a)
        CA.da(C, MO.registro(np.stack([o - d, o, o + d], 1), 5.0, col, np.arange(n, dtype=np.uint32) * 31 + 7, .6), None)

    @staticmethod
    def desde_(foco, h0, v):
        """la gente se pinta desde un punto hacia fuera, lo grueso antes que lo fino"""
        def h(reg):
            c = MO.centro(reg)
            return h0 + np.hypot(c[:, 0] - foco[0], c[:, 1] - foco[1]) / v + .05 * CA.suerte(reg) + .02 * reg['fase']
        return h

    # ---------------------------------------------------------------- todo junto
    def lienzo(self, t):
        o, m, f, hor, cx = CM.noche(t)
        cam = camara(o, f, hor, cx, o + m)
        L = llama(t)
        C = self.lejos(cam, t)
        cc = self.cam_(t)[1]
        self.chispas(C, cam, t, False)
        ma = np.zeros((540, 960), bool)
        ve = []
        for q, g in self.gente.items():
            if t < ENTRA[q] - .02 or t > CM.D0 + 2.0:
                continue
            oo, mm = CM.desde(q, o, m)
            c2 = camara(oo, f, hor, cx, oo + mm)
            ve.append((q, g, c2))
            if t > ENTRA[q] + .10:
                V = g['M'].malla(t)[2]
                ma |= self.sombra(c2, V, g['M'].F, (CM.FUEGO + (0, .34 + .02 * np.sin(t * 13), 0) - g['p']) @ g['R'])
        self.pisan = [((g['p'][0], g['p'][2]), .46 if q != 'toca' else .40) for q, g, _ in ve if t > ENTRA[q] + .1]
        self.lumbre(C, cam, t, L, ma)
        if self.pila is not None and t > s_(44):
            a = suave(41.2, 43.2, t)
            fo = cam.pon(CM.FUEGO[None])[0]
            figura(C, self.pila, t, cam, hora=self.desde_(fo, s_(44.05), 1700) if t < s_(46) else None, tinte=lambda reg: np.clip(reg['c0'] * (np.clip(.16 + .84 * L, 0, 1.15) * (1 - a) * (1 - .75 * suave(CM.D0, CM.D0 + 1.7, t)) + a * c_(.62, .82, 1.30)) + c_(4, 6, 16), 0, 255))
        if t > CM.D0 + 1.2:
            self.montana(C, cc, t, L)
        fuego = t > CM.D0 + 1.95
        if t <= CM.D0 + 1.2 and t > s_(44):
            self.montana(C, cc, t, L)
        for q, g, c2 in sorted(ve, key=lambda e: e[1]['z']):
            if not fuego and g['z'] > CM.FUEGO[2]:
                self.fuego(C, cam, t, L)
                fuego = True
            h0 = ENTRA[q]
            if q == 'toca' and t < A + .8 and self.vuelo.ok:
                bo = .045 * np.exp(-(t - A) / .07) * np.cos((t - A) * 38)                       # el rebote de la caída
                r = self.vuelo.A.en(0.0, c2)[0]
                y1 = 1500.0
                r['P'] = np.stack([r['P'][:, 0] + (r['P'][:, 0] - self.vuelo.c[0]) * bo * .5, y1 + (r['P'][:, 1] - y1) * (1 - bo)], -1).astype(F32)
                r['c0'] = r['c1'] = np.clip(r['c0'] * (.30 + .74 * L), 0, 255).astype(F32)
                CA.da(C, r)
            foco = c2.pon(np.array([[0, CM.PISO + .60, .40]]) if q == 'toca' else np.array([[0, -.10, .1]]))[0]
            v = 2300 if q == 'toca' else 1500
            hora = self.desde_(foco, h0, v)
            fin = suave(CM.D0 + .25, CM.D0 + 1.35, t)
            luz = (.24 + .80 * L) if t > h0 + .3 else .24 + .80 * L * suave(h0 - .05, h0 + .22, t)
            fr = c_(.40, .52, .95)
            tin = lambda reg: np.clip(reg['c0'] * (np.clip(luz, 0, 1.18) * c_(1, 1, 1) * (1 - .5 * fin) + .06 * fr), 0, 255)
            figura(C, g['M'], t, c2, tinte=tin, hora=hora if t < h0 + 1.0 else None, dur=.10)
        if not fuego:
            self.fuego(C, cam, t, L)
        self.vivac(C, cc, t)
        self.tres(C, cc, t)
        self.chispas(C, cam, t, True)
        return C
