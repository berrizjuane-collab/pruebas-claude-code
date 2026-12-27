"""suizos.py — de 26,0 a 33,8 s. La roca en sombra a la que se arrimó el pincel se queda en dos motas oscuras: la nieve se pinta alrededor, y las motas
son dos personas vistas desde muy arriba. Es el 18 de mayo de 1956. Se baja hasta ellas y, al final, quien va delante tapa el cuadro.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import cumbre as CU
import motor as MO
import mundo as MU
import muro
import piel as PI
import raster as RA
import sitio as SI
from base import F32, lum, smooth
from escenas.fila import tiempos
from escenas.ladera import HORAS, Ladera
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
G = MO.CACHE + 'gente/'
HORAS['1956'] = (*SI.SOL_, (((74, 96, 150), (248, 230, 200)), ((36, 37, 56), (184, 138, 92)), ((104, 74, 42), (230, 172, 84)), (22, 28, 58)))
OSCURO = c_(30, 32, 48)


class Suizos(MO.Escena):
    nombre = 'suizos'

    def __init__(self, solo=None):
        super().__init__()
        self.la = Ladera()
        self.allana()
        self.hora(self.la.h, CU.tinta, self.la.s.muestra)
        self.hora(self.la.v, MU.tinta, MU._muestra)
        self.fi = self.fina()
        ks = [t for t, _ in tiempos('suizos_??.??_t.npz')]
        de = [(t, q[:-4]) for t, q in tiempos('suizos_??.??.npz')]
        self.gente = PI.carga([f'{G}suizos_{t:05.2f}' for t in ks], ks, de if len(de) > len(ks) else None)
        self.gente.imprime = True
        self.pz = np.array([n[1] not in (0, 20) and n[0] != 'cuerda' for n in self.gente.noms])     # la nieve y las paredes tapan y hacen sombra, pero no se pintan con ellos
        self.nevada = np.array([n[0] == 'nieve' for n in self.gente.noms])
        k = [n[0] for n in self.gente.noms].index('cuerda')
        self.soga = slice(sum(n[2] for n in self.gente.noms[:k]), sum(n[2] for n in self.gente.noms[:k + 1]))
        self.t0g = min(ks[0], de[0][0])
        self.aqui = SI.al_mundo((0, 0, -3.0))
        self.nieve(ks)
        self.horas()

    # ------------------------------------------------------------ la nieve y la roca
    def allana(self):
        """donde pisan, el relieve de un metro se rinde al plano de nieve que pisan: si no, la cámara, que va a dos metros del suelo, quedaría enterrada"""
        s = self.la.s
        z = s.m['z']
        o = SI.al_mundo((0, 0, -5))
        j0, i0 = int((o[0] - CU.X0) / CU.P), int((CU.Y1 - o[1]) / CU.P)
        i, j = np.meshgrid(np.arange(i0 - 45, i0 + 46), np.arange(j0 - 45, j0 + 46), indexing='ij')
        p = SI.al_sitio(np.stack([CU.X0 + (j + .5) * CU.P, CU.Y1 - (i + .5) * CU.P, z[i, j]], -1))
        d = np.hypot(np.maximum(np.abs(p[..., 0]) - 6, 0), np.maximum(np.abs(p[..., 2] + 5) - 9, 0))
        n = z.copy()
        n[i, j] += ((SI.piso(p[..., 0], p[..., 2]) - .10 - p[..., 1]) * (1 - smooth(1.0, 14.0, d))).astype(z.dtype)
        x, y = self.la.h['Q'][..., 0], self.la.h['Q'][..., 1]
        k = (np.abs(x - o[0]) < 45).all(1) & (np.abs(y - o[1]) < 45).all(1)
        self.la.h['Q'][k, :, 2] += s.muestra(n - z, x[k], y[k])
        s.m = {**s.m, 'z': n}

    @staticmethod
    def hora(h, tinta, mu, q='1956'):
        """el color de cada pincelada a la hora de esa tarde"""
        f = f'{MO.CACHE}color_{q}_{len(h["w"])}.npy'
        if not os.path.exists(f):
            x, y = h['Q'][:, 0, 0], h['Q'][:, 0, 1]
            c0 = mu(tinta(*HORAS['tarde'])[0], x, y)
            de, l0 = h['col'] - c0, lum(c0)[:, None]
            c = mu(tinta(*HORAS[q])[0], x, y)
            np.save(f, np.clip(c + de * np.clip((lum(c)[:, None] + 20) / (l0 + 20), .3, 1.1), 0, 252).astype(F32))
        c = np.load(f)
        l = lum(c)[:, None]
        ni = np.clip(1 - np.abs(c - l).max(1, keepdims=True) / 60, 0, 1) * smooth(130, 190, l)                                  # la nieve al sol, más limpia
        c = c + (c_(248, 238, 220) * np.clip(l / 190, .88, 1.02) - c) * .80 * ni
        az = smooth(4, 30, c[:, 2:] - c[:, :1]) * smooth(50, 80, l) * smooth(150, 120, l)                                      # y la que está en sombra, un poco más clara
        h['c_' + q] = np.clip(c + (c_(92, 112, 166) - c) * .38 * az, 0, 252).astype(F32)

    def fina(self):
        """alrededor de ellos, pinceladas de un palmo"""
        f = MO.CACHE + 'siembra_1956.npz'
        if not os.path.exists(f):
            o = SI.al_mundo((0, 0, -9))
            C = CU.tinta(*HORAS['1956'])[0]
            h = MU.siembra(C, [(1.5, 0), (.75, 0), (.38, 3)], (o[0] - 44, o[1] - 44, o[0] + 44, o[1] + 44), seed=56, tierra=self.la.s)
            h['c_1956'] = h['col']
            np.savez(f, **h)
        d = np.load(f)
        return {k: d[k] for k in d.files}

    def nieve(self, ks):
        """la nieve que pisan, pintada una sola vez; su luz y sus sombras, de cada instante"""
        ru = G + 'suizos_nieve_t.npz'
        if not os.path.exists(ru):
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'personas'))
            import suizos as PS                                                                 # la malla de la nieve está con las personas
            V, F = PS.ladera(31.0)
            B = PS.Suizos.BASE
            cam = RA.CamaraB(W, H, B['ojo'], B['mira'], B['lente'])
            F = np.concatenate([F[:, :3], F[:, [0, 2, 3]]])
            x, y = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
            an = np.full((H, W), np.radians(-9), F32) + .25 * np.sin(x / 310) * np.cos(y / 170)                 # el viento peina la nieve a través de la ladera
            muro.pinta(G + 'suizos_nieve.exr', cam, V, F, ru, an, manos=((56, 90, None), (30, 74, 11), (15, 60, 10), (7.5, 52, 12), (4.0, 44, 17)), expo=1.10, largo=5.5)
        cl = [(t, f'{G}suizos_{t:05.2f}_r.exr', self.camb(t)) for t in ks]
        self.pisa = muro.Muro(ru, cl, expo=1.10, tinte=(1.02, .99, .945), blando=1.4, k=.9, h=(60, 14), hondo=(52, 66, 108))

    @staticmethod
    def camb(t):
        c = SI.camara_suizos(t)
        return RA.CamaraB(W, H, c['ojo'], c['mira'], c['lente'])

    @staticmethod
    def ojo(cam):
        return MU.Ojo(W, H, SI.al_mundo(cam.o), SI.al_mundo(cam.mira), 2 * np.degrees(np.arctan(18 / cam.lente)))

    # ------------------------------------------------------------ cuándo nace cada trazo
    def horas(self):
        cam = self.camb(self.t0)
        o = self.ojo(cam)
        V = self.gente.malla(self.t0g)[2]
        q = self.gente.Q
        self.sitio = [cam.pon(V[np.unique(self.gente.F[q == k])]).mean(0)[:2] for k in range(2)]
        r = np.random.default_rng(1956)
        m = CU.local()
        self.nace = []
        for h, mas in ((self.la.v, .55), (self.la.h, .0), (self.fi, .03)):
            P, z = o.pon(h['Q'][:, 2].astype(np.float64))
            d = np.min([np.hypot(P[:, 0] - x, P[:, 1] - y) for x, y in self.sitio], 0)
            l = lum(h['c_1956'])
            luz = smooth(105, 175, l)                                                                # primero el sol, luego la sombra, y al final la roca
            ro = self.la.s.muestra(m['roca'], h['Q'][:, 2, 0], h['Q'][:, 2, 1]) if h is not self.la.v else 0
            n = self.t0 + .02 + .62 * np.clip(d / 1250, 0, 1.2) ** .8 + .30 * (1 - luz) + .24 * np.clip(ro, 0, 1) + mas + .055 * h['niv'] + .10 * r.random(len(l))
            n[z < 3] = self.t0
            self.nace.append(n.astype(F32))

    # ------------------------------------------------------------ el cuadro
    def lienzo(self, t):
        cam = self.camb(t)
        o = self.ojo(cam)
        D = self.la.fondo(o)
        C = self.C.copy()
        luces = {'1956': 1.0}
        ya = t > self.t0 + 1.55
        if ya:
            self.la.imprime(C, o, D, luces, .86)
        capas = [(self.la.v, 60, 80, .0, 14.0), (self.la.h, 3.0, 190, .0, 3.5), (self.fi, 2.2, 150, .0, 1.3)]
        lej = float(np.linalg.norm(cam.o))
        for (h, cerca, wmax, _, tol), n in zip(capas, self.nace):
            r = MU.visibles(o, h, D, 2, wmin=1.2, wmax=wmax, cerca=cerca, tol=tol, corta=.30 if h is self.la.v else .12 if h is self.la.h else .05)
            i = r['id']
            c = self.la.color(h, i, luces)
            if lej < 14 and h is not self.la.v:                                                # al llegar, la nieve de alrededor se aclara hasta la que pisan
                l = lum(c)[:, None]
                k = smooth(48, 10, np.linalg.norm(h['Q'][i, 2].astype(np.float64) - self.aqui, axis=1))[:, None] * float(smooth(14, 5, lej))
                c = c + (c_(240, 235, 226) * np.clip(l / 188, .86, 1.03) - c) * .85 * k * smooth(135, 165, l) * np.clip(1.3 - np.abs(c - l).max(1, keepdims=True) / 45, 0, 1)
            if h is self.la.v:                                                                # el aire que hay debajo
                d = np.linalg.norm(h['Q'][i, 2].astype(np.float64) - o.o, axis=1)
                c = c + (c_(138, 154, 186) - c) * (.55 * (1 - np.exp(-d / 2600)))[:, None]
            elif h is self.fi and lej > 6:
                c = self.sombras(c, h['Q'][i, 2], t)
            r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
            if not ya:
                q = np.nonzero(n[i] <= t)[0]
                r, i = MO.toma(r, q), i[q]
                dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - n[i]) / .16, 0, 1)) ** 1.6).astype(F32))
            else:
                dibuja(C, r, 0, len(i), MO.diente(), SS, U)
        self.junto(C, t, cam, lej)
        self.personas(C, t, cam, lej)
        return C

    def sombras(self, c, Q, t):
        """la sombra que echan en la ladera, vista de lejos: se proyecta el cuerpo sobre la nieve según el sol"""
        V = self.gente.malla(max(t, self.t0g))[2].astype(np.float64)[::3]
        s = SI.hacia_el_sol()
        k = (V[:, 1] - SI.piso(0, V[:, 2])) / (s[1] - SI.PEND * s[2])                         # cuánto hay que bajar por el rayo hasta el plano
        p = V - s * k[:, None]
        g = np.zeros((420, 420), np.uint8)
        a, b = ((p[:, 0] + 10) / .05).astype(int), ((p[:, 2] + 16) / .05).astype(int)
        m = (k > .02) & (a >= 0) & (b >= 0) & (a < 420) & (b < 420)
        g[a[m], b[m]] = 1
        g = cv2.GaussianBlur(cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(F32), (0, 0), 1.0)
        q = SI.al_sitio(Q)
        i, j = np.clip((q[:, 0] + 10) / .05, 0, 419).astype(int), np.clip((q[:, 2] + 16) / .05, 0, 419).astype(int)
        f = g[i, j] * smooth(120, 190, lum(c)) * .9
        return c + (c_(84, 104, 154) - c) * f[:, None]

    def junto(self, C, t, cam, lej):
        """la nieve de cerca, con sus huellas. Mientras se cae hacia ellos va brotando a su alrededor: primero donde pisan, al final hasta el borde del cuadro"""
        if lej > 15.5:
            return
        d = self.pisa.d
        me = d['Q'][:, 2].astype(np.float64)
        if not hasattr(self, 'brota'):
            r = np.hypot(np.maximum(np.abs(me[:, 0]) - .8, 0), np.maximum(np.abs(me[:, 2] + 3.6) - 2.6, 0) * .8)
            z = PI_azar(d['sem'].astype(np.int64))
            p = RA.CamaraB(W, H, (-1.05, 2.35, .95), (.10, -.95, -2.05), 21)                  # el ojo con el que se pintó: donde se acababa aquel cuadro, se acaban las pinceladas
            a = p.pon(me)
            orilla = np.minimum(np.minimum(5 - np.abs(me[:, 0]), me[:, 2] + 13), np.min([a[:, 0], W - a[:, 0], H - a[:, 1]], 0) * a[:, 2] / p.f * 1.5)
            self.brota = np.minimum(14.6 - 1.75 * np.clip(r, 0, 6.2) + 1.3 * z, 1.2 + 3.0 * orilla + 3.6 * z) - .32 * d['niv'].astype(float)
            q = SI.al_mundo(me)
            c = self.la.s.muestra(CU.tinta(*HORAS['1956'])[0], q[:, 0], q[:, 1])
            l = lum(c)[:, None]
            self.de_lejos = c + (np.where(l > 130, c_(236, 224, 202), c_(84, 104, 160)) - c) * .6
        r = self.pisa.en(min(t, self.t1), cam)
        P = r['P'].reshape(-1, 5, 2)
        z = cam.pon(me)[:, 2]
        u = np.clip((self.brota - lej) / .9, 0, 1)
        q = np.nonzero((u > 0) & (z > .25) & (r['w0'] < 260) & (np.abs(P[:, 2, 0] - W / 2) < W * .75) & (np.abs(P[:, 2, 1] - H / 2) < H * .8))[0]
        if not len(q):
            return
        c = r['c0']
        l = lum(c)[:, None]
        c = c + (c * c_(.80, .87, 1.0) - c) * .75 * smooth(168, 128, l)                       # la sombra, más honda: encima va el texto
        c = c + (self.de_lejos - c) * float(smooth(4.5, 12.5, lej)) * .85
        r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
        r['w0'] = r['w1'] = np.maximum(r['w0'], 1.3)
        dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=u[q].astype(F32))

    def personas(self, C, t, cam, lej):
        g = self.gente
        r, V, Z = g.en(max(t, self.t0g), cam, piezas=self.pz)
        if lej > 9:                                                                      # tan pequeñas, lo fino sobra
            r = MO.toma(r, np.nonzero(r['w0'] > .55)[0])
            r['w0'] = r['w1'] = np.maximum(r['w0'], 1.3)
        a = float(smooth(27.15, 28.35, t))                                                # dos motas de la roca de antes; al acercarse, tela y cuero
        z = float(smooth(33.22, 33.80, t))                                                # y al final, otra vez roca
        c = OSCURO * (.8 + .5 * PI_azar(r['id'])[:, None]) + (r['c0'] - OSCURO) * a if a < 1 else r['c0']
        if z > 0:
            q = np.zeros(len(c)) + (r['quien'] == 0) * z
            c = c + (c_(34, 33, 46) * (.75 + .5 * PI_azar(r['id'])[:, None]) - c) * (.93 * q)[:, None]
        r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
        g.mancha(C, r, .62 if a >= 1 else .9)
        dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
        self.cuerda(C, V[self.soga].reshape(-1, 10, 3).mean(1), Z, cam, t)

    def cuerda(self, C, Q, Z, cam, t):
        """la que los une, de cáñamo: pinceladas largas y seguidas sobre su recorrido, cada una siempre en el mismo trozo. Con el pincel de los cuerpos, de tan fina, quedaría a pedazos"""
        x, y, z = cam.pon(Q).T
        i, j = np.clip(y / 2, 0, Z.shape[0] - 1).astype(int), np.clip(x / 2, 0, Z.shape[1] - 1).astype(int)
        lejos = cv2.dilate(np.where(Z > 1e8, 0, Z).astype(F32), np.ones((3, 3), np.uint8))[i, j]
        T = self.gente.debajo[1][i, j]
        encima = (T >= 0) & self.nevada[self.gente.I[T]]                                  # la nieve no la tapa: está posada en ella
        ve = (z > .25) & (np.abs(x - W / 2) < W * .6) & (np.abs(y - H / 2) < H * .6) & (z < lejos + np.where(encima, .6, .05))
        i, j = np.clip(y * SS, 8, H * SS - 9).astype(int), np.clip(x * SS, 8, W * SS - 9).astype(int)
        l = np.stack([lum(C[i + a, j + b]) for a, b in ((-7, -5), (-7, 5), (7, -5), (7, 5), (0, 0))]).max(0)
        sol = np.convolve(np.pad(smooth(125, 170, l), 4, 'edge'), np.ones(9) / 9, 'valid')
        w = np.maximum(.0145 * cam.f / np.maximum(z, .25), 1.7)
        T = [[], [], []]
        for k in range(16):
            q = np.arange(max(0, 10 * k - 1), min(160, 10 * k + 12))
            q = q[ve[q]]
            u = float(np.clip((t - 28.0 - .045 * k) / .12, 0, 1))
            if len(q) < 3 or u <= 0:
                continue
            s = np.linspace(0, 1, 12) * (len(q) - 1)
            P = np.stack([np.interp(s, np.arange(len(q)), e[q]) for e in (x, y)], 1)
            e, o, a = float(sol[q].mean()), w[q[0]], w[q[-1]]
            for n, (dy, gr, som, luz, seco) in enumerate(((.75, 1.1, c_(66, 84, 138), c_(128, 134, 166), .5), (0, 1.0, c_(62, 56, 70), c_(150, 114, 74), .15), (-.22, .42, c_(124, 112, 112), c_(232, 204, 158), .4))):
                T[n].append((P + (0, dy * .5 * (o + a)), o * gr, a * gr, som + (luz - som) * e, k * 7919 + n * 104729 + 17, seco, u))
        for c in T:
            if c:
                P, o, a, k, h, seco, u = zip(*c)
                r = MO.registro(np.array(P), np.array(o), np.array(k), np.array(h, np.uint32), np.array(seco))
                r['w1'] = np.array(a, F32)
                dibuja(C, r, 0, len(c), MO.diente(), SS, U, prog=np.array(u, F32))

    def fuerza(self, t):
        u = float(smooth(26.0, 26.9, t))
        a, b = dict(tiza=(.52, .42, .34), hueco=.74, borde=.85, tono=.42), dict(tiza=(.60, .50, .40), hueco=.66, borde=.85, tono=.5)
        return {k: tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u for k in a}


def PI_azar(i):
    return ((np.asarray(i, np.int64) * 2654435761) % 4294967296 / 4294967296.0).astype(F32)


if __name__ == '__main__':
    import time
    import letras
    VER = os.environ.get('LHOTSE_VER', MO.SALIDA)
    a = time.time()
    e = Suizos()
    print('lista', f'{time.time() - a:.1f} s', [len(x) for x in e.nace], e.sitio)
    e.empieza(MO.lee_base('suizos', (30, 30, 42)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = letras.pon(MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t)), t)
        im = np.clip(im, 0, 255)[..., ::-1].astype(np.uint8)
        cv2.imwrite(f'{VER}/suizos_{t:05.2f}.jpg', im, [1, 92])
        tira.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f'{VER}/suizos_tira.jpg', np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
