"""escenas.py — las nueve escenas, sobre un mismo lienzo. Cada una empieza donde acaba la anterior, y de sus trazos nace.

    python3 video.py mira luces 0.5 2 8.2 11      → para verlas
"""
import functools
import os
import sys

import cv2
import numpy as np

from base import F32, blur, lum, mix, ramp, smooth
from guion import T as TIEMPO
from motor import (acerca, FPS, MONT, SS, H, U, W, Acto, Escena, Lamina, Trazo, Viento, Vuelo, a8, acabado_suelo, brisa, c_, centros, curva, elige, frente, haz, iguales, mano, muestra, pix, remuestrea,
                   rng, sale, suelo, tiempos, une, vaiven)
from serie import cubre, pinta_serie

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, 'figura'))
EXR = os.path.join(AQUI, '..', 'cache', 'exr')
esta = lambda *q: not os.environ.get('PRUEBA') or os.path.exists(os.path.join(EXR, *q))          # en las pruebas, con las posturas que haya
sm = lambda a, b, x: float(smooth(a, b, x))
uv = lambda c: (c[:, 0] / W, c[:, 1] / H)


def lienzo_de(k):
    """el lienzo con que acaba una escena, a SS"""
    if os.environ.get('PRUEBA') and not os.path.exists(os.path.join(MONT, k + '_fin.npz')):
        k = 'luces'
    return np.load(os.path.join(MONT, k + '_fin.npz'))['C']


@functools.lru_cache(1)
def _figura(f, e):
    from cuadros import figura
    return figura(f, W, H, e)


# ================================================================== 1 · cinco luces
TINTES = [(8.0, (255, 208, 104), 2), (8.8, (222, 232, 250), 0), (9.6, (92, 214, 198), 3), (10.4, (244, 214, 140), 1), (11.2, (236, 92, 66), 4)]


class Luces(Escena):
    """la noche; cinco toques de oro; y luego, alrededor de ellos, la montaña que los sostiene"""
    entra = 0.0

    def monta(self):
        import montes
        L = Lamina('luces', lambda: montes.luces(W, H))
        _, q, oro = L.mas if len(L.mas) == 3 else (None, *L.mas)
        r = L.r
        c = centros(r)
        es = oro[pix(c)] > .22
        n0 = int(np.argmax(~es))                                                     # los primeros de todos: el oro
        t = np.empty(len(es))
        # cada luz se enciende en su nota
        P = np.array(q) * (W, H)
        cual = np.hypot(c[:n0, None, 0] - P[None, :, 0], c[:n0, None, 1] - P[None, :, 1]).argmin(1)
        for k, s in zip((2, 3, 0, 1, 4), (.02, .20, .38, .57, .79)):
            z = np.flatnonzero(cual == k)
            t[z] = s + .22 * np.linspace(0, 1, len(z)) ** 1.3
        t[n0:] = tiempos(elige(r, np.arange(n0, len(es))), .55, 6.6, {1: .30, 2: .24, 3: .18, 4: .12, 5: .10})
        self.actos = [Acto(r, t)]
        self.acs = [(0.0, L.ac)]
        # los cinco tesoros: cada cima toma el color del suyo, de la punta hacia abajo
        q = np.flatnonzero((oro[pix(c)] > .30) & (r['fase'] >= 2))
        d = elige(r, q)
        cd = centros(d)
        cual = np.hypot(cd[:, None, 0] - P[None, :, 0], (cd[:, None, 1] - P[None, :, 1]) * .6).argmin(1)
        l = np.clip(lum(L.T.astype(F32)[pix(cd)]) / 205, 0, 1.15)[:, None]
        for s, col, k in TINTES:
            z = np.flatnonzero(cual == k)
            e = elige(d, z)
            co = c_(*col) * l[z] ** .85 + c_(255, 250, 240) * .22 * np.clip(l[z] - .75, 0, 1)
            e['c0'] = e['c1'] = np.clip(co, 0, 255).astype(F32)
            e['sem'] = e['sem'] + 17
            y = cd[z, 1] - P[k, 1]
            self.actos.append(Acto(e, s - .03 + .42 * np.clip(y / (90 * U), 0, 1) + .10 * rng(k).random(len(z))))
        # la bruma de los valles respira
        nu = L.pl == 4
        self.actos.append(brisa(L, nu, 6.2, 12.2, (15, 0), 1500, (3, 4), 1.4, 2))
        # y un polvo de luz que cae de cada cima en su nota
        for i, (s, col, k) in enumerate(TINTES):
            x, y = P[k]
            self.pasan.append(Viento(46, lambda g, n, x=x, y=y: np.c_[x + g.normal(0, 26 * U, n), y + g.uniform(0, 30, n) * U], lambda g, n, p: np.c_[g.normal(8, 16, n), g.uniform(10, 70, n)],
                                     (.5, 1.3), 2.6, np.array(col) * .95, s, s + .35, 30 + i, largo=.05, turb=6, g=60))

    def foto(self, t):
        """nacemos cerca de las cinco luces, y nos retiramos despacio hasta que cabe la montaña"""
        q = np.clip(t / 11.3, 0, 1)
        return self.est.foto(self.encima(t), **acerca(1 + .46 * float((1 - q) ** 1.9), .53, .06))


