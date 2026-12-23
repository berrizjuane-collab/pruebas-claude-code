"""guardar.py — pinta los cuadros a tamaño de lienzo (2112 × 1188) y guarda sus trazos para animarlos.   python3 guardar.py [NOMBRE…]"""
import sys
import time

import numpy as np
from PIL import Image

import animador as N
import lienzo as L

PAISAJES = ('piedra', 'caliza', 'mar', 'vivo', 'cumbre', 'mapa', 'cielo', 'cuerpo', 'aire')
FIGURAS = ('hielo', 'blanco', 'tabei', 'foto', 'volver')


def uno(nom):
    t = time.time()
    if nom == 'humo':
        import figuras as F
        e = F.cuadro_puja(N.os.path.join(N.AQUI, 'cache', 'figuras', 'puja.png'), N.W, N.H)
        e.update(tono='NOCHE', seed=5364, orden=[(.62, .95), (.60, .75), (.72, .4), (.85, .1), (.95, .5), (.9, .9), (.5, .05), (.1, .1), (.05, .5), (.2, .3), (.2, .6), (.15, .9), (.4, .85), (.35, .55), (.35, .35), (.36, .3), (.5, .7), (.58, .75)])
    elif nom == 'lapiz':
        import dibujo
        img = dibujo.dibuja_tenzing(log=lambda *a: None)
    elif nom in PAISAJES:
        import paisajes as P
        e = P.ESCENAS[nom](N.W, N.H)
    else:
        import estudios as S
        e = S.ESTUDIOS[nom](N.W, N.H)
    if nom != 'lapiz':
        img = N.guarda(nom, e['T'], e['reg'], getattr(L, e['tono']), e.get('seed', 8848), rumbo=e['rumbo'], detalle=e.get('detalle'), protege=e.get('protege'), orden=L.camino(e['orden']),
                       desnudo=e.get('desnudo'), previo=e.get('previo'), luego=e.get('luego'), log=lambda *a: None)
        # lo que la coreografía necesita saber del cuadro, además de sus trazos
        x = {k: np.asarray(e[k]) for k in ('punta', 'fila', 'nub', 'penacho', 'foco', 'yl', 'quad', 'papel', 'fig', 'irvine', 'id', 'parte', 'sil') if k in e and e[k] is not None}
        x.update({'P_' + k: v for k, v in e.get('P', {}).items()})
        np.savez_compressed(N.os.path.join(N.CACHE, nom + '_mapas.npz'), reg=e['reg'], **{k: (v.astype(np.float16) if v.dtype.kind == 'f' and v.ndim == 2 and v.size > 9999 else v) for k, v in x.items()})
    Image.fromarray(img).save(N.os.path.join(N.CACHE, nom + '.jpg'), quality=92)
    print(f'{nom}: {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or ('humo', *PAISAJES, *FIGURAS, 'lapiz'):
        uno(n)
