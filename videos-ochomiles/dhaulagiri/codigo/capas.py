"""capas.py — lo que se mueve debajo y encima de la gente: el panorama que gira, el suelo que corre, y las figuras que se pintan a su hora."""
import functools
import os

import cv2
import numpy as np

import fondos as FO
import motor as MO
import raster as RA
import vistas as VA
from base import F32, blur, lum, mix, smooth
from pintor import dibuja

SS, U = MO.SS, MO.U
c_ = lambda *a: np.array(a, F32)


def suave(a, b, t):
    """de 0 a 1 sin arrancar ni frenar en seco"""
    u = float(np.clip((t - a) / (b - a), 0, 1))
    return u * u * u * (u * (6 * u - 15) + 10)


def camara(ojo, f, hor=540.0, cx=960.0, mira=None, W=1920, H=1080):
    """cámara de 1080p. Si no se dice a dónde, mira al frente (hacia −z) sin inclinarse. hor, cx: dónde cae en pantalla el punto de fuga"""
    m = (ojo[0], ojo[1], ojo[2] - 1) if mira is None else mira
    return RA.CamaraB(W, H, ojo, m, f / W * 36.0, ((W / 2 - cx) / W, (hor - H / 2) / W))


class Tela:
    """un lienzo de cualquier medida que se va pintando trazo a trazo. nace: hora de cada trazo"""

    def __init__(self, W, H, R, nace, tarda=.12, base=None):
        self.W, self.H, self.q, self.d = W, H, MO.Quieta(R, nace, tarda), FO.mosaico(W, H)
        b = FO.lienzo(W, H) if base is None else base
        self.C = (np.repeat(np.repeat(b, SS, 0), SS, 1) if b.shape[0] == H else b).astype(F32).copy()

    def en(self, t):
        q = self.q
        n = int(np.searchsorted(q.fin, t, 'right'))
        if n > q.i:
            dibuja(self.C, q.R, q.i, n, self.d, SS, U)
            q.i = n
        n = int(np.searchsorted(q.t, t, 'right'))
        if n <= q.i:
            return self.C
        D = self.C.copy()
        p = np.clip((t - q.t[q.i:n]) / np.maximum(q.d[q.i:n], 1e-3), 0, 1)
        dibuja(D, q.R, q.i, n, self.d, SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
        return D


class Pano:
    """un panorama cilíndrico pintado a pincel. rumbo: hacia dónde mira el eje +z del cuerpo"""

    def __init__(self, nombre, rumbo, hora=None, tarda=.12):
        _, _, _, cen, med, _ = VA.VISTAS[nombre]
        m = {**VA.MEDIDA, **med}
        self.rumbo, self.hor, self.dpx = rumbo, m['hor'], m['ancho'] / m['W']
        self.az0 = cen - m['ancho'] / 2
        self.W, self.H = m['W'], m['H']
        self.C, self.q = None, None
        if hora is None:
            self.C = FO.cuadro(nombre).astype(F32)
        else:
            R = FO.trazos(nombre)
            c = MO.centro(R)
            t = hora(c[:, 0], c[:, 1], R['fase'], np.random.default_rng(3).random(len(c)))
            self.base = np.repeat(np.repeat(FO.lienzo(self.W, self.H), SS, 0), SS, 1).astype(F32)
            self.q = MO.Quieta(R, t, tarda)
            self.d = FO.mosaico(self.W, self.H)

    def tela(self, t):
        if self.q is None:
            return self.C
        q = self.q
        if self.C is None:
            self.C = self.base
        n = int(np.searchsorted(q.fin, t, 'right'))
        if n > q.i:
            dibuja(self.C, q.R, q.i, n, self.d, SS, U)
            q.i = n
        n = int(np.searchsorted(q.t, t, 'right'))
        if n <= q.i:
            return self.C
        D = self.C.copy()
        p = np.clip((t - q.t[q.i:n]) / np.maximum(q.d[q.i:n], 1e-3), 0, 1)
        dibuja(D, q.R, q.i, n, self.d, SS, U, prog=(1 - (1 - p) ** 1.7).astype(F32))
        return D

    def mapa(self, cam, k=12):
        """para cada píxel del lienzo, en qué sitio del panorama cae"""
        w, h = cam.W * SS // k + 2, cam.H * SS // k + 2
        x, y = np.meshgrid((np.arange(w) * k) / SS, (np.arange(h) * k) / SS)
        r = np.stack([(x - cam.cx) / cam.f, (cam.cy - y) / cam.f, np.ones_like(x)], -1) @ cam.M.T
        az = (self.rumbo - np.degrees(np.arctan2(r[..., 0], r[..., 2])) - self.az0) % 360.0
        az = np.where(az > 330, az - 360, az)
        u = az / self.dpx
        v = self.hor - r[..., 1] / np.hypot(r[..., 0], r[..., 2]) / np.radians(self.dpx)
        M = np.float32([[1 / k, 0, 0], [0, 1 / k, 0]])
        W, H = cam.W * SS, cam.H * SS
        g = lambda a: cv2.warpAffine(a.astype(F32), M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        return g(u) * SS - .5, g(v) * SS - .5

    def pon(self, cam, t):
        a, b = self.mapa(cam)
        return cv2.remap(self.tela(t), a, b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------- el suelo
#          polvo (luz, sombra), grava (luz, sombra), hielo (luz, sombra), cuánto hielo
MORRENA = dict(polvo=((150, 134, 118), (84, 80, 88)), grava=((112, 106, 104), (58, 59, 68)), hielo=((194, 200, 212), (120, 136, 172)), cuanto=.33)
CAMINO = dict(polvo=((188, 152, 108), (92, 78, 80)), grava=((138, 112, 86), (62, 54, 58)), hielo=((206, 176, 132), (110, 94, 92)), cuanto=.30)


class Suelo:
    """grava, hielo y piedras clavadas al suelo. Todo se repite cada tantos metros y corre hacia atrás a la velocidad del paso.
    El pincel barre a lo ancho del cuadro: si la cámara da la vuelta, cada trazo se repinta una vez en el otro sentido"""
    BANDAS = ((0.0, 5.5, 9.0, .042), (4.5, 15, 27.0, .105), (13, 48, 81.0, .32), (42, 170, 270.0, 1.0))

    def __init__(self, y=-.832, senda=.34, seed=8, sol='a'):
        self.y, r = y, np.random.default_rng(seed)
        self.b = []
        for d0, d1, L, w in self.BANDAS:
            la = 8.5 * w
            n = int(2.3 * L * L / (w * la))
            x, z = r.random(n) * L, r.random(n) * L
            e = np.linspace(-.5, .5, 4)[None] * (la * r.uniform(.6, 1.5, n))[:, None]
            f = lambda k, s: sum(np.sin(2 * np.pi * (i * x + j * z) / L + p) for i, j, p in zip(*[r.integers(-k, k + 1, 9) for _ in range(2)], r.random(9) * 6.28)) / 2.1
            self.b.append(dict(x=x, z=z, e=e, a=r.normal(0, .20, n), cu=r.normal(0, .07, n)[:, None] * (np.linspace(-1, 1, 4) ** 2)[None] * la, u=r.uniform(.25, .75, n), L=L, d=(d0, d1), w=(w * r.uniform(.7, 1.35, n)).astype(F32), hi=f(3, 0) + .55 * f(9, 1), gr=f(6, 2) + .4 * r.normal(0, 1, n), va=.65 * r.normal(0, 1, n) + .55 * f(12, 3), sem=r.integers(0, 2 ** 31, n).astype(np.uint32)))
        L, n = 27.0, 1500
        ra = np.clip(.026 * (1 - r.random(n)) ** -.62, .026, .50)
        x, z = r.random(n) * L - L / 2, r.random(n) * L
        q = np.abs(x) > senda + 1.4 * ra
        n = int(q.sum())
        self.p = dict(x=x[q], z=z[q], r=ra[q], L=L, k=r.integers(0, 10, n), al=r.uniform(.85, 1.12, n), va=r.normal(0, 1, n), des=r.integers(0, 1 << 20, n))
        self.sol = sol
        self.g = [self.piedra(sol, k) for k in range(10)]

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def piedra(sol, k):
        d = np.load(f'{MO.CACHE}piedra_{sol}_{k}.npz')
        z = {q: d[q] for q in d.files}
        j = np.arange(int(z['cnt'].sum())) - np.repeat(np.r_[0, np.cumsum(z['cnt'])[:-1]], z['cnt']) + np.repeat(z['ini'], z['cnt'])      # sin los puntos que el pincel ya no recorre
        z['P'], z['ini'] = z['P'][j], np.r_[0, np.cumsum(z['cnt'])[:-1]].astype(np.int64)
        c = MO.centro(z)
        z['som'] = np.where((np.abs(c[:, 0]) > 1.02) | (c[:, 1] > .10), 1.0, 0.0).astype(F32)                     # la sombra que echa, para templarla
        return z

    def _copias(self, L, corre, cam, d1):
        """las repeticiones de la baldosa que caen cerca de la cámara"""
        a = np.arange(np.floor((cam.o[0] - d1) / L), np.ceil((cam.o[0] + d1) / L) + 1)
        b = np.arange(np.floor((cam.o[2] - d1) / L), np.ceil((cam.o[2] + d1) / L) + 1)
        return [(i * L, j * L) for i in a for j in b]

    def trazos(self, cam, corre, color, bruma=(170, 184, 214), sombra=None, medio=2, W=None):
        """color(x en pantalla) → paleta por trazo. sombra: máscara de lo que no recibe sol. → registro, de lejos a cerca"""
        out, W, H = [], W or cam.W, cam.H
        der = cam.M[:, 0]
        for b in self.b[::-1]:
            L, (d0, d1) = b['L'], b['d']
            for i, j in self._copias(L, corre, cam, d1):
                x, z = b['x'] + i, b['z'] + j - corre % L
                d = np.hypot(x - cam.o[0], z - cam.o[2])
                s = cam.pon(np.stack([x, np.full(len(x), self.y), z], -1))
                k = np.nonzero((d > d0) & (d < d1) & (s[:, 2] > .3) & (s[:, 0] > -160) & (s[:, 0] < W + 160) & (s[:, 1] > cam.cy) & (s[:, 1] < H + 90))[0]
                if not len(k):
                    continue
                th = np.where(der[0] ** 2 > b['u'][k], 0.0, np.pi / 2) + b['a'][k]
                co, se = np.cos(th)[:, None], np.sin(th)[:, None]
                e, cu = b['e'][k], b['cu'][k]
                P = cam.pon(np.stack([x[k][:, None] + e * co - cu * se, np.full(e.shape, self.y), z[k][:, None] + e * se + cu * co], -1))
                de = s[k, 2]
                inc = np.clip((cam.o[1] - self.y) / de, .08, 1.0)
                w = np.clip(b['w'][k] * cam.f / de * (.26 + .74 * inc), 1.5, 70)
                out.append(dict(P=P[..., :2], w=w, z=de, d=d[k], hi=b['hi'][k], gr=smooth(-.5, .6, b['gr'][k]), va=b['va'][k], sem=b['sem'][k], x=s[k, 0], y=s[k, 1]))
        if not out:
            return None
        o = {k: np.concatenate([q[k] for q in out]) for k in out[0]}
        pal = color(o['x'])
        hi = smooth(1 - 2.0 * pal['cuanto'], 1.45 - 2.0 * pal['cuanto'], o['hi'])[:, None]
        so = np.zeros(len(o['x']), F32) if sombra is None else self._en(sombra, o['x'], o['y'], medio)
        l = np.clip(.60 + .27 * o['va'] - 1.2 * so, 0, 1)[:, None]
        a = mix(mix(pal['polvo'][1], pal['polvo'][0], l), mix(pal['grava'][1], pal['grava'][0], l), o['gr'][:, None])
        a = mix(a, mix(pal['hielo'][1], pal['hielo'][0], np.clip(l * .8 + .28 - .4 * so[:, None], 0, 1)), hi * .9)
        a = mix(a, pal.get('bruma', c_(*bruma)), (1 - np.exp(-o['d'] / 210.0))[:, None])
        i = np.argsort(-o['z'], kind='stable')
        return MO.registro(o['P'][i], o['w'][i], np.clip(a[i], 0, 255), o['sem'][i], .55)

    def sombras(self, cam, m, color, sitios=((0, 0),), medio=2, paso=(.085, .040), lejos=3.4):
        """las pinceladas de la sombra de alguien: una rejilla que viaja con él, y de ella se dan solo las que caen a la sombra. color(x) → (n, 3)"""
        der = cam.M[:, 0]
        a, b = paso
        n, k = int(2 * lejos / a), int(2 * lejos / b)
        r = np.random.default_rng(77)
        u, v = np.meshgrid((np.arange(n) + .5) * a - lejos, (np.arange(k) + .5) * b - lejos, indexing='ij')
        j = r.random((2, n, k)) - .5
        la, an, va, se = r.uniform(.11, .24, (n, k)), r.normal(0, .06, (n, k)), r.normal(0, 1, (n, k)), r.integers(0, 2 ** 31, (n, k))
        out = []
        for x0, z0 in sitios:
            # la rejilla va alineada con lo ancho de la cámara
            e, g = u + j[0] * a, v + j[1] * b
            X, Z = x0 + e * der[0] - g * der[2], z0 + e * der[2] + g * der[0]
            s = cam.pon(np.stack([X.ravel(), np.full(X.size, self.y), Z.ravel()], -1))
            q = np.nonzero((s[:, 2] > .3) & (s[:, 0] > 0) & (s[:, 0] < cam.W) & (s[:, 1] > cam.cy) & (s[:, 1] < cam.H))[0]
            q = q[self._en(m, s[q, 0], s[q, 1], medio) > 0]
            if not len(q):
                continue
            t = np.linspace(-.5, .5, 4)[None] * la.ravel()[q, None]
            co, si = np.cos(an.ravel()[q, None]), np.sin(an.ravel()[q, None])
            P = cam.pon(np.stack([X.ravel()[q, None] + t * (co * der[0] - si * der[2]), np.full((len(q), 4), self.y), Z.ravel()[q, None] + t * (co * der[2] + si * der[0])], -1))[..., :2]
            inc = np.clip((cam.o[1] - self.y) / s[q, 2], .08, 1.0)
            w = np.clip(.075 * cam.f / s[q, 2] * (.26 + .74 * inc) * (1 + .2 * va.ravel()[q]), 2.0, 60)
            out.append((s[q, 2], P, w, np.clip(color(s[q, 0]) * (1 + .11 * va.ravel()[q, None]), 0, 255), se.ravel()[q]))
        if not out:
            return None
        z, P, w, c, se = (np.concatenate([o[i] for o in out]) for i in range(5))
        i = np.argsort(-z, kind='stable')
        return MO.registro(P[i], w[i], c[i], se[i].astype(np.uint32), .30)

    @staticmethod
    def _en(m, x, y, medio):
        H, W = m.shape
        i, j = np.clip((y / medio).astype(int), 0, H - 1), np.clip((x / medio).astype(int), 0, W - 1)
        return m[i, j].astype(F32)

    def piedras(self, cam, corre, tinte=None, entre=(0.0, 45.0), W=None, claro=1.0, sol=None, solo=None, sombra=(.86, .86, .80), bruma=(170, 184, 214)):
        """las piedras pintadas del natural, cada una en su sitio y a su medida; las pequeñas, con pocos toques. tinte(col, x) → col"""
        p, L, out, W, H = self.p, self.p['L'], [], W or cam.W, cam.H
        for i, j in self._copias(L, corre, cam, 45.0):
            s = cam.pon(np.stack([p['x'] + i, np.full(len(p['x']), self.y), p['z'] + j - corre % L], -1))
            px = p['r'] * cam.f / np.maximum(s[:, 2], .1)
            k = np.nonzero((s[:, 2] > max(.7, entre[0])) & (s[:, 2] <= entre[1]) & (px > 2.0) & (s[:, 0] > -4.5 * px) & (s[:, 0] < W + 4.5 * px) & (s[:, 1] < H + 1.4 * px) & (s[:, 1] > cam.cy))[0]
            out += [(s[q, 2], s[q, 0], s[q, 1], px[q], q) for q in k]
        if solo is not None:
            out = [q for q in out if solo(q[1])]
        if not out:
            return None
        out.sort(key=lambda q: -q[0])
        Ps, cs, ws, cos, ses, xs, ses_ = [], [], [], [], [], [], []
        for z, x, y, r, q in out:
            g = self.piedra(sol or self.sol, int(p['k'][q]))
            m = g['w0'] * r > (1.25 if r > 14 else .95)
            m &= g['fase'] <= (2 if r < 5 else 3 if r < 11 else 4 if r < 34 else 5)
            if not m.any():
                m = g['fase'] == 1
            P = g['P'][np.repeat(m, g['cnt'])] * (r, r * p['al'][q]) + (x, y)
            c = g['c0'][m] * (1 + .07 * p['va'][q]) * claro
            c = mix(c, c * c_(*sombra) + 6, g['som'][m][:, None])
            c = mix(c, c_(*bruma), 1 - np.exp(-z / 150.0))
            Ps.append(P); cs.append(g['cnt'][m]); ws.append(np.maximum(g['w0'][m] * r, 1.3)); cos.append(c); ses.append(g['sem'][m] + p['des'][q]); xs.append(np.full(m.sum(), x))
            ses_.append(g['seco'][m])
        cn = np.concatenate(cs)
        n = len(cn)
        c = np.concatenate(cos)
        if tinte is not None:
            c = tinte(c, np.concatenate(xs))
        c, w = np.clip(c, 0, 255).astype(F32), np.concatenate(ws).astype(F32)
        return dict(P=np.concatenate(Ps).astype(F32), ini=np.r_[0, np.cumsum(cn)[:-1]].astype(np.int64), cnt=cn.astype(np.int32), w0=w, w1=w, c0=c, c1=c, tipo=np.zeros(n, np.uint8), fase=np.zeros(n, np.uint8), sem=np.concatenate(ses).astype(np.uint32), seco=np.concatenate(ses_).astype(F32), masc=np.zeros(n, np.int8))


def paleta(p):
    """una paleta fija, para cuando todo el suelo es igual"""
    q = {k: (c_(*v[0]), c_(*v[1])) if k != 'cuanto' else v for k, v in p.items() if k != 'bruma'}
    if 'bruma' in p:
        q['bruma'] = c_(*p['bruma'])
    return lambda x: {k: ((v[0][None], v[1][None]) if isinstance(v, tuple) else (np.full(len(x), v, F32) if k == 'cuanto' else v[None])) for k, v in q.items()}


# ---------------------------------------------------------------- las figuras
def da(C, R, prog=None):
    if isinstance(C, list):                                                      # en vez de pintarlo, se apunta
        C.append(R)
    elif R is not None and len(R['cnt']):
        dibuja(C, R, 0, len(R['cnt']), MO.diente(), SS, U, **({} if prog is None else dict(prog=prog)))
    return C


def figura(C, A, t, cam, pz=None, tinte=None, hora=None, dur=.11, mancha=.62, ahora=None, k_ancho=1.0, **k):
    """pinta un cuerpo. hora(reg) → a qué hora nace cada pincelada: así también la gente se pinta delante de nosotros. ahora: el reloj de la película, si t es otro"""
    reg, V, Z = A.en(t, cam, pz, k_ancho=k_ancho, **k)
    if not len(reg['cnt']):
        return V
    p = None
    if hora is not None:
        ti = t if ahora is None else ahora
        h = hora(reg)
        q = h < ti
        if not q.any():
            return V
        p = np.clip((ti - h[q]) / dur, 0, 1)
        p = (1 - (1 - p) ** 1.7).astype(F32) if (p < 1).any() else None
        lleno = q.mean()
        reg = MO.toma(reg, q)
    else:
        lleno = 1.0
    if tinte is not None:
        reg['c0'] = np.clip(tinte(reg), 0, 255).astype(F32)
        reg['c1'] = reg['c0']
    if mancha and lleno > .985:
        if isinstance(C, list):                                                  # apuntada en trazos: las brochas gordas, más anchas y oscuras
            g = MO.toma(reg, reg['fase'] <= 3)
            g['w0'] = g['w1'] = g['w0'] * F32(1.5)
            g['c0'] = g['c1'] = g['c0'] * F32(mancha)
            C.append(g)
        else:
            A.mancha(C, reg, mancha)
    da(C, reg, p)
    return V


@functools.lru_cache(maxsize=4)
def azar(n=1 << 20, seed=9):
    return np.random.default_rng(seed).random(n).astype(F32)


def suerte(reg):
    """un número entre 0 y 1 que es siempre el mismo para la misma pincelada"""
    return azar()[(reg['id'] * 2654435761 % (1 << 20)).astype(np.int64)]


# ---------------------------------------------------------------- las plantillas
class Plantilla:
    """letras de esténcil sobre la lona, en metros de la propia carga. lineas: [(texto, altura de mayúscula, línea de base, hora)]"""
    K = 1500                                                    # píxeles por metro

    def __init__(self, lineas, caja=(-.62, .62, -1.45, -.50), eje=None, letra=.048, seed=3):
        from PIL import Image, ImageDraw, ImageFont
        self.caja, K = caja, self.K
        W, H = int((caja[1] - caja[0]) * K), int((caja[3] - caja[2]) * K)
        self.m, self.t = np.zeros((H, W), F32), np.full((H, W), 1e9, F32)
        r = np.random.default_rng(seed)
        g = blur(r.standard_normal((H, W), F32), 5) * 9 + blur(r.standard_normal((H, W), F32), 26) * 34
        g = g / g.std()
        yy, xx = np.mgrid[0:H, 0:W]
        for tx, al, base, h0, x0 in [(*q, 0.0)[:5] for q in lineas]:
            F = ImageFont.truetype(os.path.join(MO.AQUI, 'fuentes', 'BigShouldersStencil.ttf'), 400)
            F.set_variation_by_axes([780, 72])
            b = F.getbbox('H', anchor='ls')
            cu = int(round(400 * al * K / -b[1]))
            F = ImageFont.truetype(os.path.join(MO.AQUI, 'fuentes', 'BigShouldersStencil.ttf'), cu)
            F.set_variation_by_axes([780, 72])
            es = .055 * cu
            an = [F.getlength(c) + es for c in tx]
            x = (x0 - caja[0]) * K - (sum(an) - es) / 2
            y = (caja[3] - base) * K
            for i, c in enumerate(tx):
                im = Image.new('L', (W, H), 0)
                ImageDraw.Draw(im).text((x, y), c, font=F, fill=255, anchor='ls')
                a = np.asarray(im, F32) / 255
                q = a > .02
                self.m = np.maximum(self.m, a)
                # la brocha pica cada letra a golpes redondos
                bx, by = x + r.random(26) * an[i], y - r.random(26) * al * K
                d = np.full((H, W), 1e9, F32)
                x_, y_ = slice(max(int(x) - 4, 0), int(x + an[i]) + 4), slice(max(int(y - al * K) - 6, 0), int(y) + 6)
                for j in range(26):
                    e = np.hypot(xx[y_, x_] - bx[j], yy[y_, x_] - by[j]) / (.30 * al * K)
                    d[y_, x_] = np.minimum(d[y_, x_], np.where(e < 1, j / 26 * .13 + .02 * e, .17))
                self.t = np.where(q, h0 + i * .045 + d, self.t)
                x += an[i]
        self.t = cv2.erode(self.t, np.ones((5, 5), np.uint8))
        self.g = np.clip(.93 - .26 * smooth(.5, 1.9, g) - .30 * smooth(1.6, 2.4, g), 0, 1).astype(F32)
        self.eje = eje

    def __call__(self, x, y, t):
        u, v = ((x - self.caja[0]) * self.K).astype(F32), ((self.caja[3] - y) * self.K).astype(F32)
        q = lambda a, f=0: cv2.remap(a, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=f)
        a = q(self.m) * q(self.g)
        if t < 1e8:
            a = a * smooth(0, .05, t - q(self.t, 1e9))
        return a


def estarce(C, A, t, cam, pz, plantilla, ahora=None, color=(238, 231, 212), claro=70.0, medio=2):
    """la plantilla, sobre la lona que ya está pintada en C"""
    import andar as AN
    X, m = A.lugar(t, cam, pz, medio)
    if not m.any():
        return C
    ys, xs = np.nonzero(m)
    k = C.shape[0] // m.shape[0]
    # el sol que da en cada sitio se lee del propio cuadro
    s = slice(max(ys.min() * k - 40, 0), (ys.max() + 1) * k + 40), slice(max(xs.min() * k - 40, 0), (xs.max() + 1) * k + 40)
    l = np.ones(C.shape[:2], F32)
    l[s] = np.clip(blur(cv2.min(lum(C[s]), 110.0), 9) / claro, .42, 1.10)
    g = np.repeat(np.repeat(MO.diente(), 2, 0), 2, 1)

    def letras(x, y):
        return plantilla(x, y, t if ahora is None else ahora)
    y0, x0 = max(ys.min() - 1, 0) * k, max(xs.min() - 1, 0) * k
    y1, x1 = min((ys.max() + 2) * k, C.shape[0]), min((xs.max() + 2) * k, C.shape[1])
    lu = l[y0:y1, x0:x1, None]
    D = C.copy()
    AN.estarce(D, X, m, letras, color, lu)
    a = smooth(-2.3, -1.2, g)[..., None] * .96
    C[y0:y1, x0:x1] += (D[y0:y1, x0:x1] - C[y0:y1, x0:x1]) * a[y0:y1, x0:x1]
    return C
