"""cuadro.py — de una imagen objetivo a un cuadro pintado, con el registro de cada trazo en su orden.

La tubería es la del README del pincel seco: T + regiones → θ → pasadas de gruesa a fina → LANCZOS → acabado.
Dos mejoras sobre el pintor del Nanga Parbat:
  · planos: el cuadro se pinta por capas de fondo a frente (cielo, lejos, cerca, figura), como lo haría la mano;
  · foco: donde el ojo va a mirar (una cara, una cima) hay dos pasadas más, con el pincel de punta.
"""
import time

import cv2
import numpy as np
from PIL import Image

from acabado import FONDO, TIZA, Acabado
from base import F32, Ctx, blur
from pintor import PASADAS, PINCEL, SECO, Registro, dibuja, orientacion, pasada

PUNTA = [(2.1, 34, 9.0), (1.45, 30, 7.5)]


def camino(puntos, ruido=0.03, sueltos=0.08):
    """orden de los trazos: al azar alrededor de un foco que recorre el cuadro, como la atención del pintor"""
    c = np.array(puntos, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*(np.diff(c, axis=0) * (1.78, 1.0)).T))])
    tt = np.linspace(0, 1, 300)
    X = np.stack([np.interp(tt, d / d[-1], c[:, 0]), np.interp(tt, d / d[-1], c[:, 1])], -1)

    def clave(u, v):
        k = np.empty(len(u))
        for a in range(0, len(u), 20000):
            q = slice(a, a + 20000)
            k[q] = tt[(((u[q, None] - X[None, :, 0]) * 1.78) ** 2 + (v[q, None] - X[None, :, 1]) ** 2).argmin(1)]
        return k, ruido, sueltos
    return clave


def _orden(planos, caminos):
    def f(u, v, reg, rng):
        n = len(u)
        H, W = planos.shape
        pl = planos[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)].astype(float)
        k = np.zeros(n)
        for p in np.unique(pl):
            q = pl == p
            c, r, s = caminos.get(int(p), caminos[-1])(u[q], v[q])
            c = c + rng.normal(0, r, len(c))
            z = rng.random(len(c)) < s
            c[z] = rng.random(int(z.sum()))
            k[q] = c
        return pl * 10 + k
    return f


def lienzo(W, H):
    """la imprimación: un fondo oscuro dado a brochazos, no un color plano. De aquí nacen el cuadro y su reproducción"""
    g = Ctx(W, H, 11)
    a = np.ones((H, W, 3), F32) * FONDO * (0.80 + 0.40 * g.fbm(3.0, 4))[..., None]
    n = blur(g.rng.standard_normal((H, W), dtype=F32), 44 * g.U, 2.2 * g.U)
    return np.clip(a * (1 + 0.09 * np.clip(n / n.std(), -2, 2))[..., None], 0, 255)


class Cuadro:
    def __init__(self, ctx, T, reg, rumbo=None, planos=None, caminos=None, foco=None, detalle=None, SS=2, log=print,
                 pasadas=PASADAS, base=None, solo=None, sin=None, firme=None, sueltos=None, **acabado):
        """planos: mapa uint8 del orden de pintado (0 = lo primero). detalle: mapa 0..1 que afina el umbral de error.
        base: lienzo de partida a SS (el cuadro anterior); solo: máscara donde se permite pintar, y entonces solo se toca lo que cambia.
        sin: máscara donde no entra el pincel: ahí se queda el lienzo.
        sueltos: (P, cnt, w0, w1, c0, c1, sem) brochazos dados aparte, los últimos de todos; esos sí pueden asomarse a lo que no se pinta."""
        t0 = time.time()
        self.ctx, self.T, self.reg, U = ctx, np.clip(T, 0, 255).astype(F32), reg, ctx.U
        self.W, self.H, self.SS = ctx.W, ctx.H, SS
        T = self.T
        planos = np.zeros(reg.shape, np.uint8) if planos is None else planos
        caminos = caminos or {}
        caminos.setdefault(-1, camino([(0, .1), (1, .1), (1, .4), (0, .4), (0, .7), (1, .7), (1, 1), (0, 1)]))
        # el acabado se calcula al doble y se promedia: a 1080 líneas el grano directo sale a cuadritos y parece nieve (§8)
        g = Ctx(2 * ctx.W, 2 * ctx.H, 7)
        prot = acabado.pop('protege', None)
        if prot is not None:
            prot = cv2.resize(prot.astype(F32), (g.W, g.H))
        self.ac = Acabado(g, cv2.resize(reg, (g.W, g.H), interpolation=cv2.INTER_NEAREST), protege=prot, **acabado).reducido(2)
        z = self.ac.diente
        self.R = R = Registro()
        if base is None:
            base = lienzo(self.W, self.H)
        C = np.repeat(np.repeat(base, SS, 0), SS, 1).astype(F32) if base.shape[0] == self.H else base.astype(F32).copy()
        th = orientacion(ctx, T, reg, rumbo, firme)
        orden = _orden(planos, caminos)
        self.pasos = []

        if sin is not None:                                      # el borde de lo que no se pinta corta el trazo, y el pincel gordo no se arrima
            T = np.where(sin[..., None], np.array((255, 0, 255), F32), T)

        def libre(w):
            r = max(1, int(round(0.42 * w * U)))
            return ~cv2.dilate(sin.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)

        def ejecuta(p, k, seco):
            if p is None:
                return
            i0, b0, q0 = len(R), len(R.P), R.np
            R.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], PINCEL, k, p['sem'], seco, 0)
            b = R.bloques[-1]
            d = {c: b[c] for c in Registro.CAMPOS}
            d['ini'], d['P'] = d['ini'] - q0, R.P[-1]
            dibuja(C, d, 0, len(p['cnt']), z, SS, U)
            self.pasos.append((k, i0, len(R)))
        for k, (w, tol, thr) in enumerate(pasadas, 1):
            ejecuta(pasada(ctx, C, SS, T, reg, th, w, tol, 16 if thr is None and solo is not None else thr, orden, solo if sin is None else libre(w)), k, SECO[k])
        if foco is not None:
            for k, (w, tol, thr) in enumerate(PUNTA, 6):
                ejecuta(pasada(ctx, C, SS, T, reg, th, w, tol, thr, orden, (foco > 0.5) & (True if solo is None else solo) & (True if sin is None else libre(w))), k, 0.05)
        if sueltos is not None:
            P, cnt, w0, w1, c0, c1, sem = sueltos
            i0, q0 = len(R), R.np
            R.anade(P, cnt, w0, w1, c0, c1, PINCEL, 8, sem, 1.0, 0)
            d = {c: R.bloques[-1][c] for c in Registro.CAMPOS}
            d['ini'], d['P'] = d['ini'] - q0, R.P[-1]
            dibuja(C, d, 0, len(cnt), z, SS, U)
            self.pasos.append((8, i0, len(R)))
        self.C = C
        log(f'  {len(R)} trazos · {time.time() - t0:.0f} s')

    def limpio(self):
        a = np.stack([np.asarray(Image.fromarray(self.C[..., i], 'F').resize((self.W, self.H), Image.LANCZOS)) for i in range(3)], -1)
        return np.clip(a, 0, 255)

    def final(self, **k):
        return self.ac.aplica(self.limpio(), **k).astype(np.uint8)

    def guarda(self, ruta):
        np.savez(ruta, W=self.W, H=self.H, SS=self.SS, U=self.ctx.U, **self.R.junta())


def guarda(ruta, a, q=95):
    cv2.imwrite(ruta, np.clip(a, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])
