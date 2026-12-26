"""letras.py — lo que se lee. Los verbos están hechos de viento: por dentro de cada letra corren las mismas hebras que cruzan el cuadro. El relato va en
Literata y las cotas en Red Hat Mono, como en la web. Los textos y sus horas están en guion.py; aquí, dónde va cada uno y cómo entra."""
import functools

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

import guion as GU
import rio
import taller as TA
from base import F32, smooth

FU = TA.AQUI + '/fuentes/'
K = 3
RAQM = features.check('raqm')
#               fuente, cuerpo, ejes, espaciado (em), interlínea, color
ESTILOS = dict(
    frase=('L', 47, 470, .000, 1.32, (228, 242, 232)),
    cota=('M', 33, 600, .040, 1.3, (176, 242, 226)),
    verbo=('U', 112, 800, .012, 1.04, None),
    credito=('M', 17, 400, .02, 1.45, (196, 214, 204)),
)


@functools.lru_cache(maxsize=48)
def fuente(f, cu, peso):
    F = ImageFont.truetype(FU + dict(L='Literata.ttf', I='Literata-Italic.ttf', U='Unbounded.ttf', M='RedHatMono.ttf')[f], cu, layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
    try:
        ax = F.get_variation_axes()
        F.set_variation_by_axes([min(max(peso if b'eight' in a['name'] or a['name'] == 'Weight' else a['default'], a['minimum']), a['maximum']) for a in ax])
    except OSError:
        pass
    return F


@functools.lru_cache(maxsize=128)
def linea(s, f, cu, peso, esp, k=K):
    """un renglón compuesto → alfa a k, posiciones de cada letra (px), margen"""
    F = fuente(f, cu * k, peso)
    op = dict(font=F, features=['lnum', 'kern']) if RAQM else dict(font=F)
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    p = np.array([d.textlength(s[:i], **op) / k + i * esp * cu for i in range(len(s) + 1)])
    m = int(cu * .35)
    im = Image.new('L', (int((p[-1] + 2 * m) * k), int(cu * 1.75 * k)), 0)
    d = ImageDraw.Draw(im)
    if esp == 0:
        d.text((m * k, cu * 1.25 * k), s, fill=255, anchor='ls', **op)
    else:
        for i, c in enumerate(s):
            if c != ' ':
                d.text(((m + p[i]) * k, cu * 1.25 * k), c, fill=255, anchor='ls', **op)
    return np.asarray(im, F32) / 255, p - (np.arange(len(s) + 1) > 0) * esp * cu, m


@functools.lru_cache(maxsize=4)
def _tela(semilla=3):
    """el papel, visto por la brocha: por dónde agarra antes la pintura"""
    r = np.random.default_rng(semilla)
    g = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), 1.1)
    h = cv2.GaussianBlur(r.standard_normal((1080, 1920)).astype(F32), (0, 0), sigmaX=30, sigmaY=1.3)
    return np.clip(.5 + .22 * (.6 * g / g.std() + .8 * h / h.std()), 0, 1).astype(F32)


def alfa(s, est, x, y, an='l', cu=None):
    """el renglón ya en su sitio → alfa (h, w), X, Y, ancho, x de la primera letra"""
    f, cu_, peso, esp, _, _ = ESTILOS[est]
    cu = cu or cu_
    al, p, m = linea(s, f, cu, peso, esp)
    an_ = p[-1]
    x0 = x - {'l': 0, 'c': an_ / 2, 'r': an_}[an]
    xx, yy = x0 - m, y - 1.25 * cu
    X, Y = int(np.floor(xx)), int(np.floor(yy))
    h_, w_ = al.shape[0] // K + 2, al.shape[1] // K + 2
    M = np.array([[K, 0, (X - xx) * K + (K - 1) / 2], [0, K, (Y - yy) * K + (K - 1) / 2]], np.float64)
    return cv2.warpAffine(cv2.blur(al, (K, K)), M, (w_, h_), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP), X, Y, an_, x0


def _recorta(r, X, Y):
    a0, a1, b0, b1 = max(X, 0), min(X + r.shape[1], TA.W), max(Y, 0), min(Y + r.shape[0], TA.H)
    return (None,) * 5 if a1 <= a0 or b1 <= b0 else (r[b0 - Y:b1 - Y, a0 - X:a1 - X], a0, a1, b0, b1)


