"""reproduce.py — vuelve a pintar un cuadro desde su registro, trazo a trazo y en su orden, y lo graba en video.

    python3 reproduce.py luces ../salida/luces.npz ../salida/luces.mp4 [segundos]

El ritmo no es constante: la mano arranca, corre y frena; y el acabado (§7) llega al final, por donde ya se ha pintado.
"""
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

import cuadros
import montes
from acabado import Acabado
from base import F32, Ctx, smooth
from cuadro import lienzo
from pintor import dibuja

FPS = 30


class Reproductor:
    def __init__(self, nombre, ruta):
        z = np.load(ruta)
        self.R = {k: z[k] for k in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')}
        self.W, self.H, self.SS, self.U = int(z['W']), int(z['H']), int(z['SS']), float(z['U'])
        e = {**montes.ESCENAS, **cuadros.ESCENAS}[nombre](self.W, self.H)
        reg, k = e[2], dict(e[6])
        base = k.get('base')
        for q in ('foco', 'sin', 'firme', 'base', 'sueltos'):
            k.pop(q, None)
        g, pr = Ctx(2 * self.W, 2 * self.H, 7), k.pop('protege', None)
        if pr is not None:
            pr = cv2.resize(pr.astype(F32), (g.W, g.H))
        self.ac = Acabado(g, cv2.resize(reg, (g.W, g.H), interpolation=cv2.INTER_NEAREST), protege=pr, **k).reducido(2)
        base = lienzo(self.W, self.H) if base is None else base
        self.C = np.repeat(np.repeat(base, self.SS, 0), self.SS, 1).astype(F32)
        self.i, self.n = 0, len(self.R['cnt'])
        # el tiempo de cada trazo es lo que cuesta: los anchos pesan más que los finos
        w = self.R['w0'] ** 1.15
        u = self.R['fase'] == 8                                     # los brochazos sueltos del final se dan despacio, uno a uno
        if u.any():
            w[u] = .13 * w[~u].sum() / u.sum()
        n0 = int(np.argmax(self.R['c0'][:, 0] < 1.3 * self.R['c0'][:, 2]))  # si el cuadro empieza por toques de oro, se dan solos, uno a uno
        if n0 > 3 and nombre == 'luces':
            w[:n0] = .10 * w[n0:].sum() / n0
        self.t = np.cumsum(w) / w.sum()

    def hasta(self, q):
        n = int(np.searchsorted(self.t, q)) if q < 1 else self.n
        if n > self.i:
            dibuja(self.C, self.R, self.i, n, self.ac.diente, self.SS, self.U)
            self.i = n

    def foto(self, q):
        a = np.stack([np.asarray(Image.fromarray(self.C[..., i], 'F').resize((self.W, self.H), Image.LANCZOS)) for i in range(3)], -1)
        return self.ac.aplica(np.clip(a, 0, 255), q, q, q, (q, q, q), q, q, q).astype(np.uint8)


def ritmo(x):
    """0..1 → fracción pintada: arranque decidido, carrera, y los últimos toques despacio"""
    return 0.55 * smooth(0, 1, x) + 0.45 * (1 - (1 - x) ** 2.4)


if __name__ == '__main__':
    nom, ruta, sal = sys.argv[1:4]
    seg = float(sys.argv[4]) if len(sys.argv) > 4 else 5.0
    r, N, cola = Reproductor(nom, ruta), int(seg * FPS), int(1.2 * FPS)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{r.W}x{r.H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sal], stdin=subprocess.PIPE)
    for k in range(N):
        x = (k + 1) / N
        r.hasta(float(ritmo(x)))
        f = r.foto(float(smooth(0.35, 1.0, x)))
        p.stdin.write(f.tobytes())
    for k in range(cola):
        p.stdin.write(f.tobytes())
    p.stdin.close()
    p.wait()
    fin = cv2.imread(ruta.replace('.npz', '.png'))[..., ::-1]
    print(sal, N + cola, 'fotogramas · diferencia media con el cuadro terminado:', round(float(np.abs(fin.astype(float) - f).mean()), 2))
