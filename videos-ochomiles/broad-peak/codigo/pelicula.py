"""pelicula.py — la película entera.

    python pelicula.py bases              encadena los lienzos: el último de cada escena es la tela de la siguiente
    python pelicula.py mira 14.2 76.9 …   fotogramas sueltos, con sus letras → salida/f_TT.TT.jpg
    python pelicula.py tramo 300 420      fotogramas seguidos → salida/fotogramas/00300.jpg …
    python pelicula.py todo [procesos]    los 2 670, por tramos y a la vez (se salta los que ya estén)
    python pelicula.py monta              los junta con la música → broad-peak.mp4
"""
import os
import subprocess
import sys
import time

import cv2
import numpy as np

import guion as GU
import motor as MO
import rotula
from base import F32
from motor import CACHE, H, SALIDA, W

FO = SALIDA + 'fotogramas/'
N = int(round(GU.TOTAL * GU.FPS))
#             escena      → de qué lienzo parte
PARTE = dict(punta=None, cruce='punta', cima57='cruce', chogolisa='cima57', cima84='chogolisa', vuelo='cima84', antecima='vuelo', anos='antecima', segunda='anos', linea='segunda')
_E = {}


def clase(n):
    if n == 'punta':
        from esc_punta import Punta as K
    elif n == 'cruce':
        from esc_cruce import Cruce as K
    elif n in ('cima57', 'chogolisa', 'cima84'):
        import esc_cima
        K = dict(cima57=esc_cima.Cima57, chogolisa=esc_cima.Chogolisa, cima84=esc_cima.Cima84)[n]
    elif n == 'vuelo':
        from esc_vuelo import Vuelo as K
    elif n in ('antecima', 'anos'):
        import esc_arista
        K = dict(antecima=esc_arista.Antecima, anos=esc_arista.Anos)[n]
    else:
        import esc_arista2
        K = dict(segunda=esc_arista2.Segunda, linea=esc_arista2.Linea)[n]
    return K


def escena(k):
    n = GU.ESCENAS[k][0]
    if n not in _E:
        _E.clear()                                                             # una escena a la vez: pesan
        e = clase(n)()
        if PARTE[n]:
            e.empieza(MO.lee_base(PARTE[n]))
        _E[n] = e
    return _E[n]


def foto(t):
    """el fotograma del instante t, RGB float32"""
    k = GU.escena(t)
    e = escena(k)
    C = e.lienzo(t)
    im = MO.encuadra(C, *e.vista(t)) if hasattr(e, 'vista') else MO.reduce2(C)
    im = MO.acaba(im)
    if e.nombre == 'anos':
        rotula.margen(im, t, e)
    return rotula.pon(im, t, e)


def guarda(im, f, q=96):
    cv2.imwrite(f, np.clip(im + .5, 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])


def bases(cuales=None):
    """el último fotograma de cada escena, como tela"""
    for k, (n, *_) in enumerate(GU.ESCENAS[:-1]):
        if cuales and n not in cuales:
            continue
        i = time.time()
        e = escena(k)
        t = e.t1 - 1 / GU.FPS
        C = e.lienzo(t)
        if n in ('punta', 'cruce', 'chogolisa', 'cima84', 'vuelo', 'segunda'):               # con todo lo que se ve, gente incluida
            b = C
        else:                                                                   # solo lo que está quieto
            b = e.C
        if n == 'cruce':                                                        # el cruce acaba con la cámara un poco más cerca que el lienzo: se hereda lo que se ve
            b = MO.encuadra(b, *e.vista(t), grande=True)
        if n == 'cima57':
            b = b * .78
        MO.guarda_base(n, b)
        print(n, round(time.time() - i, 1), 's', flush=True)


def tramo(a, b):
    os.makedirs(FO, exist_ok=True)
    for i in range(a, min(b, N)):
        f = f'{FO}{i:05d}.jpg'
        if not os.path.exists(f):
            guarda(foto(i / GU.FPS), FO + f'_{i:05d}.jpg')
            os.replace(FO + f'_{i:05d}.jpg', f)


def tramos(largo=60):
    """la película en trozos que no cruzan de escena"""
    o = []
    for k, (n, c0, m, _) in enumerate(GU.ESCENAS):
        a = int(np.ceil(GU.c(c0) * GU.FPS - 1e-6))
        b = int(np.ceil(GU.c(c0 + m) * GU.FPS - 1e-6)) if k < len(GU.ESCENAS) - 1 else N
        p = max(1, round((b - a) / largo))
        q = np.linspace(a, b, p + 1).round().astype(int)
        o += [(int(q[j]), int(q[j + 1])) for j in range(p)]
    return o


def todo(n=4):
    from concurrent.futures import ThreadPoolExecutor
    i = time.time()

    def uno(ab):
        a, b = ab
        if all(os.path.exists(f'{FO}{j:05d}.jpg') for j in range(a, b)):
            return
        r = subprocess.run([sys.executable, os.path.abspath(__file__), 'tramo', str(a), str(b)], capture_output=True, text=True, env=dict(os.environ, NUMBA_NUM_THREADS=os.environ.get('NUMBA_NUM_THREADS', '1')))
        print(f'{a:5d}–{b:5d}  {(time.time() - i) / 60:5.1f} min', 'ok' if r.returncode == 0 else 'MAL ' + r.stderr[-400:], flush=True)
    with ThreadPoolExecutor(n) as p:
        list(p.map(uno, tramos()))


def monta(salida='../broad-peak.mp4', mbps='8.2'):
    """dos pasadas: la primera mide dónde hace falta detalle (ventisca, hielo) y la segunda reparte el peso sin llegar a los 100 MB"""
    falta = [i for i in range(N) if not os.path.exists(f'{FO}{i:05d}.jpg')]
    if falta:
        sys.exit(f'faltan {len(falta)} fotogramas: {falta[:8]}…')
    v = float(mbps)
    c = ['-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-b:v', f'{v}M', '-maxrate', f'{3 * v:.1f}M', '-bufsize', f'{4 * v:.1f}M', '-x264-params', 'aq-mode=3:deblock=-1,-1', '-pix_fmt', 'yuv420p',
         '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-passlogfile', SALIDA + 'pasada']
    e = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(GU.FPS), '-i', FO + '%05d.jpg']
    subprocess.run(e + c + ['-pass', '1', '-an', '-f', 'null', '-'], check=True)
    subprocess.run(e + ['-i', SALIDA + 'musica.wav'] + c + ['-pass', '2', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-t', f'{N / GU.FPS:.3f}', salida], check=True)


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    q, r = sys.argv[1], sys.argv[2:]
    if q == 'bases':
        bases(r)
    elif q == 'mira':
        for t in map(float, r):
            i = time.time()
            guarda(foto(t), f'{SALIDA}f_{t:05.2f}.jpg', 92)
            print(t, round(time.time() - i, 2), 's', flush=True)
    elif q == 'tramo':
        tramo(int(r[0]), int(r[1]))
    elif q == 'todo':
        todo(int(r[0]) if r else 4)
    elif q == 'monta':
        monta(*r)
