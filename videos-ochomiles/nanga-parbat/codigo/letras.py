"""letras.py — la palabra también se pinta y también se desnuda: entra por el grano del lienzo y se va perdiendo trazos, que caen.

Las frases y sus segundos salen de guion.py; aquí solo se decide dónde van, a qué tamaño y en cuántas líneas.
Letras: Fraunces, Work Sans y Gulzar, las tres de la web (licencia OFL), tomadas de los paquetes de Fontsource.
"""
import io
import os
import re
import tarfile
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from base import F32, Ctx, blur, smooth
from guion import TEXTOS

AQUI = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(AQUI, '..', 'cache')
W, H = 1920, 1080
ATRIBUCION = ('Relieve: Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, '
              'facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados · Color: datos modificados de Copernicus Sentinel 2021')
LANA, LANA2, ALBA, TINTA, AZUL, HONDO = (239, 230, 210), (207, 198, 180), (231, 182, 126), (34, 36, 48), (44, 52, 88), (27, 31, 60)
FUENTES = dict(r=('@fontsource-variable/fraunces/-/fraunces-5.3.2.tgz', 'fraunces-latin-full-normal'), i=('@fontsource-variable/fraunces/-/fraunces-5.3.2.tgz', 'fraunces-latin-full-italic'),
               w=('@fontsource-variable/work-sans/-/work-sans-5.3.1.tgz', 'work-sans-latin-wght-normal'), u=('@fontsource/gulzar/-/gulzar-5.3.1.tgz', 'gulzar-arabic-400-normal'))


def _ttf(k):
    """descarga la letra una sola vez y la pasa de woff2 a ttf"""
    paq, nom = FUENTES[k]
    o = os.path.join(CA, nom + '.ttf')
    if not os.path.exists(o):
        from fontTools.ttLib import TTFont
        with urllib.request.urlopen('https://registry.npmjs.org/' + paq, timeout=60) as h:
            t = tarfile.open(fileobj=io.BytesIO(h.read()))
        f = TTFont(io.BytesIO(t.extractfile(f'package/files/{nom}.woff2').read()))
        f.flavor = None
        f.save(o)
    return o


_F = {}


def letra(estilo, cuerpo):
    """estilo: r600, i400, w500, u"""
    k = (estilo, cuerpo)
    if k not in _F:
        f = ImageFont.truetype(_ttf(estilo[0]), cuerpo, layout_engine=ImageFont.Layout.RAQM)
        if estilo[0] != 'u':
            p = int(estilo[1:] or 500)
            ejes = f.get_variation_axes()
            nom = [(e['name'].decode() if isinstance(e['name'], bytes) else e['name']).lower() for e in ejes]
            # WONK a 0: con las formas caprichosas, la h de la cursiva parece una b y la l una f. Y el tamaño óptico, contenido: los trazos finos tienen que aguantar el grano
            f.set_variation_by_axes([p if 'weight' in n else min(60, max(9, cuerpo / 2)) if 'optical' in n else 0 if 'wonk' in n else e['default'] for n, e in zip(nom, ejes)])
        _F[k] = f
    return _F[k]


