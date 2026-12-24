"""pose57.py — vista rápida de la marcha, sin tela simulada: para juzgar el gesto antes de coser"""
import sys
sys.path.insert(0, '..')
from montanero import *
from montanero import _patron
import cv2
import raster as RA


def suelo(x, z):
    return .23 * x - .30 * np.maximum(z - .35, 0) - 1.1 * np.maximum(-.75 - z, 0)


def malla_rapida(ma, t, pat):
    c = ma.c
    ma.pose(t)
    Vs, Fs, k = [], [], 0
    def mete(V, F):
        nonlocal k
        T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])
        Vs.append(V); Fs.append(T + k); k += len(V)
    idx, F = recorta(c.V, c.G['body'], np.zeros(len(c.V), bool))
    mete(c.piel(idx), F)
    for q in pat:
        V, F, W, _ = pat[q]
        mete(c.piel(V=V, W=W), F)
    a, e, d = ma.piolet
    mete(*K.tubo([a, a + e * .865], .014, 8))
    mete(*K.tubo([a + e * .865 - d * .11, a + e * .865 + d * .18], .010, 8))
    return np.concatenate(Vs), np.concatenate(Fs)


if __name__ == '__main__':
    cam = RA.CamaraB(520, 640, (0.2, 1.25, 6.4), (0.2, .92, 0), 78)
    fil = []
    for quien, rumbo, kw in (('buhl57', 64, dict(lean=30, cabeza=16, manos=2)), ('kurt57', -62, dict(lean=6, cabeza=10, manos=1, L=.42, T=1.6))):
        s = suelo if rumbo > 0 else suelo
        ma = Marcha(quien, s, 0, 0, rumbo, **kw)
        pat = {**{'p': _patron(ma.c, 'pantalon')['pantalon']}, 'a': _patron(ma.c, 'anorak')['anorak']}
        f = []
        gx, gz = np.meshgrid(np.linspace(-3, 3, 60), np.linspace(-1.5, 2.5, 40))
        G = np.stack([gx, suelo(gx, gz), gz], -1).reshape(-1, 3)
        g = np.arange(gx.size).reshape(gx.shape)
        GF = np.concatenate([np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 3)])
        for t in np.linspace(0, ma.T, 5)[:-1] + .02:
            V, F = malla_rapida(ma, t, pat)
            f.append(RA.gris(cam, np.concatenate([V, G]), np.concatenate([F, GF + len(V)])))
        fil.append(np.hstack(f))
    cv2.imwrite(SA + 'pose57.jpg', np.vstack(fil).astype(np.uint8), [1, 88])
    print('ok')