def _brocha(r, a0, a1, b0, b1, x0, an, ent, sal):
    """la brocha entra de izquierda a derecha y se engancha en el papel; y se va como se seca, también con el viento"""
    g = _tela()[b0:b1, a0:a1]
    xx = (np.arange(a0, a1, dtype=F32)[None] - x0) / max(an, 1)
    if ent < 1.4:
        r = r * np.clip((np.clip((ent * 1.42 - xx) / .42, 0, 1) * 1.5 - g * .55) / .45, 0, 1)
    if sal < 1.4:
        r = r * np.clip((np.clip((sal * 1.42 - 1 + xx) / .42, 0, 1) * 1.5 - g * .55) / .45, 0, 1)
    return r * (1 - .18 * smooth(.76, .97, g))


def _sombra(f, a, y0, y1, cu, so):
    r = max(4, cu * .22)
    s = cv2.GaussianBlur(a, (0, 0), r) * 1.35 + cv2.GaussianBlur(a, (0, 0), max(1.2, cu * .035)) * .8
    f[y0:y1] *= 1 - so * np.clip(s, 0, 1)[..., None]


class Texto:
    """x: borde o centro según ancla ('l', 'c', 'r'); y: línea de base del primer renglón; cada: segundos entre un renglón y el siguiente"""

    def __init__(self, est, a, b, txt, x, y, ancla='l', color=None, cuerpo=None, sombra=.62, entra=.55, sale=.45, cada=GU.PULSO / 2):
        self.est, self.a, self.b, self.t = est, a, b, txt.split('\n')
        self.x, self.y, self.an = x, y, ancla
        self.col = np.array(color or ESTILOS[est][5], F32)
        self.cu, self.so, self.te, self.ts, self.cada = cuerpo or ESTILOS[est][1], sombra, entra, sale, cada

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        A = np.zeros((TA.H, TA.W), F32)
        il = ESTILOS[self.est][4] * self.cu
        for j, s in enumerate(self.t):
            r, X, Y, an, x0 = alfa(s, self.est, self.x, self.y + j * il, self.an, self.cu)
            r, a0, a1, b0, b1 = _recorta(r, X, Y)
            ent = (t - self.a - j * self.cada) / self.te
            if r is None or ent <= 0:
                continue
            r = _brocha(r, a0, a1, b0, b1, x0, an, ent, (self.b - t - .05 * (len(self.t) - 1 - j)) / self.ts)
            A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r)
        if A.max() <= 0:
            return f
        y0, y1 = max(0, int(self.y - 2.0 * self.cu)), min(TA.H, int(self.y + (len(self.t) - 1) * il + 1.3 * self.cu))
        a = A[y0:y1]
        if self.so:
            _sombra(f, a, y0, y1, self.cu, self.so)
        f[y0:y1] += (self.col - f[y0:y1]) * (a * .97)[..., None]
        return f


