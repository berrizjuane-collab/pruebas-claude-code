"""marcha26.py — cómo sube cada uno de los diez: un paso lento, de escalón en escalón, con un piolet y un bastón.

El pie de atrás no se despega hasta que la pierna no da más: primero se levanta el talón y después el resto. Todo sale de la pendiente de verdad.
Ejes de ladera.py: la fila sube hacia LD.d_ y la huella es una rampa.
"""
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, '..')]
import fila as FI
import ladera as LD
from figura import *

D, LA = LD.d_, LD.l_
M = LD.rampa()[0]
T, L, CICLO = FI.T, FI.L, FI.CICLO
RU = LD.RUMBO
ESC = -13.0                                                # la bota en su escalón: la punta, un poco más alta que el talón


def pt(s, lado=0.0, alto=0.0):
    return D * s + LA * lado + Y * (M * s + alto)


def pie(s, lado, alto, cab, sg, abre=12.0):
    """la bota apoyada en la almohadilla, con el talón al aire si hace falta → (sitio de la suela, rumbo, cabeceo)"""
    ru = RU + sg * abre
    f = rot(eje(ru + 90), cab) @ eje(ru)
    return pt(s, lado, alto) + D * .055 - f * .115, ru, cab


class Paso:
    """los números de una manera de andar. piolet: en qué mano; el otro lado lleva bastón (o los dos, si es None)"""

    def __init__(self, fig, piolet='R', lean=13.0, curva=15.0, ancho=.105, brazo=0.0, cabeza=0.0, talla=1.0):
        self.fig, self.piolet, self.lean, self.curva, self.ancho, self.brazo, self.cabeza = fig, piolet, lean, curva, ancho, brazo, cabeza
        fig.estado = self.estado

    def cadera(self, x):
        n, f = np.floor(x), x - np.floor(x)
        k = s1(.40, 1.02, f) if f < 1 else 1.0
        k0 = s1(.40, 1.02, 1.0)
        s = (n - .13 + .17 * s1(.0, .52, f) + .83 * k / k0) * L
        return s, M * L * (n + k / k0), f, int(n)

    def estado(self, t):
        fig, x = self.fig, t / T
        s, h, f, n = self.cadera(x)
        a = 1 if n % 2 == 0 else -1                                                 # el que aguanta: a = 1, el izquierdo
        carga = a * (1 - 2 * s1(.40, .95, f))                                         # de qué lado está el peso
        Lp = fig.Lp
        cad = D * s + LA * (.030 * carga) + Y * (h + .010 + fig.tob + Lp * (.955 - .022 * np.sin(np.pi * s1(.02, .60, f))))
        ru = RU - 4.5 * carga
        su = np.sin(np.pi * s1(.35, 1.0, f))                                       # el empujón
        inc = self.lean + 4.0 * su
        e = dict(cadera=cad, rumbo=ru, inclina=inc, ladea=0.0, pies={}, manos={})
        res = np.sin(2 * np.pi * x + .6)
        e['pecho'] = (self.curva + 1.2 * res + 2.5 * su, 6.5 * carga, 2.2 * carga)
        self.util = {}
        lat = eje(ru + 90)
        for l, sg in (('L', 1), ('R', -1)):
            # en qué escalón está este pie: los pares son del izquierdo
            p = 0 if l == 'L' else 1
            j = 2 * np.floor((x - .46 + 1 - p) / 2) + p                             # pisado desde j - 1 + .46
            tj = x - j
            junta = cad + lat * .095 * sg                                             # la articulación de la cadera
            def busca(s_, alto):
                for cab in np.arange(ESC, 62, 1.5):
                    q, r_, c_ = pie(s_, self.ancho * sg, alto, cab, sg)
                    f_ = rot(eje(r_ + 90), c_) @ eje(r_)
                    tb = q + rot(eje(r_ + 90), c_) @ Y * fig.tob - f_ * .035
                    if np.linalg.norm(junta - tb) < .985 * Lp:
                        break
                return cab
            if tj < .80:
                cab = busca(j * L, 0.0)
                q, r_, c_ = pie(j * L, self.ancho * sg, .0, cab, sg)
            else:
                u = (tj - .80) / .66
                cab0 = busca(j * L, 0.0)
                v = float(sua_(u))
                al = .165 * np.sin(np.pi * u ** .80) ** 1.15
                cab = cab0 * (1 - s1(.0, .55, u)) + (ESC - 9) * s1(.25, .75, u) * (1 - s1(.80, 1.0, u)) + ESC * s1(.80, 1.0, u)
                q, r_, c_ = pie((j + 2 * v) * L, self.ancho * sg - sg * .022 * np.sin(np.pi * u), al, cab, sg)
            e['pies'][l] = (q, r_, c_, D + Y * .25 + eje(RU + 90) * .16 * sg)
        # los brazos: cada útil se adelanta con el pie contrario
        ho = {}
        d_, up = eje(ru), Y
        pec = cad + d_ * (.44 * np.sin(np.radians(inc + .55 * self.curva))) + Y * .43       # más o menos, entre los hombros
        for l, sg in (('L', 1), ('R', -1)):
            hacha = l == self.piolet
            if hacha:                                                                # el piolet, a cada paso
                j = np.floor(x + .04)
                u = np.clip((x + .04 - j) / .40, 0, 1)
                sp, la_, largo, hun, al = (j - 1 + float(sua_(u))) * L + .50, .285, .74, -.06, .15
            else:                                                                    # el bastón, cada dos, con el pie contrario
                p = 1 if l == 'L' else 0
                j = 2 * np.floor((x - .50 + 1 - p) / 2) + p
                u = np.clip((x - j - 1.0) / .50, 0, 1)
                sp, la_, largo, hun, al = (j + 2 * float(sua_(u))) * L + .24, .315, 1.0, -.05, .15
            tip = pt(sp, la_ * sg, hun + al * np.sin(np.pi * u))
            com = pec + d_ * ((.22 if hacha else .25) + self.brazo) + LA * (.255 * sg) - Y * (.46 if hacha else .30)      # donde la mano está a gusto
            v = va(com - tip)
            inc_ = np.degrees(np.arccos(np.clip(v @ Y, -1, 1)))
            lim = 27.0
            if inc_ > lim:
                hz = va(v - Y * (v @ Y))
                v = Y * np.cos(np.radians(lim)) + hz * np.sin(np.radians(lim))
            mano_ = tip + v * largo
            if hacha:
                hac = va(d_ * .62 - Y * .62 + LA * .10 * sg)
                dor = va(Y * .80 + d_ * .52 + LA * .16 * sg)
                mu = mano_ + v * .030 - hac * .078 + dor * .012
                cod = -d_ * .75 - Y * .45 + LA * .62 * sg
            else:
                hac = va(d_ * .86 - v * .30 - LA * .10 * sg)
                dor = va(LA * sg * .92 + Y * .30 - d_ * .05)
                mu = mano_ - hac * .082 + dor * .016
                cod = -d_ * .45 - Y * .80 + LA * .45 * sg
            e['manos'][l] = (mu, hac, dor, cod)
            self.util[l] = (hacha, tip, v, largo, d_)
            ho[l] = (3 + 5 * np.sin(np.pi * u), 7)
        e['hombros'] = ho
        e['mira'] = pec + D * 3.0 + Y * (M * 3.0 * .55 - .32 + self.cabeza) + eje(RU + 90) * .10 * np.sin(np.pi * x + .4)
        return e


