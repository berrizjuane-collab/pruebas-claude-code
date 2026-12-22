"""reproduce.py — vuelve a pintar el cuadro a partir de su registro, trazo a trazo y en el orden real.

    python3 reproduce.py ../salida/registro.npz carpeta [ancho]     → seis momentos del cuadro y una hoja con todos

Es la pieza que moverá la animación: `Reproductor.hasta(n)` avanza hasta el trazo n (admite fracciones: el último
trazo se queda a medio camino, con sus cerdas).
"""
import os
import sys

import numpy as np
from PIL import Image

from acabado import FONDO, Acabado
from base import F32, blur
from ilustracion import reduce_lanczos
from objetivo import escena
from pintor import dibuja


class Reproductor:
    def __init__(self, ruta, ancho=1500, SS=2, seed=8126, log=print, fino=1):
        """fino: cuántas veces más grande se calcula el acabado antes de promediarlo"""
        z = np.load(ruta)
        self.R = {k: z[k] for k in ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')}
        k = ancho / float(z['W'])
        self.W, self.H, self.SS = ancho, int(round(float(z['H']) * k)), SS
        for c in ('P', 'w0', 'w1'):
            self.R[c] = (self.R[c] * k).astype(F32)
        self.U = float(z['U']) * k
        e = escena(self.W, self.H, seed, log)
        self.ac = self.ac_final = Acabado(e.ctx, e.reg)
        if fino > 1:
            g = escena(self.W * fino, self.H * fino, seed, log)
            self.ac_final = Acabado(g.ctx, g.reg).reducido(fino)
        self.n = len(self.R['cnt'])
        f = self.R['fase']
        self.fin = {int(p): int(np.nonzero(f == p)[0].max()) + 1 for p in np.unique(f)}
        self.fondo = self.imprimacion(e.ctx)
        self.vuelve()

    def imprimacion(self, ctx):
        """el lienzo antes de empezar: fondo oscuro dado a brochazos, no un color plano"""
        f = ctx.fbm
        a = np.ones((self.H, self.W, 3), F32) * FONDO
        a *= (0.80 + 0.40 * f(3.0, 4))[..., None]
        s, b = self.ac._rayas(ctx, 40, 2.2, 6, 160)
        a *= (1 + 0.10 * np.clip(s, -2, 2) * (0.4 + b))[..., None]
        a += (np.array((10, 7, 2), F32) * (f(5.0, 3) - 0.45)[..., None])
        return np.clip(a, 0, 255)

    def vuelve(self):
        self.C = np.repeat(np.repeat(self.fondo, self.SS, 0), self.SS, 1).astype(F32)
        self.i = 0
        return self

    def hasta(self, x):
        n = int(min(x, self.n))
        if n > self.i:
            dibuja(self.C, self.R, self.i, n, self.ac.diente, self.SS, self.U)
            self.i = n
        return self

    def en(self, fase, q=1.0):
        """nº de trazo en la fracción q de una pasada"""
        fs = sorted(self.fin)
        a = 0 if fase == fs[0] else self.fin[fs[fs.index(fase) - 1]]
        return a + q * (self.fin[fase] - a)

    def foto(self, acabado=0.0):
        a = reduce_lanczos(self.C, self.W, self.H)
        q = acabado
        return self.ac_final.aplica(a, q, q, q, (q, q, q), q, q, q).astype(np.uint8)


MOMENTOS = [('1 · el lienzo oscuro', 1, 0.0, 0), ('2 · pasada 1: bloquear', 1, 0.62, 0), ('3 · pasadas 2 y 3: las aristas', 3, 0.35, 0),
            ('4 · pasadas 4 y 5: lo fino', 5, 1.0, 0), ('5 · primer plano', 7, 0.55, 0), ('6 · el acabado', 8, 1.0, 1.0)]

if __name__ == '__main__':
    ruta, sal = sys.argv[1], sys.argv[2]
    os.makedirs(sal, exist_ok=True)
    ancho = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
    r = Reproductor(ruta, ancho, fino=max(1, round(3240 / ancho)))
    print(r.n, 'trazos', r.fin)
    fotos = []
    for k, (nom, fase, q, ac) in enumerate(MOMENTOS):
        r.hasta(r.en(fase, q))
        f = r.foto(ac)
        Image.fromarray(f).save(os.path.join(sal, f'momento_{k + 1}.png'))
        fotos.append(f)
        print(nom, r.i, flush=True)
    m = max(8, r.W // 90)
    hoja = np.full((2 * r.H + 3 * m, 3 * r.W + 4 * m, 3), (22, 21, 24), np.uint8)
    for k, f in enumerate(fotos):
        y, x = m + (k // 3) * (r.H + m), m + (k % 3) * (r.W + m)
        hoja[y:y + r.H, x:x + r.W] = f
    Image.fromarray(hoja).save(os.path.join(sal, 'momentos.png'))