class Texto:
    """lineas: [(cadena, estilo, cuerpo, color o None, salto hasta la siguiente)]"""
    N = 16                                                                      # en cuántos montones de trazos se deshace

    def __init__(self, a, b, x, y, lineas, color=LANA, ancla='l', velo=0.5, seed=0, sale=True, ritmo=1.0):
        self.a, self.b, self.velo, self.sale = a, b, velo, sale
        K = 2
        im = [Image.new('L', (W * K, H * K), 0) for _ in lineas]
        orden, col = np.zeros((H, W), F32), np.zeros((H, W, 3), F32) + np.array(color, F32)
        yy, xs, m = y, [], np.zeros((H, W), F32)
        for j, (s, est, cu, co, salto) in enumerate(lineas):
            f = letra(est, int(cu * K))
            d = ImageDraw.Draw(im[j])
            op = dict(font=f, features=['lnum'] if est[0] in 'riw' else None, **(dict(direction='rtl', language='ur') if est[0] == 'u' else {}))
            an = d.textlength(s, **op)
            px = x * K - {'l': 0, 'c': an / 2, 'r': an}[ancla]
            d.text((px, yy * K), s, fill=255, anchor='ls', **op)
            q = np.asarray(im[j].resize((W, H), Image.LANCZOS), F32) / 255
            xa, xb = px / K, (px + an) / K
            xs += [xa, xb]
            z = blur(q, 3) > 1e-3
            u = np.clip((np.arange(W, dtype=F32) - xa) / max(xb - xa, 1), 0, 1)
            u = 1 - u if est[0] == 'u' else u                                    # el urdu se escribe de derecha a izquierda
            orden = np.where(z, (0.55 * u * min(1.4, an / K / 700) + 0.26 * j)[None] * ritmo, orden)
            if co is not None:
                col[z] = np.array(co, F32)
            m = np.maximum(m, q)
            yy += salto
        self.caja = (min(xs), y - lineas[0][2], max(xs), yy)
        fi, co_ = np.nonzero(m > 0.02)
        if fi.min() < 34 or fi.max() > H - 34 or co_.min() < 40 or co_.max() > W - 40:
            print('¡texto fuera de margen!', lineas, self.caja)
        g = Ctx(W, H, 77 + seed)
        z = g.normal(0.9) / 0.35 + g.normal(3.0) / 0.10
        z = (z / z.std()).astype(F32)
        y0, y1, x0, x1 = max(0, fi.min() - 14), min(H, fi.max() + 130), max(0, co_.min() - 20), min(W, co_.max() + 20)
        self.R = R = np.s_[y0:y1, x0:x1]
        self.m, self.col, self.z = m[R], col[R], z[R]
        self.tau = (orden + 0.14 * np.clip(z, -2, 2) + 0.24)[R]                    # cuándo agarra cada punto del grano
        # el velo: una zona de pintura más honda, sin borde, para que la palabra se lea sobre cualquier cosa
        q = cv2.dilate(m, np.ones((9, 9), np.uint8))
        self.sombra = np.clip(0.55 * blur(q, 14) + 2.1 * blur(q, 62), 0, 1) ** 1.15 * velo if velo else None
        self.nace = (blur(q * orden, 40) + 1e-6 * orden) / (blur(q, 40) + 1e-6) + 0.24 if velo else None
        self.gasta = (0.94 + 0.06 * np.clip(self.z, -1.5, 1.0))
        # trocitos: cada uno es un trazo corto e inclinado, y cae cuando le toca
        r = np.random.default_rng(seed + 5)
        n = cv2.resize(r.random(((y1 - y0) // 13 + 2, (x1 - x0) // 5 + 2)).astype(F32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
        Y, X = np.mgrid[0:y1 - y0, 0:x1 - x0]
        n = n[Y, (X + Y // 3) % (x1 - x0)]
        self.trozo = np.minimum((n * self.N).astype(np.int32), self.N - 1)
        self.v = r.uniform(0.75, 1.35, self.N)

    def pon(self, a, t):
        fin = self.b + (0.75 if self.sale else 99)
        if not (self.a - 0.1 < t < fin):
            return a
        s = t - self.a
        if self.sombra is not None:
            v = self.sombra * smooth(-0.05, 0.55, s - self.nace * 0.92)
            if self.sale:
                v = v * float(smooth(self.b + 0.60, self.b - 0.05, t))
            a = a * (1 - v)[..., None] + np.array((22, 24, 34), F32) * (v * 0.9)[..., None]
        m = self.m * smooth(-0.07, 0.07, s - self.tau * 0.92) * self.gasta
        e = t - (self.b - 0.10)
        if self.sale and e > 0:                                                  # se desnuda: los trazos se sueltan y caen
            o = np.zeros_like(m)
            for k in range(self.N):
                q = e - 0.34 * k / self.N
                p = np.where(self.trozo == k, m, 0)
                if q > 0:
                    d = int(620 * self.v[k] * q ** 2.0)
                    if d >= min(128, len(p)) or q > 0.46:
                        continue
                    p = p * float(smooth(0.46, 0.16, q))
                    if d:
                        p = np.vstack([np.zeros((d, p.shape[1]), F32), p[:-d]])
                o = np.maximum(o, p)
            m = o
        a = a.copy() if self.sombra is None else a
        z = a[self.R]
        a[self.R] = z + (self.col - z) * m[..., None]
        return a


def todos():
    """todas las palabras de la pieza, ya compuestas. Cada una tiene que decir, letra por letra, lo que dice el guion"""
    out, quedan = [], list(TEXTOS)
    plano = lambda s: re.sub(r'[\s·]', '', s)

    def pon(x, y, *ls, **o):
        a, b, t = quedan.pop(0)
        c = [l if len(l) == 5 else (*l[:3], None, l[3]) for l in ls]
        assert plano(''.join(l[0] for l in c if l[1] != 'u')) == plano(t), (t, c)
        out.append(Texto(a, b, x, y, c, seed=len(out), **o))
    I, R = 'i450', 'r600'
    ano = lambda s, cu=104, salto=74: (s, R, cu, ALBA, salto)
    # 1 · el cuento
    pon(110, 176, ('Nanga Parbat', R, 124, 0), velo=0.42)
    out.append(Texto(1.7, 4.6, 1810, 190, [('نانگا پربت', 'u', 104, ALBA, 0)], ancla='r', velo=0.42, seed=60))
    pon(110, 128, ('Cuentan que en sus nieves', I, 62, 74), ('viven las peri,', I, 62, 0), velo=0.42)
    pon(110, 128, ('y que en la cumbre hay', I, 62, 74), ('un castillo de cristal.', I, 62, 0), velo=0.42)
    # 2 · la desnuda
    pon(1180, 170, ('nanga, desnuda', I, 76, 92), ('parvata, montaña', I, 76, 0), velo=0.38)
    pon(1180, 160, ('4600 metros de pared.', R, 64, ALBA, 78), ('La nieve no se sostiene.', I, 58, 0), velo=0.38)
    # 3 · treinta y uno
    pon(110, 196, ano('1895.'), ('Mummery, Ragobir Thapa y Goman Singh.', I, 60, 74), ('Nunca se les volvió a ver.', I, 60, 0), velo=0)
    pon(96, 190, ano('1934.'), ('El sherpa Gaylay', I, 60, 72), ('pudo bajar.', I, 60, 72), ('No quiso.', I, 60, 0), velo=0)
    pon(960, 1010, ('1937. Dieciséis, mientras dormían.', I, 62, 0), ancla='c', velo=0.55)
    pon(960, 226, ('Treinta y un muertos', R, 78, 84), ('antes de la primera cumbre.', I, 62, 0), color=AZUL, ancla='c', velo=0)
    # 4 · uno
    pon(110, 176, ('3 de julio de 1953.', R, 74, HONDO, 76), ('Hermann Buhl sigue solo.', I, 60, 0), color=HONDO, velo=0)
    pon(110, 176, ('Sin oxígeno.', I, 74, 86), ('Sin cuerda.', I, 74, 0), velo=0, ritmo=3.2)
    pon(110, 170, ('Arriba deja el piolet,', I, 66, 78), ('como prueba.', I, 66, 0), velo=0.38)
    # 5 · la noche
    pon(1320, 200, ('Sin tienda.', I, 64, 78), ('Sin saco.', I, 64, 78), ('De pie.', I, 64, 0), velo=0.5, ritmo=2.6)
    pon(1310, 190, ('Contó después', I, 60, 72), ('que sintió a su lado', I, 60, 72), ('a un compañero', I, 60, 72), ('invisible.', I, 60, 0), velo=0.5)
    # 6 · lo que devuelve
    pon(100, 130, ('Cuarenta y seis años después,', I, 60, 74), ('el piolet volvió a su viuda.', I, 60, 0), velo=0)
    pon(100, 130, ('El glaciar devolvió a Günther Messner', I, 60, 74), ('donde su hermano siempre dijo.', I, 60, 0), velo=0)
    # 7 · los que suben
    pon(100, 170, ano('2018.'), ('Dos hombres suben de noche', I, 60, 70), ('más de mil metros a buscar', I, 60, 70), ('a Élisabeth Revol.', I, 60, 0), velo=0)
    pon(100, 180, ('A Tomek no se le', I, 62, 74), ('pudo alcanzar.', I, 62, 0), velo=0)
    # 8 · lo que queda
    pon(960, 888, ('La montaña desnuda', I, 70, 80), ('también desnuda a quien la sube.', I, 70, 0), ancla='c', velo=0)
    c = ATRIBUCION.index('facilitado')
    out.append(Texto(82.6, 87.5, 960, 1021, [(ATRIBUCION[:c], 'w500', 17, LANA2, 22), (ATRIBUCION[c:], 'w500', 17, LANA2, 0)], ancla='c', velo=0, seed=99))
    assert not quedan, quedan
    return out


if __name__ == '__main__':
    import sys
    v = []
    for x in todos():
        f = np.zeros((H, W, 3), F32) + ((222, 224, 232) if tuple(x.col[0, 0]) == AZUL else (52, 60, 92))
        q = x.pon(f, min(x.b - .15, x.a + 3.0))
        q = x.pon(q, x.b + 0.22) if len(sys.argv) > 2 else q
        v.append(cv2.resize(q, (640, 360), interpolation=cv2.INTER_AREA))
    while len(v) % 4:
        v.append(v[0] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(v[i:i + 4]) for i in range(0, len(v), 4)])[..., ::-1])