def sua_(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u) * .4 + u * u * u * (u * (6 * u - 15) + 10) * .6


QUIEN['h'] = dict(formas={JM: .70, VM: .30, UM: .75, UV_: .25}, gesto={})
QUIEN['g'] = dict(formas={JM: .40, VM: .60, UM: .30, UV_: .35, F_ + 'universal-male-young-maxmuscle-averageweight': .35}, gesto={})
QUIEN['m'] = dict(formas={JF: .75, VF: .25, UF: .78, UFV: .22}, gesto={})
MODOS = {'h': dict(piolet='R', lean=15, curva=17), 'g': dict(piolet='L', lean=18, curva=15, cabeza=-.12), 'm': dict(piolet='L', lean=15, curva=18, ancho=.095, cabeza=.06)}


def hace(q):
    return Paso(Figura(q, None), **MODOS[q])


def lugar(k, tau):
    """el instante del ciclo en que va quien ocupa el sitio k, dónde estaba al coserlo y dónde está ahora: X = talla · (Xcosido - a) + b"""
    t = CICLO + (tau + FI.FASE[k] / 24 * CICLO) % CICLO
    return t, pt(FI.V_ * t), FI.en(FI.sitio(k, tau)), FI.TALLA[k]


if __name__ == '__main__':
    import cv2
    import raster as RA
    qs, modo = sys.argv[1], sys.argv[2]
    filas = []
    for q in qs:
        pa = hace(q)
        f = pa.fig
        Fb = np.array([t_ for g in f.c.G['body'] for t_ in ((g[0], g[1], g[2]), (g[0], g[2], g[-1]))])
        fi = []
        for i in range(8):
            t = i / 8 * CICLO
            f.pose(t)
            B = f.c.piel(slice(0, 13380))
            o0 = pt(FI.V_ * t)
            par = [(B, Fb, 1)]
            for l, (ha, tip, v, la, _) in pa.util.items():
                V, F = K.tubo(np.array([tip, tip + v * la]), .011, 8)
                par.append((V, np.array([[a, b, c_] for g in F for a, b, c_ in ([g[:3], [g[0], g[2], g[3]]] if len(g) == 4 else [g[:3]])]), 2))
            for n in range(-4, 6):                                                    # los escalones
                sg = 1 if n % 2 == 0 else -1
                q4 = [pt(n * L + a, (pa.ancho + b) * sg) * (1, 0, 1) + Y * (M * n * L + a * .23 + .012) for a, b in ((-.12, -.07), (.20, -.07), (.20, .07), (-.12, .07))]
                par.append((np.array(q4), np.array([[0, 1, 2], [0, 2, 3]]), 3))
            g = np.array([pt(a, b, -.02) for a, b in ((-2, -2), (3, -2), (3, 2), (-2, 2))])
            par.append((g, np.array([[0, 1, 2], [0, 2, 3]]), 0))
            Vs, Fs, I, n0 = [], [], [], 0
            for V, F, z in par:
                Vs.append(V); Fs.append(np.asarray(F)[:, :3] + n0); I += [z] * len(F); n0 += len(V)
            V_, F_, I = np.concatenate(Vs).astype(np.float32), np.concatenate(Fs).astype(np.int32), np.array(I)
            if modo == 'frente':
                A, E, dd = 81.0, 30.0, 3.9
            else:
                A, E, dd = float(modo), 12.0, 4.2
            m = o0 + Y * .82
            o = m + dd * np.array([np.sin(np.radians(A)) * np.cos(np.radians(E)), np.sin(np.radians(E)), -np.cos(np.radians(A)) * np.cos(np.radians(E))])
            ca = RA.CamaraB(520, 760, o, m, 36 * 1.35)
            Z_, T_ = RA.traza(ca, V_, F_)
            nn = RA.normales_t(V_, F_)
            s = np.abs(nn @ va(o - m + Y * 1.2 + D * .3))
            pal = np.array([[205, 215, 228], [150, 175, 205], [40, 40, 60], [160, 180, 205]], float)
            im = np.where((T_ >= 0)[..., None], pal[I[T_]] * (.30 + .75 * s[T_])[..., None], 60)
            im = np.clip(im, 0, 255).astype(np.uint8)
            nl = {l: round(float(e_[0]), 3) for l, e_ in f.estira.items() if e_[0] > .012}
            cv2.putText(im, f'{q} {i}/8 {nl or ""}', (6, 20), 0, .5, (30, 30, 200), 1)
            fi.append(im)
        filas.append(np.hstack(fi[:4]))
        filas.append(np.hstack(fi[4:]))
    cv2.imwrite(sys.argv[3], np.vstack(filas), [1, 88])
