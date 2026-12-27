"""acabado.py — el «toque humano» (la receta del pincel seco), con cada campo por separado para poder animarlo.

Todos los campos se calculan una vez, a resolución final. `aplica()` con los valores por defecto da el
acabado completo de la especificación; con valores entre 0 y 1 da un acabado a medio hacer:
  temblor · lavado · hueco (mapa 0..1) · tiza (mapa 0..1) · borde
"""
import copy

import cv2
import numpy as np

from base import F32, blur, lum, mixc, smooth

W_TIZA = np.array([0.58, 0.36, 0.40, 0.36, 0.28, 0.22], F32)
W_HUECO = np.array([0.34, 0.20, 0.30, 0.34, 0.32, 0.28], F32)
c_oscuro = np.array((.70, .71, .78), F32)                          # lo que le pasa a un color claro donde no llegó la pintura
FONDO = np.array((34, 36, 48), F32)
TIZA = np.array((240, 236, 224), F32)


class Acabado:
    def __init__(self, ctx, reg, fondo=FONDO, tiza=TIZA, k_tiza=1.0, k_hueco=1.0, protege=None):
        """protege: mapa 0..1 donde la tiza y los huecos cargan menos (p. ej. las hebras de pasto)"""
        W, H, U = ctx.W, ctx.H, ctx.U
        self.W, self.H, self.U, self.fondo, self.ctiza = W, H, U, fondo, tiza
        f = ctx.fbm
        # 7.1 pulso inseguro
        self.dx = ((f(26, 3) - 0.5) * 9 * U + (f(90, 2) - 0.5) * 2 * U).astype(F32)
        self.dy = ((f(26, 3) - 0.5) * 9 * U + (f(90, 2) - 0.5) * 2 * U).astype(F32)
        self.xx, self.yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
        rw = cv2.remap(reg, self.xx + self.dx, self.yy + self.dy, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        Wt, Wh = blur(W_TIZA[rw], 5 * U) * k_tiza, blur(W_HUECO[rw], 5 * U) * k_hueco
        # 7.2 lavado
        self.claro = 0.89 + 0.20 * f(2.2, 4)
        self.velo = 0.12 * smooth(0.35, 0.75, f(3.5, 3))
        # 7.3 grano del papel
        g1, g2 = ctx.normal(0.75 * U), ctx.normal(1.9 * U)
        self.diente = (0.7 * g1 / g1.std() + 0.6 * g2 / g2.std()).astype(F32)
        z = self.diente
        # 7.5 el fondo que asoma, solo en los valles
        s1, b1 = self._rayas(ctx, 46, 1.5, 9, 150)
        h = smooth(0.9, 2.1, s1 + 2.0 * (b1 - 0.5)) * smooth(0.5, -0.9, z)
        s2, b2 = self._rayas(ctx, 16, 1.0, -14, 90)
        h = np.maximum(h, smooth(1.1, 2.2, s2 + 2.2 * (b2 - 0.5)) * smooth(0.4, -0.8, z))
        self.hueco = np.clip(h * Wh, 0, 1)
        self.poros = 0.20 * smooth(-1.35, -2.1, z)
        # 7.6 tiza, solo en las crestas; tres familias de arrastres, cada una con su ángulo
        s3, b3 = self._rayas(ctx, 60, 1.3, 7, 170)
        s4, b4 = self._rayas(ctx, 22, 0.9, 19, 110)
        s5, b5 = self._rayas(ctx, 9, 1.6, -30, 70)
        # en el cielo se agrupa más en bandas (con silencios entre ellas) para que nunca parezca nieve (§8)
        cie = blur((rw == 0).astype(F32), 5 * U)
        kb, q = 2.4 + 2.2 * cie, 0.42 * cie
        self.tiza = [np.clip(Wt * smooth(0.7, 1.9, s3 + kb * (b3 - 0.5) - q) * smooth(0.1, 1.1, z), 0, 1),
                     np.clip(Wt * smooth(0.9, 2.0, s4 + kb * (b4 - 0.5) - q) * smooth(0.2, 1.2, z), 0, 1),
                     np.clip(Wt * 0.8 * smooth(1.2, 2.2, s5 + 2.6 * (b5 - 0.5)) * smooth(0.3, 1.2, z), 0, 1)]
        self.angulos = (7, 19, -30)
        # 7.7 borde y viñeta
        dist = np.minimum(np.minimum(self.xx, W - 1 - self.xx), np.minimum(self.yy, H - 1 - self.yy)) / U
        self.borde = 0.6 * smooth(12 + 34 * f(7, 3), 0, dist) * smooth(1.0, -0.6, z + 0.8)
        r2 = 2 * ((self.xx / W - 0.5) ** 2 + (self.yy / H - 0.5) ** 2)
        self.vin = 0.20 * smooth(0.25, 1.0, r2)
        if protege is not None:
            self.hueco *= 1 - protege
            self.poros *= 1 - protege
            self.tiza = [t * (1 - protege) for t in self.tiza]

    def _rayas(self, ctx, largo, grosor, ang, escala):
        """7.4: ruido normal con desenfoque anisótropo, girado, y un ruido grande que lo agrupa en bandas.
        Ángulo positivo = sube hacia la derecha."""
        W, H, U = ctx.W, ctx.H, ctx.U
        D = int(np.hypot(W, H)) + 8
        k = 4 if largo * U > 24 else 2 if largo * U > 10 else 1
        n = ctx.rng.standard_normal((D, D // k + 2), dtype=F32)
        s = cv2.GaussianBlur(n, (0, 0), largo * U / k, sigmaY=grosor * U, borderType=cv2.BORDER_REFLECT)
        a = np.radians(ang)
        cx, cy = self.xx - W / 2, self.yy - H / 2
        mu = ((cx * np.cos(a) - cy * np.sin(a)) + D / 2) / k
        mv = (cx * np.sin(a) + cy * np.cos(a)) + D / 2
        s = cv2.remap(s, mu.astype(F32), mv.astype(F32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return s / (s.std() + 1e-9), ctx.vnoise(1946.0 / escala)

    def reducido(self, k):
        """los mismos campos a 1/k de tamaño. Con pocos píxeles el grano calculado directamente parece nieve (§8);
        calculado en grande y promediado se ve como lo vería el ojo desde más lejos"""
        o = copy.copy(self)
        o.W, o.H, o.U = self.W // k, self.H // k, self.U / k
        red = lambda a: cv2.resize(np.asarray(a, F32), (o.W, o.H), interpolation=cv2.INTER_AREA)
        for c in ('claro', 'velo', 'diente', 'hueco', 'poros', 'borde', 'vin'):
            setattr(o, c, red(getattr(self, c)))
        o.dx, o.dy, o.tiza = red(self.dx) / k, red(self.dy) / k, [red(t) for t in self.tiza]
        o.xx, o.yy = np.meshgrid(np.arange(o.W, dtype=F32), np.arange(o.H, dtype=F32))
        return o

    def aplica(self, a, temblor=1.0, lavado=1.0, hueco=1.0, tiza=(1.0, 1.0, 1.0), borde=1.0, tono=1.0, enfoque=1.0):
        """a: float32 (H, W, 3) ya reducida → float32. Los parámetros pueden ser números o mapas (H, W)."""
        ex = lambda x: float(x) if np.ndim(x) == 0 else np.asarray(x, F32)      # nunca float64: contagiaría a los mapas
        if np.ndim(temblor) or temblor > 0:
            t = ex(temblor)
            a = cv2.remap(a, self.xx + self.dx * t, self.yy + self.dy * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        l3 = lambda x: x[..., None] if np.ndim(x) else x
        k = ex(lavado)
        a = a + (lum(a)[..., None] - a) * (0.20 * l3(k))
        a = a * (1 + (self.claro - 1) * k)[..., None]
        a = mixc(a, (96, 100, 118), self.velo * k)
        # el fondo que asoma: en lo oscuro es el fondo; en lo claro, el mismo color a media luz. Si no, la nieve parece espolvoreada de pimienta
        cla = smooth(70, 165, blur(lum(a), 2.5 * self.U))[..., None]
        asoma = self.fondo + (a * c_oscuro - self.fondo) * cla
        a = a + (asoma - a) * (np.clip(self.hueco * ex(hueco) + self.poros * k, 0, 1)[..., None] * (1 - .45 * cla))
        sc = np.zeros((self.H, self.W), F32)
        for s, t in zip(self.tiza, tiza):
            sc = np.maximum(sc, s * ex(t))
        # en zonas muy oscuras la tiza carga menos, para que no parezca nieve cayendo (§8)
        kt = 0.72 * (0.50 + 0.50 * smooth(30, 150, lum(a)))
        # sobre un fondo oscuro la tiza no es blanca: es el mismo color, más claro. Así un cielo de altura no parece nevado (§8)
        osc = 1 - smooth(70, 190, lum(a))
        ct = self.ctiza + (np.clip(a * 1.25 + 34, 0, 255) - self.ctiza) * (0.72 * osc)[..., None]
        a = a + (ct - a) * (kt * sc)[..., None]
        a = a * (1 + 0.045 * np.clip(self.diente, -2.5, 2.5) * k)[..., None]
        b = ex(borde)
        a = a + (asoma - a) * (self.borde * b)[..., None]
        a = a * (1 - self.vin * b)[..., None]
        a = a * (1 + (np.array((1.015, 1.0, 0.965), F32) - 1) * tono)
        a = np.clip(a, 0, 255)
        if enfoque > 0:                      # máscara de enfoque: radio 1,2 U, 35 %, umbral 2
            d = a - blur(a, 1.2 * self.U)
            a = np.clip(a + np.where(np.abs(d) > 2, 0.35 * enfoque * d, 0), 0, 255)
        return a.astype(F32)
