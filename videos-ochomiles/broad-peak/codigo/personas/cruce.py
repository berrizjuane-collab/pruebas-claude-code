"""cruce.py — 9 de junio de 1957, en la arista: uno baja de la cima, el otro sube despacio; el que baja da media vuelta para acompañarlo.

    python3 cruce.py cose kurt57|buhl57 anorak|pantalon
    python3 cruce.py monta k W H muestras          (k = número de instante clave, cada 0,475 s)
    python3 cruce.py vista                          (hoja de poses, sin tela)
"""
import os, sys, time
from montanero import *

DUR, CLAVE = 11.4, .475
CAM = dict(ojo=(0.0, 1.42, 7.6), mira=(0.0, .80, 0), lente=53.0)
AZ = 62.0                                                 # la cámara mira al estenordeste: la cima, al sur, queda a la derecha
SOL = (.85, -.27, -.45)                                   # hacia donde viaja la luz: la tarde, baja, desde la izquierda


def suelo(x, z):
    """la arista sube hacia la derecha; delante cae la ladera de Pakistán, detrás la de China"""
    h = .235 * x + .035 * np.sin(1.7 * x + .6) + .018 * np.sin(4.1 * x + 1.3 * z)
    return h - .26 * np.log1p(np.exp((z - .75) * 3.2)) / 3.2 * 1.6 - 1.25 * np.log1p(np.exp((-.62 - z) * 6.0)) / 6.0


class Buhl(Marcha):
    def __init__(self):
        super().__init__('buhl57', suelo, -2.12, .10, 66, L=.30, T=1.9, lean=31, cabeza=18, manos=2)


class Kurt(Marcha):
    """baja tres pasos, se para, da la vuelta y vuelve a subir"""

    def __init__(self):
        super().__init__('kurt57', suelo, 1.95, .02, -64, L=.42, T=1.9, lean=9, cabeza=12, manos=1, apoyo='L')
        self.sube = Marcha('kurt57', suelo, 0, 0, 66, L=.34, T=1.9, lean=22, cabeza=4, manos=1, apoyo='L')
        self.reps = self.reps

    def estado(self, t):
        T1 = 3 * self.T                                                    # 5,7 s: tres pasos
        if t < T1 + 1e-6:
            e = super().estado(t)
            e['cabeza'], e['gira'] = 12 + 4 * s1(2.8, 4.2, t), 0
            return e
        a = super().estado(T1)
        g = lambda q: s1(*q, t)
        # los pies giran de uno en uno
        ru0, ru1 = -64, 66
        o = .5 * (a['pies']['L'][0] + a['pies']['R'][0])
        d1, l1 = self.eje(ru1), self.eje(ru1 + 90)
        fin = {'L': o + d1 * .10 + l1 * .10, 'R': o - d1 * .16 - l1 * .10}
        pies = {}
        for l, v in (('R', (7.55, 8.15)), ('L', (8.15, 8.80)), ('R2', (8.80, 9.35))):
            k = g(v)
            m = l[0]
            med = -4 if l == 'R' else None
            p0 = pies.get(m, (a['pies'][m][0], 0, ru0))
            q1 = (o + self.eje(0) * .02 + self.eje(90) * (-.13)) if l == 'R' else fin[m]
            y1 = 0 if l == 'R' else ru1
            q = p0[0] * (1 - k) + q1 * k
            q[1] = suelo(q[0], q[2]) + .085 * np.sin(np.pi * k)
            pies[m] = (q, 0.0, p0[2] * (1 - k) + y1 * k)
        v = 1 - (1 - g((7.6, 9.2)))
        ru = ru0 + (ru1 - ru0) * v
        cad = .5 * (pies['L'][0] + pies['R'][0])
        cad[1] = min(pies['L'][0][1], pies['R'][0][1]) + self.tob + self.Lp * (.93 + .012 * np.sin(1.6 * t) - .03 * np.sin(np.pi * v))
        res = np.sin(2 * np.pi * (t - self.t0) / self.T)
        # mira a Buhl; después, hacia la cima
        gi = 0 + 16 * s1(5.6, 6.6, t) * 0 + 26 * np.sin(np.pi * s1(7.3, 9.2, t))
        pun0 = a['punta']
        pun1 = o + d1 * .42 + l1 * .30
        pk = g((8.2, 9.0))
        pun = pun0 * (1 - pk) + pun1 * pk
        pun[1] = suelo(pun[0], pun[2]) - .07 + .16 * np.sin(np.pi * pk)
        e = dict(pies=pies, cadera=cad, punta=pun, lean=9 + 9 * v, rumbo=ru, res=res, cabeza=16 - 14 * v, gira=gi)
        if t > 9.5:                                                          # y un paso hacia arriba
            f = (t - 9.5) / 1.9
            u, k = s1(.12, .55, f), s1(.45, .98, f)
            q = fin['R'] + d1 * (.16 + .10 + .34) * u + 0
            q[1] = suelo(q[0], q[2]) + .11 * np.sin(np.pi * u)
            pies['R'] = (q, 22 * np.sin(np.pi * min(1, u * 1.6)) * (u < .62), ru1)
            c0, c1 = cad.copy(), .5 * (pies['L'][0] + fin['R'] + d1 * .60)
            cad = c0 * (1 - k) + (fin['L'] * .35 + (fin['R'] + d1 * .60) * .65) * k
            h = min(pies['L'][0][1], suelo(*(fin['R'] + d1 * .6)[[0, 2]]))
            cad[1] = h + (suelo(cad[0], cad[2]) - h) * .5 + self.tob + self.Lp * (.93 - .035 * np.sin(np.pi * s1(.05, .95, f)))
            e.update(cadera=cad, lean=18 + 5 * np.sin(np.pi * s1(.1, .9, f)))
        return e


