"""ritmo.py — cuándo cae cada trazo. Reparte el registro del pintor en los tiempos de guion.py.

    python3 ritmo.py graba  ../salida/registro.npz ../salida/cuadro.mkv [ancho [desde]]  → solo el lienzo, fotograma a fotograma
    python3 ritmo.py monta  ../salida/cuadro.mkv ../salida/musica.wav ../salida/animatica.mp4 [--abre foto] [--cierra foto]

Cada trazo tiene su instante de empezar y tarda un poco en recorrerse, con sus cerdas. El caudal nunca es constante:
arranca con impulso, se frena al final de cada pasada y da un empujón en el primer tiempo de cada compás.
"""
import subprocess
import sys

import cv2
import numpy as np

from base import F32, smooth
from guion import DURACION, tiempos
from pintor import dibuja
from reproduce import Reproductor

T = {nom: (a, b, c) for nom, a, b, c in tiempos()}
#        fase: (tramo, desde, hasta, segundos que tarda un trazo, cuánto se frena al final)
FASES = {1: ('pasada 1', 0.00, 0.99, 0.24, 0.55), 2: ('pasada 2', 0.00, 0.99, 0.30, 0.62), 3: ('pasada 3', 0.00, 0.99, 0.36, 0.68),
         4: ('pasada 4', 0.00, 0.99, 0.44, 0.74), 5: ('pasada 5', 0.00, 0.98, 0.52, 0.80),
         6: ('primer plano', 0.00, 0.30, 0.30, 0.35), 7: ('primer plano', 0.27, 0.90, 0.34, 0.45), 8: ('primer plano', 0.88, 0.97, 0.20, 0.30)}


def reparte(fase):
    """fase de cada trazo → (t0, dur): cuándo empieza y cuánto tarda"""
    t0, du = np.empty(len(fase)), np.empty(len(fase))
    ult = 0.0
    for f, (nom, q0, q1, d, freno) in FASES.items():
        q = np.nonzero(fase == f)[0]
        if len(q) == 0:
            continue
        a, b, comp = T[nom]
        a, b = a + (b - a) * q0, a + (b - a) * q1 - d
        t = np.linspace(a, b, 2400)
        u = (t - a) / (b - a)
        r = smooth(-0.02, 0.07, u) * (1 - freno * smooth(0.25, 1.0, u)) + 0.02
        for c in comp:                                    # el primer tiempo de cada compás empuja
            r = r * (1 + 0.55 * np.where(t >= c, np.exp(-np.maximum(t - c, 0) / 0.28), 0))
        F = np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]))])
        t0[q] = np.interp((np.arange(len(q)) + 0.5) / len(q), F / F[-1], t)
        du[q] = d
        t0[q] = np.maximum(t0[q], ult)                    # las fases se pisan un poco, pero el orden se respeta
        ult = t0[q[-1]]
    fin = np.maximum.accumulate(t0 + du)
    return t0, du, fin


def gesto_final(ac, t):
    """el acabado repartido en los cuatro compases del clímax: tiza, tiza cruzada, huecos y temblor, borde y viñeta"""
    a, b, c = T['acabado']
    if t <= a:
        return None
    c = [*c, b]
    ent = lambda i, r=1.0: float(smooth(0, 1, (t - c[i]) / ((c[i + 1] - c[i]) * r)))
    W, H = ac.W, ac.H

    def barre(i, ang, vuelta=False):                      # un frente que avanza arrastrando la tiza en su dirección
        q = (t - c[i]) / (c[i + 1] - c[i])
        if q >= 1.25:
            return 1.0
        an = np.radians(ang)
        s = (ac.xx / W - 0.5) * np.cos(an) - (ac.yy / H - 0.5) * np.sin(an) * H / W
        s = 0.5 + (-s if vuelta else s)
        s = s + 0.10 * np.sin(ac.yy / H * 23 + 1.7 * i) + 0.05 * np.sin(ac.yy / H * 61 + i)       # varias pasadas de la mano, no una cortina
        k = float(smooth(0, 1.2, q)) * 1.5 - 0.2
        return smooth(k, k - 0.16, s).astype(F32)
    pulso = 1 + 0.35 * np.exp(-max(t - c[2], 0) / 0.25) * np.sin(38 * max(t - c[2], 0))
    return dict(tiza=(barre(0, ac.angulos[0]), barre(1, ac.angulos[1], True), barre(2, ac.angulos[2])),
                hueco=ent(1, 1.6), temblor=ent(2) * pulso, lavado=ent(2, 1.5), borde=ent(3), tono=ent(3), enfoque=ent(3))


