"""letreros.py — las tablas que pinta el anfitrión: cal sobre madera vieja, letra de brocha, dos cordeles y el viento.

Cada tabla se pinta a pincel seco una vez, por las dos caras, y luego cuelga: se balancea como un péndulo amortiguado y puede darse la vuelta.
"""
import functools

import cv2
import numpy as np

import fondos as FO
import letras as LE
import motor as MO
from base import F32, blur, mix, smooth

SS = MO.SS
c_ = lambda *a: np.array(a, F32)
CAL, HOLLIN, ROJO, PIZARRA, MADERA = c_(226, 219, 204), c_(43, 35, 32), c_(176, 52, 44), c_(74, 88, 104), c_(98, 74, 60)


def ruido(H, W, sx, sy, r):
    n = blur(r.standard_normal((H, W), F32), sx, sy)
    return n / n.std()


@functools.lru_cache(maxsize=32)
def tabla(w, h, tablones=2, seed=1, cara='cal', franjas=True, gasto=1.0):
    """→ RGBA a doble tamaño (0..255, alfa 0..1), pintada a pincel. w, h: medida en el fotograma"""
    r = np.random.default_rng(seed)
    W, H = w + 16, h + 16
    y, x = np.mgrid[0:H, 0:W].astype(F32)
    x -= 8
    y -= 8
    # el canto, comido
    bx, by = ruido(H, W, 3, 9, r) * 1.0, ruido(H, W, 22, 2.0, r) * 1.0
    a = ((x > 1.5 + bx) & (x < w - 1.5 + bx) & (y > 1.5 + by) & (y < h - 1.5 + by)).astype(F32)
    ve = ruido(H, W, 46, .8, r)
    ma = MADERA * (1 + .16 * ve[..., None]) * (1 + .10 * ruido(H, W, 60, 7, r)[..., None])
    if cara == 'cal':
        p = CAL * (1 + .035 * ruido(H, W, 40, 1.4, r) + .03 * ruido(H, W, 50, 30, r))[..., None]
        ju = np.zeros((H, W), F32)
        for k in range(1, tablones):                                                      # la junta entre tablones, por donde salta la cal
            d = np.abs(y - h * k / tablones - 1.2 * ruido(H, W, 60, 60, r))
            ju = np.maximum(ju, np.exp(-(d / 2.6) ** 2) * 3.2 + np.exp(-(d / 8) ** 2) * 1.0)
        bo = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
        des = ruido(H, W, 13, 1.5, r) + ju + 1.35 * np.exp(-bo / 7.0)
        sal = smooth(2.15 - .2 * gasto, 2.55 - .2 * gasto, des)[..., None]                  # donde se ha caído la cal, asoma la madera
        if franjas:
            for q, col in ((.030, ROJO), (.083, PIZARRA)):
                for s in (0, 1):
                    xx = x / w if s == 0 else 1 - x / w
                    e = .0022 * ruido(H, W, 2.5, 7, r)
                    f = (np.abs(xx - q + e) < .0165).astype(F32)[..., None]
                    p = mix(p, col * (1 + .07 * ruido(H, W, 1.5, 14, r)[..., None]), f)
        T = mix(p, ma * .78, sal)
        T = T * (1 - .55 * np.clip(ju - 1.6, 0, 1))[..., None]
    else:
        T = ma * 1.10
    for q in (.055 if not franjas else .118, .945 if not franjas else .882):                # los clavos
        for k in range(tablones):
            d = np.hypot(x - q * w, y - h * (k + .5) / tablones)
            T = mix(T, c_(66, 44, 36), smooth(3.4, 2.0, d)[..., None])
            T = mix(T, c_(150, 96, 70), .5 * np.exp(-((x - q * w) / 2.0) ** 2 - (np.clip(y - h * (k + .5) / tablones, 0, 99) / 12) ** 2)[..., None] * (y > h * (k + .5) / tablones)[..., None])
    luz = 1.05 - .16 * y / h - .05 * x / w                                                  # la luz viene de arriba y de la izquierda
    luz = luz * (1 - .42 * smooth(7, 0, h - y)) * (1 - .25 * smooth(6, 0, w - x))
    T = np.clip(T * luz[..., None], 0, 255)
    reg = np.where(a > .5, 3, 0).astype(np.uint8)
    T0 = T
    T = np.where(a[..., None] > .5, T, blur(T * a[..., None], 6) / np.maximum(blur(a, 6), .05)[..., None])
    R, C = FO.pinta(T.astype(F32), np.full((H, W), 3, np.uint8), np.zeros((H, W), F32), seed, mano=[(15, 60, None), (8, 44, 12), (4.2, 34, 9), (2.4, 28, 8)], log=False)
    A = cv2.resize(cv2.GaussianBlur(a, (0, 0), .8), None, fx=SS, fy=SS, interpolation=cv2.INTER_CUBIC).clip(0, 1)
    return np.dstack([C.clip(0, 255), A]).astype(F32)


