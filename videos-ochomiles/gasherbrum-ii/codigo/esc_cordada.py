"""esc_cordada.py — 45,3–70,7 s. La cuerda que ataba la carga une a dos mujeres en la cima; el verano se da la vuelta, trazo a trazo, y es febrero;
y la propia pintura se desprende de la ladera, rueda hacia nosotros y lo tapa todo.
"""
import json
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
import tomas as TO
from base import F32, blur, lum, mix, smooth
from capas import Tela, c_, camara, figura, suave
from nube import Alud

SS, U, P = MO.SS, MO.U, GU.PASO
E0, G0, H0, J0 = 68 * P, 88 * P, 98 * P, 106 * P              # 45,33 la cuerda · 58,67 el invierno · 65,33 el chasquido · 70,67 la mano
TOMAS, CI, LL = TO.TOMAS, TO.CI, CM.LLEGA
SOL_G = np.array((.62, -.47, .10))
Z_E = (.47, .56)                                              # hacia dónde se acerca la mirada en la cima


def hay(*n):
    return all(os.path.exists(f'{TOMAS}{q}_t.npz') or os.path.exists(f'{TOMAS}{q}.npz') and TO.L[q].get('m', 20) == 0 for q in n)


def acerca(P_, cx, cy, z):
    """lo mismo que motor.encuadra, pero con puntos: del cuadro a la pantalla"""
    h = .5 / z
    cx, cy = min(max(cx, h), 1 - h), min(max(cy, h), 1 - h)
    return (np.asarray(P_) - (cx * 1920, cy * 1080)) * z + (960, 540)


trozo = AR.trozo


def cable(C, Q, w, claro=(236, 222, 190), oscuro=(128, 112, 104), seed=1, t=0.0, vueltas=None):
    """una cuerda de verdad: su sombra, su cuerpo y el torcido, a pinceladas cortas. Q: polilínea en píxeles. De cerca se le ven los cabos"""
    Q = np.asarray(Q, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    if s[-1] < 2:
        return
    en = lambda u: np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], -1)
    n = max(3, int(s[-1] / 46))
    a = np.linspace(0, s[-1], n + 1)
    e = np.linspace(0, 1, 5)[None]
    tr = en(a[:-1, None] - 3 + (np.diff(a)[:, None] + 6) * e)
    r = np.random.default_rng(seed)
    se = r.integers(0, 2 ** 30, 9000).astype(np.uint32)
    CA.da(C, MO.registro(tr + (0, .16 * w), w * 1.28, c_(*oscuro), se[:n], .10))
    cerca = float(np.clip((w - 10) / 6, 0, 1)) if sum(claro) > 330 else 0.0             # a partir de cierto grueso ya no basta con rayitas
    base = mix(c_(*claro), mix(c_(*oscuro), c_(*claro), .30), cerca * .9)
    CA.da(C, MO.registro(tr - (0, .06 * w), w * .92, base * r.uniform(.90, 1.04, n)[:, None], se[n:2 * n], .16))
    if cerca > 0:
        p = .60 * w
        k = max(2, int(s[-1] / p) + 1)
        b = np.minimum((np.arange(k) + .5) * p, s[-1] - .1 * w)
        g = en(b + .6 * w) - en(b - .6 * w)
        g /= np.hypot(*g.T)[:, None] + 1e-9
        no = np.stack([-g[:, 1], g[:, 0]], -1)
        no = np.where((no[:, 1] > 0)[:, None], -no, no)                             # hacia arriba, que es de donde viene la luz
        gi = np.where((g[:, 0] * no[:, 1] - g[:, 1] * no[:, 0]) > 0, 1.0, -1.0)[:, None]     # y el torcido, siempre al mismo lado
        c = en(b)
        az = r.random((k, 3))
        se = np.arange(k, dtype=np.uint32) * 11 + seed * 131

        def ese(e0, e1, m, al=0.0):
            u = np.linspace(e0, e1, m)[None, :, None]
            return c[:, None] + g[:, None] * al * w + no[:, None] * (.43 * u * w) + (g * gi)[:, None] * (.44 * np.sin(u * np.pi / 2) * w)
        cl, os_ = c_(*claro), c_(*oscuro)
        capa = lambda P_, an, col, s0, seco: CA.da(C, MO.registro(P_, max(1.0, an * w), mix(base, np.clip(col, 0, 255), cerca), se + s0, seco))
        capa(ese(-1, 1, 5), .50, cl * (.80 + .12 * az[:, :1]), 1, .14)                       # el cabo
        capa(ese(-1.05, -.25, 3), .30, mix(os_, cl, .42 + .16 * az[:, 1:2]), 2, .16)          # su panza, en sombra
        capa(ese(-.05, .72, 3, -.03), .20, cl * (1.0 + .09 * az[:, 2:3]) + 6, 3, .22)         # y donde le da la luz
        capa(ese(-1.02, 1.02, 5, .31), .105, os_ * .62, 4, .10)                             # lo que lo separa del siguiente
        return
    k = max(2, int(s[-1] / (vueltas or 1.45 * w)))
    b = np.linspace(0, s[-1], k)
    g = en(b + .5) - en(b - .5)
    g /= np.hypot(*g.T)[:, None] + 1e-9
    no = np.stack([-g[:, 1], g[:, 0]], -1)
    c = en(b)
    e = np.linspace(-1, 1, 3)[None, :, None]
    P_ = c[:, None] + (g[:, None] * .42 * w + no[:, None] * .40 * w) * e
    CA.da(C, MO.registro(P_, max(1.2, .20 * w), mix(c_(*oscuro), c_(*claro), .25), np.arange(k, dtype=np.uint32) * 7 + seed, .10))


def panza(a, b, cae, n=28):
    """una cuerda floja entre dos puntos del espacio"""
    u = np.linspace(0, 1, n)[:, None]
    Q = a + (b - a) * u
    Q[:, 1] -= cae * (1 - (2 * u[:, 0] - 1) ** 2)
    return Q


