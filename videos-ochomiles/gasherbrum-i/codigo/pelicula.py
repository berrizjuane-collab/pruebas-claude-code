"""pelicula.py — la película: qué trozo toca en cada instante, su luz, su acabado y sus rótulos.

    E=.5 python pelicula.py hoja SALE.jpg COLUMNAS t1 t2 …      hoja de contactos (E = escala)
    python pelicula.py foto t SALE.png
    python pelicula.py todo [de a]                               todos los fotogramas (o de un segundo a otro), a cuatro manos → ../salida/tomas/*.mp4
    python pelicula.py junta SALE.mp4 [Mb/s]                     une las tomas, pone la música y codifica a dos pasadas
    python pelicula.py miniatura SALE.jpg                        la mujer del chal, con el nombre
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import guion
from motor import *

N = int(round(guion.DURACION * FPS))


def _tramos():
    import acto1
    import acto2
    import acto3
    L = [acto1.Celosia, acto1.Red, acto1.Mil856, acto1.Vuelo, acto1.Hidden, acto2.Lana, acto2.Gasherbrum, acto2.Carga, acto2.Suelta, acto2.Dias, acto3.Hoja, acto3.DosLados, acto3.Negro]
    return L


TRAMOS = _tramos()
_vivo = {}


def tramo_en(t):
    for c in TRAMOS:
        if t < c.b - 1e-6:
            return c
    return TRAMOS[-1]


def _obj(c):
    """el trozo de película en marcha; solo uno a la vez, que pesan"""
    if c not in _vivo:
        _vivo.clear()
        _vivo[c] = c()
    return _vivo[c]


_rot = {}


def rotulos(f, t, propias=None):
    """propias: rótulos que son de la escena y no del guion (las marcas de 1856)"""
    import letras
    if propias:
        f = propias(f) if E == 1 else red_(propias(red_(f, 1920, 1080)), W, H)
    for i, (a, b, ti, de, si) in enumerate(guion.TEXTOS):
        if a <= t < b:
            if i not in _rot:
                _rot[i] = letras.rotulo(i, ti, de, si)
            r = _rot[i]
            g = red_(f, 1920, 1080) if E != 1 else f
            g = r.pon(g, r.abierto(t, a, b), GRANO[0])
            f = red_(g, W, H) if E != 1 else g
    return f


red_ = lambda a, w, h: cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if w < a.shape[1] else cv2.INTER_CUBIC)
GRANO = [np.load(os.path.join(CAC, 'ac_comun.npz'))['diente'].astype(F32)]


def foto(t, letra=True):
    o = _obj(tramo_en(t))
    D, piel, k = o.en(t)
    f = baja(D)
    if 'antes' in k:
        f = k['antes'](f)
    if k.get('monte'):
        f = presente(f, k['monte'])
    f = acaba(np.clip(f, 0, 255), piel, **k.get('acabado', {}))
    if 'luego' in k:
        f = k['luego'](f)
    if letra:
        f = rotulos(f, t, k.get('letras'))
    return np.clip(f + .5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ grabar
TOMAS = os.path.join(SAL, 'tomas' if E == 1 else f'ensayo_{H}')
ATRIBUCION = ('Relieve: Copernicus DEM GLO-30, © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, bajo COPERNICUS por la Unión Europea y la ESA. '
              'Contiene datos modificados de Copernicus Sentinel 2021. Figuras: MakeHuman (CC0). Tipografías: Young Serif y Figtree (OFL). Música original.')


def _toma(z):
    a, b, sal = z
    if os.path.exists(sal):
        return
    t = time.time()
    e = dict(os.environ, NUMBA_NUM_THREADS='1', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    subprocess.run([sys.executable, os.path.abspath(__file__), 'toma', str(a), str(b), sal + '.x.mp4'], check=True, env=e)
    os.replace(sal + '.x.mp4', sal)
    print(f'{a / FPS:6.2f}–{b / FPS:6.2f} s · {time.time() - t:.0f} s', flush=True)


def tomas(largo=48):
    """los cortes de las tomas caen donde empieza cada escena y cada `largo` fotogramas"""
    c = sorted({0, N, *[int(np.ceil(o.a * FPS - 1e-6)) for o in TRAMOS[1:]]})
    c = [x for x in c if x <= N]
    L = []
    for a, b in zip(c, c[1:]):
        n = max(1, round((b - a) / largo))
        q = np.linspace(a, b, n + 1).round().astype(int)
        L += list(zip(q[:-1].tolist(), q[1:].tolist()))
    return [(a, b, os.path.join(TOMAS, f'{a:05d}.mp4')) for a, b in L]


def todo(de=0., a=1e9, manos=4):
    """los trozos que ya están no se repiten: para rehacer uno, se borra su archivo"""
    os.makedirs(TOMAS, exist_ok=True)
    z = [x for x in tomas() if x[1] > de * FPS and x[0] < a * FPS]
    with ThreadPoolExecutor(manos) as p:
        list(p.map(_toma, z))


def lista():
    z = tomas()
    falta = [x[2] for x in z if not os.path.exists(x[2])]
    assert not falta, falta
    f = os.path.join(TOMAS, 'lista.txt')
    with open(f, 'w') as h:
        h.writelines(f"file '{os.path.abspath(x[2])}'\n" for x in z)
    return f


def junta(sale, mbps=8.2):
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista(), '-i', os.path.join(SAL, 'musica.wav'), '-map', '0:v', '-map', '1:a', '-pix_fmt', 'yuv420p',
            '-c:v', 'libx264', '-preset', 'slow', '-b:v', f'{mbps}M', '-maxrate', '16M', '-bufsize', '24M', '-profile:v', 'high', '-level', '4.1', '-g', '60', '-x264-params', 'aq-mode=3:aq-strength=0.9:deblock=-1,-1',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    log = ['-passlogfile', os.path.join(TOMAS, 'pasada')]
    subprocess.run(base + ['-pass', '1', *log, '-an', '-f', 'null', '/dev/null'], check=True)
    subprocess.run(base + ['-pass', '2', *log, '-c:a', 'aac', '-b:a', '320k', '-cutoff', '20000', '-t', f'{guion.DURACION}', '-movflags', '+faststart', '-metadata', 'title=Gasherbrum I · Desde aquí no se ve',
                           '-metadata', 'comment=' + ATRIBUCION, '-metadata', 'language=es', sale], check=True)
    print(sale, f'{os.path.getsize(sale) / 1e6:.1f} MB')


def miniatura(sale, t=27.6):
    import letras
    f = foto(t, letra=False).astype(F32)
    f = letras.Rotulo(96, [('Gasherbrum I', 'Y', 118, 188, letras.CLARA, .0), ('Desde aquí no se ve', 'Y', 50, 266, letras.OREJON, .0)], 'l', .58).pon(f, 1.0, GRANO[0])
    cv2.imwrite(sale, np.clip(f + .5, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


if __name__ == '__main__':
    o = sys.argv[1]
    if o == 'foto':
        cv2.imwrite(sys.argv[3], foto(float(sys.argv[2]))[..., ::-1])
    elif o == 'hoja':
        t0 = time.time()
        ts = [float(x) for x in sys.argv[4:]]
        w = int(os.environ.get('ANCHO', 640))
        ims = []
        for t in ts:
            f = foto(t).copy()
            f = cv2.resize(f, (w, w * 9 // 16), interpolation=cv2.INTER_AREA)
            cv2.putText(f, f'{t:.2f}', (6, 16), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 0), 1, cv2.LINE_AA)
            ims.append(f)
        n = int(sys.argv[3])
        ims += [np.zeros_like(ims[0])] * (-len(ims) % n)
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(ims[i:i + n]) for i in range(0, len(ims), n)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f'{len(ts)} fotos · {time.time() - t0:.0f} s')
    elif o == 'toma':
        a, b = int(sys.argv[2]), int(sys.argv[3])
        a_video((foto(i / FPS) for i in range(a, b)), sys.argv[4], '6' if E == 1 else '12')
    elif o == 'todo':
        todo(*[float(x) for x in sys.argv[2:4]])
    elif o == 'junta':
        junta(sys.argv[2], *[float(x) for x in sys.argv[3:4]])
    elif o == 'miniatura':
        miniatura(sys.argv[2])