class Letrero:
    """una tabla con lo que lleva escrito. textos: [(texto, fuente, cuerpo, x centro 0..1, línea de base 0..1, color, hora)]; tachas: [(x0, y0, x1, y1, ancho, color, hora, tarda)]"""

    def __init__(self, w, h, textos=(), tachas=(), dorso=(), dorso_t=(), cordel=210, **k):
        self.w, self.h, self.L = w, h, cordel
        self.base = tabla(w, h, **k)
        self.H, self.W = self.base.shape[:2]
        r = np.random.default_rng(k.get('seed', 1) + 50)
        self.g = np.clip(.5 + .22 * (.5 * ruido(self.H, self.W, 1.6, 1.6, r) + .85 * ruido(self.H, self.W, 34, 2.0, r)), 0, 1).astype(F32)
        self.caras = [self._capas(textos, tachas), self._capas(dorso, dorso_t)]
        if dorso or dorso_t:
            self.base2 = tabla(w, h, **dict(k, seed=k.get('seed', 1) + 7))
        self._c = {}

    def _capas(self, textos, tachas):
        o = []
        for s, f, cu, cx, by, col, t0 in textos:
            al, an, m, ba = LE.palabra(s.replace(' ', '\u2002') if False else s, f, int(cu), 0.0, 4)
            al = cv2.resize(al, None, fx=SS / 4, fy=SS / 4, interpolation=cv2.INTER_AREA)
            A = np.zeros((self.H, self.W), F32)
            x, y = int(round((8 + cx * self.w - an / 2 - m) * SS)), int(round((8 + by * self.h - ba) * SS))
            a0, a1, b0, b1 = max(x, 0), min(x + al.shape[1], self.W), max(y, 0), min(y + al.shape[0], self.H)
            A[b0:b1, a0:a1] = al[b0 - y:b1 - y, a0 - x:a1 - x]
            xx = (np.arange(self.W, dtype=F32)[None] - (x + m * SS)) / max(an * SS, 1)
            yy = (np.arange(self.H, dtype=F32)[:, None] - y) / max(al.shape[0], 1)
            o.append(dict(A=A, h=(.80 * xx + .16 * yy + np.zeros_like(A)).clip(0, 1), col=c_(*col), t=t0, d=max(.28, .055 * len(s)), g=1.0))
        for x0, y0, x1, y1, an, col, t0, d in tachas:
            p, q = (c_(x0, y0) * (self.w, self.h) + 8) * SS, (c_(x1, y1) * (self.w, self.h) + 8) * SS
            e = q - p
            L = np.hypot(*e)
            e /= L
            Y, X = np.mgrid[0:self.H, 0:self.W].astype(F32)
            u, v = (X - p[0]) * e[0] + (Y - p[1]) * e[1], -(X - p[0]) * e[1] + (Y - p[1]) * e[0]
            v = v + 5 * SS * np.sin(u / L * 5.2 + .6) * .5
            an = an * SS
            f = (u / L).clip(0, None)
            r = np.random.default_rng(7)
            ce = np.interp(v, np.linspace(-an, an, 70), r.random(70)).astype(F32)            # cada cerda, su surco: al final de la pasada va seca
            A = smooth(an * .5 + 2, an * .5 - 2, np.abs(v) * (1 + .10 * np.sin(u / 17))) * smooth(-6, 6, u) * smooth(L + 10, L - 26, u + 22 * ce * SS)
            A = A * np.clip((1.30 - .95 * f ** 1.6 - .75 * ce * f) / .35, 0, 1)
            o.append(dict(A=A.astype(F32), h=f.clip(0, 1), col=c_(*col), t=t0, d=d, g=.6))
        return o

    def cara(self, t, k=0):
        """la tabla en el instante t → RGBA a doble tamaño"""
        ca = self.caras[k]
        ley = tuple(round(float(np.clip((t - q['t']) / q['d'], 0, 1.4)), 3) for q in ca)
        if self._c.get(k, (None,))[0] == ley:
            return self._c[k][1]
        C = (self.base if k == 0 or not hasattr(self, 'base2') else self.base2).copy()
        for q, e in zip(ca, ley):
            if e <= 0:
                continue
            fr = np.clip((e * 1.15 - q['h']) / .10, 0, 1)
            a = q['A'] * np.clip((fr * 1.5 - self.g * .55 * q['g']) / .45, 0, 1) * (1 - .30 * q['g'] * smooth(.66, .92, self.g))
            C[..., :3] += (q['col'] * (C[..., :3].mean(-1, keepdims=True) / 235 * .25 + .80) - C[..., :3]) * (a * .96)[..., None]
        self._c[k] = (ley, C)
        return C

    def cuelga(self, C, t, x, y, ang=0.0, giro=0.0, esc=1.0, sombra=.5, cordel=None):
        """la cuelga en el lienzo C (a SS). x, y: el clavo, en píxeles de 1080p; ang: balanceo en grados; giro: vuelta sobre el eje vertical, en grados"""
        L = self.L if cordel is None else cordel
        a, g = np.radians(ang), np.radians(giro)
        co, si = np.cos(a), np.sin(a)
        f = 2600.0                                                                         # perspectiva suave para la vuelta
        def pr(u, v):
            """u: a lo ancho desde el eje; v: hacia abajo desde el clavo → pantalla"""
            X, Z = u * np.cos(g), u * np.sin(g)
            s = f / (f + Z) * esc
            X, Y = X * s, v * s
            return (x + X * co - Y * si) * SS, (y + X * si + Y * co) * SS
        w, h = self.w, self.h
        k = 1 if np.cos(g) < 0 else 0
        Q = self.cara(t, k)
        m = 8.0
        es = [(-w / 2 - m, L - m), (w / 2 + m, L - m), (w / 2 + m, L + h + m), (-w / 2 - m, L + h + m)]
        D = np.float32([pr(*e) for e in es])
        F = np.float32([(0, 0), (self.W, 0), (self.W, self.H), (0, self.H)])
        if k:
            F = F[[1, 0, 3, 2]]
        if abs(np.cos(g)) < .02:
            D = np.float32([(px + (1.5 if i in (1, 2) else -1.5), py) for i, (px, py) in enumerate(D)])
        x0, y0 = np.floor(D.min(0) - 40 * SS).astype(int)
        x1, y1 = np.ceil(D.max(0) + 60 * SS).astype(int)
        hh, ww = C.shape[:2]
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, ww), min(y1, hh)
        # los cordeles
        for u in (-.36 * w, .36 * w):
            p, q = np.array(pr(0, 0)), np.array(pr(u, L + 6))
            for d, col, an in ((1.2 * SS, (24, 20, 18), 3.4), (0, (172, 150, 118), 2.2)):
                n = 26
                e = np.linspace(0, 1, n)[:, None]
                P = p + (q - p) * e + (d, d * .6)
                R = MO.registro(P[None].astype(F32) / SS, an * esc, c_(*col), np.array([77 + int(u > 0)], np.uint32), .25)
                MO.dibuja(C, R, 0, 1, MO.diente(), SS, MO.U)
        if x1 <= x0 or y1 <= y0:
            return C
        M = cv2.getPerspectiveTransform(F, D - np.float32([x0, y0]))
        P = Q.copy()
        P[..., :3] *= P[..., 3:]
        R = cv2.warpPerspective(P, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if esc < .8 else cv2.INTER_LINEAR)
        s = C[y0:y1, x0:x1]
        if sombra:
            so = cv2.warpAffine(cv2.GaussianBlur(R[..., 3], (0, 0), 9 * SS), np.float32([[1, 0, 7 * SS], [0, 1, 10 * SS]]), (R.shape[1], R.shape[0]))
            s *= 1 - sombra * so[..., None]
        luz = 1 - .28 * abs(np.sin(g)) if abs(giro) > .5 else 1.0
        s *= 1 - R[..., 3:]
        s += R[..., :3] * luz
        return C


