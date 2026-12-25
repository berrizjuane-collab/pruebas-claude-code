"""esc_anda.py — 0–12 s. Una montaña se pinta sola en su cielo. Da un paso. La lleva un hombre."""
import numpy as np

import andar as AN
import camaras as CM
import capas as CA
import guion as GU
import motor as MO
from base import F32, blur, lum, mix, smooth
from andar import bulto
from capas import SS, U, Pano, Plantilla, Suelo, camara, estarce, figura, paleta, suave, suerte
from tomas import TC, TOMAS

RUMBO = 70.0                                                # hacia dónde anda: glaciar arriba. La cámara mira glaciar abajo
def reloj(t, a=2.20, b=3.02):
    """quieto hasta que se echa el peso encima; desde ahí, un paso por pulso"""
    if t >= b:
        return t
    w0 = 4 * GU.PASO - .60
    if t <= a:
        return w0
    u, h = (t - a) / (b - a), b - a
    return (2 * u ** 3 - 3 * u ** 2 + 1) * w0 + (3 * u ** 2 - 2 * u ** 3) * b + (u ** 3 - u ** 2) * h


def cajon(pre, n=8):
    """las claves pintadas y las mallas de paso de un ciclo"""
    c, v = {}, []
    import raster as RA
    for k in range(n):
        d = np.load(f'{TOMAS}{pre}{k}.npz')
        v.append(RA.cuerpo(d['V']).astype(F32))
        if k % 2 == 0:
            c[f'{pre}{k}'] = AN.lee(f'{TOMAS}{pre}{k}')
    return c, v


class Anda:
    nombre = 'anda'

    def __init__(self):
        self.pano = Pano('abajo', RUMBO, hora=self.h_cielo, tarda=.16)
        self.suelo, self.pal = Suelo(sol='a'), paleta(CA.MORRENA)
        self.base = np.repeat(np.repeat(CA.FO.lienzo(1920, 1080), SS, 0), SS, 1).astype(F32)
        cs = [(q, *AN.lee(TOMAS + f'anda_c{q}'), bulto(0.0)) for q in (0, 1)]
        self.R = AN.Rigida(cs, elige=lambda t: self.q)
        self.R.T = lambda t: bulto(reloj(t))
        a, va = cajon('anda_h')
        b, vb = cajon('anda_m')
        fila, finas = [], []
        for k in range(0, 110):                                     # doce segundos de claves, una cada ocho partes de ciclo; a los 9,2 s levanta los ojos
            t = k * TC / 8
            m = t >= 9.2
            finas.append((t, (vb if m else va)[k % 8]))
            if k % 2 == 0:
                fila.append((t, f'anda_{"m" if m else "h"}{k % 8}'))
        self.H = AN.Banda({**a, **b}, fila, finas)
        ps = [n[1] for n in self.R.noms]
        self.monte, self.lona, self.cabos = (np.array([p in q for p in ps]) for q in ((10,), (11,), (12, 13)))
        self.todo = self.monte | self.lona | self.cabos
        self.letras = Plantilla([('GASHERBRUM II', .088, -.792, 1.00), ('8 035 M', .058, -.880, 1.70)])

    # ------------------------------------------------ a qué hora nace cada pincelada
    @staticmethod
    def h_cielo(x, y, n, r):
        cx, cy = (250 - 195) * 24.0, 470.0
        d = np.hypot((x - cx) / 1150, (y - cy) / 620)
        return -.10 + .42 * d + np.array([0, 0, .10, .20, .30, .38])[n] + .10 * r

    def h_carga(self, reg):
        c = MO.centro(reg)
        x, y, n, r = c[:, 0], c[:, 1], reg['fase'].astype(int), suerte(reg)
        p = reg['pieza']
        h = .16 + .62 * np.clip((y - self.cumbre) / 560, 0, 1) + .07 * n + .12 * r                    # la montaña, de la cima abajo
        l = .82 + .38 * np.clip((x - 360) / 1200, 0, 1) + .055 * n + .10 * r                             # la lona parece una fila de cerros
        k = 1.72 + .52 * np.clip((x - 360) / 1200, 0, 1) + .16 * np.clip((y - 620) / 460, 0, 1) + .03 * r         # y entonces llegan las cuerdas
        return np.where(self.monte[p], h, np.where(self.lona[p], l, k))

    def camara(self, t):
        o, m, f, hor, cx = CM.anda(t)
        return camara(o, f, hor, cx, o + m)

    def lienzo(self, t):
        cam = self.camara(t)
        self.q = suave(3.6, 5.6, t)
        C = self.pano.pon(cam, t).astype(F32)
        w = reloj(t)
        corre = (w - 2.067) * .66                                    # el suelo se va hacia atrás, a la velocidad de sus pies
        y0 = int(cam.cy + 4)
        if t < 1.9:                                                  # abajo todavía está la tela
            y1 = y0 + 34
            C[y1 * SS:] = self.base[y1 * SS:1080 * SS, :1920 * SS]
        for R, a, b in ((self.suelo.trazos(cam, corre, self.pal, bruma=(150, 172, 212)), .22, .62), (self.suelo.piedras(cam, corre, bruma=(150, 172, 212)), .62, .72)):
            if t < 1.9:
                y = MO.centro(R)[:, 1]
                h = a + b * np.clip((y - y0) / (1080 - y0), 0, 1) + .16 * CA.azar()[(R['sem'] % (1 << 20)).astype(np.int64)]
                q = h < t
                if q.any():
                    CA.da(C, MO.toma(R, q), (1 - (1 - np.clip((t - h[q]) / .13, 0, 1)) ** 1.7).astype(F32))
            else:
                CA.da(C, R)
        self.cumbre = float(cam.pon(np.array([bulto(w)[1]]))[0, 1])
        figura(C, self.R, t, cam, self.todo, hora=self.h_carga if t < 3.2 else None)
        if t > 1.3:
            estarce(C, self.R, t, cam, self.lona, self.letras, ahora=t if t < 3.2 else 1e9)
        if t > 3.0:
            figura(C, self.H, w, cam)
        return C