# ================================================================== 2 · hechos de nieve
class Nieve(Escena):
    """dos manos enormes entran por los lados: aquello era un puñado de nieve. Y de él se levanta la primera pareja"""
    entra = 11.6
    T0 = 13.0

    @staticmethod
    def pon(B, k):
        t = 12 + k / 10
        F, a, idx, Z, P = _figura(os.path.join(EXR, 'nieve', f'{k:03d}.exr'), .50 + .16 * sm(13, 18, t))
        F = F * c_(1.02, 1.0, 1.02)
        ma, mo, ce = idx[1], idx[2], np.clip(idx[3] + idx[4] + idx[5], 0, 1)
        color = np.zeros((H, W), F32)
        if t > 19.05:                                                              # el color les sube por la ropa, de los pies a la cabeza
            G, b, idb, _, _ = _figura(os.path.join(EXR, 'danza', f'{k - 80:03d}.exr'), .86)
            y = np.arange(H)[:, None] / H + .05 * (_ruido()[..., 0] - .5)
            f = .84 - .62 * ((t - 19.05) / .85)
            color = smooth(f - .02, f + .02, y) * b
            F, a = mix(F, G, color[..., None]), np.maximum(a * (1 - ce * smooth(f - .02, f + .02, y) * (b < .5) * .0), color)
        F = np.where((mo > .5)[..., None], np.clip(F * c_(1.03, 1.06, 1.16) * 1.05, 0, 255), F)      # la nieve, en la sombra, es azul
        borde = smooth(.0, .5, a)
        T = mix(B, F, (borde * a)[..., None])
        reg = np.where(ma > .5, 5, np.where(a > .5, 3, 2)).astype(np.uint8)
        ru = np.where(mo > .5, .15 * np.sin(np.arange(W) / W * 7)[None], np.nan).astype(F32)
        foco = np.maximum(blur(ce, 2) > .3, color > .5).astype(F32)
        return T, reg, ru, foco, a > .02

    def monta(self):
        C0 = lienzo_de('luces')

        mano_ = _figura(os.path.join(EXR, 'nieve', '010.exr'), .5)[2][1] > .4

        def tau(c, f):
            """las manos entran por los lados, de la muñeca a la punta de los dedos; y la nieve sube entre ellas, del borde a la cima"""
            u, v = uv(c)
            q = np.minimum(u, 1 - u) * 2
            z = ~mano_[pix(c)]
            n = _ruido()[pix(c)][:, 0] - .5
            return 11.62 + np.where(z, .50 + 1.15 * (1 - v) + .22 * np.abs(u - .5) + .5 * n, .42 * q + .55 * (1 - v) + .25 * n) + .08 * f + .06 * rng(1).random(len(u))

        def cuadros():
            yield dict(t=self.T0, pon=lambda B: self.pon(B, 10), tau=tau, op=dict(pasadas=[(30, 70, 14), (15, 60, 14), (8.5, 52, 13), (4.6, 46, 12), (3.0, 40, 12)]))
            for k in range(11, 80):
                if not hay(k):
                    return
                yield dict(t=12 + k / 10, pon=lambda B, k=k: self.pon(B, k))
        hay = lambda k: os.path.exists(os.path.join(EXR, 'nieve', f'{k:03d}.exr'))
        todo = hay(79)
        self.actos = [pinta_serie('nieve' if todo else 'nieve_p', C0, acabado_suelo().diente, cuadros(), rehaz=not todo)]
        # nieve suelta que se desprende de ellos al levantarse, y la que el aire se lleva
        self.pasan = [Viento(150, lambda g, n: np.c_[W * g.choice([.41, .59], n) + g.normal(0, 60 * U, n), H * g.uniform(.45, .75, n)], lambda g, n, p: np.c_[g.normal(10, 26, n), g.uniform(20, 90, n)], (.5, 1.1), 3.0,
                             ((236, 226, 220), (170, 180, 220)), 14.6, 17.0, 3, largo=.04, turb=8, g=160)]


@functools.lru_cache(1)
def _ruido():
    from base import Ctx
    g = Ctx(W, H, 63)
    return np.stack([g.fbm(6, 4), g.fbm(14, 3), g.fbm(3, 4)], -1)


# ================================================================== 3 · el testigo
def onda(u, v):
    """cuándo llega a cada punto la danza: nace entre los dos y se abre en corro"""
    n = _ruido()
    i = np.clip((np.asarray(v) * H).astype(int), 0, H - 1), np.clip((np.asarray(u) * W).astype(int), 0, W - 1)
    return 20.0 + 1.75 * (np.hypot((u - .5) * 1.25, (v - .64) * .95) / .8) ** .85 + .55 * (n[i][..., 0] - .5) + .20 * (n[i][..., 1] - .5)


