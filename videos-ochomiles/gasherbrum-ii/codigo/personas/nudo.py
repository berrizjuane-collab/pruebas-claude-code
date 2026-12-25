"""nudo.py — la mano que suelta los amarres: el mismo porteador, la misma cuerda y el mismo sitio del cuadro en que Moro acaba de cerrar el guante.

    python nudo.py cose            la manga, simulada en las dos posturas
    python nudo.py mira            las dos posturas, en gris
"""
import sys

import corro
from corro import *

#        dónde está la muñeca, hacia dónde van los dedos y hacia dónde mira el dorso (ejes de Moro: x a la derecha del cuadro, z hacia nosotros)
AGARRA = ((.075, 1.115, .42), (-.80, -.10, .42), (.22, .92, .34))
TIRA = ((.165, 1.095, .44), (-.76, -.02, .50), (.30, .90, .36))


class Desata:
    cual = 'nudo'
    q = dict(asiento=0.0)
    poses = {'coge': (0.0,), 'tira': (1.0,)}

    def __init__(self, quien='balti'):
        c = self.c = Cuerpo(QUIEN[quien]['formas'])
        c.nombre = self.quien = quien

    def pose(self, k=0.0, s=1.0):
        """de pie a la derecha, de perfil: solo entran en el cuadro su brazo izquierdo y un costado"""
        c = self.c
        p = {'root': [('g', X, 6), ('g', Y, -78)]}
        for h, w in (('spine05', .26), ('spine04', .26), ('spine03', .20), ('spine02', .15), ('spine01', .13)):
            p[h] = [('l', X, w * (16 - 7 * k))]
        for h, w in (('neck01', .22), ('neck02', .24), ('neck03', .22), ('head', .32)):
            p[h] = [('l', X, w * 14)]
        rep = {'L': mano(c, p, 'L', (74, 88, 50), abre=(-50, 3, 0, -3, -6), pulgar=(10, 30, 30)), 'R': mano(c, p, 'R', (16, 22, 14))}
        c.posa(p, s)
        r = np.array((.452 + .070 * k, 1.330, .300)) - c.punto('upperarm01.L')
        a, b, d = (np.array(u) * (1 - k) + np.array(v) * k for u, v in zip(AGARRA, TIRA))
        ho = c.punto('upperarm01.R') + r
        p = brazos(c, p, r, {'L': (a, np.array((.55, -1.0, .10))), 'R': (ho + (-.10, -.44, -.02), np.array((.3, -.4, -1.0)))})
        p = orienta(c, p, r, 'L', b, d, rep['L'])
        p = orienta(c, p, r, 'R', np.array((-.2, -1.0, .1)), np.array((0, .1, -1.0)), rep['R'])
        c.posa(p, 1.0, r)
        self.p, self.r = p, r
        return p, r


def viste_nudo(ma, nom):
    """solo entra el brazo: el puño y la manga del kameez con que empezó la película"""
    c, q = ma.c, QUIEN[ma.quien]
    ma.pose(*ma.poses[nom])
    m = c.cab['wrist.L'][0]
    piel(c, 'balti', lambda V: V[:, 0] > m - .085, frio=.25, sub=2)
    lana = lambda n, col, **k: K.material(n, col, .92, **{**dict(brillo=.10, relieve=((620, .0008), (60, .0022)), tinte=.16, pelusa=.25), **k})
    P, F, R = prenda_c(ma, 'kameez', nom)
    P = alisa(P, F, 3, .5)
    F = [g for g in F if all(R[i, 0] > .150 for i in g)]
    P = alisa_borde(P, F)
    # el puño de la manga, algo más ceñido: se ve la muñeca y no el forro
    w, e = c.punto('wrist.L'), c.punto('lowerarm01.L')
    d = (e - w) / np.linalg.norm(e - w)
    us = np.unique([i for g in F for i in g])
    v = P[us] - w
    s = v @ d
    ro = v - s[:, None] * d
    h = np.linalg.norm(ro, axis=1)
    s0 = np.percentile(s, .6)
    u = np.cross(d, (0, 1.0, 0)); u /= np.linalg.norm(u)
    an = np.arctan2(ro @ np.cross(u, d), ro @ u)
    tope = .0445 + .40 * np.maximum(s - s0 - .018, 0) + .0030 * np.sin(6 * an + 90 * s) + .0016 * np.sin(13 * an)
    k = ss(.16, .02, s - s0)
    P[us] = P[us] - ro * (k * np.where(h > tope, 1 - tope / np.maximum(h, 1e-6), 0))[:, None]
    o = nueva('kameez', bl(P), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0032
    K.pon(o, lana('kameez', q['kameez']), 2, 1)


def toma(ruta, nom, cam, muestras=22, luz=None):
    from cordada import alumbra
    t0 = time.time()
    ma = Desata()
    vacia()
    viste_nudo(ma, nom)
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
    alumbra(**luz)
    t1 = time.time()
    exporta(ruta + '.npz', cam)
    if muestras:
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'montar {t1 - t0:.0f} s · pintar {time.time() - t1:.0f} s', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_corro(Desata(), ('kameez',))