class Nieve:
    """sitios fijos de la nieve; se pintan de azul solo los que en ese instante están a la sombra"""

    def __init__(self, cam, suelo, caja, paso, largo, tono, k_ancho=1.0, seed=31, azul=(.56, .66, .92)):
        r = np.random.default_rng(seed)
        a, b = paso
        x, z = np.meshgrid(np.arange(caja[0], caja[1], a), np.arange(caja[2], caja[3], b), indexing='ij')
        x, z = (q.ravel() + (r.random(q.size) - .5) * w for q, w in ((x, a), (z, b)))
        la, an = r.uniform(*largo, len(x)), r.normal(0, .09, len(x))
        e = np.linspace(-.5, .5, 4)[None] * la[:, None]
        X, Z = x[:, None] + e * np.cos(an)[:, None], z[:, None] + e * np.sin(an)[:, None]
        S = cam.pon(np.stack([X, suelo(X, Z), Z], -1))
        c = S[:, 1:3].mean(1)
        q = (c[:, 2] > .3) & (c[:, 0] > 0) & (c[:, 0] < cam.W - 1) & (c[:, 1] > 0) & (c[:, 1] < cam.H - 1)
        o = np.nonzero(q)[0]
        o = o[np.argsort(-c[o, 2], kind='stable')]
        self.P, self.c, d = S[o, :, :2], c[o], c[o, 2]
        inc = np.clip((cam.o[1] - suelo(x[o], z[o])) / d, .07, 1)
        self.w = np.clip(2.1 * b * cam.f / d * (.30 + .70 * inc) * r.uniform(.75, 1.3, len(o)) * k_ancho, 1.8, 46)
        T = tono[np.clip(c[o, 1].astype(int), 0, 1079), np.clip(c[o, 0].astype(int), 0, 1919)]
        self.col = np.clip(T * c_(*azul) * (1 + .07 * r.normal(0, 1, (len(o), 1))), 0, 255)
        self.sem = r.integers(0, 2 ** 30, len(o)).astype(np.uint32)

    def da(self, C, m, fuera=None):
        i, j = (self.c[:, 1] / 2).astype(int), (self.c[:, 0] / 2).astype(int)
        q = m[np.clip(i, 0, m.shape[0] - 1), np.clip(j, 0, m.shape[1] - 1)]
        if q.any():
            CA.da(C, MO.registro(self.P[q], self.w[q], self.col[q], self.sem[q], .30))