class Cuadro:
    """el cuadro en el instante t. Solo avanza: los trazos acabados quedan en C y los que están en marcha se dibujan encima"""

    def __init__(self, registro, ancho=1080, SS=2):
        self.r = Reproductor(registro, ancho, SS, log=lambda *a: None, fino=max(1, round(3240 / ancho)))
        self.t0, self.du, self.fin = reparte(self.r.R['fase'])
        self.cache = None

    def en(self, t):
        r = self.r
        i0, i1 = int(np.searchsorted(self.fin, t, 'right')), int(np.searchsorted(self.t0, t, 'right'))
        r.hasta(i0)
        C = r.C
        if i1 > i0:
            C = C.copy()
            u = np.clip((t - self.t0[i0:i1]) / self.du[i0:i1], 0, 1)
            dibuja(C, r.R, i0, i1, r.ac.diente, r.SS, r.U, prog=1 - (1 - u) ** 1.8)
        elif self.cache is not None and self.cache[0] == i0 and t < T['acabado'][0]:
            return self.cache[1]
        a = np.clip(cv2.resize(C, (r.W, r.H), interpolation=cv2.INTER_AREA), 0, 255)
        g = gesto_final(r.ac_final, t)
        if g is not None:
            if t > T['acabado'][1] + 0.1 and self.cache is not None and self.cache[0] == -1:
                return self.cache[1]
            a = r.ac_final.aplica(a, **g)
        self.cache = (-1 if t > T['acabado'][1] + 0.1 else i0, a)
        return a


def foto(ruta):
    return cv2.imread(ruta)[..., ::-1].astype(F32) if ruta else None


def encuadra(im, z, cx, cy, W, H):
    """acercamiento plano sobre una foto fija: z = aumento respecto a llenar el cuadro"""
    h, w = im.shape[:2]
    k = max(W / w, H / h) * z
    x0, y0 = np.clip(cx * w - W / 2 / k, 0, w - W / k), np.clip(cy * h - H / 2 / k, 0, h - H / k)
    return cv2.warpAffine(im, np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]]), (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)


class Grabado:
    """el cuadro ya reproducido, leído de un vídeo sin submuestreo de color"""

    def __init__(self, ruta):
        self.v, self.i, self.a = cv2.VideoCapture(ruta), -1, None

    def en(self, t):
        while self.i < round(t * FPS):
            ok, a = self.v.read()
            self.i += 1
            if ok:
                self.a = a[..., ::-1].astype(F32)
        return self.a


def escritor(sal, W, H, *op):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *op, sal], stdin=subprocess.PIPE)


def bytes_(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8).tobytes()


FPS = 30

if __name__ == '__main__':
    orden, ent = sys.argv[1:3]
    n = round(DURACION * FPS)
    if orden == 'graba':
        q = Cuadro(ent, int(sys.argv[4]) if len(sys.argv) > 4 else 1080)
        p = escritor(sys.argv[3], q.r.W, q.r.H, '-c:v', 'libx264rgb', '-preset', 'ultrafast', '-crf', '10')
        for i in range(round(float(sys.argv[5]) * FPS) if len(sys.argv) > 5 else 0, n):
            p.stdin.write(bytes_(q.en(i / FPS)))
            if i % 150 == 0:
                print(f'{i / FPS:5.1f} s', flush=True)
    else:
        op = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
        W, H, q = 1280, 720, Grabado(ent)
        abre, cierra = foto(op('--abre')), foto(op('--cierra'))
        p = escritor(sys.argv[4], W, H, '-i', sys.argv[3], '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p',
                     '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart')
        ta, tb = T['pasada 1'][0], T['cierre'][0]
        for i in range(n):
            t = i / FPS
            v = np.full((H, W, 3), (13, 12, 14), F32)
            v[:, 100:1180] = q.en(t)
            if abre is not None and t < ta:
                k = float(smooth(ta - 0.9, ta, t))
                v = v * k + encuadra(abre, 1.0 + 0.10 * float(smooth(-2, ta + 1, t)), 0.50, 0.42, W, H) * (1 - k)
            if cierra is not None and t > tb - 0.2:
                k = float(smooth(tb - 0.2, tb + 1.0, t))
                v = v * (1 - k) + encuadra(cierra, 1.9 - 0.9 * float(smooth(tb - 1.5, DURACION - 0.8, t)), 0.655, 0.44, W, H) * k
            p.stdin.write(bytes_(v * float(smooth(0, 0.8, t) * smooth(DURACION - 0.02, DURACION - 1.6, t))))
    p.stdin.close()
    p.wait()
    print('hecho')