GENTE = {'buhl57': Buhl, 'kurt57': Kurt}


def suelo_m():
    """la nieve de la arista, con las huellas de quien ya pasó y las estrías del viento"""
    import cv2
    x, z = np.meshgrid(np.linspace(-4.2, 4.2, 1300), np.r_[np.linspace(-1.9, 1.8, 560), np.linspace(1.81, 4.6, 200)])
    r = np.random.default_rng(9)
    y = suelo(x, z)
    def ru(e, ax, az):
        n = cv2.GaussianBlur(r.standard_normal(x.shape), (0, 0), ax, sigmaY=az)
        return n / n.std()
    y = y + .014 * ru(0, 70, 26) + .0065 * ru(0, 26, 7) + .0022 * ru(0, 7, 3)
    for k in range(9):                                                       # huellas de bajada y de subida
        for sx, dx, la in ((2.35, -.42, 1), (-3.2, .30, -1)):
            q = np.array((sx + dx * k, .06 + .095 * (1 if k % 2 else -1)))
            if (dx < 0 and q[0] < 1.80) or (dx > 0 and q[0] > -2.2):
                continue
            g = np.hypot((x - q[0]) / .165, (z - q[1]) / .075)
            y += -.040 * ss(1.1, .6, g) + .016 * np.exp(-((g - 1.3) / .24) ** 2)
    g = np.arange(x.size).reshape(x.shape)
    o = nueva('suelo', bl(np.stack([x, y, z], -1).reshape(-1, 3)), np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4).tolist())
    return K.pon(o, K.material('nieve', (.82, .85, .90), .85, relieve=((14, .010), (60, .004), (190, .0018)), brillo=.15), 20)


def monta(k, W, H, muestras, ruta=None, solo=None):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.27, .43, .88, 1), .40
    t = k * CLAVE
    suelo_m()
    mi = {'buhl57': None, 'kurt57': None}
    for q in GENTE:
        if solo in (None, q):
            ma = GENTE[q]()
            viste_marcha(ma, 'cruce_' + q, min(t, DUR), mi[q], gaf=1.0)
    sol(SOL, 5.6, (1.0, .76, .50), .8)
    camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H)
    ruta = ruta or f'{SA}cruce_{k:02d}'
    exporta(ruta + '.npz', dict(CAM, W=W, H=H))
    marco(ruta + '.npz')
    pases(ruta + '.exr', muestras)


def solo_suelo(W, H, muestras):
    sc = vacia()
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (.27, .43, .88, 1), .40
    suelo_m()
    sol(SOL, 5.6, (1.0, .76, .50), .8)
    camara(CAM['ojo'], CAM['mira'], 49.5, W, H, (0, -.0104))         # el encuadre del cuadro: algo más abierto que el de los estudios
    pases(f'{SA}cruce_suelo.exr', muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'suelo':
        solo_suelo(*(int(a) for a in sys.argv[2:5]))
    elif sys.argv[1] == 'cose':
        cose_marcha(GENTE[sys.argv[2]](), 'cruce_' + sys.argv[2], sys.argv[3], 0.0, DUR, CLAVE)
        asienta_tela(GENTE[sys.argv[2]](), 'cruce_' + sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'asienta':
        asienta_tela(GENTE[sys.argv[2]](), 'cruce_' + sys.argv[2], sys.argv[3], mira=True)
    elif sys.argv[1] == 'monta':
        monta(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    else:
        sys.path.insert(0, '..')
        import cv2
        import raster as RA
        from pose57 import malla_rapida, _patron
        cam = RA.CamaraB(640, 360, **CAM)
        ma = {q: GENTE[q]() for q in GENTE}
        pat = {q: {'p': _patron(ma[q].c, 'pantalon')['pantalon'], 'a': _patron(ma[q].c, 'anorak')['anorak']} for q in ma}
        gx, gz = np.meshgrid(np.linspace(-4, 4, 80), np.linspace(-1.9, 4.5, 60))
        G = np.stack([gx, suelo(gx, gz), gz], -1).reshape(-1, 3)
        g = np.arange(gx.size).reshape(gx.shape)
        GF = np.concatenate([np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 3)])
        f = []
        for t in (0, 1.4, 3.3, 5.7, 7.2, 8.0, 8.5, 9.1, 10.3):
            V, F, k = [G], [GF], len(G)
            for q in ma:
                v, ff = malla_rapida(ma[q], t, pat[q])
                V.append(v); F.append(ff + k); k += len(v)
            f.append(RA.gris(cam, np.concatenate(V), np.concatenate(F)))
        cv2.imwrite(SA + 'cruce_poses.jpg', np.vstack([np.hstack(f[i:i + 3]) for i in (0, 3, 6)]).astype(np.uint8), [1, 88])