def pendulo(t, t0, a0=13.0, f=.62, k=.55, viento=.7):
    """grados: cae, se balancea y se va calmando; el viento no lo deja quieto del todo"""
    u = t - t0
    if u < 0:
        return a0
    return a0 * np.exp(-k * u) * np.cos(2 * np.pi * f * u) + viento * (np.sin(1.9 * t + 1) + .6 * np.sin(3.1 * t))


NEGRO = tuple(HOLLIN)


@functools.lru_cache(maxsize=16)
def etiqueta(n, texto):
    """la tablilla de cada escena: el número y con qué se mide"""
    an = LE.palabra(texto, 'yatraone-400', 54, 0.0, 4)[1]
    w = int(an + 168)
    return Letrero(w, 104, [(str(n), 'yatraone-400', 84, 62 / w, .80, tuple(ROJO), -9), (texto, 'yatraone-400', 54, (112 + an / 2) / w, .69, NEGRO, -9)], tablones=1, seed=20 + n, franjas=False, cordel=120)


if __name__ == '__main__':
    import sys
    import guion as GU
    f = np.ones((1080 * SS, 1920 * SS, 3), F32) * (72, 78, 100)
    L = Letrero(640, 400, [('1808–1838', 'yatraone-400', 88, .5, .32, tuple(ROJO), 0), ('la más alta', 'yatraone-400', 92, .5, .57, NEGRO, 0), ('del mundo', 'yatraone-400', 92, .5, .80, NEGRO, 0)], [(.13, .60, .88, .47, 30, tuple(ROJO), 0, .5)],
                [('gracias', 'yatraone-400', 128, .5, .46, tuple(ROJO), 0), ('por subir', 'yatraone-400', 104, .5, .78, NEGRO, 0)], tablones=3, seed=3)
    L.cuelga(f, 9, 420, -40, 4)
    L.cuelga(f, 9, 1250, 80, -5, 180)
    L.cuelga(f, 9, 1700, 60, 0, 58, .7)
    for i, (n, _, _, q) in enumerate(GU.ESCENAS):
        etiqueta(i + 1, q).cuelga(f, 9, 330 + (i % 4) * 430, 620 + 230 * (i // 4), 3 - 2 * (i % 3))
    cv2.imwrite(sys.argv[1], MO.acaba(MO.reduce2(f))[..., ::-1].clip(0, 255).astype(np.uint8))