class Verbo:
    """letras grandes hechas de viento. Se pintan aparte las hebras y la letra es la ventana por la que se ven pasar"""

    def __init__(self, a, b, txt, x, y, cuerpo=112, tinta=((236, 246, 236), (150, 226, 210)), seed=1, sombra=.55, entra=.85, sale=.7):
        self.a, self.b, self.t, self.x, self.y, self.cu = a, b, txt.split('\n'), x, y, cuerpo
        self.so, self.te, self.ts, self.seed, self.tinta = sombra, entra, sale, seed, np.array(tinta, F32)
        self.il = ESTILOS['verbo'][4] * cuerpo

    @functools.cached_property
    def cuerpo(self):
        P = [alfa(s, 'verbo', self.x, self.y + j * self.il, 'l', self.cu) for j, s in enumerate(self.t)]
        x0, x1 = min(p[1] for p in P), max(p[1] + p[0].shape[1] for p in P)
        y0, y1 = min(p[2] for p in P), max(p[2] + p[0].shape[0] for p in P)
        A = np.zeros((TA.H, TA.W), F32)
        for r, X, Y, an, xx in P:
            r, a0, a1, b0, b1 = _recorta(r, X, Y)
            A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r)
        g = np.random.default_rng(self.seed)
        # hebras largas, casi horizontales, con la misma ondulación que el cielo
        n = int((x1 - x0 + 500) * (y1 - y0) / 1500)
        L = g.uniform(500, 1100, n)
        X = g.uniform(x0 - 700, x1, n)
        Y = g.uniform(y0, y1, n)
        s = np.linspace(0, 1, 18)[None]
        xs = X[:, None] + s * L[:, None]
        ys = Y[:, None] + 7 * np.sin(xs / 190 + Y[:, None] / 60) + 3 * np.sin(xs / 71 + Y[:, None] / 23)
        w = np.exp(g.uniform(np.log(4.5), np.log(17), n))
        k = g.random(n)[:, None] ** 1.5
        c = self.tinta[0] * (1 - k) + self.tinta[1] * k + g.normal(0, 5, (n, 3))
        T = g.uniform(150, 420, n)
        q = rio.Rio(np.stack([xs, ys], -1).reshape(-1, 2), np.full(n, 18), w, np.clip(c, 0, 255), g.integers(0, 2 ** 31, n), 1, T, seco=.55, corre=g.uniform(.7, 1.3, n), nace=-g.uniform(0, 40, n), pinta=1e-3,
                    brinco=14, lleno=g.uniform(.55, .95, n))
        an = max(p[3] for p in P)
        return A, (x0, x1, y0, y1), q, an

    def pon(self, f, t):
        if not self.a <= t < self.b:
            return f
        A, (x0, x1, y0, y1), q, an = self.cuerpo
        x0, x1, y0, y1 = max(x0, 0), min(x1, TA.W), max(y0 - 40, 0), min(y1 + 40, TA.H)
        S = np.zeros_like(f)
        S[y0:y1, x0:x1] = self.tinta.mean(0) * .80
        TA.corre(S, q, t)
        a = A[y0:y1].copy()
        r = _brocha(a[:, x0:x1], x0, x1, y0, y1, self.x, an, (t - self.a) / self.te, (self.b - t) / self.ts)
        a[:, x0:x1] = r
        _sombra(f, a, y0, y1, self.cu * .7, self.so)
        f[y0:y1] += (S[y0:y1] - f[y0:y1]) * (a * .98)[..., None]
        return f


#        hora de entrada, estilo → dónde
SITIOS = {
    (3.60, 'verbo'): dict(x=104, y=252, cuerpo=132),
    (4.10, 'cota'): dict(x=112, y=326, cuerpo=46, color=(236, 246, 236)),
    (4.90, 'frase'): dict(x=112, y=404),
    (10.00, 'verbo'): dict(x=104, y=196, cuerpo=100, seed=2),
    (10.60, 'cota'): dict(x=1808, y=150, ancla='r', cuerpo=34, color=(250, 244, 226)),
    (10.60, 'frase'): dict(x=112, y=268),
    (15.30, 'frase'): dict(x=112, y=150),
    (20.20, 'verbo'): dict(x=104, y=196, cuerpo=100, seed=3, tinta=((255, 240, 208), (246, 190, 112))),
    (21.20, 'frase'): dict(x=112, y=278, color=(250, 236, 212)),
    (21.60, 'cota'): dict(x=112, y=496, color=(252, 206, 140)),
    (28.90, 'cota'): dict(x=112, y=140),
    (29.10, 'frase'): dict(x=112, y=212),
    (32.70, 'frase'): dict(x=112, y=212),
    (37.00, 'cota'): dict(x=92, y=560, cuerpo=30, corta='Otoño de 1954\nunos 7 000 m'),
    (37.20, 'frase'): dict(x=92, y=668, cuerpo=42, corta='Una tormenta rasga\nlas tiendas. A Herbert\nTichy se le congelan\nlas manos.'),
    (41.60, 'frase'): dict(x=92, y=668, cuerpo=42, corta='Pasang Dawa Lama\ny Angnima Sherpa\nse las calientan\nentre los muslos.', color=(250, 234, 206)),
    (45.90, 'verbo'): dict(x=90, y=640, cuerpo=74, seed=4, corta='EL CALOR\nTAMBIÉN\nCRUZA', tinta=((255, 238, 206), (250, 170, 92))),
    (49.90, 'frase'): dict(x=112, y=160),
    (53.90, 'frase'): dict(x=112, y=160),
    (57.60, 'cota'): dict(x=112, y=124),
    (57.80, 'frase'): dict(x=112, y=192),
    (62.05, 'frase'): dict(x=112, y=192),
    (65.20, 'cota'): dict(x=112, y=150, color=(18, 92, 96), sombra=0),
    (65.60, 'frase'): dict(x=112, y=224, color=(16, 48, 54), sombra=0),
    (68.90, 'frase'): dict(x=112, y=224, color=(16, 48, 54), sombra=0),
    (80.70, 'frase'): dict(x=112, y=168, cuerpo=56),
    (84.60, 'verbo'): dict(x=104, y=204, cuerpo=104, seed=6),
    (86.00, 'credito'): dict(x=108, y=246, cuerpo=16, color=(176, 214, 208), sombra=0),
}


