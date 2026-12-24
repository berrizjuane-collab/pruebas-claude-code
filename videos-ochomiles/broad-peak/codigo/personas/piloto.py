"""piloto.py — 2022: quien vuela, colgado de su silla y visto desde atrás. Se pinta aparte y la escena lo lleva por el aire.

    python piloto.py monta W H muestras ; python piloto.py pinta
"""
from montanero import *
from montanero import _patron

CAM = dict(ojo=(.55, .95, 5.6), mira=(0, .28, 0), lente=62.0)
QUIEN['vedrines22'] = dict(formas={JM: .85, VM: .15, UM: 1.0, 'head/head-oval': .3}, edad=.4, gesto=FRIO(), piel=dict(foto=f_('young'), tinte=(.88, .70, .60), sangre=.8, sombra=.2, relieve=.001), vello=(.3, .003, (.07, .045, .03)), iris=(.06, .06, .05),
                           ropa='pluma', anorak=(.045, .062, .150), pantalon=(.020, .022, .032), gorro=(.72, .72, .70), guante=(.05, .05, .055), polaina=(.05, .05, .06))


class Colgado(Marcha):
    def __init__(self):
        super().__init__('vedrines22', lambda x, z: 0.0, 0, 0, 180)
        self.piolet = None

    def pose(self, t):
        c = self.c
        d, lat = self.eje(180), self.eje(270)                                  # mira hacia el fondo
        p = {'root': [('g', X, 14), ('g', Y, 180)]}
        for h, k in (('spine05', 3), ('spine04', 4), ('spine03', 5), ('spine02', 5), ('spine01', 4)):
            p[h] = [('l', X, k)]
        for h, k in (('neck01', .2), ('neck02', .22), ('neck03', .23), ('head', .35)):
            p[h] = [('l', X, -26 * k), ('l', Y, 22 * k)]
        p.update(dict(QUIEN[self.quien]['gesto']))
        p.update(self.puno)
        c.posa(p)
        r = -np.asarray(.5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R')))
        c.posa(p, 1.0, r)
        ab = {'L': 1, 'R': -1}
        ca = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        p = piernas(c, p, r, {'L': (ca + d * .44 - (0, .60, 0) + lat * .15, d + (0, .5, 0) + lat * .3), 'R': (ca + d * .54 - (0, .50, 0) - lat * .17, d + (0, .5, 0) - lat * .3)})
        for l in 'LR':
            p[f'foot.{l}'] = [('a', d * .85 - (0, .42, 0) + lat * .12 * ab[l])]
        c.posa(p, 1.0, r)
        ho = {l: c.punto(f'upperarm01.{l}') for l in 'LR'}
        p = brazos(c, p, r, {'L': (ho['L'] + (0, .235, 0) + d * .16 + lat * .10, lat * 1.0 - (0, .55, 0)), 'R': (ho['R'] + (0, .150, 0) + d * .20 - lat * .12, -lat * 1.0 - (0, .55, 0))})
        for l in 'LR':
            p = orienta(c, p, r, l, d * .75 - lat * .35 * ab[l] + (0, .35, 0), d * -.4 + (0, .9, 0), self.reps[l])
        c.posa(p, 1.0, r)
        return p, r


def silla(c):
    """la silla: respaldo con la mochila, dos cintas y los mosquetones"""
    cu, ca = c.punto('neck01'), .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
    e = (cu - ca) / np.linalg.norm(cu - ca)
    x, y = np.array((-1.0, 0, 0)), np.cross((-1.0, 0, 0), e)
    n = 40
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    V = []
    for h, w, g in ((-.10, .10, .05), (-.06, .17, .09), (.04, .19, .115), (.18, .18, .125), (.32, .165, .11), (.42, .14, .085), (.47, .08, .045)):
        q = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6
        V.append(ca + e * h + np.array((0, 0, .155)) + np.outer(w * q[0], x) + np.outer(g * q[1], (0, 0, 1.0)))
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(6) for j in range(n)] + [list(range(n))[::-1], list(range(6 * n, 7 * n))]
    K.pon(nueva('mochila', bl(V), F), K.material('mochila', (.50, .47, .42), .8, brillo=.2, relieve=((40, .006), (12, .012)), tinte=.2), 6, 2)
    par = []
    for s in (-1, 1):
        par.append(K.tubo([ca + (s * .17, .02, .08), ca + (s * .20, .20, -.02), (s * .235, -.10, -.02), (s * .235, .14, 0), (s * .24, .62, .02)], .014, 8))
        par.append(K.tubo([ca + (s * .17, .02, .08), ca + (s * .20, -.04, -.14), ca + (s * .10, -.06, -.30)], .016, 8))
    V, F = K.une(par)
    K.pon(nueva('cintas', bl(V), F), K.material('cinta', (.62, .30, .06), .7, brillo=.2), 6)


def casco(c):
    casquete(c, K.material('casco', (.80, .80, .78), .35, brillo=.5), 4, baja=-.40, frente=.62, holgura=.026, seed=9, sub=2, grueso=.006)


if __name__ == '__main__':
    ruta = SA + 'piloto'
    if sys.argv[1] == 'monta':
        W, H, mu = (int(a) for a in sys.argv[2:5])
        ma = Colgado()
        c = ma.c
        for cual in ('anorak', 'pantalon'):                                       # sin simular: es pequeño y va tenso por las cintas
            V, F, Wp, _ = _patron(c, cual)[cual]
            ma.pose(0)
            P = bl(c.piel(V=V, W=Wp))
            np.savez(f'{CA}m_piloto_{cual}.npz', P=P[None].astype(np.float32), F=np.array(F), R=V, t=np.zeros(1), tob=ma.tob)
        sc = vacia()
        bg = sc.world.node_tree.nodes['Background'].inputs
        bg[0].default_value, bg[1].default_value = (.42, .60, .92, 1), .75
        sol((-.45, -.62, -.64), 4.2, (1.0, .96, .88), .6)
        viste_marcha(ma, 'piloto', 0.0, None, gaf=None)
        casco(c)
        silla(c)
        camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H)
        exporta(ruta + '.npz', dict(CAM, W=W, H=H))
        marco(ruta + '.npz')
        pases(ruta + '.exr', mu)
    else:
        sys.path.insert(0, '..')
        import cv2
        import motor as MO
        import piel
        import raster as RA
        T, m, I, Z = piel.objetivo(ruta + '.exr')
        tr, C = piel.pinta(T, m, 3, esc=1.5)
        R = MO.junta(*tr)
        cam = json.loads(str(np.load(ruta + '.npz')['cam']))
        q = RA.CamaraB(cam['W'], cam['H'], cam['ojo'], cam['mira'], cam['lente']).pon(np.array([(0, 0, 0), (0, 1.0, 0)], float))
        np.savez(CA + 'piloto.npz', hombros=q[0, :2], ppm=np.linalg.norm(q[1, :2] - q[0, :2]), **{k: R[k] for k in MO.CAMPOS + ('P',)})
        cv2.imwrite(SA + 'piloto.jpg', np.clip(cv2.resize(C, (cam['W'], cam['H']), interpolation=cv2.INTER_AREA), 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
        print(len(R['cnt']), 'trazos', q)
