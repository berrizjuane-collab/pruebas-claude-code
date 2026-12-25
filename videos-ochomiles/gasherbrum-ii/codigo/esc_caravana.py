"""esc_caravana.py — 12–25,3 s. Se rodea la carga y detrás aparece la fila entera. Ocho días de marcha, uno cada dos pasos: cada noche es una franja oscura que los cruza, y cada mañana trae otro trozo del Baltoro."""
import os

import numpy as np

import andar as AN
import camaras as CM
import capas as CA
import ficha as FI
import fondos as FO
import guion as GU
import motor as MO
import piel as PI
import raster as RA
from base import F32, lum, mix, smooth
from capas import SS, Pano, Suelo, Tela, c_, camara, figura, paleta, suave
from tomas import FILA, MANANA, TARDE, DE_DIA, TOMAS

TC = AN.TC
D0 = 22 * GU.PASO                                            # 14,67 s: el primer día
DIAS = [D0 + k * TC for k in range(8)]
VEL = .66
FINA = 24.76                                                 # la última mano de la última noche
#        polvo (luz, sombra), grava, hielo, cuánto hielo, bruma; tinte de la gente
P_ = lambda a, b, c, d, e, f, g, h: dict(polvo=(a, b), grava=(c, d), hielo=(e, f), cuanto=g, bruma=h)
SUELOS = [P_((104, 98, 108), (54, 54, 76), (82, 82, 98), (44, 46, 66), (134, 138, 160), (84, 90, 122), .10, (120, 124, 156)),
          P_((186, 156, 118), (98, 84, 84), (146, 126, 104), (72, 66, 72), (206, 190, 160), (126, 116, 122), .16, (176, 172, 182)),
          P_((204, 176, 136), (112, 96, 90), (160, 142, 120), (82, 76, 80), (214, 204, 184), (138, 134, 146), .18, (190, 188, 196)),
          P_((184, 162, 132), (98, 88, 88), (140, 130, 120), (70, 68, 76), (210, 210, 210), (132, 140, 166), .26, (184, 188, 204)),
          P_((168, 150, 130), (86, 80, 88), (124, 116, 112), (60, 60, 70), (204, 208, 216), (124, 138, 172), .32, (178, 186, 208)),
          P_((162, 140, 114), (82, 74, 82), (118, 108, 100), (56, 56, 66), (206, 204, 206), (118, 130, 168), .36, (176, 176, 194)),
          P_((156, 118, 88), (76, 64, 78), (110, 92, 86), (52, 48, 62), (212, 186, 162), (112, 112, 152), .38, (172, 150, 156)),
          P_((128, 88, 78), (58, 48, 72), (88, 68, 76), (40, 36, 56), (180, 134, 128), (84, 78, 124), .40, (128, 100, 126))]
NOCHE = P_((40, 46, 78), (18, 22, 46), (30, 36, 64), (14, 18, 38), (64, 74, 116), (30, 38, 74), .3, (30, 38, 74))
TINTES = np.array([(.74, .76, .96), (1.0, .93, .84), (1.03, .99, .93), (1.02, 1.0, .97), (1.0, .98, .95), (1.0, .95, .88), (1.02, .90, .78), (.98, .74, .64)], F32)
TNOCHE = c_(.34, .40, .66)
BANDA = 300.0                                                  # lo ancha que es una noche, en px


def frente(k, t):
    """por dónde va la noche del día k: entra por la derecha, por donde se anda"""
    a, d = DIAS[k] - .26, .70
    u = (t - a) / d
    return 2140 - 2560 * (u if u < 0 else u ** 1.12 if u < 1 else u)


def dia_de(x, t):
    """para cada x del cuadro: qué día es ya, y cuánta noche le está pasando por encima (0..1)"""
    x = np.asarray(x, float)
    k = np.full(x.shape, -1)
    n = np.zeros(x.shape)
    for j in range(8):
        if t < DIAS[j] - .40:
            break
        xf = frente(j, t)
        k = np.where(x > xf + BANDA * .5, j, k)
        n = np.maximum(n, smooth(xf, xf + 60, x) * smooth(xf + BANDA + 60, xf + BANDA * .62, x))
    return k, n.astype(F32)


