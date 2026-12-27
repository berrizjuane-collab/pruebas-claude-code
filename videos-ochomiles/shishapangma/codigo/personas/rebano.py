"""rebano.py — el yak que bebe en la orilla y los que echan a andar por ella.

    python3 rebano.py tomas orilla [muestras] [a/b]     las mallas del que bebe, y con muestras, sus claves de color
    python3 rebano.py tomas anda [muestras] [a/b]       un ciclo de su paso
"""
import os
import sys
import time

from comun import *
from montanero import exporta, marco
from tienda import CAM_O, LUZ_O, alumbra_o, suelo_y
from yak import CA, Yak, anda, bebe

X0, Z0, RU = 1.53, -.56, -64.0                                                  # dónde bebe
BAJA = (15.15, 16.80)                                                          # cuándo baja la cabeza: el morro llega al agua con la nota


def baja(t):
    u = np.clip((t - BAJA[0]) / (BAJA[1] - BAJA[0]), 0, 1)
    return u * u * (3 - 2 * u)


def en_orilla(t):
    u = float(baja(t))
    p = bebe(t, 0.0, u)
    p['cuello'] += 5.5 * u
    return dict(p, x=X0, y=float(suelo_y(X0, Z0)), z=Z0, rumbo=RU)


PM, DI = 150.0, 26.0
CAM_A = dict(W=560, H=360, ojo=(0, .80, DI), mira=(0, .80, 0.0), lente=PM * DI / 560 * 36)
#              cámara, postura(t), mallas, claves de color, quién
COSAS = dict(
    orilla=(CAM_O, en_orilla, np.r_[np.arange(9.6, 14.9, .70), np.arange(15.0, 17.2, .175), np.arange(17.25, 21.1, .175)], (10.3, 15.75, 16.2, 17.05), dict(seed=1)),
    anda=(CAM_A, lambda t: dict(anda(t), z=0.0, x=0.0, rumbo=90 - 12), np.arange(0, 2.1 - 1e-6, .175), np.arange(0, 2.1 - 1e-6, .35), dict(seed=1)),
    anda2=(CAM_A, lambda t: dict(anda(t), z=0.0, x=0.0, rumbo=90 - 9), np.arange(0, 2.1 - 1e-6, .175), np.arange(0, 2.1 - 1e-6, .35), dict(seed=3, careta=1.0, talla=.93)),
)


def nombre(cual, t):
    return f'{CA}tomas/yak_{cual}_{int(round(t * 1000)):05d}'


def tomas(cual, muestras=0, parte=(0, 1)):
    os.makedirs(CA + 'tomas', exist_ok=True)
    cam, pose, ma, cl, quien = COSAS[cual]
    y = Yak(**quien)
    cl = {round(float(t), 3) for t in cl}
    for t in sorted(cl if muestras else {round(float(t), 3) for t in ma} | cl)[parte[0]::parte[1]]:
        r = nombre(cual, t)
        if os.path.exists(r + ('.exr' if muestras else '.npz')):
            continue
        i = time.time()
        y.posa(pose(t))
        vacia()
        v = .25 * np.sin(2 * np.pi * t / 2.8) if cual == 'orilla' else .5 * np.sin(2 * np.pi * t / 2.1)
        y.viste(n=90000 if muestras else 1200, vaiven=v)
        camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
        alumbra_o()
        exporta(r + '.npz', cam)
        if muestras:
            marco(r + '.npz')
            pases(r + '_.exr', muestras)
            os.replace(r + '_.exr', r + '.exr')
        print(os.path.basename(r), f'{time.time() - i:.0f} s', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'tomas':
        tomas(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0, tuple(map(int, sys.argv[4].split('/'))) if len(sys.argv) > 4 else (0, 1))
