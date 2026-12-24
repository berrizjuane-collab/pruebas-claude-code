"""pelicula.py — la pieza entera, 88,2 s. Aquí se decide qué se ve en cada fotograma; quién lo pinta está en los demás archivos.

    python pelicula.py prepara [cuadro …]         deja listas las capas de cada cuadro
    python pelicula.py foto 12.5 sale.png          un solo fotograma
    python pelicula.py tramo 0 300 t.mp4           fotogramas [a, b)
    python pelicula.py todo                        todo, en paralelo → ../salida/muda.mp4
"""
import os
import pickle
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from PIL import Image

import giros as G
import guion
from base import F32, Ctx, blur, mixc
from cuadros import CH, CUADROS, L1, L2, VH
from giros import dentro, haz, registro, ss
from letras import BANDERA, LIQUEN, NIEVE, PIZARRA, TINTA, Letrero
from pintor import dibuja

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, '..', 'salida')
W, H, FPS = 1920, 1080, 30
U = float(np.sqrt(W * H)) / 1946
FIN = guion.DURACION
N = int(round(FIN * FPS))
FASE = 4                                                   # hasta esta pasada llega el giro; las finas se pintan al llegar

#        de           a          empieza  acaba
GIROS = [('samagaon', 'piedras', 8.25, 9.95), ('piedras', 'vecinos', 17.15, 18.85), ('vecinos', 'casa', 26.35, 28.42), ('casa', 'noche', 34.95, 36.35),
         ('noche', 'tres', 44.55, 46.35), ('tres', 'tienda', 52.98, 54.22), ('tienda', 'falsa', 62.65, 64.45)]
NO, OTRA = 26.88, 27.22                                    # la palma para el giro; los paneles empiezan a correr
NIEBLA, PUNTA, VUELVE, CASA, MANO, LOSA, NEGRO = 69.56, 72.56, 81.20, 82.82, 84.35, 86.715, 87.62
ALTO0, ALTO1 = CH - H, 418                                 # el encuadre dentro del cuadro alto, abajo y arriba
#              llega  detalle acaba  se va
VIDA = {'samagaon': (0.0, 4.05, 8.25), 'piedras': (9.95, 12.3, 17.15), 'vecinos': (18.85, 21.2, 26.35), 'casa': (28.42, 30.7, 34.95), 'noche': (36.35, 38.4, 44.55),
        'tres': (46.35, 48.5, 52.98), 'tienda': (54.22, 56.2, 62.65), 'falsa': (64.45, 66.4, NIEBLA)}
#            lado, alto, acercarse, punto al que se mira (u, v)
CAMARA = {'samagaon': (16, 0, .030, (.45, .30)), 'piedras': (-20, 0, .026, (.49, .36)), 'vecinos': (9, 0, .040, (.39, .33)), 'casa': (12, 3, .034, (.40, .55)), 'noche': (-15, 0, .034, (.47, .32)),
          'tres': (13, 0, .030, (.60, .34)), 'tienda': (-14, 0, .036, L2), 'falsa': (10, 0, .022, (.55, .50))}
ruta = lambda n: f'{SAL}/capas/{n}'


def paso(x, a=0.0, b=1.0):
    return float(ss(np.float64(x), a, b))


# ---------------------------------------------------------------- preparar
def _acabado(nom):
    from acabado import Acabado
    from cuadros import CUADROS
    ctx, T, reg, ru, pl, cam, ac, ex = CUADROS[nom](W, H)
    h = ctx.H
    ac = {k: v for k, v in ac.items() if k not in ('foco', 'sin', 'firme', 'base')}
    g, pr = Ctx(2 * W, 2 * h, 7), ac.pop('protege', None)
    if pr is not None:
        pr = cv2.resize(pr.astype(F32), (g.W, g.H))
    return Acabado(g, cv2.resize(reg, (g.W, g.H), interpolation=cv2.INTER_NEAREST), protege=pr, **ac).reducido(2), ex, pl