class Nombre:
    """Kelsang Namtso. Su nombre va en la fila, en el sitio de una persona, y anda como los demás. Cuando la fila se rompe sigue a su paso, solo. Se para.
    Las palabras de la noticia vienen después y se colocan a su alrededor: el nombre ya estaba"""
    FRASE = 'Muere Kelsang Namtso, monja, de 17 años.'
    Y, CU, V, PARA, VIENTO = 616.0, 54, 35.0, 70.40, 78.30
    TINTA = (104, 26, 36)

    def __init__(self, a, b, txt, a2, b2):
        self.a, self.b, self.a2, self.b2 = a, b, a2, b2
        assert txt in self.FRASE
        self.i = self.FRASE.index(txt)
        self.j = self.i + len(txt)
        _, p, m = linea(self.FRASE, 'L', self.CU, 470, .0)
        self.p, self.x0 = p, TA.W / 2 - p[-1] / 2

    def lleva(self, t):
        """lo que le falta para llegar a donde se queda"""
        u = max(self.PARA - t, 0)
        return -self.V * (u - .30 * (1 - np.exp(-u / .30)))

    def suelta(self, k):
        """a qué hora se levanta la letra k: la primera, la última, que es de la que tira el viento. Desde ahí la pinta esc_otro.py"""
        return self.VIENTO + .02 + .34 * (1 - (self.p[k + 1] - self.p[self.i]) / (self.p[self.j] - self.p[self.i]))

    def pon(self, f, t):
        if self.a <= t < max(self.b, self.suelta(self.i)):
            d = self.lleva(t)
            A = np.zeros((TA.H, TA.W), F32)
            for k in range(self.i, self.j):
                c = self.FRASE[k]
                if c == ' ' or t >= self.suelta(k):
                    continue
                q = float(np.clip((self.PARA - t) / .5, 0, 1))
                y = self.Y - 3.4 * abs(np.sin(np.pi * (t / .56) + 1.9 * k)) * q
                r, X, Y, an, x0 = alfa(c, 'frase', self.x0 + self.p[k] + d, y, 'l', self.CU)
                r, a0, a1, b0, b1 = _recorta(r, X, Y)
                ent = (t - self.a - .05 * (self.j - k)) / .5
                if r is None or ent <= 0:
                    continue
                r = _brocha(r, a0, a1, b0, b1, x0, an, ent, 9)
                A[b0:b1, a0:a1] = np.maximum(A[b0:b1, a0:a1], r)
            y0, y1 = int(self.Y - 90), int(self.Y + 40)
            f[y0:y1] += (np.array(self.TINTA, F32) - f[y0:y1]) * (A[y0:y1] * .97)[..., None]
        if self.a2 <= t < self.b2:
            r, X, Y, an, x0 = alfa(self.FRASE, 'frase', self.x0, self.Y, 'l', self.CU)
            r, a0, a1, b0, b1 = _recorta(r, X, Y)
            xx = np.arange(a0, a1) - self.x0
            r = _brocha(r, a0, a1, b0, b1, x0, an, (t - self.a2) / 1.5, (self.b2 - t) / .6)
            r = r * ((xx < self.p[self.i] - 3) | (xx > self.p[self.j] - .5))[None]
            f[b0:b1, a0:a1] += (np.array((16, 48, 54), F32) - f[b0:b1, a0:a1]) * (r * .97)[..., None]
        return f


@functools.lru_cache(maxsize=1)
def textos():
    o = []
    for e, a, b, x in GU.TEXTOS:
        if (a, e) in SITIOS:
            q = dict(SITIOS[(a, e)])
            if 'corta' in q:                                  # los mismos renglones, partidos por otro sitio
                y = q.pop('corta')
                assert y.replace('\n', ' ').split() == [p for p in x.split() if p != '·' or '·' in y], (y, x)
                x = y
            o.append(Verbo(a, b, x, **q) if e == 'verbo' else Texto(e, a, b, x, **q))
        elif e == 'nombre':
            a2, b2 = next((c, d) for g, c, d, y in GU.TEXTOS if y == Nombre.FRASE)
            o.append(Nombre(a, b, x, a2, b2))
    return o


def pon(f, t):
    for q in textos():
        f = q.pon(f, t)
    return f