class Caravana:
    nombre = 'caravana'

    def __init__(self):
        self.pano = Pano('abajo', 70.0)
        # los ocho paisajes, uno encima de otro, con una noche entre cada dos
        Rs, Ns, r = [], [], np.random.default_rng(12)
        self.dy = CM.HOR - 690.0
        self.despl = lambda t: 24 + 24.0 * (t - D0)
        for k in range(8):
            off = self.despl(DIAS[k])
            n = 620                                            # la noche: brochazos anchos, con alguna estrella
            x, y = r.random(n) * 2300 - 30, r.random(n) * 760 - 10
            la, an = r.uniform(120, 320, n), -.22 + r.normal(0, .12, n)
            s = np.linspace(-.5, .5, 5)[None]
            P = np.stack([x[:, None] + s * (la * np.cos(an))[:, None], y[:, None] + s * (la * np.sin(an))[:, None] + 6 * np.sin(s * 5 + r.random(n)[:, None] * 6)], -1)
            v = r.normal(0, 1, n)[:, None]
            col = c_(22, 30, 70) * (1 + .22 * v) * (1 + .35 * (y / 760))[:, None]
            R = MO.registro(P, r.uniform(34, 74, n), np.clip(col, 0, 255), r.integers(0, 2 ** 31, n).astype(np.uint32), .42)
            m = 46
            xs, ys = r.random(m) * 2240, r.random(m) ** 1.4 * 560
            E = np.stack([np.stack([xs - 1.2, ys], -1), np.stack([xs + 1.2, ys + .6], -1)], 1)
            E = MO.registro(E, r.uniform(2.0, 4.6, m), c_(214, 220, 240) * r.uniform(.6, 1, m)[:, None], r.integers(0, 2 ** 31, m).astype(np.uint32), .1)
            tt = np.linspace(DIAS[k] - .5, DIAS[k] + .8, 400)
            hora = lambda x, d=0.0: np.interp(-(x - off + d), -np.array([frente(k, q) for q in tt])[np.argsort(-np.array([frente(k, q) for q in tt]))], tt)
            Rs += [R, E]
            Ns += [hora(x) + r.random(n) * .05, hora(xs, -40) + .05 + r.random(m) * .03]
            if k == 0:                                         # por dónde ha pasado ya la brocha de la primera noche: hasta ahí llega todavía la vuelta
                self.brocha = Tela(2240, 1080, {**R, 'c0': np.full((n, 3), 255, F32), 'c1': np.full((n, 3), 255, F32)}, Ns[-2], .09, base=np.zeros((1080, 2240, 3), F32))
            V = FO.trazos(f'd{k + 1}')
            c = MO.centro(V)
            q = c[:, 1] + self.dy < CM.HOR + 90
            V, c = MO.toma(V, q), c[q]
            niv = np.array([0, 0, .045, .085, .12, .15])[V['fase']]
            Rs.append(V)
            Ns.append(hora(c[:, 0], -BANDA * .78) + niv + r.random(len(c)) * .06)
        self.tela = Tela(2240, 1080, MO.junta(*Rs), np.concatenate(Ns), .09)
        self.suelo = Suelo(sol='a')
        self.morrena = paleta(CA.MORRENA)
        # la gente
        self.fila = []
        for k, (qu, ll, z, x, fa) in enumerate(FILA):
            if os.environ.get('G2_SOLO') and str(k) not in os.environ['G2_SOLO']:      # para probar antes de que estén todos
                continue
            self.fila.append(self.uno(k, ll, z, x, fa))
        self.ficha = FI.Ficha([('carton', [('frase', 'Cada porteador carga', 50), ('frase', 'unos 25 kilos.', 50)], 13.0),
                               ('cobalto', [('frase', 'Cada carga lleva su número.', 47), ('frase', 'La montaña, también:', 47), ('frase', 'K4, 1856.', 47)], 25 * GU.PASO),
                               ('carton', [('frase', 'Unos ocho días de marcha,', 48), ('frase', 'casi todos sobre los 63 km', 48), ('frase', 'del glaciar del Baltoro.', 48)], 31 * GU.PASO)], 13.10, 25.02, DIAS)
        import esc_noche as EN
        self.ultima, self.vuelo = EN.enlace(), EN.Vuelo()
        c = MO.centro(self.ultima)
        r = np.random.default_rng(5)
        self.hu = 24.60 + (2000 - c[:, 0]) / 2100 * .56 + np.array([0, 0, .03, .06, .09, .1])[np.minimum(self.ultima['fase'], 5)] + r.random(len(c)) * .07
        # y detrás, la última mano: pasadas más finas que dejan el campamento como lo va a encontrar el primer golpe
        self.campo = EN.vacio()
        n = 1900
        x, y = r.random(n) * 2120 - 100, r.random(n) * 1130 - 25
        la, an = r.uniform(110, 330, n), r.normal(-.02, .045, n)
        s = np.linspace(-.5, .5, 5)[None]
        P = np.stack([x[:, None] + s * (la * np.cos(an))[:, None], y[:, None] + s * (la * np.sin(an))[:, None] + 4 * np.sin(s * 5 + r.random(n)[:, None] * 6)], -1)
        self.fina = Tela(1920, 1080, MO.registro(P, r.uniform(13, 38, n), np.full((n, 3), 255, F32), r.integers(0, 2 ** 31, n).astype(np.uint32), .42), FINA + (2000 - x) / 2100 * .40 + r.random(n) * .08, .09, base=np.zeros((1080, 1920, 3), F32))

    def uno(self, k, lleva, z, x, fa):
        """un porteador: su gente y su carga, con todas sus claves puestas en hora. El reloj de cada uno va adelantado fa ciclos"""
        ca, vs = {}, []
        for q in range(8):
            d = np.load(f'{TOMAS}dia{k}m{q}.npz')
            vs.append(RA.cuerpo(d['V']).astype(F32))
        fila, tar = [], []
        orbita = [j for j in range(8) if os.path.exists(f'{TOMAS}orb{k}_{j}_gente_t.npz')]
        for j in orbita:
            n = f'orb{k}_{j}_gente'
            ca[n] = AN.lee(TOMAS + n)
            fila.append((12 + j * TC / 4 + fa * TC, n))
        for q in (0, 2, 4, 6):
            for l in 'mt':
                ca[f'{l}{q}'] = AN.lee(f'{TOMAS}dia{k}{l}{q}')
        xk = CM.CX + 1280 * (z + .15) / CM.LEJOS                # en qué x del cuadro va
        tarde = DIAS[4] - .26 + .70 * np.clip((2140 - xk) / 2560, 0, 1) + .10
        for m in range(int(np.ceil((D0 + fa * TC) / (TC / 4) - .35)), int((26 + fa * TC) / (TC / 4)) + 3):
            t = m * TC / 4
            fila.append((t, f'{"t" if t - fa * TC > tarde else "m"}{(m * 2) % 8}'))
        finas = [(m * TC / 8, vs[m % 8]) for m in range(int(11.5 / TC * 8), int(28 / TC * 8))]
        G = AN.Banda(ca, fila, finas)
        T0 = lambda t: AN.bulto(t, **AN.LLEVA[lleva])               # como estaba al pintarla
        T = T0
        if lleva == 'monte':                                        # de frente va un poco apartada para que se lea; de lado, pegada a la espalda, que es donde pesa
            T = lambda t: AN.bulto(t, cima=(0, 1.680, -.600 + .285 * CA.suave(12.05, 13.75, t)), echa=8 + 3.0 * CA.suave(12.05, 13.75, t))
        cl = []
        for j in orbita:
            cl.append((float(j), *AN.lee(f'{TOMAS}orb{k}_{j}_carga'), T0((j / 4 + fa) % 1.0 * TC)))
        cl += [(8.0, *AN.lee(f'{TOMAS}dia{k}mc'), T0(0.0)), (9.0, *AN.lee(f'{TOMAS}dia{k}tc'), T0(0.0))]
        C = AN.Rigida(cl, elige=lambda t: self.mando(t - fa * TC, tarde))
        C.T = T
        return dict(G=G, C=C, z=z, x=x, fa=fa, k=k, xk=xk)

    @staticmethod
    def mando(t, tarde):
        q = np.clip((t - 12) / (TC / 4), 0, 7)
        q = q + np.clip((t - (12 + 7 * TC / 4)) / .30, 0, 1)
        return float(q + np.clip((t - tarde) / .22, 0, 1))

    def color(self, t):
        """la paleta del suelo en cada x: la del día que ya ha llegado hasta ahí"""
        L = [CA.MORRENA] + SUELOS

        def f(x):
            k, n = dia_de(x, t)
            o = {}
            for q in ('polvo', 'grava', 'hielo'):
                o[q] = tuple(mix(np.array([p[q][i] for p in L], F32)[k + 1], c_(*NOCHE[q][i])[None], n[:, None]) for i in (0, 1))
            o['cuanto'] = np.array([p['cuanto'] for p in L], F32)[k + 1]
            br = np.array([p.get('bruma', (150, 172, 212)) for p in L], F32)[k + 1]
            o['bruma'] = mix(br, c_(*NOCHE['bruma'])[None], n[:, None])
            return o
        return f

    def oscuro(self, t, x):
        """el color de la sombra que echan: la del polvo de ese día, honda y azulada"""
        p = self.color(t)(np.asarray(x, float))
        return p['polvo'][1] * c_(.44, .46, .60) + c_(6, 8, 14)

    def tinte(self, t, x):
        k, n = dia_de(x, t)
        a = np.vstack([np.ones((1, 3), F32), TINTES])[k + 1]
        return mix(a, TNOCHE[None], n[:, None])

    def lienzo(self, t):
        o, m, f, hor, cx = CM.caravana(t)
        cam = camara(o, f, hor, cx, o + m)
        corre = (t - 2.067) * VEL
        if t < DIAS[0] - .30:
            C = self.pano.pon(cam, t).astype(F32)
        else:
            D = self.tela.en(t)
            a = self.despl(t) * SS
            i, u = int(np.floor(a)), float(a - np.floor(a))
            y0 = int(round(-self.dy * SS))
            Q = np.concatenate([D[y0:, :], np.repeat(D[-1:, :], max(y0, 0), 0)])[:1080 * SS] if y0 > 0 else D[:1080 * SS]
            C = (Q[:, i:i + 1920 * SS] * (1 - u) + Q[:, i + 1:i + 1 + 1920 * SS] * u).astype(F32)
            xf = frente(0, t)
            if xf > -BANDA - 60:                                # lo que la primera noche no ha alcanzado sigue siendo la vuelta
                P = self.pano.pon(cam, t)
                M = self.brocha.en(t)[..., :1]
                M = np.concatenate([M[y0:], np.zeros((max(y0, 0),) + M.shape[1:], F32)])[:1080 * SS] if y0 > 0 else M[:1080 * SS]
                M = np.clip((M[:, i:i + 1920 * SS] - 70) / 110, 0, 1)
                xx = np.arange(1920 * SS, dtype=F32)[None] / SS
                yy = np.arange(1080 * SS, dtype=F32)[:, None] / SS
                on = 34 * np.sin(yy / 41.0) + 22 * np.sin(yy / 17.0 + 2)
                M = np.maximum(M, np.clip((xx - (xf + 250 + on)) / 70, 0, 1)[..., None])      # y más atrás ya no queda ni una rendija
                C = P + (C - P) * M
        # sombras en el suelo
        ma = np.zeros((540, 960), bool)
        k_, _ = dia_de(np.array([960.0]), t)
        sol = DE_DIA['sol_'] if k_[0] < 0 else (MANANA if k_[0] < 4 else TARDE)['sol_']
        quien = []
        for q in self.fila:
            ti = t + q['fa'] * TC
            s = cam.pon(np.array([[q['x'], .4, q['z']]]))[0]
            if s[2] < .4 or s[0] < -330 or s[0] > 2250 or (q['k'] and t < 12.62):
                continue
            c2 = camara(o - np.array((q['x'], 0, q['z'])), f, hor, cx, o - np.array((q['x'], 0, q['z'])) + m)
            quien.append((s[2], q, c2, ti))
            for A in (q['G'], q['C']):
                V = A.malla(ti)[2]
                ma |= PI.sombra(c2, V, A.F, sol, lambda x, z: np.full_like(x, -.832), 2, 5)
        CA.da(C, self.suelo.trazos(cam, corre, self.color(t), sombra=ma.astype(F32)))
        if ma.any():
            CA.da(C, self.suelo.sombras(cam, ma, lambda x: self.oscuro(t, x), [(q['x'], q['z']) for _, q, _, _ in quien]))
        for so, a, b in (('a', -2, -1), ('m', 0, 3), ('t', 4, 7)):
            if a <= dia_de(np.array([2300.0]), t)[0][0] and b >= dia_de(np.array([-400.0]), t)[0][0]:
                CA.da(C, self.suelo.piedras(cam, corre, tinte=lambda c, x: c * self.tinte(t, x), sol=so, solo=lambda x: a <= dia_de(np.array([x]), t)[0][0] <= b))
        salta = None
        for _, q, c2, ti in sorted(quien, key=lambda q: -q[0]):
            ti_ = lambda reg: reg['c0'] * self.tinte(t, MO.centro(reg)[:, 0])
            if q['k'] == 2 and self.vuelo.ok and t >= self.vuelo.SALE:                  # este bidón se va a otra parte
                s = c2.pon(q['C'].malla(ti - t + self.vuelo.SALE)[2][::7])
                salta = .5 * (s[:, :2].min(0) + s[:, :2].max(0)), np.ptp(s[:, 1])
            else:
                figura(C, q['C'], ti, c2, tinte=ti_)
            figura(C, q['G'], ti, c2, tinte=ti_)
        if t > 24.58:                                                              # la última noche los cubre a todos
            q = np.nonzero(self.hu < t)[0]
            if len(q):
                p = np.clip((t - self.hu[q]) / .10, 0, 1)
                CA.da(C, MO.toma(self.ultima, q), (1 - (1 - p) ** 1.7).astype(F32))
            if t > FINA:
                M = np.clip((self.fina.en(t)[..., :1] - 70) / 110, 0, 1)
                xx, yy = np.arange(1920 * SS, dtype=F32)[None] / SS, np.arange(1080 * SS, dtype=F32)[:, None] / SS
                xf = 2000 - (t - FINA) / .40 * 2100 + 300 + 34 * np.sin(yy / 41.0) + 22 * np.sin(yy / 17.0 + 2)
                M = np.maximum(M, np.clip((xx - xf) / 70, 0, 1)[..., None])
                C += (self.campo - C) * M
        if salta:
            self.vuelo.pon(C, *salta, t, self.tinte(t, np.array([708.0]))[0])
        return self.ficha.pon(C, t)