def baja(C):
    if C.shape[1] == W:
        return C
    return np.stack([np.asarray(Image.fromarray(C[..., i], 'F').resize((W, C.shape[0] // 2), Image.LANCZOS)) for i in range(C.shape[2])], -1) if C.ndim == 3 else np.asarray(Image.fromarray(C, 'F').resize((W, C.shape[0] // 2), Image.LANCZOS))


def sube(c):
    return np.repeat(np.repeat(c, 2, 0), 2, 1).astype(F32)


def _cerca(Z):
    """profundidad → 0 lejos, 1 cerca, sin saltos: lo de delante manda en los bordes"""
    z = np.where(np.isfinite(Z) & (Z > 0), Z, 1e4).astype(F32)
    d = 1 / z
    d = np.clip(d / np.percentile(d, 99), 0, 1)
    d = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    return blur(d, 7)


def _alfa(m, k=.8):
    return np.clip(blur(m.astype(F32), k), 0, 1)


def capa(nom, img, alfa):
    ys, xs = np.nonzero(alfa > .004)
    y0, y1, x0, x1 = max(ys.min() - 2, 0), ys.max() + 3, max(xs.min() - 2, 0), xs.max() + 3
    np.savez(ruta(nom + '_capa.npz'), img=np.clip(img[y0:y1, x0:x1], 0, 255).astype(np.uint8), alfa=(alfa[y0:y1, x0:x1] * 255).astype(np.uint8), en=np.array((x0, y0)))


def lienzo0():
    from cuadro import lienzo
    return lienzo(W, H)


def dibuja_haz(C, h, dien, i0=0, i1=None):
    dibuja(C, registro(h), i0, len(h['Q']) if i1 is None else i1, dien, C.shape[1] // W, U)


def prepara(nom):
    os.makedirs(ruta(''), exist_ok=True)
    if nom == 'falsa':
        return _prepara_falsa()
    ac, ex, pl = _acabado(nom)
    h = haz(np.load(f'{SAL}/{nom}.npz'))
    al = ac.H
    if ex.get('de'):                                                          # el fondo sin la figura
        z = np.load(f'{SAL}/{nom}_C.npy').astype(F32)
        np.save(ruta(nom + '.npy'), np.clip(ac.aplica(baja(z), borde=0), 0, 255).astype(np.uint8))
        return
    if ex.get('solo') is not None and nom != 'bruma':                         # una capa suelta
        base = {'maza': 'piedras', 'solo': 'cresta', 'mano': 'muro'}[nom]
        C = np.load(f'{SAL}/{nom}_C.npy').astype(F32)
        f = ac.aplica(baja(C), borde=0)
        m = ex['solo'].astype(np.uint8)
        capa(nom, f, _alfa(cv2.erode(m, np.ones((5, 5), np.uint8)) if nom == 'mano' else m, .9))         # la mano, sin el filo claro del fondo
        pickle.dump(ac, open(ruta(nom + '_ac.pkl'), 'wb'))
        if nom == 'mano':                                                      # la sombra que deja al posarse
            from cuadros import lee, lum
            a, b = lee('ultima.exr', W, H)[0], lee('ultima_sin.exr', W, H)[0]
            k = np.clip((lum(a) + .004) / (lum(b) + .004), 0, 1)
            k = np.where(ex['solo'], np.nan, k)
            k = np.where(np.isnan(k), .35, k)
            np.save(ruta('mano_sombra.npy'), blur(k.astype(F32), 2.0).astype(np.float16))
        return
    if nom == 'bruma':
        return
    pickle.dump(ac, open(ruta(nom + '_ac.pkl'), 'wb'))
    from cuadro import lienzo
    C = sube(lienzo(W, H)) if al == H else sube(np.load(f'{SAL}/{nom}_C.npy').astype(F32)[::2, ::2])
    dibuja_haz(C, h, ac.diente)
    f = np.clip(ac.aplica(baja(C), borde=0), 0, 255)
    np.save(ruta(nom + '.npy'), f.astype(np.uint8))
    np.save(ruta(nom + '_d.npy'), _cerca(ex['Z']).astype(np.float16))
    m = np.array([x.astype(np.uint8) for x in ex['hilos']]) if ex['hilos'] else np.zeros((0, al, W), np.uint8)
    lab = np.zeros((1, 1), np.uint8)
    if nom == 'tienda':
        q, e, st, _ = cv2.connectedComponentsWithStats(ex['hojas'].astype(np.uint8))
        lab, j = np.zeros(e.shape, np.uint8), 0
        for i in range(1, q):
            if st[i, 4] > 300:
                capa(f'hoja{j}', f, _alfa(cv2.dilate((e == i).astype(np.uint8), np.ones((3, 3), np.uint8))))
                j += 1
                lab[e == i] = j
        print('hojas', j)
    np.savez_compressed(ruta(nom + '_m.npz'), lab=lab, hilos=m, luz=np.array(ex.get('luz', (0, 0))), cuerda=ex.get('cuerda', np.zeros((1, 2))))
    for k, x in dict(samagaon=[('caminante', 0)], piedras=[('lama', 0)], casa=[('lampara', 0)], noche=[('farol', 0)]).get(nom, []):
        capa(k, f, _alfa(cv2.dilate(m[x], np.ones((3, 3), np.uint8))))


def haces_falsa():
    """el primer encuadre de la cumbre: lo de detrás, la niebla y quien está sentado → (lo que trae el giro, lo que se pinta después)"""
    rec = lambda h: {k: (v - (0, ALTO0) if k == 'Q' else v) for k, v in h.items()}
    sel = lambda h, m: {k: v[m] for k, v in h.items()}
    hc, hb, hs = (haz(np.load(f'{SAL}/{n}.npz')) for n in ('cresta', 'bruma', 'solo'))
    tapa = CUADROS['bruma'](W, H)[7]['solo']
    tapa = cv2.erode(tapa.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)
    ve = lambda h: h['Q'][..., 1].max(1) > ALTO0 - 40
    hc = sel(hc, ve(hc) & (~dentro(hc, tapa) | (hc['fase'] <= 2)))
    hb, hs = sel(hb, ve(hb)), sel(hs, ve(hs))
    # detrás de la niebla queda la primera mano, que tapa el lienzo
    f = lambda h: h['fase'] <= FASE
    return rec(G.junta(sel(hc, f(hc)), hb, sel(hs, f(hs)))), rec(G.junta(sel(hc, ~f(hc)), sel(hs, ~f(hs)))), rec(hb)


def _prepara_falsa():
    ac = pickle.load(open(ruta('cresta_ac.pkl'), 'rb'))
    import copy
    a = copy.copy(ac)
    a.H = H
    for c in ('claro', 'velo', 'diente', 'hueco', 'poros', 'borde', 'vin', 'dx', 'dy'):
        setattr(a, c, getattr(ac, c)[ALTO0:ALTO0 + H].copy())
    a.tiza = [t[ALTO0:ALTO0 + H].copy() for t in ac.tiza]
    a.xx, a.yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
    s = np.load(ruta('solo_capa.npz'))
    m = np.zeros((CH, W), F32)
    x0, y0 = s['en']
    m[y0:y0 + s['alfa'].shape[0], x0:x0 + s['alfa'].shape[1]] = s['alfa'] / 255
    m = m[ALTO0:]
    a.hueco, a.poros = a.hueco * .45, a.poros * .45
    for c in ('hueco', 'poros'):                                              # quien está sentado no lleva rasguños en la cara
        setattr(a, c, getattr(a, c) * (1 - .8 * m))
    a.tiza = [t * (1 - .8 * m) for t in a.tiza]
    pickle.dump(a, open(ruta('falsa_ac.pkl'), 'wb'))
    p, d, _ = haces_falsa()
    C = sube(lienzo0())
    dibuja_haz(C, p, a.diente)
    dibuja_haz(C, d, a.diente)
    np.save(ruta('falsa.npy'), np.clip(a.aplica(baja(C), borde=0), 0, 255).astype(np.uint8))
    from cuadros import lee
    Z = lee('solo.exr', W, CH)[2][ALTO0:]
    np.save(ruta('falsa_d.npy'), _cerca(np.where(m > .5, Z, 90)).astype(np.float16))
    np.savez_compressed(ruta('falsa_m.npz'), hilos=np.zeros((0, H, W), np.uint8), luz=np.array(L2), lab=np.zeros((1, 1), np.uint8), cuerda=np.zeros((1, 2)))


# ---------------------------------------------------------------- lo que hay cargado
class Almacen(dict):
    def __missing__(self, k):
        t, n = k
        if t == 'img':
            v = np.load(ruta(n + '.npy')).astype(F32) + .5                             # se guardó truncado
        elif t == 'd':
            v = np.load(ruta(n + '_d.npy')).astype(F32)
        elif t == 'ac':
            v = pickle.load(open(ruta(n + '_ac.pkl'), 'rb'))
        elif t == 'm':
            z = np.load(ruta(n + '_m.npz'))
            v = {a: z[a] for a in z.files}
        elif t == 'capa':
            z = np.load(ruta(n + '_capa.npz'))
            v = z['img'].astype(F32), z['alfa'].astype(F32) / 255, tuple(int(x) for x in z['en'])
        elif t == 'haz':
            v = haz(np.load(f'{SAL}/{n}.npz'))
        elif t == 'marco':
            a = self['ac', 'samagaon']
            v = a.borde, a.vin, a.diente, a.fondo
        elif t == 'mar':
            v = np.stack(np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32)), -1)
        elif t == 'giro':
            v = _haz_giro(n)
        elif t == 'pinta':
            v = Pinta(n)
        elif t == 'letra':
            v = _letrero(n)
        self[k] = v
        return v

    def suelta(self, *ns):
        for k in [k for k in self if k[1] in ns or (k[0] == 'giro' and k[1] in ns)]:
            del self[k]


A_ = Almacen()


class Pinta:
    """lo que falta por pintar cuando llega el giro (o todo, si es el primer cuadro), trazo a trazo"""

    def __init__(self, nom):
        self.ac = A_['ac', nom]
        if nom == 'falsa':
            pre, h, _ = haces_falsa()
        else:
            h = A_['haz', nom]
            if nom == 'piedras':
                h = con_maza(h)
            f = h['fase'] <= FASE
            pre, h = {k: v[f] for k, v in h.items()}, {k: v[~f] for k, v in h.items()}
        if nom == 'samagaon':
            h, pre = A_['haz', nom], None
        self.C = sube(lienzo0())
        if pre is not None:
            dibuja_haz(self.C, pre, self.ac.diente)
        self.R, self.i, self.n = registro(h), 0, len(h['Q'])
        w = h['w0'] ** (1.15 if pre is None else .5)
        self.t = np.cumsum(w) / w.sum()
        self.primero = pre is None

    def en(self, q):
        n = int(np.searchsorted(self.t, q)) if q < 1 else self.n
        if n > self.i:
            dibuja(self.C, self.R, self.i, n, self.ac.diente, 2, U)
            self.i = n
        k = q if self.primero else 1.0
        return self.ac.aplica(np.clip(baja(self.C), 0, 255), k, k, k, (k, k, k), 0, k, k)


def con_maza(h):
    """la maza va pintada encima del cuadro, pero antes que lo fino"""
    m = A_['haz', 'maza']
    x0, y0 = A_['capa', 'maza'][2]
    al = A_['capa', 'maza'][1]
    ma = np.zeros((H, W), np.uint8)
    ma[y0:y0 + al.shape[0], x0:x0 + al.shape[1]] = al > .3
    q = (h['fase'] > FASE) & dentro(h, cv2.dilate(ma, np.ones((3, 3), np.uint8)))
    j = G.junta({k: v[~q] for k, v in h.items()}, m)
    o = np.argsort(np.where(j['fase'] <= FASE, 0, 1), kind='stable')
    return {k: v[o] for k, v in j.items()}


# ---------------------------------------------------------------- cámara y figuras que se mueven
def avance(nom, t):
    a, _, b = VIDA[nom]
    u = (t - a) / (b - a)
    f = lambda u: u - .12 * (1 - np.exp(-max(u, 0) / .12))
    return f(u) / f(1.0)


def empuja(nom, t, P):
    """dónde va a parar un punto del cuadro cuando la mirada avanza. P: (…, 2) → (…, 2), escala"""
    ax, ay, k, (cu, cv) = CAMARA[nom]
    m = avance(nom, t)
    D = A_['d', nom]
    d = D[np.clip(P[..., 1], 0, H - 1).astype(int), np.clip(P[..., 0], 0, W - 1).astype(int)]
    c = np.array((cu * W, cv * H), F32)
    z = 1 + k * m * (.45 + d)
    return c + (P - c) * z[..., None] + np.stack([(d - .5) * ax * m, (d - .5) * ay * m], -1), z


def boca(nom, t, x, y):
    """dónde está ahora una boca pintada en (x, y): el aliento la sigue"""
    return empuja(nom, t, np.array([[x, y]], F32))[0][0]


def mira(nom, t, f):
    ax, ay, k, (cu, cv) = CAMARA[nom]
    m = avance(nom, t)
    if m <= 1e-4:
        return f
    d, g = A_['d', nom], A_['mar', 0]
    z = 1 / (1 + k * m * (.45 + d))
    x = cu * W + (g[..., 0] - (d - .5) * ax * m - cu * W) * z
    y = cv * H + (g[..., 1] - (d - .5) * ay * m - cv * H) * z
    return cv2.remap(f, x.astype(F32), y.astype(F32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def pega(f, nom, M=None, alfa=1.0, gana=1.0):
    """pone una capa sobre f con una transformación afín (2×3) del cuadro"""
    im, al, (x0, y0) = A_['capa', nom]
    M = np.array([[1, 0, 0], [0, 1, 0]], np.float64) if M is None else np.asarray(M, np.float64)
    h, w = al.shape
    e = np.array([[x0, y0], [x0 + w, y0], [x0, y0 + h], [x0 + w, y0 + h]], np.float64) @ M[:, :2].T + M[:, 2]
    X0, Y0 = np.maximum(np.floor(e.min(0)).astype(int) - 2, 0)
    X1, Y1 = np.minimum(np.ceil(e.max(0)).astype(int) + 2, (f.shape[1], f.shape[0]))
    if X1 <= X0 or Y1 <= Y0:
        return f
    m = M.copy()
    m[:, 2] += m[:, :2] @ (x0, y0) - (X0, Y0)
    s = (int(X1 - X0), int(Y1 - Y0))
    a = cv2.warpAffine(al, m, s, flags=cv2.INTER_LINEAR) * alfa
    c = cv2.warpAffine(im, m, s, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    v = f[Y0:Y1, X0:X1]
    f[Y0:Y1, X0:X1] = v + (np.clip(c * gana, 0, 255) - v) * a[..., None]
    return f


def afin(c, giro=0.0, esc=1.0, mueve=(0, 0)):
    a = np.radians(giro)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * esc
    c = np.array(c, np.float64)
    return np.c_[R, c - R @ c + mueve]


def paso_a_paso(nom, t):
    """la figura que camina: → afín. Avanza a pasos (cae el peso en cada uno) y nunca del todo recto"""
    a, c, b = VIDA[nom]
    if nom == 'samagaon':                                                     # se aleja por la senda, con el muro a la derecha
        q = max(0, t - 4.2) / (b - 4.2)
        ca = 1.5625 * max(0, t - 4.48)                                         # un paso cada dos notas
        e = 1 - .050 * q
        return afin((.476 * W, .945 * H), .7 * np.sin(np.pi * ca) * (q > 0), e, (-10 * q, -13 * q - 2.6 * abs(np.sin(np.pi * ca)) * (q > 0)))
    q = max(0, t - c) / (b - c)
    ca = 1.5625 * max(0, t - c)
    e = 1 - .105 * q
    return afin((.49 * W, .632 * H), .9 * np.sin(np.pi * ca) * min(1, 6 * q), e, (5 * q, -12 * q - 5 * abs(np.sin(np.pi * ca)) * min(1, 6 * q)))


GOLPES = [12.80, 14.08, 15.36, 16.64]                                          # cuándo cae la maza: en pasos de la música
PIVOTE, GOLPE_EN = (276.0, 862.0), (474.0, 925.0)                              # el puño, y donde muerde el cincel


def maza(t):
    """la maza: se echa atrás, cae de golpe sobre el cincel, rebota y vuelve. → afín"""
    r = d = 0.0
    for g in GOLPES:
        x = t - g
        du = min(.70, g - VIDA['piedras'][1])                                 # la primera vez sale de donde está pintada
        if -du < x <= 0:
            u = (x + du) / du
            r = -13 * paso(u, 0, .70) if u < .78 else -13 + 34 * ((u - .78) / .22) ** 2.2
            d = 0 if u < .78 else ((u - .78) / .22) ** 2
        elif 0 < x < .55:
            r = 21 * np.exp(-7 * x) * (1 - x / .55) + 4 * np.sin(np.pi * min(x / .16, 1)) * -1
            d = np.exp(-7 * x) * (1 - x / .55)
    return afin(PIVOTE, r, 1, (30 * d, -3 * d))


# ---------------------------------------------------------------- trazos vivos
def vivos(f, P, w0, w1, col, alfa=1.0, seco=.5, sem=1, tipo=0):
    """trazos sueltos sobre el fotograma. P: (n, k, 2); el color se mezcla con lo que hay debajo de cada punta, como la pintura aguada"""
    n, k = P.shape[:2]
    if not n:
        return f
    def debajo(p):
        return f[np.clip(p[:, 1], 0, f.shape[0] - 1).astype(int), np.clip(p[:, 0], 0, f.shape[1] - 1).astype(int)]
    col = np.broadcast_to(np.asarray(col, F32), (n, 3))
    al = np.broadcast_to(np.asarray(alfa, F32), (n,))[:, None]
    b0, b1 = debajo(P[:, 0]), debajo(P[:, -1])
    R = dict(P=P.reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * k, cnt=np.full(n, k, np.int32), w0=np.broadcast_to(np.asarray(w0, F32), (n,)).copy(), w1=np.broadcast_to(np.asarray(w1, F32), (n,)).copy(),
             c0=(b0 + (col - b0) * al).astype(F32), c1=(b1 + (col - b1) * al).astype(F32), tipo=np.full(n, tipo, np.int8), fase=np.zeros(n, np.int8), sem=(np.arange(n, dtype=np.uint32) * 7919 + sem),
             seco=np.full(n, seco, F32), masc=np.zeros(n, np.int8))
    f = np.ascontiguousarray(f)
    dibuja(f, R, 0, n, A_['marco', 0][2], 1, U)
    return f


def nieve(f, tau, n, ang, vel, largo, grueso, col, alfa, sem, zona=None, encoge=1.0, onda=14.0):
    """copos que pasan, en trazos. tau: el tiempo del viento (si se para, se quedan en el aire)"""
    r = np.random.default_rng(sem)
    a = np.radians(ang)
    d, p = np.array((np.cos(a), np.sin(a))), np.array((-np.sin(a), np.cos(a)))
    c = r.random((n, 2)) * (W + 700, H + 700)
    k = r.uniform(.55, 1.5, n)
    q = c + d * (vel * k * tau)[:, None] + p * (onda * np.sin(tau * r.uniform(1.5, 4, n) + 6.28 * r.random(n)))[:, None]
    q = q % (W + 700, H + 700) - 350
    l = largo * k * r.uniform(.6, 1.4, n)
    s = np.linspace(-.5, .5, 4)
    P = q[:, None] + d * (s[None, :, None] * l[:, None, None]) + p * (np.sin(3 * s + 6.28 * r.random((n, 1))) * .05 * l[:, None])[..., None]
    w = grueso * k * r.uniform(.6, 1.3, n) * encoge
    al = alfa * r.uniform(.5, 1, n)
    if zona is not None:
        al = al * zona(q[:, 0] / W, q[:, 1] / H)
    m = (al > .02) & (np.asarray(w) > .25) if np.ndim(w) else al > .02
    return vivos(f, P[m], w[m], w[m] * .6, col, al[m], .55, sem)


def aguada(f, caja, P, w0, w1, col, alfa, seco, sem, k):
    """trazos que son aire (vaho, vapor, polvo): dejan un velo de su color y no arrastran la pintura de debajo. col: un color o un mapa"""
    x0, y0, x1, y1 = (int(v) for v in (max(caja[0], 0), max(caja[1], 0), min(caja[2], W), min(caja[3], H)))
    if x1 - x0 < 8 or y1 - y0 < 8 or not len(P):
        return f
    n, j = P.shape[:2]
    a = np.repeat((255 * np.broadcast_to(np.asarray(alfa, F32), (n,)))[:, None], 3, 1).astype(F32)
    R = dict(P=(P - (x0, y0)).reshape(-1, 2).astype(F32), ini=np.arange(n, dtype=np.int64) * j, cnt=np.full(n, j, np.int32), w0=np.broadcast_to(np.asarray(w0, F32), (n,)).copy(), w1=np.broadcast_to(np.asarray(w1, F32), (n,)).copy(),
             c0=a, c1=a.copy(), tipo=np.zeros(n, np.int8), fase=np.zeros(n, np.int8), sem=(np.arange(n, dtype=np.uint32) * 7919 + sem), seco=np.full(n, seco, F32), masc=np.zeros(n, np.int8))
    V = np.zeros((y1 - y0, x1 - x0, 3), F32)
    dibuja(V, R, 0, n, np.ascontiguousarray(A_['marco', 0][2][y0:y1, x0:x1]), 1, U)
    v = np.clip(blur(V[..., 0], k) / 255, 0, 1)[..., None]
    col = np.asarray(col, F32)
    f[y0:y1, x0:x1] += ((col if col.ndim == 1 else col[y0:y1, x0:x1]) - f[y0:y1, x0:x1]) * v
    return f


def aliento(f, boca, dir_, t, cada, fase, tam, col=(232, 230, 224), alfa=.42, sem=1):
    """el vaho de quien respira en el frío: sale, se abre y se deshace"""
    x = (t + fase) % cada
    if x > 1.7:
        return f
    r = np.random.default_rng(sem + int((t + fase) // cada))
    n = 34
    u = r.random(n)
    v = np.clip(x - .35 * u, 0, None)
    d = np.array(dir_, float)
    p = np.array((-d[1], d[0]))
    e = 1 - np.exp(-1.7 * v)
    q = np.array(boca) + d * (tam * (.42 + 1.3 * r.random(n)) * e)[:, None] + p * (tam * .55 * r.normal(size=n) * e)[:, None] + np.stack([0 * v, -.22 * tam * v ** 1.4], -1)
    l = tam * (.10 + .34 * e)
    a = r.uniform(-.7, .7, n)
    s = np.linspace(-.5, .5, 4)
    di = np.stack([np.cos(a), np.sin(a) * .6], -1)
    P = q[:, None] + di[:, None] * (s[None, :, None] * l[:, None, None]) + np.stack([0 * s, -.10 * tam * np.cos(3 * s)], -1)[None] * e[:, None, None]
    al = alfa * np.sin(np.pi * np.clip(v / 1.35, 0, 1)) ** .8
    w = tam * (.05 + .13 * e)
    m = al > .02
    b = np.array(boca)
    return aguada(f, (b[0] - 4 * tam, b[1] - 3.5 * tam, b[0] + 4 * tam, b[1] + 3.5 * tam), P[m], w[m], w[m] * .5, col, al[m], .9, sem, tam * .10)


def vapor(f, c, t, tam, col, alfa, sem=3):
    """el té: hilos que suben y se rizan"""
    n = 9
    s = np.linspace(0, 1, 7)
    P, w, al = [], [], []
    for i in range(n):
        x = ((t * .34 + i / n) % 1)
        y = x + s * .26
        P.append(np.stack([c[0] + tam * (.16 * np.sin(5 * y + 1.7 * t + i) * (.2 + y) + .10 * np.sin(i * 2.4)), c[1] - tam * 1.5 * y], -1))
        al.append(alfa * np.sin(np.pi * x) ** 1.2)
        w.append(tam * (.03 + .07 * x))
    return aguada(f, (c[0] - tam, c[1] - 2.2 * tam, c[0] + tam, c[1] + 9), np.array(P), np.array(w), np.array(w) * 1.4, col, np.array(al), .85, sem, 4)


def penacho(f, c, t, largo, k, col, sem):
    """la bandera de nieve de una cumbre con viento"""
    n = 150
    r = np.random.default_rng(sem)
    x = (r.random(n) + t * r.uniform(.10, .30, n)) % 1
    ab = r.normal(size=n)
    q = np.stack([c[0] + largo * x ** .85, c[1] + .10 * largo * x + largo * (.055 * ab + .030 * np.sin(7 * x - 1.6 * t + ab)) * x ** .8], -1)
    s = np.linspace(-.5, .5, 4)
    l = largo * (.05 + .13 * x) * r.uniform(.5, 1.3, n)
    P = q[:, None] + np.stack([s * l[:, None], s * l[:, None] * (.10 + .05 * ab[:, None])], -1)
    w = largo * (.010 + .030 * x)
    al = .34 * k * (1 - x) ** 1.1 * np.clip(x * 12, 0, 1)
    return aguada(f, (c[0] - 30, c[1] - .4 * largo, c[0] + 1.35 * largo, c[1] + .6 * largo), P, w, w * .5, col, al, .9, sem, 1.6 + largo * .004)


def polvo(f, t0x, x, fuerza, sem=77):
    """el aire del alud: bocanadas que cruzan de izquierda a derecha, grandes, y cada vez más quietas"""
    if fuerza < .004:
        return f
    n = 230
    r = np.random.default_rng(sem)
    v = r.uniform(.6, 1.5, n)
    q = np.stack([(r.random(n) * 1.6 * W + 1250 * v * x) % (1.6 * W) - .3 * W, r.random(n) ** .8 * H * 1.1 - 40 + 26 * np.sin(2 * x * v + 6 * r.random(n))], -1)
    l = r.uniform(120, 420, n)
    s = np.linspace(-.5, .5, 5)
    cu = r.uniform(-.25, .25, n)
    P = q[:, None] + np.stack([s * l[:, None], s * l[:, None] * .16 + cu[:, None] * l[:, None] * (s * s - .1)], -1)
    w = r.uniform(26, 120, n)
    g = A_['mar', 0]
    luz_ = np.exp(-((g[..., 0] - L2[0] * W) ** 2 + (g[..., 1] - L2[1] * H) ** 2) / 420 ** 2)[..., None]
    col = np.array((150, 166, 200), F32) * (1 - luz_) + np.array((236, 176, 104), F32) * luz_
    al = np.clip(fuerza * r.uniform(.25, .9, n), 0, .8) * (1 - .55 * np.exp(-(np.hypot(q[:, 0] - L2[0] * W, q[:, 1] - L2[1] * H) / 420) ** 2))
    return aguada(f, (0, 0, W, H), P, w, w * .4, col, al, .95, sem, 7)


def lascas(f, c, x, sem):
    """lo que salta de la piedra con cada golpe"""
    if not 0 <= x < .75:
        return f
    r = np.random.default_rng(sem)
    n = 16
    a, v = r.uniform(-2.9, -.25, n), r.uniform(120, 520, n)
    d = np.stack([np.cos(a), np.sin(a)], -1)
    q = lambda t: np.array(c) + d * (v * t * np.exp(-1.2 * t))[:, None] + np.stack([0 * a, np.full(n, 760 * t * t)], -1)
    P = np.stack([q(x), q(x + .012), q(x + .024)], 1)
    w = r.uniform(1.5, 5, n) * (1 - x / .75)
    f = vivos(f, P, w, w * .6, (150, 152, 158), .95, .2, sem)
    n = 14                                                                      # y el polvo
    e = 1 - np.exp(-5 * x)
    a = r.uniform(-2.8, -.3, n)
    q = np.array(c) + np.stack([np.cos(a), .6 * np.sin(a)], -1) * (90 * r.uniform(.3, 1, n) * e)[:, None]
    s = np.linspace(-.5, .5, 3)
    P = q[:, None] + np.stack([s * 46 * (.4 + e), -8 * np.cos(3 * s)], -1)[None]
    return vivos(f, P, 15 * (.4 + e), 8, (206, 204, 200), .45 * (1 - x / .75) ** 1.3, .9, sem + 1)


def luz(f, c, r, g, col=(1, 1, 1)):
    """sube o baja la luz alrededor de un punto"""
    m = A_['mar', 0]
    k = np.exp(-(np.hypot(m[..., 0] - c[0], m[..., 1] - c[1]) / r) ** 1.5)[..., None]
    return f * (1 + k * (g - 1) * np.array(col, F32))


def llama(t, sem=0.0):
    """una llama no parpadea al azar: respira y a veces se encoge"""
    return .5 * np.sin(2.3 * t + sem) + .3 * np.sin(6.1 * t + 1.7 * np.sin(1.3 * t) + sem) + .2 * np.sin(13.7 * t + 2 * sem)


def agonia(t):
    """la llama del farol en «La noche»: 1 viva → casi nada cuando se cuenta la muerte de Schlick"""
    g = 1 + .05 * llama(t) - .10 * paso(t, 39.7, 40.2) - .16 * paso(t, 41.6, 43.2) - .40 * paso(t, 43.0, 44.4)
    return g - .10 * max(0, np.sin(7 * t)) * paso(t, 41.5, 44)


# ---------------------------------------------------------------- las escenas
def figuras(nom, t):
    """[(capa, afín)] de lo que se mueve en cada cuadro; vale para la imagen y para los trazos del giro"""
    if nom == 'samagaon':
        return [('caminante', paso_a_paso(nom, t), 0)]
    if nom == 'piedras':
        return [('lama', paso_a_paso(nom, t), 0)]
    if nom == 'casa':
        _, a, b = VIDA[nom]
        k = paso(t, a, a + 1.5)
        return [('lampara', afin((.399 * W, -120), k * .55 * np.sin(2 * np.pi * (t - a) / 3.3)), 0)]
    if nom == 'noche':
        _, a, b = VIDA[nom]
        k = paso(t, a, a + .8) * (1 - .85 * paso(t, 43.4, 44.5))
        return [('farol', afin((.400 * W, .085 * H), k * (2.6 * np.sin(2 * np.pi * (t - a) / 1.9) + .9 * np.sin(2 * np.pi * (t - a) / .83))), 0)]
    if nom == 'tienda':
        return [(f'hoja{i}', hoja(i, t), 10 + i) for i in range(int(A_['m', nom]['lab'].max()))]
    return []


def viento_noche(t):
    """el tiempo de la ventisca: en 44,2 se para. Los copos se quedan en el aire"""
    c, p = 43.9, .75
    return t if t < c else c + p * (1 - np.exp(-(t - c) / (p / 2.2))) / 2.2


def hoja(i, t):
    """las hojas del libro: el aire del alud todavía las lleva, y van cayendo → afín"""
    x = max(0, t - VIDA['tienda'][1])
    im, al, (x0, y0) = A_['capa', f'hoja{i}']
    r = np.random.default_rng(40 + i)
    c = np.array((x0 + al.shape[1] / 2, y0 + al.shape[0] / 2))
    v = 1 - np.exp(-x / 2.6)
    d = np.array((r.uniform(120, 330), r.uniform(-120, 90))) * v + np.array((0, 34 * np.sin(1.4 * x + i) + 16 * x * c[1] / H)) * min(1, x)
    if i == 5:                                                                 # esta cruzaría por encima del rótulo: se la lleva el aire hacia arriba
        d = np.array((430 * v, -270 * v + 18 * np.sin(1.4 * x) * min(1, x)))
    fl = np.cos(1.7 * x * r.uniform(.6, 1.3)) * .22 * min(1, x)
    M = afin(c, 30 * np.sin(.9 * x + i) * min(1, x / 1.5) * r.choice((-1, 1)), 1, d)
    S = np.array([[1 - abs(fl), 0], [0, 1]])
    return np.c_[M[:, :2] @ S, M[:, 2] + M[:, :2] @ (c - S @ c)]


def cuadro(nom, t):
    """el cuadro (terminado o a medio pintar) con sus figuras en su sitio, antes de la cámara"""
    a, b, _ = VIDA[nom]
    if t < b:
        q = (t - a) / (b - a)
        if nom == 'samagaon':
            q = (t + 1 / FPS) / b
            return A_['pinta', nom].en(min(.20 * q + .80 * q ** 2.3, 1.0))         # la montaña, en el primer segundo; lo demás, sin prisa
        return A_['pinta', nom].en(min(.55 * paso(q) + .45 * (1 - (1 - q) ** 2), 1.0))
    if nom == 'falsa':
        return A_['img', nom].copy()
    s = nom + '_f'
    f = A_['img', s].copy() if nom in ('samagaon', 'piedras', 'casa', 'noche', 'tienda') else A_['img', nom].copy()
    for c, M, _ in figuras(nom, t):
        f = pega(f, c, M)
    if nom == 'piedras':
        f = pega(f, 'maza', maza(t))
    return f


def viva(nom, t, f):
    """el aire de cada cuadro"""
    a, b, c = VIDA[nom]
    if nom == 'samagaon':
        k = paso(t, 3.4, 6)
        f = nieve(f, t, 60, -4, 26, 150, 9, (226, 222, 212), .34 * k, 11, lambda u, v: np.exp(-((v - .30) / .05) ** 2) + .9 * np.exp(-((v - .74) / .06) ** 2) * (u < .55))
        f = penacho(f, (.4545 * W, .083 * H), t, 210, k, (250, 226, 184), 5)              # la nieve que el viento arranca de la cumbre
    elif nom == 'piedras':
        k = paso(t, a + .3, a + 1.8)
        f = nieve(f, t, 130, 78, 70, 13, 5.5, (246, 246, 246), .75 * k, 21, onda=26)
        for i, g in enumerate(GOLPES):
            f = lascas(f, GOLPE_EN, t - g, 60 + i)
        f = aliento(f, boca(nom, t, 468, 722), (.70, .45), t, 3.1, .4, 74, alfa=.40 * k, sem=71)
        f = aliento(f, boca(nom, t, 1524, 243), (.80, -.35), t, 3.6, 1.9, 66, alfa=.38 * k, sem=72)
    elif nom == 'vecinos':
        k = paso(t, a + .5, a + 2)
        f = nieve(f, t, 120, 74, 62, 14, 5.5, (246, 246, 246), .70 * k, 22, onda=26)
        f = aliento(f, boca(nom, t, 737, 381), (.35, .75), t, 3.4, .2, 86, alfa=.46 * k, sem=81)
        f = aliento(f, boca(nom, t, 205, 397), (.35, .75), t, 3.9, 1.3, 74, alfa=.42 * k, sem=82)
        f = aliento(f, boca(nom, t, 1344, 360), (-.35, .75), t, 3.0, 2.2, 78, alfa=.44 * k, sem=83)
    elif nom == 'casa':
        k = paso(t, a, a + 1.2)
        g = 1 + .035 * llama(t, 1) * k
        cx = (.399 * W + 16 * np.sin(2 * np.pi * (t - a) / 3.3) * k, .30 * H)
        f = luz(f, cx, .42 * W, g + .02 * k, (1, .96, .86))
        f = vapor(f, (.755 * W, .862 * H), t, 118, (196, 186, 176), .42 * k)
        r = np.random.default_rng(7)                                              # polvo en la luz
        n = 46
        q = np.stack([(.24 + .32 * r.random(n)) * W + 22 * np.sin(.5 * t + 6 * r.random(n)), ((.33 + .42 * r.random(n) - .010 * (t - a) * r.random(n)) % .75) * H], -1)
        P = q[:, None] + np.array([[0, 0], [1.6, 1]])
        f = vivos(f, P, r.uniform(1.4, 3.2, n), 1.2, (255, 220, 160), .55 * k * (.5 + .5 * np.sin(t * r.uniform(.6, 1.6, n) + 6 * r.random(n))), .1, 9)
    elif nom == 'noche':
        k, g, tau = paso(t, a, a + .5), agonia(t), viento_noche(t)
        lu = np.array((.402 * W, .285 * H))
        f = f * (1 - .20 * (1 - g) * k)
        f = luz(f, lu, .52 * W, 1 - .62 * (1 - g), (1, 1, .92))
        f = ventisca(f, tau, k)
        f = aliento(f, boca(nom, t, 1097, 437), (-.5, .45), t, 2.3, .4, 78, (236, 206, 168), .40 * k * g, 91)
    elif nom == 'tres':
        k = paso(t, a, a + 1.4)
        f = luz(f, (L1[0] * W, L1[1] * H), .20 * W, 1 + .04 * np.sin(1.3 * t) * k, (1, .95, .8))
        f = nieve(f, t, 110, 11, 330, 46, 3.4, (255, 240, 208), .55 * k, 23, lambda u, v: .25 + .75 * smooth_(v, .35, .95), onda=22)
        f = aliento(f, boca(nom, t, 955, 493), (-.55, .45), t, 3.0, 1.2, 74, (255, 236, 206), .36 * k, 95)
        f = aliento(f, boca(nom, t, 1343, 401), (-.55, .45), t, 2.6, .1, 70, (255, 236, 206), .36 * k, 96)
    elif nom == 'tienda':
        x = t - a
        p = np.exp(-x / 1.5)                                                       # el alud: mucho al principio, y luego se posa
        tau = 3.2 * (1 - np.exp(-x / 1.1)) + .16 * x
        f = polvo(f, 0, 1.3 * (1 - np.exp(-x / 1.3)) + .05 * x, .85 * np.exp(-x / 1.15))
        f = nieve(f, tau, int(500 * min(1, .25 + p)), 9, 1050, 60 + 120 * p, 2.6 + 2.4 * p, (196, 208, 232), .34 + .40 * p, 24, onda=8)
        f = nieve(f, x, 120, 83, 80, 9, 4.6, (214, 224, 240), .62 * paso(x, 1.0, 3.5), 25, onda=34)
        f = luz(f, (L2[0] * W, L2[1] * H), .17 * W, 1 + .025 * np.sin(1.1 * t) - .25 * p * abs(np.sin(9 * t)), (1, .97, .85))
    elif nom == 'falsa':
        k = paso(t, a, a + 1.5)
        f = nieve(f, t, 70, 4, 240, 60, 3.2, (255, 240, 212), .50 * k, 26, lambda u, v: smooth_(v, .55, .9), onda=18)
        f = aliento(f, boca(nom, t, 1224, 613), (-.5, .5), t, 2.9, .9, 62, (255, 238, 212), .40 * k, 98)
    return f


smooth_ = lambda x, a, b: ss(x, a, b)


def ventisca(f, tau, k, encoge=1.0, zona=None):
    """lo que pasa por delante del farol: lejos fino y lento; cerca, gordo y en un suspiro. Cerca de la luz, los copos arden"""
    z = zona or (lambda u, v: 1.0)
    cara = lambda u, v: z(u, v) * (1 - .85 * np.exp(-((u - .55) / .055) ** 2 - ((v - .36) / .11) ** 2))
    cal = lambda u, v: np.exp(-(np.hypot((u - .402) * W, (v - .285) * H) / 330) ** 1.4)
    f = nieve(f, tau, 300, 20, 900, 70, 2.6, (150, 166, 204), .62 * k, 31, lambda u, v: cara(u, v) * (1 - .8 * cal(u, v)), encoge)
    f = nieve(f, tau, 420, 21, 1000, 60, 2.8, (255, 196, 116), .90 * k, 32, lambda u, v: cara(u, v) * cal(u, v), encoge)
    return nieve(f, tau, 60, 19, 2300, 190, 7.5, (120, 136, 172), .42 * k, 33, cara, encoge)


# ---------------------------------------------------------------- los giros
def _haz_giro(i):
    a, b, *_ = GIROS[i]
    A, B = A_['haz', a], A_['haz', b] if b != 'falsa' else None
    if a == 'piedras':
        A = con_maza(A)
    if b == 'piedras':
        B = con_maza(B)
    t = GIROS[i][2]
    ma = [m.astype(bool) for m in A_['m', a]['hilos']]
    # el cuadro no está donde se pintó: la mirada ha avanzado y las figuras se han movido
    fi = figuras(a, t)
    if fi:
        lab = A_['m', a]['lab']
        mov, cual = [], np.zeros(len(A['Q']), bool)
        for c, M, k in fi:
            m = dentro(A, cv2.dilate((lab == k - 9).astype(np.uint8), np.ones((3, 3), np.uint8)) if k >= 10 else ma[k])
            h = {n: v[m] for n, v in A.items()}
            h['Q'] = (h['Q'] @ M[:, :2].T + M[:, 2]).astype(F32)
            mov.append((h, k))
            cual |= m
        fo = A_['haz', a + ('_ff' if i == 1 else '_f')]
        n0 = int((~cual).sum()) + len(fo['Q'])
        es = np.concatenate([np.full(n0, -1)] + [np.full(len(h['Q']), k) for h, k in mov])
        quieto = np.r_[~cual, np.zeros(len(fo['Q']), bool)]
        base_ = {n: np.concatenate([A[n][~cual], fo[n]] + [h[n] for h, _ in mov]) for n in A}
        dn = [np.r_[dentro({'Q': base_['Q'][:n0]}, m) & (np.arange(n0) < int((~cual).sum())), np.zeros(len(es) - n0, bool)] | (es == j) for j, m in enumerate(ma)]
        A = base_
    else:
        dn = [dentro(A, m) for m in ma]
    Q, z = empuja(a, t, A['Q'])
    z = z.mean(1)
    A = dict(A, Q=Q.astype(F32), w0=A['w0'] * z, w1=A['w1'] * z)
    if i == 1:                                                                # y debajo de los que llegan, suelo
        B = G.junta(A_['haz', 'vecinos_ff'], B)
        lleg = [np.r_[np.zeros(len(A_['haz', 'vecinos_ff']['Q']), bool), dentro(A_['haz', b], m)] for m in A_['m', b]['hilos'].astype(bool)]
        lleg = [x[B['fase'] <= FASE] for x in lleg]
    B = haces_falsa()[0] if b == 'falsa' else {k: v[B['fase'] <= FASE] for k, v in B.items()}
    mas, mb = dn, A_['m', b]['hilos'].astype(bool)
    if i == 5:                                                                # cielo detrás del sol, que se queda quieto cuando el cielo se va
        hue = cv2.dilate(ma[0].astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)
        tr = []
        for dx in (-150, 0):
            m = dentro(A, cv2.warpAffine(hue, np.float32([[1, 0, dx], [0, 1, 0 if dx else -110]]), (W, H)) > .5) & (A['fase'] <= FASE) & ~dn[0]
            tr.append({k: v[m] for k, v in A.items()})
            tr[-1]['Q'] = (tr[-1]['Q'] - (dx, 0 if dx else -110)).astype(F32)
        an = (cv2.dilate(ma[0].astype(np.uint8), np.ones((75, 75), np.uint8)) > 0) & ~(hue > .5) & (np.arange(W)[None] < L1[0] * W)
        an = dentro(A, an) & (A['fase'] <= FASE)
        for x in tr:                                                          # con el color del resplandor de alrededor
            for k in ('c0', 'c1'):
                x[k] = (.25 * x[k] + .75 * np.median(A[k][an], 0)).astype(x[k].dtype)
        A = G.junta(*tr, A)
        mas = [np.r_[np.zeros(sum(len(x['Q']) for x in tr), bool), m] for m in dn]
    if i == 0:
        return G.Cuarto(A, B, W, H, [(mas[0], mb[0])])
    if i == 1:
        return G.Corro(A, B, W, H, list(zip(mas, lleg)))
    if i == 2:
        return G.Cuarto(A, B, W, H, [(mas[0], A_['m', a]['hilos'][0].astype(bool))]), G.Paneles(A, B, W, H)
    if i == 3:
        return G.Viento(A, B, W, H, [(mas[0], mb[0])], L1)
    if i == 4:
        return G.Amanecer(A, B, W, H, [(mas[0], mb[0])], L1)
    if i == 5:
        return G.Caida(A, B, W, H, [(mas[0], mb[0])])
    return G.Remolino(A, B, W, H, L2)


def cuerda(f, t):
    """el rosario se vuelve cuerda: un solo hilo, de la mano del lama a la foto del periódico"""
    x = paso(t, NO + .10, GIROS[2][3] - .02)
    s = np.linspace(0, 1, 60)
    # el rosario, en la mano izquierda del lama (vecinos)
    a = -np.pi / 2 + 2 * np.pi * s
    m, _ = empuja('vecinos', GIROS[2][2], np.stack([.3975 * W + 27 * np.cos(a), .845 * H + 98 * np.sin(a)], -1).astype(F32))
    c = A_['m', 'casa']['cuerda']
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    foto = np.stack([np.interp(s, d / d[-1], c[:, j]) for j in (0, 1)], -1)
    ten = np.stack([-60 + (W + 120) * s, .64 * H + .10 * H * (s - .5) + 26 * np.sin(np.pi * s) + 9 * np.sin(3 * np.pi * s) * np.sin(38 * t) * np.exp(-9 * max(0, t - NO - .45))], -1)     # tensa, de lado a lado
    p, q = paso(x, .0, .42), paso(x, .56, 1.0)
    Q = m * (1 - p) + ten * p
    Q = Q * (1 - q) + foto * q
    w = 9 * (1 - p) + 6.5 * p
    w = w * (1 - q) + 2.2 * q
    k = min(1, 8 * x)
    f = vivos(f, (Q + (2, 5))[None], w * 1.1, w * 1.1, (30, 24, 24), .45 * k * (1 - q), .1, 4)
    for z in range(3):                                                         # tres cabos retorcidos
        g = Q + np.stack([0 * s, w * .30 * np.sin(2 * np.pi * (s * 60 * (1 - .6 * q) + z / 3))], -1)
        f = vivos(f, g[None], w * .62, w * .62, ((196, 150, 92), (226, 188, 128), (168, 122, 72))[z], k * (1 - .5 * q), .1, 5 + z)
    return f


def sacude(t):
    """el golpe del serac: la cámara lo nota"""
    x = t - 53.76
    if x < -.35:
        return 0.0, 0.0
    e = 26 * np.exp(-max(x, 0) / .42) * paso(x, -.35, 0)
    return e * np.sin(47 * x), e * .8 * np.sin(61 * x + 1)


def giro(i, t):
    a, b, t0, t1 = GIROS[i]
    g = A_['giro', i]
    q = (t - t0) / (t1 - t0)
    acA, acB = A_['ac', a], A_['ac', b]
    if i == 2:
        cu, pa = g
        if t < OTRA:                                                        # al revés, con las piedras a la izquierda: hasta que una palma dice que no
            if t < NO:
                x = (t - t0) / (NO - t0)
                th = -.30 * x ** 1.7
            else:
                x = (t - NO) / (OTRA - NO)
                th = -.30 * np.exp(-5.5 * x) * np.cos(9.5 * x) * (1 - x) ** .6
            R, w = cu.registro(th, fijo=True), float(np.sin(th * np.pi / 2) ** 2)
        else:
            q = (t - OTRA) / (t1 - OTRA)
            R, w = pa.registro(q), paso(q, .1, .9)
    else:
        if i in (0, 1):
            x = q ** (1.12 if i == 0 else 1.0)
            q = .5 * paso(x) + .5 * (6 * x ** 5 - 15 * x ** 4 + 10 * x ** 3) if i == 0 else q
        R = g.registro(q)
        w = float(np.sin(q * np.pi / 2) ** 2)
    ba, bb = A_['base', a], A_['base', b]
    if i in (3, 5):                                                          # por los huecos se ve ya la noche que viene
        ba = bb = bb * (.62 if i == 5 else .85)
        if i == 5:
            y = np.linspace(0, 1, H, dtype=F32)[:, None, None]
            z = paso(q, .50, .82)
            ba = bb = bb * z + (np.array((20, 26, 44), F32) * (1 - y) + np.array((40, 52, 84), F32) * y) * (1 - z)
    C = ba * (1 - w) + bb * w
    if i == 2 and t >= OTRA:                                                 # entre panel y panel, la oscuridad de la casa
        x = min(paso(q, 0, .12), paso(1 - q, 0, .10))
        C = C * (1 - x) + lienzo0() * (1.0, .82, .66) * x
    C = sube(C)
    dien = acA.diente if w < .5 else acB.diente
    dibuja(C, R, 0, len(R['cnt']), dien, 2, U)
    c = np.clip(baja(C), 0, 255)
    k = paso(w, .15, .85)
    f = acA.aplica(c, borde=0) * (1 - k) if k < 1 else 0
    f = f + acB.aplica(c, borde=0) * k if k > 0 else f
    f = np.ascontiguousarray(f.astype(F32))
    # el aire de los dos cuadros sigue: el del primero se va, el del segundo llega
    if i == 2 and t >= NO:
        f = cuerda(f, t)
    if i == 3:
        z = paso(q, .15, .8)
        f = ventisca(f, viento_noche(t), z)
    if i == 4:
        an = g.onda(q)
        e = lambda u, v: 1 - ss(np.asarray(an - np.hypot((u - L1[0]) * W, (v - L1[1]) * H), F32), -60, 60)
        f = f * (1 - .20 * (1 - agonia(t0)) * (1 - paso(q, 0, .3)))
        f = luz(f, (.402 * W, .285 * H), .52 * W, 1 - .62 * (1 - agonia(t0)) * (1 - paso(q, 0, .16)), (1, 1, .92))
        f = ventisca(f, viento_noche(t), 1.0, 1.0, e)
        f = luz(f, (L1[0] * W, L1[1] * H), .30 * W, 1 + .55 * np.exp(-((q - .20) / .16) ** 2), (1, .86, .55))
    if i == 5:
        z = paso(q, .35, 1)
        x, y = np.arange(W, dtype=F32)[None], np.arange(H, dtype=F32)[:, None]
        d = np.hypot(x - L1[0] * W - (L2[0] - L1[0]) * W * paso(q, .30, .86), y - L1[1] * H - (L2[1] - L1[1]) * H * paso(q, .30, .86))
        f = f + (np.array((255, 206, 140), F32) * ((.42 + .50 * paso(q, .38, .55)) * paso(q, .06, .22) * (1 - paso(q, .74, .98))) * np.exp(-(d / (150 + 70 * paso(q, .38, .55))) ** 1.1)[..., None]) * (1 - f / 300)
        f = polvo(f, 0, 1.0 * (t - t1), .85 * z)
    if i == 6:
        f = nieve(f, t, 70, 4, 240, 60, 3.2, (255, 240, 212), .50 * paso(q, .7, 1) * 0, 26)
    return f


# ---------------------------------------------------------------- lo que quedaba: la niebla se abre, la mirada sube, la niebla vuelve
class Cumbre:
    def __init__(self):
        self.lejos = A_['img', 'cresta']
        _, _, h = haces_falsa()
        self.h = dict(h, Q=h['Q'] + np.array((0, ALTO0), F32))
        m = self.h['Q'].mean(1)
        r = np.random.default_rng(8)
        n = len(m)
        self.m, self.u, self.g = m, r.random(n).astype(F32), r.normal(size=(n, 2)).astype(F32)
        alto = np.clip((1900 - m[:, 1]) / (1900 - 760), 0, 1)
        self.t = NIEBLA + .15 + 2.75 * alto ** 1.15 + .55 * self.u - .25                          # se abre de abajo arriba: la punta, lo último
        self.vel = 260 + 420 * self.u

    def niebla(self, f, t, y0):
        x = np.maximum(t - self.t, 0)
        v = np.clip(1 - x / (1.15 + .7 * self.u), 0, 1)
        m = v > .02
        if not m.any():
            return f
        e = x ** 1.6
        d = np.stack([self.vel * e, 34 * self.g[:, 1] * x - 70 * e], -1)
        c = self.h['Q'] - self.m[:, None]
        fo = np.stack([c[..., 0] * (1 + 1.3 * np.minimum(x, 1.5))[:, None], c[..., 1] * v[:, None]], -1)
        P = self.m[:, None] + fo + d[:, None] - (0, y0)
        R = _elige(self.h, P, v ** .8, m)
        dibuja(f, R, 0, len(R['cnt']), A_['marco', 0][2], 1, U)
        return f


def _elige(h, P, k, m):
    n = int(m.sum())
    q = {c: h[c][m] for c in G.CAMPOS}
    q['w0'], q['w1'] = q['w0'] * k[m].astype(F32), q['w1'] * k[m].astype(F32)
    return dict(P=np.ascontiguousarray(P[m].reshape(-1, 2).astype(F32)), ini=np.arange(n, dtype=np.int64) * G.K, cnt=np.full(n, G.K, np.int32), **q)


def subida(t):
    """0 abajo, con quien está sentado; 1 arriba, con la punta delante"""
    x = np.clip((t - NIEBLA - .15) / (76.4 - NIEBLA), 0, 1)
    return float(.35 * ss(x) + .65 * (6 * x ** 5 - 15 * x ** 4 + 10 * x ** 3))


def verdad(t):
    c = A_['cumbre', 0] if ('cumbre', 0) in A_ else A_.setdefault(('cumbre', 0), Cumbre())
    s = subida(t)
    y0 = ALTO0 + (ALTO1 - ALTO0) * s
    acer = 1 + .050 * paso(t, 74, 83.5) * 1.0                                                     # y un paso más, muy despacio, hacia la punta
    cx, cy = 1152.0, 778.0 - y0
    M = np.array([[acer, 0, cx * (1 - acer)], [0, acer, -y0 * acer + cy * (1 - acer)]])
    f = cv2.warpAffine(c.lejos, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    f = np.ascontiguousarray(f)
    # penacho de la cumbre verdadera
    k = paso(t, 73.2, 75)
    if k > 0:
        f = penacho(f, (cx + 6, cy + 5), t, 330, k, (255, 236, 208), 15)
    f = c.niebla(f, t, y0)
    if s < .995:                                                                                 # lo de cerca baja más deprisa que lo de lejos: es la mirada la que sube
        dy = -y0 + 620 * s ** 1.05
        f = pega(f, 'solo', np.array([[1 + .05 * s, 0, -.05 * s * 1220], [0, 1 + .05 * s, dy - .05 * s * 1360]]))
        f = aliento(f, (1224, 613 - (y0 - ALTO0) + 620 * s ** 1.05), (-.5, .5), t, 2.9, .9, 62, (255, 238, 212), .40 * (1 - paso(t, 73, 75)), 98)
    f = nieve(f, t, 70, 4, 240, 60, 3.2, (255, 240, 212), .50, 26, lambda u, v: smooth_(v, .55, .9), onda=18)
    return f


class Final:
    """la niebla vuelve: son ya los trazos de otro sitio, el muro. Y alguien deja una piedra sin nombre"""

    def __init__(self):
        h = A_['haz', 'muro']
        self.ac = A_['ac', 'muro']
        reg = np.load(f'{SAL}/muro_x.npz')['reg']
        cielo = dentro(h, reg == 1)
        v = cielo & (h['fase'] <= 3)
        self.v = {k: x[v] for k, x in h.items()}
        self.f = {k: x[~v] for k, x in h.items()}
        for d in (self.v, self.f):
            d['masc'] = np.ones(len(d['Q']), d['masc'].dtype)
        m = self.v['Q'].mean(1)
        r = np.random.default_rng(12)
        n = len(m)
        self.m, self.u, self.g = m, r.random(n).astype(F32), r.normal(size=(n, 2)).astype(F32)
        d = np.hypot((m[:, 0] - 1152) / 1000, (m[:, 1] - 360) / 560)
        d = d / d.max()
        self.t = VUELVE + .15 + .58 * (1 - d) + .20 * self.u + .35 * np.clip((960 - m[:, 0]) / 560, 0, 1)                                       # la punta es lo último que se pierde
        self.C = None
        w = self.f['w0'] ** .8
        c = self.f['Q'].mean(1)                                                                    # un muro se hace desde abajo, hilada a hilada; el aire, a la vez
        pi = dentro(self.f, reg != 1)
        cl = np.where(pi, .80 * np.clip((H - c[:, 1] + 60 * np.sin(c[:, 0] / 170)) / 640, 0, 1) + .05 * r.random(len(c)), .15 + .8 * r.random(len(c))) + .11 * (self.f['fase'] - 1)
        o = np.argsort(cl, kind='stable')
        self.f = {k: x[o] for k, x in self.f.items()}
        w = w[o]
        self.ct = np.cumsum(w) / w.sum()
        self.Rf = registro(self.f)
        self.i = 0

    def en(self, t):
        if self.C is None:
            self.C, self.M = sube(lienzo0()), np.zeros((2 * H, 2 * W), F32)
            self.puesta = False
        dur = .72
        x = np.clip((t - self.t) / dur, 0, 1)
        e = 1 - (1 - x) ** 3
        if not self.puesta:
            m = x > 0
            P = self.v['Q'] + np.stack([(1 - e) * (900 + 500 * self.u), (1 - e) * (120 * self.g[:, 1] - 60)], -1)[:, None]
            c = P.mean(1, keepdims=True)
            P = c + (P - c) * np.stack([1 + 1.4 * (1 - e), .4 + .6 * e], -1)[:, None]
            R = _elige(self.v, P, np.clip(x * 3, 0, 1), m)
            C, Mk = self.C.copy(), self.M.copy()
            dibuja(C, R, 0, len(R['cnt']), self.ac.diente, 2, U, M=Mk)
            if x.min() >= 1:
                self.C, self.M, self.puesta = C, Mk, True
        else:
            C, Mk = self.C, self.M
        if self.puesta:
            q = np.clip((t - VUELVE - 1.65) / 2.0, 0, 1)
            q = .25 * paso(q) + .75 * q ** 1.25
            n = int(np.searchsorted(self.ct, q)) if q < 1 else len(self.ct)
            if self.puesta and n > self.i:
                dibuja(self.C, self.Rf, self.i, n, self.ac.diente, 2, U, M=self.M)
                self.i = n
                C, Mk = self.C, self.M
        f = self.ac.aplica(np.clip(baja(C), 0, 255), borde=0)
        k = np.clip(cv2.resize(Mk, (W, H), interpolation=cv2.INTER_AREA), 0, 1)
        return f, k


def llega_mano(t):
    """la mano con la piedra: baja despacio, y el último dedo pesa. → (dx, dy, giro), 0 = posada"""
    x = np.clip((t - MANO) / (LOSA - MANO), 0, 1)
    if t < LOSA:
        e = 1 - (.55 * ss(x) + .45 * (1 - (1 - x) ** 2.2))
        y = 1 - x ** 2.6
        return -1470 * float(e) ** 1.25, -150 * float(y) * (1 - float(e) * .2) - 10 * (x < 1), -5.5 * float(e)
    z = t - LOSA
    return 0.0, -3.0 * np.exp(-16 * z) * abs(np.sin(30 * z)), 0.0


def final(t):
    F_ = A_['final', 0] if ('final', 0) in A_ else A_.setdefault(('final', 0), Final())
    f, k = F_.en(t)
    if k.min() < .995:
        f = verdad(t) * (1 - k[..., None]) + f * k[..., None]
    f = np.ascontiguousarray(f.astype(F32))
    if t > MANO:
        dx, dy, an = llega_mano(t)
        s = A_['som', 0] if ('som', 0) in A_ else A_.setdefault(('som', 0), np.load(ruta('mano_sombra.npy')).astype(F32))
        cer = np.exp(-(abs(dx) / 260 + abs(dy) / 46))
        g = cv2.warpAffine(blur(s, 1 + 20 * (1 - cer)) if cer < .97 else s, np.array([[1, 0, .92 * dx], [0, 1, 0]]), (W, H), borderValue=1.0)
        f = f * (1 - (1 - g) * cer ** .6)[..., None]
        f = pega(f, 'mano', afin((-200, 760), an, 1, (dx, dy)))
    f = nieve(f, t, 60, 76, 60, 13, 5.0, (250, 250, 250), .75 * paso(t, 84, 85.5), 28, onda=26)
    return f


# ---------------------------------------------------------------- los rótulos
TX = guion.TEXTOS
#  x, ancla, [(texto, estilo, cuerpo, y, color, espaciado)], velo, color del velo
LETRAS = [
    (960, 'c', [('MANASLU', 'M', 168, 560, TINTA, .16), ('La montaña del espíritu', 'i', 58, 648, PIZARRA, .02)], .30, None),
    (960, 'c', [('Manasa', 'M', 132, 556, TINTA, .10), ('en sánscrito, la mente, el espíritu', 'i', 54, 640, PIZARRA, .012)], .30, None),
    (92, 'l', [('Las piedras,', 'M', 78, 140, TINTA, .03), ('siempre a la derecha', 'i', 58, 214, PIZARRA, .01)], .36, None),
    (92, 'l', [('Los nubri tienen la montaña', 'm', 48, 120, TINTA, .006), ('por morada de Pungyen,', 'm', 48, 178, TINTA, .006), ('su deidad protectora', 'i', 48, 236, PIZARRA, .006)], .36, None),
    (92, 'l', [('1954', 'M', 92, 122, TINTA, .08), ('Los vecinos de Sama y sus lamas', 'm', 44, 180, TINTA, .008), ('les cerraron el paso', 'm', 44, 230, TINTA, .008)], .34, None),
    (92, 'l', [('Culpaban a la expedición anterior', 'm', 44, 112, TINTA, .006), ('de una avalancha', 'm', 44, 164, TINTA, .006), ('y de epidemias de viruela', 'm', 44, 216, TINTA, .006)], .34, None),
    (1300, 'l', [('9 de mayo de 1956', 'M', 58, 250, NIEVE, .02), ('Toshio Imanishi', 'm', 52, 330, (236, 214, 176), .01), ('y Gyalzen Norbu', 'm', 52, 392, (236, 214, 176), .01)], .30, (14, 13, 18)),
    (1300, 'l', [('Valor y esperanza', 'M', 58, 250, NIEVE, .02), ('para un Japón desmoralizado', 'm', 44, 322, (236, 214, 176), .006), ('por la derrota', 'm', 44, 374, (236, 214, 176), .006)], .30, (14, 13, 18)),
    (96, 'l', [('25 de abril de 1972', 'M', 60, 800, NIEVE, .02), ('En el descenso', 'm', 50, 876, (214, 220, 234), .008), ('estalla una ventisca', 'm', 50, 934, (214, 220, 234), .008)], .62, (22, 28, 46)),
    (96, 'l', [('Franz Jäger', 'M', 64, 836, NIEVE, .02), ('nunca apareció', 'm', 52, 908, (214, 220, 234), .008)], .62, (22, 28, 46)),
    (96, 'l', [('Andi Schlick', 'M', 64, 800, NIEVE, .02), ('salió a buscarlo', 'm', 52, 874, (214, 220, 234), .008), ('y murió esa noche', 'm', 52, 934, (214, 220, 234), .008)], .62, (22, 28, 46)),
    (92, 'l', [('4 de mayo de 1974', 'M', 54, 500, TINTA, .02), ('Naoko Nakaseko', 'm', 50, 576, TINTA, .008), ('Masako Uchida', 'm', 50, 636, TINTA, .008), ('y Mieko Mori', 'm', 50, 696, TINTA, .008)], .42, (244, 224, 184)),
    (92, 'l', [('Por primera vez,', 'M', 54, 540, TINTA, .02), ('mujeres en la cima', 'm', 50, 612, TINTA, .008), ('de un ochomil', 'm', 50, 672, TINTA, .008)], .42, (244, 224, 184)),
    (1010, 'l', [('23 de septiembre de 2012, 4:45', 'M', 50, 858, NIEVE, .01), ('Un serac cae sobre el Campo 3', 'm', 48, 926, (222, 228, 240), .006), ('Mueren once personas', 'm', 48, 984, (222, 228, 240), .006)], .55, (44, 56, 88)),
    (1010, 'l', [('Glen Plake se detuvo', 'M', 50, 858, NIEVE, .01), ('dentro de la tienda,', 'm', 48, 926, (222, 228, 240), .006), ('con el frontal encendido', 'm', 48, 984, (246, 212, 150), .006)], .55, (44, 56, 88)),
    (110, 'l', [('MANASLU', 'M', 150, 214, TINTA, .12), ('8163 m', 'M', 70, 306, BANDERA, .06)], .30, (226, 214, 196)),
    (110, 'l', [('Durante décadas,', 'M', 62, 196, TINTA, .02), ('casi todos se detuvieron aquí', 'm', 50, 268, TINTA, .008)], .34, (226, 214, 196)),
    (110, 'l', [('De 35 alpinistas', 'M', 60, 210, NIEVE, .02), ('de los catorce ochomiles,', 'm', 48, 280, (222, 228, 240), .008), ('6 pisaron la cima verdadera', 'm', 48, 340, (246, 212, 150), .008)], .40, (42, 62, 104)),
    (110, 'l', [('Si creíste de buena fe', 'm', 54, 230, NIEVE, .008), ('que habías llegado,', 'm', 54, 294, NIEVE, .008), ('¿llegaste?', 'M', 84, 400, (246, 212, 150), .02)], .40, (42, 62, 104)),
    (960, 'c', [('La montaña lleva el nombre', 'M', 72, 236, TINTA, .02), ('de lo que no se ve', 'i', 68, 326, TINTA, .012)], .30, None),
]


def _letrero(i):
    x, an, lin, _, _ = LETRAS[i]
    return Letrero(x, lin, an, 4 + 5 * i)


def rotulos(f, t):
    z = A_['marco', 0][2]
    g = A_.setdefault(('grano', 0), (z - z.min()) / (z.max() - z.min()))
    for i, (a, b, _) in enumerate(TX):
        if not a - .05 < t < b + .45:
            continue
        ll = 1 - (1 - np.clip((t - a + .05) / 1.25, 0, 1)) ** 3
        sa = paso(t, b, b + .40)
        ang = -.42 * (1 - ll) + .85 * sa ** 1.6
        q = min(1.0, (t - a + .05) / .95) * (1 - sa)
        velo, cl = LETRAS[i][3:]
        f = A_['letra', i].pon(f, ang, q, g, velo, (222, 219, 208) if cl is None else cl)
    return f


# ---------------------------------------------------------------- un fotograma
def base(nom):
    """lo que hay debajo mientras los trazos vuelan: las primeras manos del cuadro, para que ningún hueco sea un agujero"""
    h = haces_falsa()[0] if nom == 'falsa' else A_['haz', nom]
    h = {k: v[h['fase'] <= 2] for k, v in h.items()}
    C = sube(lienzo0())
    R = G.registro(h)
    dibuja(C, R, 0, len(R['cnt']), A_['ac', nom].diente, 2, U)
    return blur(np.clip(baja(C), 0, 255).astype(F32), 1.2) * .94


def foto(t):
    if t >= NEGRO:
        return np.zeros((H, W, 3), np.uint8)
    f = None
    for i, (a, b, t0, t1) in enumerate(GIROS):
        if t0 <= t < t1:
            for n in (a, b):
                if ('base', n) not in A_:
                    A_['base', n] = base(n)
            f = giro(i, t)
            if t - t0 < 4 / FPS:                                              # los primeros instantes, el cuadro todavía manda
                k = (t - t0) * FPS / 4
                f = (1 - k) * viva(a, t0, mira(a, t0, cuadro(a, t0 - 1e-6))) + k * f
    if f is None:
        for n, (a, b, c) in VIDA.items():
            if a <= t < c:
                f = viva(n, t, mira(n, t, cuadro(n, t)))
                if n == 'falsa' and t > c - .6:                                 # el cuadro se separa en capas sin que se note
                    k = paso(t, c - .6, c - .1)
                    f = (1 - k) * f + k * mira_capas(t)
                break
    if f is None:
        f = verdad_o_final(t)
    f = np.ascontiguousarray(np.clip(f, 0, 255).astype(F32))
    f = rotulos(f, t)
    dx, dy = sacude(t)
    if abs(dx) + abs(dy) > .05:
        f = cv2.warpAffine(f, np.array([[1.0, 0, dx], [0, 1.0, dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    bo, vi, di, fo = A_['marco', 0]                                                 # el borde del papel no se mueve nunca: es la ventana
    k = paso(t, .4, 3.4)
    f = mixc(f, fo, bo * k) * (1 - vi * k)[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)


def mira_capas(t):
    return verdad(t)


def verdad_o_final(t):
    return verdad(t) if t < VUELVE + .15 else final(t)


def tramo(a, b, sal, crf='11'):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', crf, '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', sal], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(foto(i / FPS).tobytes())
    p.stdin.close()
    p.wait()


def _trozo(z):
    a, b, sal = z
    t = time.time()
    e = dict(os.environ, NUMBA_NUM_THREADS='1', OMP_NUM_THREADS='1')
    subprocess.run([sys.executable, os.path.join(AQUI, 'pelicula.py'), 'tramo', str(a), str(b), sal + '.x.mp4', '5'], check=True, env=e)
    os.replace(sal + '.x.mp4', sal)
    print(f'{a}-{b} · {time.time() - t:.0f} s', flush=True)


def todo(a=0, b=None, largo=60, manos=4):
    """la película entera, sin sonido, en trozos y a cuatro manos → salida/tomas/*.mp4 → salida/muda.mp4. Los trozos que ya están no se repiten"""
    b = b or N
    d = f'{SAL}/tomas'
    os.makedirs(d, exist_ok=True)
    z = [(i, min(i + largo, b), f'{d}/{i:05d}.mp4') for i in range(a, b, largo)]
    with ThreadPoolExecutor(manos) as p:
        list(p.map(_trozo, [x for x in z if not os.path.exists(x[2])]))
    with open(f'{d}/lista.txt', 'w') as f:
        f.writelines(f"file '{os.path.abspath(x[2])}'\n" for x in z)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{d}/lista.txt', '-c', 'copy', f'{SAL}/muda.mp4'], check=True)


if __name__ == '__main__':
    o = sys.argv[1]
    if o == 'prepara':
        for n in sys.argv[2:] or ['samagaon', 'piedras', 'maza', 'vecinos', 'casa', 'noche', 'tres', 'tienda', 'cresta', 'solo', 'falsa', 'muro', 'mano', 'samagaon_f', 'piedras_f', 'casa_f', 'noche_f', 'tienda_f']:
            prepara(n)
            print(n, flush=True)
    elif o == 'foto':
        cv2.imwrite(sys.argv[3], foto(float(sys.argv[2]))[..., ::-1])
    elif o == 'hoja':                                                         # una hoja de contactos: python pelicula.py hoja sale.jpg columnas t1 t2 …
        ts = [float(x) for x in sys.argv[4:]]
        ims = [cv2.resize(foto(t), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for t in ts]
        n = int(sys.argv[3])
        ims += [np.zeros_like(ims[0])] * (-len(ims) % n)
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(ims[i:i + n]) for i in range(0, len(ims), n)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    elif o == 'todo':
        todo(*[int(x) for x in sys.argv[2:]])
    elif o == 'tramo':
        tramo(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
