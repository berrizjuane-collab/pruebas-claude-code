"""motor.py — lo que todas las escenas comparten: el lienzo, los haces, el acabado, el monte que nunca se va y la salida a video.

E (variable de entorno) es la escala: 1 = 1920×1080; .5 para probar deprisa. Todo lo demás se da en píxeles de 1920.
"""
import os
import subprocess

import cv2
import numpy as np
from PIL import Image

import haces as HC
import monte as M
from acabado import FONDO, Acabado
from base import F32, Ctx, al_disco, blur, lum, smooth
from cuadro import lienzo
from haces import Pintando, cercano, centro, dentro, haz, junta, por_camino, registro, ss, toma
from pintor import dibuja

E = float(os.environ.get('E', 1))
W, H, SS, FPS = int(round(1920 * E)), int(round(1080 * E)), 2, 30
U = float(np.sqrt(W * H) / 1946)
AQUI = os.path.dirname(os.path.abspath(__file__))
SAL, CAC = os.path.join(AQUI, '..', 'salida'), M.CACHE
c_ = lambda *a: np.array(a, F32)


def red(a, i=cv2.INTER_AREA):
    return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=i)


# ------------------------------------------------------------------ lienzos y haces
class _Memo(dict):
    def __init__(self, f):
        self.f = f

    def __missing__(self, k):
        self[k] = self.f(k)
        return self[k]


_comun = np.load(os.path.join(CAC, 'ac_comun.npz')) if os.path.exists(os.path.join(CAC, 'ac_comun.npz')) else None
DIENTE = red(_comun['diente'].astype(F32)) if _comun is not None else None
HAZ = _Memo(lambda n: haz(np.load(os.path.join(CAC, n + '.npz')), e=E))


def nuevo():
    return np.repeat(np.repeat(lienzo(W, H), SS, 0), SS, 1).astype(F32)


def pon(C, h, P=None, i=None, M=None, G=None, prog=None, **cambia):
    """todo el haz (o los i, en ese orden) sobre C, con la forma P si se da"""
    n = len(h['Q']) if i is None else len(i)
    if n:
        r = registro(h, P, i, **cambia)
        if M is not None:
            r['masc'] = np.ones(n, np.int8)
        dibuja(C, r, 0, n, DIENTE, SS, U, M=M, G=G, prog=prog)
    return C


def en_disco(nombre, hace):
    """un lienzo ya acabado se guarda en 8 bits: así cada tramo de la película puede empezar por su cuenta"""
    f = os.path.join(CAC, f'lz_{nombre}_{W}.npy')
    if not os.path.exists(f):
        al_disco(f, np.clip(hace() + .5, 0, 255).astype(np.uint8))
    return np.load(f).astype(F32)


def baja(C):
    """de SS al tamaño del fotograma, con LANCZOS"""
    if C.ndim == 2:
        return np.asarray(Image.fromarray(C, 'F').resize((W, H), Image.LANCZOS))
    return np.stack([np.asarray(Image.fromarray(C[..., i], 'F').resize((W, H), Image.LANCZOS)) for i in range(3)], -1)


# ------------------------------------------------------------------ el acabado: el mismo papel de principio a fin; cambia dónde agarra la tiza
class _Piel:
    def __init__(self, n):
        q = np.load(os.path.join(CAC, f'ac_{n}.npz'))
        for k in ('hueco', 'poros', 't0', 't1', 't2'):
            setattr(self, k, red(q[k].astype(F32) / 255))
        self.ctiza = q['ctiza']


PIEL = _Memo(_Piel)
_ac = None


def _papel():
    global _ac
    if _ac is None:
        a = _ac = Acabado.__new__(Acabado)
        a.W, a.H, a.U, a.fondo = W, H, U, FONDO
        for k in ('claro', 'velo', 'diente', 'borde', 'vin'):
            setattr(a, k, red(_comun[k].astype(F32)))
        a.dx, a.dy = red(_comun['dx'].astype(F32)) * F32(E), red(_comun['dy'].astype(F32)) * F32(E)
        a.xx, a.yy = np.meshgrid(np.arange(W, dtype=F32), np.arange(H, dtype=F32))
    return _ac


def acaba(f, pieles, **k):
    """pieles: 'nombre' o [(nombre, peso)], con pesos que son números o mapas y suman 1"""
    a = _papel()
    if isinstance(pieles, str):
        pieles = [(pieles, 1.0)]
    g = lambda c: sum(getattr(PIEL[n], c) * p for n, p in pieles)
    a.hueco, a.poros, a.tiza = g('hueco'), g('poros'), [g('t0'), g('t1'), g('t2')]
    a.ctiza = sum(PIEL[n].ctiza * (p if np.ndim(p) == 0 else p[..., None]) for n, p in pieles)
    return a.aplica(f, **k)