class Danza(Escena):
    """la nieve se ha vuelto color; el color, corro; y el corro pinta alrededor el patio, los valles y la montaña que mira"""
    entra = 20.0
    TRAMO = (0, 120)

    def monta(self):
        import danza_fondo as D
        C0 = lienzo_de('nieve')
        L = Lamina('danza', lambda: D.sikkim(W, H))
        piso = L.mas['piso']
        f = cubre('danza_f', L, C0, frente(L.r, onda, off=np.array([0, 0, .10, .20, .32, .45, .55, .65, .7]), cola=.25, ruido=.04, fondo=.05))
        br = brisa(L, (L.pl == 0) | ((L.pl == 1) & (np.arange(H)[:, None] / H > .30)), 23.2, 31.6, (9, 0), 520, (3, 4), 1.2, 3)      # el cielo y la bruma de los valles
        f = Acto(une(f.r, br.r), np.concatenate([f.t, br.t]))
        u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
        cu = onda(u, v)

        # el paisaje de nieve sin la pareja, para que lo que ella destape sea de verdad lo de detrás
        a = _figura(os.path.join(EXR, 'danza', '-01.exr'), .86)[1]
        m = cv2.dilate((a > .02).astype(np.uint8), np.ones((19, 19), np.uint8))
        nv = _figura(os.path.join(EXR, 'nieve', '079.exr'), .5)[2][2] > .5
        x = np.arange(W)
        q = nv.any(0) & ~(m.any(0))
        alto = np.interp(x, x[q], np.argmax(nv, 0)[q])                                # por dónde va la nieve detrás de ellos
        m2 = np.repeat(np.repeat(m, SS, 0), SS, 1)
        en = np.repeat(np.repeat((np.arange(H)[:, None] > alto[None]) & (m > 0), SS, 0), SS, 1)
        luces = lienzo_de('luces')
        limpio = np.where((m2 > 0)[..., None], luces, C0)
        chico = cv2.resize(limpio, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        tapa = cv2.inpaint(np.where(cv2.resize(m, (W // 2, H // 2))[..., None] > 0, 0, chico).astype(np.uint8), cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA)
        limpio = np.where(en[..., None], cv2.resize(tapa, (W * SS, H * SS), interpolation=cv2.INTER_CUBIC), limpio).astype(np.uint8)

        def pon(B, k):
            t = 20 + k / 10
            F, a, idx, Z, P = _figura(os.path.join(EXR, 'danza', f'{k:03d}.exr'), .95)
            F = np.clip(lum(F)[..., None] + (F - lum(F)[..., None]) * 1.10, 0, 255)
            s = D.sombras(Z, a, W, H) * piso
            vis = smooth(0, .22, t - cu)
            s = s * vis
            if t < 21.6:
                vis = np.maximum(vis, blur(cv2.dilate(cv2.morphologyEx((Z < 6.5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), np.ones((5, 5), np.uint8)).astype(F32), 1.0))              # los dos de delante ya estaban
            a = a * vis
            T = B * (1 - .62 * s)[..., None]
            T = mix(T, F, smooth(.0, .5, a)[..., None])
            reg = np.where(a > .5, 3, np.where(s > .1, 5, L.reg)).astype(np.uint8)
            ru = np.where(a > .5, np.nan, L.ru.astype(F32))
            foco = np.maximum(.6 * (a > .3), blur(idx[1] + idx[4] + idx[5] + idx[2], 1.5) > .25).astype(F32)      # la punta fina, en las máscaras y las manos; la ropa, con la siguiente; las sombras, a brocha
            return T, reg, ru, foco, (a > .02) | (s > .05)
        op = dict(pasadas=[(15, 60, 17), (8.5, 52, 13), (4.6, 46, 12)], punta=[(3.0, 40, 12, .5), (2.0, 34, 8.5, .9)])
        self.actos = [pinta_serie('danza_s', C0, L.ac.diente, (dict(t=20 + k / 10, pon=lambda B, k=k: pon(B, k), op=op) for k in range(*self.TRAMO) if esta('danza', f'{k:03d}.exr')), fondo=f, limpio=limpio, antes=m > 0)]
        self.acs = [(20.0, L.ac)]


# ================================================================== 4 · la tienda
def _hombre(T, x, y, h, paso):
    """una marca oscura que anda: cabeza, cuerpo, una pierna delante de la otra"""
    X, Y = x * W, y * H
    q = lambda *p: tuple((np.array(p) * 8).round().astype(int).tolist())
    k = dict(lineType=cv2.LINE_AA, shift=3)
    c = (17, 16, 30)
    s = .12 * h * np.sin(paso)
    cv2.line(T, q(X, Y - .42 * h), q(X - s, Y), c, max(1, round(.15 * h)), **k)
    cv2.line(T, q(X, Y - .42 * h), q(X + s, Y), c, max(1, round(.15 * h)), **k)
    cv2.line(T, q(X - .04 * h, Y - .70 * h), q(X, Y - .42 * h), c, max(2, round(.30 * h)), **k)
    cv2.circle(T, q(X - .10 * h, Y - .93 * h), int(.115 * h * 8), c, -1, **k)
    cv2.line(T, q(X - .26 * h, Y - .62 * h), q(X - .34 * h, Y + .02 * h), c, 1, **k)


class Tienda(Escena):
    """cae la noche de fuera adentro; lo último que queda encendido es la tienda. Dentro, un hombre no se mueve"""
    entra = 32.0

    def monta(self):
        import tienda_cuadro as Q
        C0 = lienzo_de('danza')
        e = Q.escena(W, H)
        reg, ru, pl, tie = Q.regiones(e)

        def hace():
            T = Q.cuadro(e)
            return e['ctx'], T, reg, ru, pl, {0: Q.camino([(.5, .5), (.3, .2), (.7, .1)], .1)}, dict(tiza=c_(150, 152, 200), k_tiza=.35, k_hueco=.35, protege=tie.astype(F32))
        L = Lamina('tienda', hace)

        def tau(u, v):
            n = _ruido()[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)]
            d = np.clip(np.hypot((u - .5) * 1.1, (v - .66) * .95) / .72, 0, 1)
            t = 32.0 + .85 * (1 - d) ** 1.2 + .35 * (n[:, 0] - .5)
            den = tie[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)]
            return np.where(den, 32.62 + .55 * np.clip((v - .42) / .48, 0, 1) + .12 * (n[:, 1] - .5), t)
        f = cubre('tienda_f', L, C0, frente(L.r, tau, off=np.array([0, 0, .06, .13, .21, .30, .36, .42, .45]), cola=.18, ruido=.03, fondo=.04), cola=.2)
        self.actos = [f]
        self.acs = [(32.0, L.ac)]
        al = Q.alud_en(W, H)
        g = rng(1905)
        dire = np.array(Q.BAJADA[3]) - np.array(Q.BAJADA[1])
        dire = dire / np.hypot(*dire)

        def pon(B, t):
            nu = None
            if t > 33.3:
                nu = [cv2.resize(q, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1) for q in al.en(t)]
            luz = 1.0 + .07 * np.sin(np.floor(t * 3.3) * 2.399) * (t > 33.8)
            luz *= 1 - sm(39.55, 39.98, t)
            T = Q.cuadro(e, luz, 1.0, nu)
            zo = tie | (e['costura'] > .02)
            if luz < .9:
                zo = zo | e['su']
            if nu is not None:
                zo = zo | ((nu[1] > .01) | (blur(nu[1], .030 * W) > .02)) & (e['a'] < .99) | (e['idx'] == 6) & (nu[1] > .01)
            T = np.ascontiguousarray(T.astype(F32))
            for i, ((x, y), s) in enumerate(zip(Q.CUATRO, Q.GOLPES)):
                if t < s + .04:
                    x, y = np.array((x, y)) + dire * (t - s) * .0085
                    _hombre(T, x, y, (23 - 2 * abs(i - 1)), 7 * t + 2 * i)
                    a, b = int(x * W), int(y * H)
                    zo[b - 34:b + 8, a - 18:a + 18] = True
            r = np.where(nu[1] > .3, 4, reg).astype(np.uint8) if nu is not None else reg
            ro = np.where(nu[1] > .3, np.nan, ru) if nu is not None else ru
            foco = (tie | (blur(zo.astype(F32), 1) > .5) & (e['v'] < .5) & (nu[1] < .1 if nu is not None else True)).astype(F32)
            return T, r, ro, foco, zo
        T_ = [round(33.3 + .1 * k, 1) for k in range(67)] + [39.98]
        self.actos.append(pinta_serie('tienda_s', self._con(C0, f), L.ac.diente, (dict(t=t, pon=lambda B, t=t: pon(B, t), quieto=True) for t in T_)))

    @staticmethod
    def _con(C0, a):
        from pintor import dibuja
        C = C0.astype(F32).copy()
        dibuja(C, a.r, 0, len(a.t), acabado_suelo().diente, SS, U)
        return C


def _color(L, c):
    return L.T.astype(F32)[pix(c)]


def _con(C0, a, diente):
    """el lienzo C0 (uint8, a SS) con un acto encima"""
    from pintor import dibuja
    C = C0.astype(F32).copy()
    dibuja(C, a.r, 0, len(a.t), diente, SS, U)
    return a8(C)


# ================================================================== 5 · ella quiso seguir
class Ellas(Escena):
    """la lámpara se apaga, y la única luz que quedaba, la costura de la puerta, sale volando y es el filo de una arista a 8300 metros"""
    entra = 40.0

    def monta(self):
        import arista as A
        import tienda_cuadro as Q
        ac0 = acabado_suelo()
        C0 = lienzo_de('tienda')
        N, M = Lamina('arista_noche', lambda: A.arista(W, H, 'noche')), Lamina('arista_alba', lambda: A.arista(W, H, 'alba'))
        B = Lamina('nube', lambda: A.nube(W, H))
        rn = _ruido()
        en = lambda F, u, v: F[np.clip((v * H).astype(int), 0, H - 1), np.clip((u * W).astype(int), 0, W - 1)]
        # ---- el filo: dónde empieza la nieve en cada columna
        nieve = N.pl == 3
        xs = np.arange(W)[nieve.any(0)]
        filo = cv2.GaussianBlur(np.argmax(nieve, 0).astype(F32)[xs][None], (0, 0), 3)[0]
        filo = iguales(np.c_[xs, filo], 150 * 5).reshape(150, 5, 2)
        co = Q.escena(W, H)['costura'] > .35
        y, x = np.nonzero(co)
        g = rng(5)
        k = np.sort(g.choice(len(y), 150))
        P = np.c_[x[k], y[k]].astype(F32)[:, None] + np.linspace(-1, 1, 5)[None, :, None] * np.c_[np.full(150, 1.0), g.uniform(5, 9, 150)][:, None] * U
        lu = np.clip(suelo_color(C0)[y[k], x[k]] * 1.05 + 14, 0, 255)
        o = np.argsort(filo[:, 2, 0])[np.argsort(np.argsort(-P[:, 2, 1]))]                                    # lo más bajo de la costura, a la izquierda de la arista
        F = filo[o]
        fin = 40.42 + .42 * (F[:, 2, 0] - F[:, 2, 0].min()) / np.ptp(F[:, 2, 0]) + g.uniform(0, .08, 150)
        self.vuela = Vuelo((P, np.full(150, 3.4 * U), lu), (F, g.uniform(4.0, 7.0, 150) * U, np.clip(c_(222, 226, 240) + g.normal(0, 8, (150, 1)), 0, 255)), fin, g.uniform(.30, .40, 150), estela=1.3, color=(.2, .8),
                           ruta=lambda k, e, a, b: a + (b - a) * e[:, None] + np.c_[0 * e, -np.sin(np.pi * e) * (60 + 90 * (k % 7) / 7) * U])
        self.pasan = [self.vuela]
        # la costura se apaga según se van
        q = np.c_[P[:, 2]] + g.normal(0, 1.2, (150, 2))
        apaga = haz(q[:, None] + np.linspace(-1, 1, 5)[None, :, None] * np.c_[np.full(150, .5), np.full(150, 13.0)][:, None] * U, 9 * U, c_(13, 14, 26) + g.normal(0, 2, (150, 1)), masc=1)
        self.actos = [Acto(apaga, self.vuela.t0 + .02), self.vuela.llegan()]
        # ---- del filo hacia arriba, la noche; del filo hacia abajo, la nieve
        nx = np.interp(np.arange(W), xs, np.argmax(nieve, 0)[xs], left=H * 1.05)
        di = cv2.distanceTransform((np.abs(np.arange(H)[:, None] - nx[None]) > 2).astype(np.uint8), cv2.DIST_L2, 5) / H
        noche = cubre('ellas_n', N, C0, frente(N.r, lambda u, v: 40.62 + .95 * np.clip(en(di, u, v) / .9, 0, 1) ** .8 + .26 * (en(rn, u, v)[:, 1] - .5), off=np.array([0, 0, .07, .15, .24, .33, .42, .5, .55]), cola=.2, ruido=.03, fondo=.05))
        C1 = _con(C0, noche, ac0.diente)
        # ---- la nube sube de abajo y se la lleva
        U_, V_ = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
        cn = 44.55 + 1.65 * np.clip((U_ * .80 + (1 - V_) * .42) / 1.22, 0, 1) + .55 * (rn[..., 0] - .5) + .16 * (rn[..., 1] - .5)
        nube = cubre('ellas_b', B, C1, frente(B.r, lambda u, v: en(cn, u, v), off=np.array([0, 0, .06, .14, .24, .34, .44, .5, .55]), cola=.2, ruido=.03, fondo=.05))
        C2 = _con(C1, nube, ac0.diente)
        lento = brisa(B, np.ones((H, W), bool), 46.4, 48.9, (46, -14), 1500, (3, 4), 2.0, 9)
        # ---- y por el mismo sitio, seis años después, se abre la mañana: de la derecha, que es de donde viene el sol
        ca = 48.30 + 1.25 * np.clip(((1 - U_) * .95 + np.abs(V_ - .55) * .30) / 1.05, 0, 1) + .50 * (rn[..., 2] - .5) + .14 * (rn[..., 1] - .5)
        alba = cubre('ellas_a', M, C2, frente(M.r, lambda u, v: en(ca, u, v), off=np.array([0, 0, .07, .15, .25, .35, .45, .5, .55]), cola=.2, ruido=.03, fondo=.05))
        mar_ = brisa(M, M.pl == 2, 50.3, 52.0, (7, 0), 420, (3, 4), 1.2, 4)
        fondo = Acto(une(noche.r, nube.r, lento.r, alba.r, mar_.r), np.concatenate([noche.t, nube.t, lento.t, alba.t, mar_.t]))
        # ---- ellas
        base = {h: A.luz(os.path.join(EXR, 'ellas', h + '.exr'), W, H, h)[:2] for h in ('noche', 'alba')}

        def pon(B_, k):
            t, h, L = k / 10, 'noche' if k < 470 else 'alba', N if k < 470 else M
            F, a, idx, Z, P = A.luz(os.path.join(EXR, 'ellas', f'{k:03d}.exr'), W, H, h)
            F0, a0 = base[h]
            fig = idx[1] + idx[3] + idx[4] + idx[5]
            dif = np.maximum(blur(np.abs(F * a[..., None] - F0 * a0[..., None]).max(-1), 4), 60 * blur(fig, 1.5))
            z = smooth(7, 13, dif)
            z = z * (smooth(.02, .22, cn - t) if h == 'noche' else smooth(.0, .22, t - ca))
            T = mix(B_, mix(B_, F, a[..., None]), z[..., None])
            reg = np.where(fig > .5, 5, L.reg).astype(np.uint8)
            ru = np.where(fig > .3, np.nan, L.ru.astype(F32))
            return T, reg, ru, (blur(idx[1] + idx[4] + idx[5], 1.5) > .2).astype(F32), z > .02
        _, _, i0, _, _ = A.luz(os.path.join(EXR, 'ellas', '410.exr'), W, H, 'noche')
        cu = (i0[1] + i0[3] + i0[4] + i0[5]) > .4
        yy = np.flatnonzero(cu.any(1))

        def tau(c, f):
            """a ella, de las botas a la cabeza; y al final, la luz de la frontal"""
            v = np.clip((c[:, 1] - yy[0]) / (yy[-1] - yy[0]), 0, 1)
            return 41.30 + np.where(cu[pix(c)], .40 * (1 - v), .44) + .05 * np.maximum(f.astype(float) - 2, 0) + .03 * rng(2).random(len(f))
        cuadros = [dict(t=41.28, pon=lambda B_: pon(B_, 410), tau=tau)] + [dict(t=k / 10, pon=lambda B_, k=k: pon(B_, k)) for k in [*range(419, 463), *range(489, 520)] if esta('ellas', f'{k:03d}.exr')]
        self.actos.append(pinta_serie('ellas_s', _con(C0, self.actos[0], ac0.diente), ac0.diente, cuadros, fondo=fondo))
        self.acs = [(40.6, N.ac), (44.5, B.ac), (48.25, M.ac)]


def suelo_color(C):
    """el lienzo, a tamaño de pantalla"""
    from pintor import reduce_caja
    return reduce_caja(C.astype(F32), SS)


# ================================================================== 6 · la palabra
class Palabra(Escena):
    """el mar de nubes baja, se ordena en renglones, y lo que era nube ahora es letra: un libro de hojas sueltas, una lámpara, y tres manos"""
    entra = 52.0

    def monta(self):
        import dentro as D
        ac0 = acabado_suelo()
        C0 = lienzo_de('ellas')
        L, M = Lamina('palabra', lambda: D.palabra(W, H)), Lamina('arista_alba')
        m, P = L.mas, L.mas['P']
        n = _ruido()
        U_, V_ = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
        x0, x1 = P['e0'][0], P['e1'][0]
        x0, x1 = min(x0, x1), max(x0, x1)
        cy = np.mean([P[f'e{i}'][1] for i in range(4)])
        R = .5 * (n[..., 0] - .5) + .2 * (n[..., 1] - .5)
        ct = 52.95 + .95 * np.clip(np.hypot((U_ - .5) * .8, V_ - cy) / .75, 0, 1) + .8 * R                       # la mesa y la penumbra
        ct = np.where(m['ropa'], 52.55 + .55 * np.abs(U_ - .5) * 2 + .35 * np.abs(V_ - cy) / .4 + .5 * R, ct)
        ct = np.where(m['hoja'], 52.08 + .42 * np.clip((U_ - x0) / (x1 - x0), 0, 1) + .3 * R, ct)
        ct = np.where(m['lampara'], 53.75 + .25 * (1 - V_), ct)
        ct = np.where(m['mano'], 53.55 + .55 * np.clip(V_ / .40, 0, 1) + .2 * R, ct)                            # las manos, de la muñeca a los dedos
        i = pix(centros(L.r))
        off = np.array([0, 0, .06, .12, .20, .28, .36, .44, .5])
        ta = frente(L.r, lambda u, v: ct[i], off=off, cola=.12, ruido=.025, fondo=.04)
        # ---- los renglones: la tinta de la hoja
        T = lum(L.T.astype(F32))
        c = centros(L.r)
        lc = lum(L.r['c0'][None])[0]
        tinta = m['hoja'][i] & (L.r['fase'] >= 4) & (lc < blur(T, 9)[i] - 16) & (V_[i] < max(P['e2'][1], P['e3'][1]) + .01)
        fila = np.floor((V_[i] - P['e0'][1]) / .021)
        ta[tinta] = 52.95 + .10 * np.clip(fila[tinta], 0, 9) + .80 * np.clip((U_[i][tinta] - x0) / (x1 - x0), 0, 1) + rng(4).uniform(0, .10, int(tinta.sum()))
        k = np.flatnonzero(tinta)
        k = k[np.argsort(-L.r['w0'][k] * L.r['cnt'][k])][:1100]
        d = elige(L.r, k)
        g = rng(52)
        (Pa, wa, ca), _ = muestra(M.r, 1100, (M.pl == 2).astype(F32), (3, 4), seed=6)
        o = np.argsort(Pa[:, 2, 0])
        Pb = remuestrea(d, 0, len(k), 5)
        z = np.argsort(np.argsort(Pb[:, 2, 0]))[:len(Pb)]
        q = o[np.linspace(0, len(o) - 1, len(k)).astype(int)][z]
        self.vuela = Vuelo((Pa[q], wa[q], ca[q]), (Pb, d['w0'], d['c0']), ta[k], np.minimum(ta[k] - 52.0, g.uniform(.65, 1.0, len(k))), estela=.9, color=(.45, .98), sem=d['sem'], seco=d['seco'],
                           ruta=lambda k, e, a, b: np.c_[a[:, 0] + (b[:, 0] - a[:, 0]) * sale(e, 1.5), a[:, 1] + (b[:, 1] - a[:, 1]) * e])
        self.pasan = [self.vuela]
        f = cubre('palabra_f', L, C0, ta, cola=.10, hasta=8)
        # ---- Evans pone la mano
        C1 = _con(C0, f, ac0.diente)
        F0 = D.libro(W, H)[0]

        def pon(B, k):
            G, idx, Z, P_, _ = D.libro(W, H, os.path.join(EXR, 'palabra', f'{k:03d}.exr'))
            dif = blur(np.abs(G - F0).max(-1), 3)
            a = smooth(9, 17, dif)
            reg = np.where(idx[2] > .5, 5, L.reg).astype(np.uint8)
            ru = np.where((idx[2] > .3) | ((idx[5] > .5) & (a > .5)), np.nan, L.ru.astype(F32))
            return mix(B, G, a[..., None]), reg, ru, (blur(idx[2], 2) > .2).astype(F32), a > .02
        cu = [dict(t=k / 10, pon=lambda B, k=k: pon(B, k)) for k in range(566, 588) if esta('palabra', f'{k:03d}.exr')]
        # la llama no se está quieta
        x, y = P['llama']
        ll = np.hypot((U_ - x) * W / H, V_ - y) < .11
        br = brisa(L, ll, 54.4, 60.0, (0, 0), 150, (4, 5), 1.0, 8, mece=1.4)
        self.actos = [f, pinta_serie('palabra_s', C1, ac0.diente, cu), br]
        self.acs = [(52.05, L.ac)]


# ================================================================== 7 · la fisura
class Fisura(Escena):
    """entre dos hojas del libro hay una rendija. Nos metemos en ella, el mundo se pone de pie, y la rendija es de roca"""
    entra = 60.0
    CAE = 60.80
    X = 13.0                                                                      # cuánto se acerca

    def _mira(self, t):
        """del lienzo a la pantalla: se acerca a la rendija y gira un cuarto de vuelta"""
        q = np.clip((t - 60.0) / (self.CAE - 60.0), 0, 1)
        e = float(vaiven(q, 2.3))
        s, a = self.X ** e, np.pi / 2 * float(vaiven(np.clip(q * 1.06 - .03, 0, 1), 2.6))
        p = self.r
        k = 1 - (1 - e) ** 1.6
        c = p + (np.array((W, H)) / 2 - p) * k
        A = s * np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        return np.c_[A, c - A @ p]

    def monta(self):
        import dentro as D
        ac0 = acabado_suelo()
        self.r = np.array(np.load(os.path.join(EXR, 'palabra', '520.npz'))['r3']) * (W, H)
        self.r[1] = H - self.r[1]
        cla = suelo_color(lienzo_de('palabra'))
        y, x = self.r.astype(int)[::-1]                                            # el punto más oscuro de la rendija, ahí mismo
        z = blur(lum(cla[y - 16:y + 17, x - 40:x + 41]), 1.5).mean(1)
        self.r[1] = y - 16 + int(z.argmin())
        A = self._mira(self.CAE)
        A[:, 2] *= SS
        self.C0 = cv2.warpAffine(lienzo_de('palabra'), A, (W * SS, H * SS), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        L = Lamina('fisura', lambda: D.fisura(W, H))
        n = _ruido()
        U_, V_ = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
        ct = 60.72 + .80 * np.clip(np.abs(U_ - .48) / .55, 0, 1) ** .85 + .40 * (n[..., 0] - .5) + .12 * (n[..., 1] - .5)
        i = pix(centros(L.r))
        f = cubre('fisura_f', L, self.C0, np.maximum(frente(L.r, lambda u, v: ct[i], off=np.array([0, 0, .07, .15, .24, .33, .42, .5, .55]), cola=.2, ruido=.03, fondo=.05), self.CAE + .001))
        F0, a0 = D.fisura(W, H)[1], None

        def pon(B, k):
            G, a, idx, Z, P = D.roca(W, H, os.path.join(EXR, 'fisura', f'{k:03d}.exr'))
            G = np.clip(G + c_(7, 8, 15), 0, 255)
            fig = idx[1] + idx[3] + idx[4] + idx[5]
            dif = np.maximum(blur(np.abs(G - F0).max(-1) * (a > .5), 5), 60 * blur(fig, 1.5))
            z = smooth(12, 20, dif)
            reg = np.where(fig > .5, 5, L.reg).astype(np.uint8)
            ru = np.where(fig > .3, np.nan, L.ru.astype(F32))
            return mix(B, G, z[..., None]), reg, ru, (blur(idx[1] + idx[4] + idx[5], 1.5) > .2).astype(F32), z > .02
        idx = D.roca(W, H, os.path.join(EXR, 'fisura', '012.exr'))[2]
        cu = (idx[1] + idx[3] + idx[4] + idx[5]) > .4
        yy = np.flatnonzero(cu.any(1))

        def tau(c, f):
            v = np.clip((c[:, 1] - yy[0]) / (yy[-1] - yy[0]), 0, 1)
            return 61.22 + .32 * (1 - v) + .045 * np.maximum(f.astype(float) - 2, 0) + .03 * rng(2).random(len(f))
        cuadros = [dict(t=61.2, pon=lambda B: pon(B, 12), tau=tau)] + [dict(t=60 + k / 10, pon=lambda B, k=k: pon(B, k)) for k in range(18, 65) if esta('fisura', f'{k:03d}.exr')]
        self.actos = [pinta_serie('fisura_s', self.C0, ac0.diente, cuadros, fondo=f)]
        self.acs = [(60.85, L.ac)]
        self.hecho = False

    def paso(self, t0, t1):
        if t1 >= self.CAE and not self.hecho:                                      # hemos llegado: lo que se ve es ya el lienzo
            self.est.C = self.C0.astype(F32)
            a = acabado_suelo()
            self.est.a, self.est.b, self.est.M[:] = self.est._campos(a), None, 0
            self.hecho = True
        super().paso(t0, t1)

    def foto(self, t):
        if t >= self.CAE:
            return super().foto(t)
        A, e = self._mira(t), float(vaiven((t - 60.0) / (self.CAE - 60.0), 2.3))
        lim = self.est._campos(acabado_suelo())

        def mapas(m):
            k = {}
            for z, v in m.items():
                w = v if v.shape[-1] != 1 else v[..., 0]
                w = cv2.warpAffine(np.asarray(w, F32), A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                k[z] = w * (1 - e) + lim[z] * e
            return k
        return self.est.foto(self.encima(t), mira=A, mapas=mapas)


# ================================================================== 8 · la parada
class Parada(Escena):
    """los dos muros eran dos hojas: se abren, y detrás hay lino limpio. En él, dos hombres se paran"""
    entra = 66.4
    ABRE = 1.35

    def monta(self):
        import cuadros as Q
        self.hoja = a8(self.est.C)
        self.grano = self.est._mezcla()
        L = Lamina('parada', lambda: Q.parada(W, H), base='lino')
        m = Lamina('fisura').mas['izq']
        x = np.array([np.flatnonzero(f)[-1] + 1 if f.any() else np.nan for f in m], float)      # por dónde se parten: por la fisura
        x = np.interp(np.arange(H), np.flatnonzero(~np.isnan(x)), x[~np.isnan(x)])
        x = np.where((x > .3 * W) & (x < .7 * W), x, np.median(x))
        self.raja = cv2.GaussianBlur(x[None].astype(F32), (0, 0), 5)[0]
        self.actos = [Acto(L.r, tiempos(L.r, 66.75, 71.75, {1: .20, 2: .20, 3: .19, 4: .15, 5: .11, 6: .08, 7: .05, 8: .05}))]
        self.acs = []
        self.est.nuevo('lino')
        self.est.acabado(L.ac)
        P = {k: (float(v[0]), 1 - float(v[1])) for k, v in np.load(Q.PARADA.replace('.exr', '.npz')).items() if v.shape == (2,)}
        P = {k: (1 - x, y) for k, (x, y) in P.items()}
        # un aliento, solo uno, en mitad del silencio
        bx, by = P['brown_boca']
        s = 1 if P['brown_boca'][0] > P['brown_cara'][0] else -1
        self.pasan = [Viento(30, lambda g, n: np.c_[bx * W + s * (92 + 20 * g.random(n)) * U, by * H + g.normal(-4, 7, n) * U], lambda g, n, p: np.c_[s * g.uniform(26, 92, n), g.uniform(-30, -6, n)], (.8, 1.7), 2.6,
                             ((92, 96, 130), (120, 122, 152), (74, 80, 118)), 73.35, 73.8, 6, largo=.16, turb=9, seco=.96, crece=1.6)]
        self.actos.append(brisa(L, L.pl == 2, 75.4, 78.4, (6, 0), 420, (3, 4), 1.2, 5))

    @staticmethod
    def camara(t):
        """nos acercamos a ellos, y en el segundo 72, cuando calla la música, la cámara también se para"""
        q = np.clip((t - 67.8) / 4.2, 0, 1)
        return acerca(1 + .075 * float(q * q * (3 - 2 * q)), .37, .40)

    def _puerta(self, t):
        """→ las dos matrices de 3×3 (lienzo → pantalla) y cuánta luz les queda"""
        q = np.clip((t - 66.4) / self.ABRE, 0, 1)
        a = np.radians(112) * float(np.where(q < 1, .35 * q + .65 * q ** 2.2, 1))
        d, w = 1.7 * W, W / 2.0
        out = []
        for lado in (-1, 1):
            f = []
            for x, y in ((0, 0), (w, 0), (w, H), (0, H)):                             # x: desde el lomo (el borde de fuera) hacia la fisura
                X, z = x * np.cos(a), x * np.sin(a)
                k = d / max(d - z, 1)
                X = lado * (w - X) * k
                f.append((W / 2 + X, H / 2 + (y - H / 2) * k))
            o = [(W / 2 + lado * (w - x), y) for x, y in ((0, 0), (w, 0), (w, H), (0, H))]
            out.append(cv2.getPerspectiveTransform(np.array(o, F32), np.array(f, F32)))
        return out, a

    def foto(self, t):
        if t >= 66.4 + self.ABRE:
            return self.est.foto(self.encima(t), **self.camara(t))
        Ms, a = self._puerta(t)
        E = np.diag([SS, SS, 1.0])
        pasa = {}
        sombra = .55 * (1 - sm(.15, 1.3, a))

        def hojas(C, H_, f, k):
            """pone las dos hojas sobre C. f: la imagen de la hoja; k: píxeles por píxel de pantalla"""
            h, w = C.shape[:2]
            x = np.arange(w)[None] / k
            r = np.repeat(self.raja, int(k))[:, None] if k > 1 else self.raja[:, None]
            C = C * (1 - sombra) if H_ is None else C
            for lado, M in zip((-1, 1), Ms):
                G = np.diag([k, k, 1.0]) @ M @ np.diag([1 / k, 1 / k, 1.0])
                mk = (np.clip((r - x) * k + .5, 0, 1) if lado < 0 else np.clip((x - r) * k + .5, 0, 1)).astype(F32)
                mk = cv2.warpPerspective(mk, G, (w, h), flags=cv2.INTER_LINEAR)
                im = cv2.warpPerspective(f, G, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(F32)
                if H_ is None:
                    im = im * (1 - .62 * np.sin(min(a, np.pi / 2)) ** 1.3) if lado > 0 else im * (1 - .40 * np.sin(min(a, np.pi / 2)))
                C = (C + (im - C) * (mk[..., None] if C.ndim == 3 else mk)).astype(F32)
            return C
        return self.est.foto(self.encima(t), sobre=lambda C: hojas(C, None, self.hoja, SS), mapas=lambda m: {z: hojas(np.asarray(v * np.ones((1, 1, 3), F32) if v.ndim == 3 and v.shape[-1] == 1 else v, F32), 1, np.asarray(self.grano[z] * np.ones((1, 1, 3), F32) if self.grano[z].ndim == 3 and self.grano[z].shape[-1] == 1 else self.grano[z], F32), 1) for z, v in m.items()})


# ================================================================== 9 · donde ya no sigue
class Cierre(Escena):
    """el lienzo sube: debajo de sus botas el lino sigue, sin pintar. Alrededor de ese hueco aparece la montaña, y de todas partes llegan huellas que se paran en él"""
    entra = 78.4
    SUBE = 1.9

    def monta(self):
        import dentro as D
        cam = Parada.camara(self.entra)                                                # tal como se quedó mirando la cámara
        A = cam['mira'].copy()
        A[:, 2] *= SS
        self.arriba, self.grano = a8(cv2.warpAffine(self.est.C, A, (W * SS, H * SS), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)), cam['mapas'](self.est._mezcla())
        L = Lamina('cumbre', lambda: D.cumbre(W, H), base='lino')
        m, P = L.mas, L.mas['P']
        self.est.nuevo('lino')
        self.est.acabado(L.ac)
        ta = np.empty(len(L.r['cnt']))
        c = centros(L.r)
        mo = m['a'][pix(c)]
        ta[~mo] = tiempos(elige(L.r, ~mo), 78.9, 81.9)
        # la montaña, de abajo arriba, y se queda donde se queda
        d = np.clip(m['d'].astype(F32)[pix(c)] / (.75 * H), 0, 1)
        z = np.flatnonzero(mo)
        f = L.r['fase'][z]
        ta[z] = 79.7 + 2.0 * (1 - d[z]) ** 1.2 + np.array([0, 0, .12, .26, .42, .58, .72, .8, .9])[np.minimum(f, 8)] + rng(3).uniform(0, .28, len(z))
        self.actos = [Acto(L.r, ta)]
        # ---- las huellas, cordada a cordada, año tras año
        G, a, idx, _, Q = D.cima(W, H, 'huellas')
        F0 = D.cima(W, H, 'lisa')[0]
        dentro = m['sin'] | (a < .5)
        rutas = {}
        for k, v in Q.items():
            if k[0] == 'h':
                i, j = map(int, k[1:].split('_'))
                rutas.setdefault(i, {})[j] = v
        dif = blur(np.abs(G - F0).max(-1), 2)

        def pon(B, zona):
            a = smooth(5, 11, dif) * zona
            return mix(B, G, a[..., None]), L.reg, L.ru.astype(F32), np.zeros((H, W), F32), a > .02
        ya = np.zeros((H, W), F32)
        cuadros, X = [], np.stack(np.meshgrid(np.arange(W), np.arange(H)), -1).astype(F32)
        for i in sorted(rutas):
            q = np.array([rutas[i][j] for j in sorted(rutas[i])]) * (W, H)
            esc = np.interp(q[:, 1], [.3 * H, H], [26, 74]) * U                            # más cerca, más grandes
            D2 = np.full((H, W), 9.0, F32)
            for (x, y), r in zip(q, esc):
                x0, x1, y0, y1 = max(0, int(x - r)), min(W, int(x + r)), max(0, int(y - r)), min(H, int(y + r))
                if x1 > x0 and y1 > y0:
                    D2[y0:y1, x0:x1] = np.minimum(D2[y0:y1, x0:x1], np.hypot(X[y0:y1, x0:x1, 0] - x, X[y0:y1, x0:x1, 1] - y) / r)
            ya = zo = np.maximum(ya, smooth(1.0, .8, D2) * ~dentro)                        # las de antes siguen ahí
            t0, t1 = 82.0 + .36 * i, 82.0 + .36 * i + 1.25

            def tau(c, f, q=q, t0=t0, t1=t1):
                j = np.hypot(c[:, None, 0] - q[None, :, 0], c[:, None, 1] - q[None, :, 1]).argmin(1)
                return t0 + (t1 - t0) * j / len(q) + .012 * f
            cuadros.append(dict(t=t0, pon=lambda B, zo=zo: pon(B, zo), tau=tau, op=dict(pasadas=[(8.5, 52, 13), (4.6, 46, 12), (3.0, 40, 12)])))
        self.actos.append(brisa(L, L.pl == 0, 82.2, 88.0, (7, 0), 420, (3, 4), 1.2, 7))                    # abajo, las nubes siguen pasando
        self.actos.append(pinta_serie('cierre_s', L.C, L.ac.diente, cuadros))

    def foto(self, t):
        if t >= self.entra + self.SUBE:
            q = np.clip((t - 81.2) / 5.6, 0, 1)                                    # nos acercamos a la cima, y también nos paramos antes de llegar
            return self.est.foto(self.encima(t), **acerca(1 + .17 * float(.5 * vaiven(q, 1.8) + .5 * sale(q, 2.4) * vaiven(min(1, 3 * q), 2)), .49, .40))
        e = float(vaiven((t - self.entra) / self.SUBE, 2.2))

        def corre(C, A, k):
            n = int(round(e * H)) * k
            return C if n >= H * k else np.concatenate([A[n:].astype(F32), C[:n]]) if n else A.astype(F32)
        ig = lambda v: np.asarray(v * np.ones((1, 1, 3), F32) if v.ndim == 3 and v.shape[-1] == 1 else v, F32)
        return self.est.foto(self.encima(t), sobre=lambda C: corre(C, self.arriba, SS), mapas=lambda m: {z: corre(ig(v), ig(self.grano[z]), 1) for z, v in m.items()})


ESCENAS = dict(luces=Luces, nieve=Nieve, danza=Danza, tienda=Tienda, ellas=Ellas, palabra=Palabra, fisura=Fisura, parada=Parada, cierre=Cierre)