class Cordada:
    nombre = 'cordada'

    def __init__(self):
        self.listo = {}
        self.t_ = None

    def pide(self, que):
        if que not in self.listo:
            self.listo[que] = getattr(self, 'crea_' + que)()
        return self.listo[que]

    # ================================================================ E · la cima, 1975
    def crea_cima(self):
        f = f'{MO.CACHE}base_cuerda.npy'
        if not os.path.exists(f) or os.environ.get('G2_REHAZ'):
            import esc_noche
            MO.guarda_base('cuerda', esc_noche.Noche().lienzo(E0 - .004))
        base = np.load(f).astype(F32)
        R = FO.trazos('cima')
        c = MO.centro(R)
        T = np.load(MO.CACHE + 'T_cima.npy').astype(F32)
        # el cielo de la derecha se deja limpio: ahí se escribe
        R['c0'] = self.despeja(R['c0'], c, T)
        R['c1'] = R['c0']
        q0 = self.cabo0()
        k = np.linspace(0, len(q0) - 1, 24).astype(int)
        d = np.min(np.hypot(c[:, None, 0] - q0[k, 0], (c[:, None, 1] - q0[k, 1]) * 1.15), 1)
        r = np.random.default_rng(6)
        nace = E0 + .06 + d / 930 + np.array([0, 0, .10, .22, .34, .44])[R['fase']] + r.random(len(d)) * .12
        o = CM.cima75()
        cam = camara(o[0], o[2], o[3], o[4], o[0] + o[1])
        return dict(tela=Tela(1920, 1080, R, nace, .14, base), cam=cam, R=R, q0=q0, nieve=Nieve(cam, CM.cresta, (-3.4, 2.2, -5.0, -2.0), (.070, .032), (.10, .24), T))

    @staticmethod
    def despeja(col, c, T):
        """donde irán las letras, la nube se queda en velo"""
        y = c[:, 1]
        limpio = np.stack([np.interp(y, (0, 90, 180, 280, 372), q) for q in ((26, 38, 62, 92, 128), (52, 74, 106, 142, 172), (134, 160, 188, 208, 220))], -1)
        k = (smooth(760, 1060, c[:, 0]) * smooth(392, 366, y))[:, None] * .84
        q = (lum(col) > 60)[:, None] * k                                               # solo lo que era nube o velo
        return (col + (limpio * (.92 + .16 * np.random.default_rng(4).random((len(y), 1))) - col) * q).astype(F32)

    def cabo0(self):
        """por dónde pasa, en el último instante de la noche, la cuerda que sujeta la carga (en píxeles), de la derecha a la izquierda"""
        q = np.array(CABO, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        from scipy.interpolate import PchipInterpolator
        u = np.linspace(0, s[-1], 72)
        return np.stack([PchipInterpolator(s, q[:, 0])(u), PchipInterpolator(s, q[:, 1])(u)], -1)

    def crea_halina(self):
        ci, un = [TO.nom('hal', t) for t in TO.HAL], [TO.nom('hal', t) for t in TO.HAL2]
        me = [TO.nom('hal', E0 + k / 8 * CI) for k in range(8)]
        if not hay(*ci, *un, *me):
            return None
        fin = TO.HAL2[0]
        caj = {q: AN.lee(TOMAS + q) for q in ci + un}
        a, b = TO.nom('hal', E0 + CI / 2), TO.nom('hal', LL + 5 / 3)                # dos en que la chaqueta cuelga bien: tirando de la cuerda y ya juntas
        B = AR.arregla(caj, {q: a for t, q in [(E0, ci[0]), (E0 + .75 * CI, ci[3])] + list(zip(TO.HAL2, un)) if t < LL + .1})
        AR.arregla(caj, {q: b for t, q in zip(TO.HAL2, un) if t > LL + .1 and q != b}, alto=(.30, .44))
        fila = [(t, q) for t, q in AN.ciclo(ci, E0, fin, CI, desde=E0) if t < fin - .02] + list(zip(TO.HAL2, un))
        V = [RA.cuerpo(B[a].plancha(np.load(TOMAS + q + '.npz')['V']) if k in (0, 1, 5, 6, 7) else np.load(TOMAS + q + '.npz')['V']).astype(F32) for k, q in enumerate(me)]
        finas = [(E0 + k * CI / 8, V[k % 8]) for k in range(-2, 60) if E0 + k * CI / 8 < fin - .02] + [(t, RA.cuerpo(caj[q][0]['V']).astype(F32)) for t, q in zip(TO.HAL2, un)]
        A = AN.Banda(caj, fila, finas)
        m = caj[ci[0]][0]
        A.mL, A.mR = trozo(m, 'manopla'), trozo(m, 'manopla.001')
        A.cinto = AR.cinto(caj[b][0])
        return A

    def crea_anna(self):
        cl = [TO.nom('ana', t) for t in TO.ANA]
        fi = sorted(TO.ANA + TO.ANAm)
        if not hay(*cl, *[TO.nom('ana', t) for t in fi]):
            return None
        caj = {q: AN.lee(TOMAS + q) for q in cl}
        AR.arregla(caj, {q: TO.nom('ana', LL + 5 / 3) for t, q in zip(TO.ANA, cl) if t > LL + .9 and abs(t - LL - 1.5) > .3})
        A = AN.Banda(caj, list(zip(TO.ANA, cl)), [(t, RA.cuerpo(caj[TO.nom('ana', t)][0]['V']).astype(F32) if t in TO.ANA else MU.V_(TOMAS + TO.nom('ana', t))) for t in fi])
        A.cinto = AR.cinto(caj[TO.nom('ana', LL + 5 / 3)][0])
        return A

    def cinto(self, C, cam, X, V, w, nudo=True):
        """la cuerda va atada a la cintura: se ve por donde nada la tapa. → dónde está el nudo, en el espacio"""
        P_ = V[X.cinto]
        ce = P_.mean(0)
        n = (P_ - ce) * (1, 0, 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        P_ = P_ + n * .012
        for _ in range(3):                                                       # ceñida: no sigue cada pliegue
            P_ = .25 * np.roll(P_, 1, 0) + .5 * P_ + .25 * np.roll(P_, -1, 0)
        P_[:, 1] = self.plano(P_, P_)
        S = cam.pon(P_)
        x0, x1, y0, y1 = S[:, 0].min() - 30, S[:, 0].max() + 30, S[:, 1].min() - 30, S[:, 1].max() + 30
        c2 = RA.CamaraB(960, 540, cam.o, cam.mira, cam.lente, cam.corr)
        Z, _ = RA.traza(c2, V, X.F)
        i, j = np.clip((S[:, 1] / 2).astype(int), 0, 539), np.clip((S[:, 0] / 2).astype(int), 0, 959)
        ve = (S[:, 2] < Z[i, j] + .022) & ((n * (cam.o - P_)).sum(1) > 0)
        k = len(ve)
        if not ve.any():
            return ce
        a = next((q for q in range(k) if not ve[q - 1] and ve[q]), 0)             # cada tramo a la vista, de un tirón
        o = np.roll(np.arange(k), -a)
        tr, q = [], []
        for h in o:
            if ve[h]:
                q.append(h)
            elif q:
                tr.append(q); q = []
        if q:
            tr.append(q)
        for q in tr:
            if len(q) > 1:
                Q = S[q][:, :2]
                cable(C, Q, w, seed=81 + q[0], claro=(222, 208, 178), oscuro=(92, 80, 84))
        return P_

    def cuerda_e(self, t, H, A):
        """la cuerda de verdad: de la cintura de Anna a la mano de Halina, de ahí a la otra mano, y lo recogido, en la nieve"""
        cam = self.pide('cima')['cam']
        VH, VA = H.malla(t)[2], A.malla(t)[2]
        mL, mR, nu = VH[H.mL].mean(0), VH[H.mR].mean(0), self.nudo(A, VA)
        lejos = np.linalg.norm(nu - mL)
        if mL[0] < mR[0]:
            mL, mR = mR, mL
        f = ((t - E0) / CI) % 1.0
        tira = max(0.0, 1 - abs(f - .20) / .30) * (1 - suave(LL - .6, LL, t))
        cae = .05 + .10 * (1 - tira) + .13 * suave(LL - .2, LL + 1.2, t)
        su = suave(LL - .75, LL + .05, t)                                               # suelta esa mano para abrazarla: la cuerda se queda en la otra
        mL = mL + (mR - mL) * su + np.array((0, -.10, .16)) * np.sin(np.pi * su)
        a = panza(nu, mL, cae * min(1.0, lejos), 36)
        pie = np.array((CM.H_[0] + .18, 0, CM.H_[2] + .30))
        pie[1] = CM.cresta(pie[0], pie[2]) + .02
        b = panza(mL, mR, .05, 8)
        c = panza(mR, pie, .10 * np.linalg.norm(mR - pie), 14)
        p = lambda Q: cam.pon(Q)[:, :2]
        return p(a), p(b), p(c), cam.f / cam.pon(mL[None])[0, 2] * .0125, pie

    @staticmethod
    def plano(P_, q):
        """una cuerda ceñida se queda en un plano: la altura que le toca en cada punto"""
        M = np.stack([np.ones(len(P_)), P_[:, 0], P_[:, 2]], 1)
        a = np.linalg.lstsq(M, P_[:, 1], rcond=None)[0]
        return a[0] + q[:, 0] * a[1] + q[:, 2] * a[2]

    @staticmethod
    def nudo(X, V):
        """delante, un poco hacia el lado de donde viene la cuerda"""
        P_ = V[X.cinto].copy()
        P_[:, 1] = Cordada.plano(P_, P_)
        ce = P_.mean(0)
        q = P_ - ce
        i = int(np.argmax(q @ np.array((-.38, 0, .92))))
        n = q[i] * (1, 0, 1)
        return P_[i] + n / np.linalg.norm(n) * .030

    def rollo(self, C, cam, pie, t):
        """la cuerda que ya no hace falta, en espiras sobre la nieve: crece con cada brazada"""
        n = 2 + int(np.clip((t - E0) / CI, 0, 6))
        for k in range(n):
            a = np.linspace(0, 2 * np.pi, 22) + k * .9
            ra = .105 + .016 * np.sin(k * 2.3)
            X = np.stack([pie[0] - .10 + ra * np.cos(a) + .012 * np.cos(k * 4), np.zeros(22), pie[2] + ra * .85 * np.sin(a) + .012 * np.sin(k * 5)], -1)
            X[:, 1] = CM.cresta(X[:, 0], X[:, 2]) + .008 + .009 * k
            cable(C, cam.pon(X)[:, :2], cam.f / 3.0 * .0115, seed=40 + k)

    def cima(self, t, solo=None):
        """solo: 'paisaje' (sin ellas, con sus sombras) o 'gente' (la lista de sus trazos y los de la cuerda, sin pintar)"""
        g = self.pide('cima')
        C = [] if solo == 'gente' else g['tela'].en(t).copy()
        cam = g['cam']
        H, A = self.pide('halina'), self.pide('anna')
        if H is None or A is None:
            Q = self.cuerda_sin(t)
            cable(C, Q, 6.0)
            return C
        nH, nA = E0 + .28, E0 + .66
        VS = [(X, X.malla(t)[2]) for X, h in ((H, nH), (A, nA)) if t > h + .55]
        ma = np.zeros((540, 960), bool)
        for X, V in VS:
            ma |= PI.sombra(cam, V, X.F, CM.SOL_E, CM.cresta)
        if solo != 'gente':
            g['nieve'].da(C, ma)
        if solo == 'paisaje':
            return C
        a, b, c, w, pie = self.cuerda_e(t, H, A)
        k = suave(E0 - .02, E0 + .74, t)
        if t > nH + .8:
            self.rollo(C, cam, pie, t)
        foH, foA = cam.pon(H.malla(t)[2][H.mL].mean(0)[None])[0], cam.pon(self.nudo(A, A.malla(t)[2])[None])[0]
        for X, h0, fo, v in sorted(((H, nH, foH, 1250.0), (A, nA, foA, 1250.0)), key=lambda q: -cam.pon(q[0].malla(t)[2].mean(0)[None])[0, 2]):
            if t > h0:
                figura(C, X, t, cam, hora=self.desde_(fo, h0, v) if t < h0 + 1.5 else None, dur=.11, mancha=0 if solo else .62)
        # la cuerda: al principio es la de la carga; se tensa y ya une a las dos
        if k < 1:
            Q = np.concatenate([a, b[1:]])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
            u = np.linspace(0, s[-1], 72)
            Q = np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], -1)
            re = np.sin(np.clip((t - E0 - .30) / .75, 0, 1) * 3 * np.pi) * np.exp(-3.2 * np.clip((t - E0 - .30) / .75, 0, 1)) * 26
            q = g['q0'] + (Q - g['q0']) * k
            q[:, 1] += re * np.sin(np.linspace(0, np.pi, 72))
            cable(C, q, 19.0 + (w - 19.0) * k)
        else:
            cable(C, c, w * .92, seed=3)
            for X, h0 in ((H, nH), (A, nA)):
                self.cinto(C, cam, X, X.malla(t)[2], w * .95)
            cable(C, a, w, seed=2)
            n = a[0]                                                              # y el nudo: dos vueltas y un cabo que cuelga
            e = np.linspace(0, 1, 6)[:, None]
            cable(C, n + (2, 2) + e * (5, 4.6 * w) + np.sin(e * 3) * (3, 0), w * .8, seed=7)
            for g, d in ((.5, -.5), (-.4, .55)):
                v = np.array((np.cos(g), np.sin(g)))
                cable(C, n + (d * w, 0) + np.linspace(-1, 1, 6)[:, None] * v[::-1] * (1, 1) * 1.25 * w, w * .9, seed=9 + int(10 * abs(g)))
        return C

    def cuerda_sin(self, t):
        q0 = self.pide('cima')['q0']
        k = suave(E0, E0 + .74, t)
        u = np.linspace(0, 1, 72)
        Q = np.stack([1320 - 700 * u, 640 + 40 * np.sin(np.pi * u) - 30 * u], -1)
        return q0 + (Q - q0) * k

    @staticmethod
    def desde_(foco, h0, v):
        def h(reg):
            c = MO.centro(reg)
            return h0 + np.hypot(c[:, 0] - foco[0], c[:, 1] - foco[1]) / v + .05 * CA.suerte(reg) + .025 * reg['fase']
        return h

    # ================================================================ G · febrero de 2011
    def crea_vuelta(self):
        """el verano se da la vuelta: cada pincelada del cuadro gira como una ficha y por detrás es invierno. Ellas, cuando les llega, las dos a la vez"""
        g = self.pide('cima')
        z = self.zoom(G0)
        t0 = G0 - .004
        lleno = self.en_cima(t0)
        T = self.pide('t_inv')
        rn = np.random.default_rng(12)
        R = dict(g['R'], P=acerca(g['R']['P'], *Z_E, z).astype(F32), w0=g['R']['w0'] * z)
        R['w1'] = R['w0']
        c = MO.centro(R)
        d = np.clip(c[:, 1].astype(int), 0, 1079), np.clip(c[:, 0].astype(int), 0, 1919)
        n = blur(rn.standard_normal((1080, 1920)).astype(F32), 90)
        n /= n.std()
        # la vuelta corre con el viento, de derecha a izquierda, y no va pareja
        h = G0 + (1 - c[:, 0] / 1920) * .66 + .10 * n[d] + np.array([0, 0, .03, .07, .11, .15])[R['fase']] + rn.random(len(c)) * .13
        h = np.maximum(h, G0)
        R['cb'] = np.clip(T[d] + rn.normal(0, 7, (len(c), 1)), 0, 255).astype(F32)
        o = np.argsort(h, kind='stable')
        v = dict(R=MO.toma(R, o), h=h[o], C=lleno, i=0, gente=None)
        if self.pide('halina') is not None and self.pide('anna') is not None:
            C = MO.encuadra(self.cima(t0, 'paisaje'), *Z_E, z, grande=True).astype(F32)
            L = self.cima(t0, 'gente')
            m = np.abs(cv2.resize(lleno - C, (1920, 1080), interpolation=cv2.INTER_AREA)).max(-1) > 5
            m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            ij = np.nonzero(m)
            y0, y1, x0, x1 = ij[0].min(), ij[0].max() + 1, ij[1].min(), ij[1].max() + 1
            m = cv2.resize(m[y0:y1, x0:x1].astype(F32), None, fx=SS, fy=SS, interpolation=cv2.INTER_LINEAR)[..., None]
            caja = slice(y0 * SS, y1 * SS), slice(x0 * SS, x1 * SS)
            G = MO.junta(*[{q: r[q] for q in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')} for r in L])
            G['P'] = acerca(G['P'], *Z_E, z).astype(F32)
            G['w0'] = (G['w0'] * z).astype(F32)
            G['w1'] = G['w0']
            c = MO.centro(G)
            d = np.clip(c[:, 1].astype(int), 0, 1079), np.clip(c[:, 0].astype(int), 0, 1919)
            G['cb'] = np.clip(T[d] + rn.normal(0, 7, (len(c), 1)), 0, 255).astype(F32)
            h0 = G0 + .44
            v.update(C=C, gente=dict(R=G, h=h0 + rn.random(len(c)) * .24 + .02 * n[d], h0=h0, M=m, caja=caja, foto=lleno[caja].copy()))
        return v

    DV = .36                                                                     # lo que tarda una ficha en darse la vuelta

    def crea_t_inv(self):
        return np.load(MO.CACHE + 'T_invierno.npy').astype(F32)

    def crea_invierno(self):
        R = FO.trazos('invierno')
        c = MO.centro(R)
        # la nube, más baja de tono: es febrero, y ahí se escribe
        k = (smooth(640, 820, c[:, 0]) * smooth(1660, 1500, c[:, 0]) * smooth(560, 430, c[:, 1]))[:, None] * (lum(R['c0']) > 70)[:, None] * .42
        R['c0'] = (R['c0'] + (c_(40, 50, 94) - R['c0']) * k).astype(F32)
        R['c1'] = R['c0']
        r = np.random.default_rng(14)
        nace = G0 + .50 + (1 - c[:, 0] / 1920) * .66 + np.array([0, 0, .10, .22, .36, .50])[R['fase']] + r.random(len(c)) * .22
        o = CM.OJO11
        cam = camara(o, CM.F11, CM.HOR11, 960.0, o + (0, 0, -1.0))
        return dict(R=R, q=MO.Quieta(R, nace, .15), cam=cam, C=None, nieve=Nieve(cam, CM.glaciar, (-9.5, 11.0, -15.5, -8.6), (.16, .070), (.22, .50), self.pide('t_inv'), azul=(.50, .60, .86), seed=9))

    def crea_tres(self):
        cl, me = [f'inv_{k}' for k in range(4)], [f'inv_m{k}' for k in range(4)]
        if not hay(*cl, *me):
            return None
        D = np.array((CM.D11[0], -CM.PEND11, CM.D11[2]))
        suyo = lambda n: D * (TO.L[n]['t'] / P * .40)                              # por dónde iba en esa toma: se le quita, para que el ciclo cierre
        caj = {}
        for n in cl:
            m, z = AN.lee(TOMAS + n)
            p = suyo(n)
            caj[n] = (dict(m, V=m['V'] - np.array((p[0], -p[2], p[1]), F32)), z)
        V = {n: MU.V_(TOMAS + n) - suyo(n).astype(F32) for n in cl + me}
        se = [V[q] for k in range(4) for q in (cl[k], me[k])]
        out = []
        for j, d in enumerate((0.0, .5, .25)):
            de = CM.T11 + d * CI
            fila = AN.ciclo(cl, G0, J0, CI, desde=de)
            a = int(np.floor((G0 - de) / CI * 8)) - 2
            A = AN.Banda(caj, fila, [(de + k * CI / 8, se[k % 8]) for k in range(a, a + int((J0 - G0) / CI * 8) + 8)])
            A.de = de
            out.append(A)
        m = caj[cl[0]][0]
        s = trozo(m, 'arnes')
        self.cint = s
        self.mono = np.array([n[0].split('.')[0] in ('anorak', 'pantalon', 'casquete', 'cuello') for n in json.loads(str(m['noms']))])      # lo que se tiñe: la ropa, nunca la cara
        return out

    TON = (None, c_(46, 104, 196), c_(196, 150, 40))                                 # tres hombres, tres colores: naranja, azul, amarillo

    def sitio11(self, t, k):
        """dónde está el k-ésimo sobre el glaciar, con el mismo avance que llevan sus botas"""
        p, s = CM.baja11(t, k)
        return p

    def tres(self, C, t, cubre=None):
        """encordados, glaciar abajo"""
        g, A3 = self.pide('invierno'), self.pide('tres')
        if A3 is None:
            return
        o = CM.OJO11
        cam0 = g['cam']
        nace = [G0 + 1.15 + .16 * k for k in range(3)]
        ma, V_, cams = np.zeros((540, 960), bool), [], []
        for k, A in enumerate(A3):
            p = self.sitio11(t, k)
            c = camara(o - p, CM.F11, CM.HOR11, 960.0, o - p + (0, 0, -1.0))
            cams.append(c)
            V = A.malla(t)[2]
            V_.append(V + p.astype(F32))
            if t > nace[k] + .3 and -300 < cam0.pon(p[None])[0, 0] < 2300:
                ma |= PI.sombra(cam0, V_[-1], A.F, SOL_G, CM.glaciar)
        self.huellas(C, cam0, t, nace)
        g['nieve'].da(C, ma)
        cu = [V[self.cint].mean(0) for V in V_]
        for k in (2, 1, 0):
            q = cam0.pon(self.sitio11(t, k)[None])[0]
            if q[0] < -200 or q[0] > 2150 or t < nace[k]:
                continue
            if k < 2 and t > nace[k + 1] + .5:
                Q = panza(cu[k + 1], cu[k], .16, 20)
                Q[:, 1] = np.maximum(Q[:, 1], CM.glaciar(Q[:, 0], Q[:, 2]) + .02)
                S_ = Q + SOL_G * ((Q[:, 1] - CM.glaciar(Q[:, 0], Q[:, 2])) / -SOL_G[1])[:, None]
                S_[:, 1] = CM.glaciar(S_[:, 0], S_[:, 2])
                cable(C, cam0.pon(S_)[:, :2], 2.6, claro=(118, 134, 186), oscuro=(104, 120, 172), seed=70 + k)        # su sombra en la nieve
                cable(C, cam0.pon(Q)[:, :2], 3.3, claro=(246, 226, 176), oscuro=(62, 44, 48), seed=60 + k)
            ton = self.TON[k]

            def tin(reg, ton=ton):
                co, ro = reg['c0'], self.mono[reg['pieza']]
                co = np.where((ro & (lum(co) < 56))[:, None], c_(120, 54, 26) * (.86 + .28 * CA.suerte(reg))[:, None], co)      # al inclinarse se abre una rendija en la cintura: ropa en sombra, no un agujero
                if ton is None:
                    return co
                r = np.clip((co[:, 0] - co[:, 2] - 24) / 40, 0, 1) * ro
                return mix(co, (lum(co) / 104.0)[:, None] * ton, r[:, None])
            h = self.desde_(q[:2] - (0, 130), nace[k], 700.0) if t < nace[k] + .9 else None
            figura(C, A3[k], t, cams[k], tinte=tin, hora=h, dur=.12, k_ancho=1.1)

    def huellas(self, C, cam, t, nace):
        """lo que van dejando atrás"""
        P_, w, z = [], [], []
        for k in range(3):
            if t < nace[k] + .2:
                continue
            n1 = int(np.floor((t - CM.T11) / P))
            for n in range(n1 - 34 + 4 * k, n1 + 1):
                s = n * .40 - 1.95 * k + .10
                a = CM.S11 + CM.D11 * s + np.array((-CM.D11[2], 0, CM.D11[0])) * (.105 if n % 2 else -.105)
                q = a + CM.D11 * np.array((-.15, 0, .15))[:, None] * 1.0
                q[:, 1] = CM.glaciar(q[:, 0], q[:, 2])
                S = cam.pon(q)
                if S[1, 0] < -40 or S[1, 0] > 1960:
                    continue
                P_.append(S[:, :2]); w.append(.17 * cam.f / S[1, 2] * .30 + 1.4); z.append(S[1, 2])
        if P_:
            i = np.argsort(-np.array(z))
            P_, w = np.array(P_)[i], np.array(w)[i]
            CA.da(C, MO.registro(P_ + (0, 1.2), w * 1.0, c_(96, 112, 158), np.arange(len(w), dtype=np.uint32) + 5, .25))
            CA.da(C, MO.registro(P_ - (0, 1.6), w * .45, c_(226, 230, 240), np.arange(len(w), dtype=np.uint32) + 500, .3))

    def vuelta(self, t):
        """el cuadro mientras cambia de estación"""
        v, g = self.pide('vuelta'), self.pide('invierno')
        if v['i'] < len(v['h']) or g['C'] is None:
            R, h = v['R'], v['h']
            u = (t - h) / self.DV
            n1 = int(np.searchsorted(h, t - self.DV, 'right'))
            if n1 > v['i']:                                                      # las que ya han acabado de girar
                q = np.arange(v['i'], n1)
                r = MO.toma(R, q)
                r['c0'] = r['c1'] = r['cb']
                CA.da(v['C'], r)
                v['i'] = n1
            C = v['C'].copy()
            n2 = int(np.searchsorted(h, t, 'right'))
            if n2 > n1:
                self.gira(C, MO.toma(R, np.arange(n1, n2)), u[n1:n2])
            e = v['gente']
            if e is not None and t < e['h'].max() + self.DV:
                if t < e['h0']:                                                    # siguen ahí, de una pieza, mientras se les da la vuelta el mundo
                    C[e['caja']] += (e['foto'] - C[e['caja']]) * e['M']
                else:
                    w = np.clip((t - e['h']) / self.DV, 0, 1)
                    q = w < .999
                    self.gira(C, MO.toma(e['R'], q), w[q], sombra=False)
            if n2 < len(h) or t < g['q'].t[0] or n1 < len(h):
                g['C'] = None
            if n1 >= len(h) and g['C'] is None:
                g['C'] = v['C'].copy()
            # y sobre lo vuelto, la mano sigue y remata el invierno
            if t > g['q'].t[0]:
                w = g.setdefault('W', None)
                C = self.remata(C, t)
            return C
        return self.remata(g['C'], t, fijo=True)

    @staticmethod
    def gira(C, r, u, sombra=True):
        """una ficha que se da la vuelta: se estrecha, enseña el canto y vuelve a abrirse con el color de detrás"""
        k = np.clip(u, 0, 1)
        k = k * k * (3 - 2 * k)
        if sombra:
            som = dict(r, c0=np.repeat(c_(22, 28, 58)[None], len(k), 0), w0=(r['w0'] * 1.02).astype(F32))
            som['c1'], som['w1'] = som['c0'], som['w0']
            CA.da(C, som)
        co = np.abs(np.cos(np.pi * k))
        col = np.where((k < .5)[:, None], r['c0'], r['cb'])
        canto = np.clip(1 - co / .42, 0, 1)[:, None] * (k > 0)[:, None]                         # de canto, brilla el cartón
        r['c0'] = mix(col, c_(228, 220, 200), canto * .75).astype(F32)
        r['c1'], r['w0'] = r['c0'], np.maximum(r['w0'] * (.10 + .90 * co), .7).astype(F32)
        r['w1'] = r['w0']
        CA.da(C, r)

    def remata(self, C, t, fijo=False):
        q = self.pide('invierno')['q']
        if fijo:
            q.fija(C, t)
            C = C.copy()
            q.vivos(C, t)
            return C
        n = int(np.searchsorted(q.t, t, 'right'))
        if n:
            p = np.clip((t - q.t[:n]) / np.maximum(q.d[:n], 1e-3), 0, 1)
            MO.dibuja(C, q.R, 0, n, MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
        return C

    # ================================================================ H · el alud
    GRIETA = np.array(((64, 470), (112, 446), (150, 452), (196, 408), (236, 398), (262, 366), (304, 356), (338, 322), (372, 318), (398, 292)), float)

    def crea_alud(self):
        g = self.pide('invierno')
        R = g['R']
        c = MO.centro(R)
        # la placa: lo que hay por debajo de la grieta, hasta el pie de la ladera
        x = c[:, 0]
        yg = np.interp(x, self.GRIETA[:, 0], self.GRIETA[:, 1])
        pie = np.interp(x, (0, 200, 440, 470), (800, 760, 722, 700))
        q = (x > 20) & (x < 455) & (c[:, 1] > yg + 4) & (c[:, 1] < pie) & (x < 380 + .12 * c[:, 1])
        i = np.nonzero(q)[0]
        r = np.random.default_rng(21)
        de = np.hypot(0, c[i, 1] - yg[i]) / 1500
        # la nube: racimos que nacen en la placa y vienen, primero por la izquierda
        n = 96
        e = np.sort(r.random(n))
        x0 = r.uniform(60, 430, n)
        y0 = np.interp(x0, self.GRIETA[:, 0], self.GRIETA[:, 1]) + 20 + r.random(n) ** .8 * 290
        p1 = np.stack([np.clip(-260 + 2500 * e + r.normal(0, 420, n), -340, 2260), 1000 - 760 * r.random(n) ** 1.25], -1)
        p1[-16:] = np.stack([r.uniform(1350, 2150, 16), r.uniform(-20, 560, 16)], -1)              # y la esquina que queda
        nube = Alud(H0 + .10 + .56 * e, np.stack([x0, y0], -1), p1, r.uniform(300, 560, n), r.uniform(.60, .88, n))
        return dict(i=i, R=MO.toma(R, i), c=c[i], h=H0 + .05 + de + r.random(len(i)) * .10, va=r.uniform(.75, 1.3, len(i)), gi=r.normal(0, 1.5, len(i)), hueco=np.clip(R['c0'][i] * .42 + c_(24, 34, 74) * .55, 0, 255).astype(F32), nube=nube)

    def bocanadas(self, C, t):
        self.pide('alud')['nube'].pinta(C, t)

    def alud(self, t):
        a = self.pide('alud')
        C = self.remata(self.pide('invierno')['C'], t, fijo=True)
        u = t - a['h']
        q = np.nonzero(u > 0)[0]
        # donde estaba la placa queda la ladera desnuda
        if len(q):
            r = MO.toma(a['R'], q)
            r['c0'] = r['c1'] = a['hueco'][q]
            CA.da(C, r)
        # la grieta se abre de un golpe
        s = np.clip((t - H0) / .12, 0, 1)
        n = max(2, int(round(s * (len(self.GRIETA) - 1))) + 1)
        Q = self.GRIETA[:n]
        ab = 8 + 11 * suave(H0, H0 + .35, t)
        g = [np.stack([a_, .5 * (a_ + b_) + (0, 2), b_]) for a_, b_ in zip(Q, Q[1:])]
        CA.da(C, MO.registro(np.array(g) + (0, ab * .3), ab, c_(16, 24, 62), np.arange(len(g), dtype=np.uint32) + 3, .10))
        CA.da(C, MO.registro(np.array(g) - (0, ab * .35), 2.6, c_(240, 242, 248), np.arange(len(g), dtype=np.uint32) + 30, .15))
        self.tres(C, min(t, H0 + .55))                                              # siguen andando un instante; luego, se paran a mirar
        if len(q):
            r = MO.toma(a['R'], q)
            uu = u[q]
            d = .5 * 1500 * a['va'][q] * uu * uu
            ang = a['gi'][q] * np.clip(uu * 2.2, 0, 1.5)
            c = a['c'][q]
            k = np.repeat(np.arange(len(q)), r['cnt'])
            Pp = r['P'] - c[k]
            co, se = np.cos(ang)[k], np.sin(ang)[k]
            Pp = np.stack([Pp[:, 0] * co - Pp[:, 1] * se, Pp[:, 0] * se + Pp[:, 1] * co], -1) * (1 + .9 * uu[k, None])
            r['P'] = (Pp + c[k] + np.stack([.22 * d, d], -1)[k]).astype(F32)
            vi = c[:, 1] + d < 800
            r['c0'] = mix(r['c0'], c_(228, 233, 244), np.clip(uu * 1.6, 0, .7)[:, None]).astype(F32)
            r['c1'], r['w0'] = r['c0'], r['w0'] * (1 + .8 * uu).astype(F32)
            r['w1'] = r['w0']
            CA.da(C, MO.toma(r, vi))
        self.bocanadas(C, t)
        # y al final, el cuadro entero
        return C

    # ================================================================ I · debajo
    def crea_bajo(self):
        """lo que se ve desde dentro de la nieve: azul, y arriba una claridad que no se sabe si está cerca"""
        W, H = 1920, 1080
        r = np.random.default_rng(33)
        y, x = np.mgrid[0:H, 0:W].astype(F32)
        n = [blur(r.standard_normal((H, W)).astype(F32), s, s * .55) for s in (150, 60, 22)]
        n = [q / q.std() for q in n]
        d = np.hypot((x - 1010 + 60 * n[0]) / 760, (y - 330 + 40 * n[0]) / 470) + .10 * n[1] + .035 * n[2]
        k = np.exp(-np.clip(d, 0, None) ** 2 * 1.25)[..., None]
        T = mix(c_(9, 14, 42), c_(66, 98, 168), k) + c_(5, 7, 12) * n[1][..., None] + c_(4, 5, 8) * n[2][..., None]
        T = np.clip(T, 0, 255).astype(F32)
        f = MO.CACHE + 'v_bajo.npz'
        if not os.path.exists(f):
            ru = (np.arctan2(y - 330, x - 1010) + np.pi / 2 + .35 * n[1]).astype(F32)                # el pincel da vueltas alrededor de la claridad
            R, L = FO.pinta(T, np.full((H, W), 1, np.uint8), ru, seed=52, mano=[(46, 60, None), (24, 44, 5), (12, 36, 4.5), (6.5, 30, 4)], base=FO.lienzo(W, H, (10, 14, 40)))
            FO.guarda('bajo', R, L)
        R = FO.trazos('bajo')
        c = MO.centro(R)
        # se cierra desde los bordes
        i_, j_ = np.clip(c[:, 1].astype(int), 0, H - 1), np.clip(c[:, 0].astype(int), 0, W - 1)
        de = np.hypot((c[:, 0] - 1010) / 1010, (c[:, 1] - 330) / 760) + .17 * n[0][i_, j_] + .09 * n[1][i_, j_]
        nace = H0 + 1.20 + np.clip(1.30 - de, 0, 1.3) / 1.3 * .92 + np.array([0, 0, .08, .16, .24])[np.minimum(R['fase'], 4)] + r.random(len(c)) * .16
        m = np.exp(-(((x - 1010) / 620) ** 2 + ((y - 330) / 400) ** 2)).astype(F32)
        q = r.random((150, 5))
        return dict(R=R, nace=nace, T=T, m=np.repeat(np.repeat(m, SS, 0), SS, 1)[..., None], copos=q)

    def bajo(self, t):
        b = self.pide('bajo')
        if 'q' not in b:
            b['q'], b['C'] = MO.Quieta(b['R'], b['nace'], .20), None
        if t < b['q'].fin[-1] + .02:
            C = self.alud(min(t, H0 + 1.95))
            n = int(np.searchsorted(b['q'].t, t, 'right'))
            if n:
                p = np.clip((t - b['q'].t[:n]) / b['q'].d[:n], 0, 1)
                MO.dibuja(C, b['q'].R, 0, n, MO.diente(), SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
        else:
            C = np.repeat(np.repeat(FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32) if b['C'] is None else b['C']
            if b['C'] is None:
                MO.dibuja(C, b['q'].R, 0, len(b['q'].t), MO.diente(), SS, U)
                b['C'] = C
            C = C.copy()
        # respira: la claridad sube y baja, despacio, y cada vez menos
        z = t - (H0 + 2.0)
        if z > 0:
            C *= 1 + b['m'] * F32(.13 * np.sin(2 * np.pi * z / 1.9) * np.exp(-z / 6.0) * suave(0, .6, z) - .16 * suave(0, 3.0, z))
        self.copos(C, b, t)
        return C

    @staticmethod
    def copos(C, b, t):
        """el polvo que se posa"""
        z = t - (H0 + 1.7)
        if z < 0:
            return
        q = b['copos']
        x = (q[:, 0] * 1920 + 26 * np.sin(z * (.5 + q[:, 2]) + q[:, 3] * 6.3)) % 1920
        y = q[:, 1] * 1080 + (30 + 70 * q[:, 2]) * (1 - np.exp(-z / 2.2)) * 3
        a = suave(0, .7, z) * (.25 + .75 * np.clip(np.sin(z * (1.1 + 1.7 * q[:, 3]) + q[:, 4] * 6.3), 0, 1))
        d = np.stack([np.cos(q[:, 4] * 6.3), np.sin(q[:, 4] * 6.3)], -1) * (2 + 5 * q[:, 2])[:, None]
        p = np.stack([x, y], -1)
        i, j = np.clip((y * SS).astype(int), 0, 1080 * SS - 1), np.clip((x * SS).astype(int), 0, 1920 * SS - 1)
        c = C[i, j]
        CA.da(C, MO.registro(np.stack([p - d, p, p + d], 1), 1.6 + 2.2 * q[:, 2], np.clip(c + (c_(150, 178, 232) - c) * (a * .60)[:, None], 0, 255), np.arange(len(q), dtype=np.uint32), .2))

    # ================================================================ el plano entero
    @staticmethod
    def zoom(t):
        return 1.0 + .065 * suave(E0 + 1.8, G0 + 1.0, t) / suave(E0 + 1.8, G0 + 1.0, G0) * (t < G0 + .001) if t <= G0 else 1.065

    def en_cima(self, t):
        C = self.cima(t)
        z = self.zoom(t)
        return MO.encuadra(C, *Z_E, z, grande=True).astype(F32) if z > 1.0004 else C

    def lienzo(self, t):
        if t < G0:
            return self.en_cima(t)
        if t < H0:
            C = self.vuelta(t)
            self.tres(C, t)
            return C
        self.asegura(H0)
        if t < H0 + 1.20:
            C = self.alud(t)
        else:
            C = self.bajo(t)
        z = t - H0
        k = np.clip(z / .5, 0, 1) * np.exp(-max(0.0, z - 1.15) / .28)                     # el suelo tiembla
        if k > .02:
            r = lambda f, a: np.sin(z * f + a) * .55 + np.sin(z * f * 1.73 + a * 2.1) * .45
            C = MO.encuadra(C, .5 + .0042 * k * r(61, .3), .5 + .0060 * k * r(73, 1.7), 1.0 + .020 * min(1.0, k * 1.2), .30 * k * r(47, 2.2), grande=True).astype(F32)
        return C

    def asegura(self, t):
        """si se empieza a medias (una prueba, un tramo), el invierno tiene que estar ya pintado"""
        g = self.pide('invierno')
        if g['C'] is None:
            C = np.repeat(np.repeat(FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32)
            MO.dibuja(C, g['q'].R, 0, len(g['q'].t), MO.diente(), SS, U)
            g['C'] = C
            g['q'].i = len(g['q'].t)
            if 'vuelta' in self.listo:
                self.listo['vuelta']['i'] = 10 ** 9

    def fuerza(self, t):
        """el papel, en cada luz"""
        k = suave(G0 + .2, G0 + 1.6, t)
        b = suave(H0 + 1.3, H0 + 2.2, t)
        return dict(tiza=tuple(np.array((.62, .50, .40)) * (1 - .10 * k - .35 * b)), hueco=.72 - .20 * b)


#        por dónde pasa la cuerda en el último fotograma de la noche, en píxeles: se mira en pantalla (ver `cabo0`)
CABO = [(1660, 820), (1620, 827), (1550, 847), (1470, 858), (1370, 856), (1290, 847), (1200, 845), (1140, 830), (1110, 842), (1060, 825), (980, 808), (890, 793), (820, 790), (775, 805), (735, 850), (710, 930), (705, 1020), (704, 1080)]


if __name__ == '__main__':
    import sys
    import pelicula as PE
    PE.SALIDA = os.path.join(MO.CACHE, '')
    e = Cordada()
    for t in map(float, sys.argv[1:]):
        im = MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t))
        cv2.imwrite(f'{MO.SALIDA}f_{t:05.2f}.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(t, flush=True)