# ------------------------------------------------------------------ el monte: está en todos los fotogramas
S1920 = M.contorno(1920, 1080)
XC, YC = 960.0, 310.0                                                                    # la cima


def S(x):
    """el contorno del G I en x (px de 1920) → y"""
    return np.interp(x, np.arange(1920) + .5, S1920)


def _relieve():
    f = os.path.join(CAC, 'presencia.npy')
    if not os.path.exists(f):
        import talla as TA
        ctx, z, den, ve = TA.bajorrelieve(1920, 1080)
        z = blur(z, 1.6)
        l = blur(TA.rasante(z, 158, 26), 1.2)
        l = l - blur(l, 150)
        l = np.clip(l / l[den > .5].std(), -2.2, 2.2) * blur(den, 1.2)
        al_disco(f, l.astype(np.float16))
    return red(np.load(f).astype(F32))


PRESENCIA = _Memo(lambda _: _relieve())


def presente(f, k=.040):
    """la luz rasante que siempre está dando en la tabla: apenas un 4 % por desviación, dentro del contorno"""
    return f * (1 + k * PRESENCIA[0])[..., None]


# ------------------------------------------------------------------ gestos
def vuelve(x, k=1.7):
    """llega, se pasa un poco y vuelve"""
    x = np.clip(x, 0, 1) - 1
    return x * x * ((k + 1) * x + k) + 1


def cae(x):
    x = np.clip(x, 0, 1)
    return x * x


def frena(x, n=3):
    return 1 - (1 - np.clip(x, 0, 1)) ** n


def ruido(n, seed):
    return np.random.default_rng(seed).random(n).astype(F32)


def vivos(C, P, w0, w1, col, seco=.5, sem=1, prog=None, c1=None, G=None):
    """trazos sueltos, dados en píxeles de 1920: P (n, k, 2)"""
    P = np.asarray(P, F32) * F32(E)
    n, k = P.shape[:2]
    if n == 0:
        return C
    b = lambda x: np.broadcast_to(np.asarray(x, F32), (n,)).copy() * F32(E)
    co = lambda c: np.broadcast_to(np.asarray(c, F32), (n, 3)).copy()
    r = dict(P=P.reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * k, cnt=np.full(n, k, np.int32), w0=b(w0), w1=b(w1), c0=co(col), c1=co(col if c1 is None else c1),
             tipo=np.zeros(n, np.uint8), fase=np.zeros(n, np.uint8), sem=(np.arange(n) * 7919 + sem * 104729).astype(np.uint32), seco=np.broadcast_to(np.asarray(seco, F32), (n,)).copy(), masc=np.zeros(n, np.int8))
    dibuja(C, r, 0, n, DIENTE, SS, U, prog=None if prog is None else np.asarray(prog, F32), G=G)
    return C


# ------------------------------------------------------------------ salida
def a_video(fotos, sal, crf='11'):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', crf, '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', sal], stdin=subprocess.PIPE)
    for f in fotos:
        p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(sal)


# ------------------------------------------------------------------ qué es cada trazo
MAPA = _Memo(lambda n: dict(np.load(os.path.join(CAC, f'mapa_{n}.npz'))))


def plano(h, n, cual='pl_f'):
    """el plano (cielo, lejos, suelo, gente…) del cuadro n en el que cae el centro de cada trazo"""
    return dentro(h, MAPA[n][cual], E)


def desde(B, i, Q0, c0, w0, k):
    """los trazos i de B, a k (0..1) de camino desde otra forma, otro color y otro grueso"""
    kk = k[:, None, None]
    Q = Q0 * (1 - kk) + B['Q'][i] * kk
    c = c0 * (1 - k[:, None]) + B['c0'][i] * k[:, None]
    w = w0 * (1 - k) + B['w0'][i] * k
    return Q.astype(F32), c.astype(F32), w.astype(F32)


def debajo(D, p):
    """el color que ya hay en el lienzo en cada punto p (px de 1920): un trazo que se gasta arrastra lo de debajo"""
    i = np.clip((p[:, 1] * E * SS).astype(int), 0, H * SS - 1)
    j = np.clip((p[:, 0] * E * SS).astype(int), 0, W * SS - 1)
    return D[i, j].astype(F32)


def lote(D, B, i, Q, c, w, M=None, prog=None):
    """dibuja los trazos i de B con estas formas, colores y gruesos, en el orden del pintor"""
    if len(i) == 0:
        return
    r = registro(B, Q, None, **{k: B[k][i] for k in HC.CAMPOS if k not in ('c0', 'c1', 'w0', 'w1')}, c0=c, c1=c, w0=w, w1=w)
    if M is not None:
        r['masc'] = np.ones(len(i), np.int8)
    dibuja(D, r, 0, len(i), DIENTE, SS, U, M=M, prog=None if prog is None else prog.astype(F32))
