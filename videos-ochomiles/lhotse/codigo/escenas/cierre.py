"""cierre.py — de 78 a 88,4 s. El sol da en la cresta y baja por la cara sur. Nadie enciende el cuadro: cada pincelada se vuelve a dar, con su color
de día, a la hora en que el sol llegaría a ese sitio de la pared (cara_sur.alba, calculada sobre el relieve). Quien mira se aleja hasta verla entera.

Al empezar, unas linternas escribían EVEREST sobre la otra cara de este monte. Aquí lo hace el sol: en la pared todavía en sombra,
las pinceladas que caen dentro de seis letras reciben la luz antes que las demás. El Everest queda detrás, donde no se ve.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import cara_sur as CS
import motor as MO
import mundo as MU
from base import F32, mix, smooth
from escenas.sur import Sur, azar
from pintor import dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
#        hora → altura del sol. No llega a lo hondo: el pie de la pared se queda en sombra
SOL = np.array([(77.98, -2.2), (78.45, .4), (79.0, 2.6), (80.0, 5.2), (81.0, 7.5), (82.0, 8.9), (84.0, 10.0), (88.4, 11.8)])
TARDA = .24
REF = 84.0                                                                              # desde dónde están compuestas las letras
ESCRIBE = 82.10
CUERPO, BASE, CENTRO = 292, 706, 902                                                      # del nombre: cuerpo de letra, línea de base y centro, en píxeles


class Cierre(MO.Escena):
    nombre = 'cierre'

    def __init__(self):
        super().__init__()
        self.ca = CS.Cara()
        self.marca = Sur.__new__(Sur)
        self.marca.rojo_()
        for h in (self.ca.g, self.ca.h, self.ca.p, self.ca.b):
            h['hora'] = self.hora(h['alba'], h['sem'], h['Q'][:, 2, 2])
        self.letras_()

    @staticmethod
    def altura(t):
        return float(np.interp(t, SOL[:, 0], SOL[:, 1]))

    @staticmethod
    def hora(alba, sem, z):
        """a qué hora de la película le da el sol a cada trazo; los que no, nunca"""
        a = alba + 1.3 * (azar(sem) - .5) + np.where(alba < 80, np.clip((8500 - z) * .0075, 0, 2.2), 0)      # y de arriba abajo
        return np.where(a < SOL[-1, 1], np.interp(a, SOL[:, 1], SOL[:, 0]), 1e6)

    @staticmethod
    def tinte(t, t_i):
        """el primer sol es rosa y se va haciendo blanco"""
        e = np.interp(np.minimum(t, 1e5), SOL[:, 0], SOL[:, 1])
        return mix(c_(1.08, .70, .56), c_(1, 1, 1), float(smooth(-1, 12, e)))

    # ------------------------------------------------------------ el nombre
    @staticmethod
    def molde(k=2):
        """las seis letras, una máscara cada una, a k por píxel"""
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(os.path.join(MO.AQUI, 'fuentes', 'ZillaSlab-700.ttf'), CUERPO * k)
        an = [f.getlength(c) + .035 * CUERPO * k for c in 'LHOTSE']
        x, out = CENTRO * k - .5 * (sum(an) - .035 * CUERPO * k), []
        for c, a in zip('LHOTSE', an):
            im = Image.new('L', (W * k, H * k), 0)
            ImageDraw.Draw(im).text((x, BASE * k), c, 255, font=f, anchor='ls')
            out.append(np.asarray(im) > 127)
            x += a
        return out

    def letras_(self):
        """trozos de pared al sol con forma de letra: pinceladas que bajan con la ladera y se paran donde se acaba la letra, clavadas en el relieve"""
        o, _ = CS.vista(REF)
        D = self.ca.fondo(o)
        r = np.random.default_rng(8516)
        ms, k = self.molde(), 2
        lej = cv2.distanceTransform((~np.any(ms, 0)[::2, ::2]).astype(np.uint8), cv2.DIST_L2, 5)
        # alrededor, el sol no llega: la pared se queda en sombra y la letra se lee
        for h in (self.ca.g, self.ca.h):
            P, z = o.pon(h['Q'][:, 2].astype(np.float64))
            x, y = np.clip(P[:, 0], 0, W - 1).astype(int), np.clip(P[:, 1], 0, H - 1).astype(int)
            dentro = (P[:, 0] > 0) & (P[:, 0] < W) & (P[:, 1] > 0) & (P[:, 1] < H) & (z > 0)
            az = azar(h['sem'] ^ 5)
            h['hora'][dentro & ((lej[y, x] < 34 + 46 * az) | ((np.abs(P[:, 0] - CENTRO) < 470 + 60 * az) & (np.abs(P[:, 1] - 788) < 44 + 22 * az)))] = 1e6
        m = CS.S.malla_viva()
        Ps, ws, cs, ts, ses = [], [], [], [], []
        for j, M in enumerate(ms):
            ys, xs = np.nonzero(M)
            y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
            for capa, (an, sep, lmin, lmax, falta) in enumerate(((13.0, 7.6, 60, 130, 0), (8.6, 5.4, 30, 96, .06), (5.0, 5.4, 16, 60, .46))):
                for c in np.arange(x0 - .1 * (y1 - y0), x1 + .1 * (y1 - y0), sep * k):
                    if r.random() < falta:
                        continue
                    y = np.arange(y0 - 2, y1 + 3)
                    x = c + r.normal(0, .18 * sep * k) + .055 * (y - y0) + 1.2 * k * np.sin(y / (43.0 * k) + c)
                    q = (x >= 0) & (x < W * k)
                    a = np.zeros(len(y) + 2, bool)
                    a[1:-1] = q & M[np.clip(y, 0, H * k - 1), np.clip(x, 0, W * k - 1).astype(int)]
                    for a0, a1 in zip(np.nonzero(a[1:] & ~a[:-1])[0], np.nonzero(~a[1:] & a[:-1])[0]):      # cada tramo de columna dentro de la letra
                        a1 -= 1
                        mar = .34 * an * k
                        if a1 - a0 < 1.1 * mar + 4:
                            continue
                        u, fin = a0 + mar * r.uniform(.55, 1.5), a1 - mar * r.uniform(.55, 1.5)
                        while u < fin:
                            v = min(u + r.uniform(lmin, lmax) * k, fin)
                            if fin - v < 14 * k:
                                v = fin
                            i = np.clip(np.linspace(u, v, 6), 0, len(y) - 1)
                            Ps.append(np.stack([np.interp(i, np.arange(len(y)), x) / k, np.interp(i, np.arange(len(y)), y) / k], 1))
                            ws.append(an * r.uniform(.86, 1.12)), cs.append(capa), ses.append(j)
                            ts.append(ESCRIBE + .15 * j + .16 * capa + .26 * (.6 * (c - x0) / max(x1 - x0, 1) + .4 * (u + y0 - y0) / (y1 - y0)) + .05 * r.random())
                            if v >= fin:
                                break
                            u = v - 3 * k
            # el borde, con un pincel pequeño: que la letra acabe donde acaba
            for q in cv2.findContours(cv2.erode(M[y0 - 4:y1 + 5, x0 - 4:x1 + 5].astype(np.uint8), np.ones((3, 3), np.uint8), iterations=3), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
                q = q[:, 0].astype(np.float64) + (x0 - 4, y0 - 4)
                u = 0
                while u < len(q) - 8:
                    n = int(r.uniform(38, 96) * k)
                    b = q[u:min(u + n, len(q))]
                    p_, q_ = b[8:-8] - b[:-16], b[16:] - b[8:-8]
                    giro = np.nonzero(np.abs(p_[:, 0] * q_[:, 1] - p_[:, 1] * q_[:, 0]) > 26)[0] if len(b) > 24 else []        # en la esquina se levanta el pincel
                    if len(giro) and giro[0] + 8 > 10:
                        b = b[:giro[0] + 8]
                    elif len(giro):
                        b = b[:18]
                    i = np.linspace(0, len(b) - 1, 6)
                    Ps.append(np.stack([np.interp(i, np.arange(len(b)), b[:, e]) / k for e in (0, 1)], 1))
                    ws.append(5.2 * r.uniform(.85, 1.15)), cs.append(1), ses.append(j)
                    ts.append(ESCRIBE + .15 * j + .30 + .22 * u / len(q) + .05 * r.random())
                    u += max(len(b) - 4, 6)
        P, capa = np.array(Ps), np.array(cs)
        n = len(P)
        e = W / D.shape[1]
        v = np.stack([(P[..., 0] - o.cx) / o.f, (o.cy - P[..., 1]) / o.f, np.ones(P.shape[:2])], -1) @ o.M.T
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        dd = cv2.medianBlur(D.astype(F32), 5)[np.clip(P[..., 1] / e, 0, D.shape[0] - 1).astype(int), np.clip(P[..., 0] / e, 0, D.shape[1] - 1).astype(int)]
        dd = np.median(dd, 1, keepdims=True) + .3 * (dd - np.median(dd, 1, keepdims=True))
        Q = o.o + v * dd[..., None]
        nv, br = (MU._muestra(np.asarray(m[q], F32), Q[:, 2, 0], Q[:, 2, 1]) for q in ('nieve', 'brillo'))
        z = np.clip(.5 + .75 * (nv - .5) + r.normal(0, .16, n) + .12 * (capa == 0), 0, 1)[:, None]
        c = mix(c_(212, 158, 92), c_(255, 241, 212), smooth(.18, .62, z)) * (np.array((.88, .975, 1.015))[capa] + .048 * r.normal(0, 1, n))[:, None] * (1 + .05 * np.clip(br, -1, 1))[:, None]
        i = np.lexsort((ts, capa, ses))
        self.sol = dict(Q=Q[i], w=np.array(ws)[i] / o.f, d=dd[i, 0], col=np.clip(c, 0, 253)[i].astype(F32), t=np.array(ts)[i], sem=r.integers(0, 2 ** 31, n).astype(np.uint32), seco=np.array((.24, .34, .46), F32)[capa[i]], niv=(capa[i] + 2))

    def nombre_(self, C, o, t):
        s = self.sol
        if t <= s['t'].min():
            return
        P, z = o.pon(s['Q'].copy())
        q = np.nonzero(s['t'] < t)[0]
        r = MO.registro(P[q], np.maximum(s['w'][q] * s['d'][q] * o.f / z.mean(1)[q], 1.2), s['col'][q], s['sem'][q], s['seco'][q], s['niv'][q])
        dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=(1 - (1 - np.clip((t - s['t'][q]) / .13, 0, 1)) ** 1.6).astype(F32))

    # ------------------------------------------------------------ el cuadro
    def pared(self, C, r, i, h, t, o, luz):
        """cada trazo, con su color de antes, o con el del sol, o a medio volver a dar"""
        fr, so = h['c_sur_frio'][i], h['c_sur_sol'][i]
        ti = h['hora'][i]
        fr = fr * (1 + .16 * float(smooth(79.5, 85.5, t))) + c_(4, 6, 10) * float(smooth(79.5, 85.5, t))            # lo que sigue en sombra también clarea, y sigue siendo azul
        so = np.clip(so * self.tinte(t, ti), 0, 252)
        d = np.linalg.norm(h['Q'][i, 2].astype(np.float64) - o.o, axis=1)
        fr, so = self.ca.aire(fr, d, luz * .6), self.ca.aire(so, d, luz)
        u = np.clip((t - ti) / TARDA, 0, 1)
        n = np.where((u > 0) & (u < 1), 2, 1)
        q = np.repeat(np.arange(len(i)), n)
        dos = np.r_[False, q[1:] == q[:-1]] if len(q) else np.zeros(0, bool)
        r = MO.toma(r, q)
        sol = dos | (u[q] >= 1)
        r['c0'] = r['c1'] = np.where(sol[:, None], so[q], fr[q]).astype(F32)
        dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=np.where(dos, 1 - (1 - u[q]) ** 1.6, 1).astype(F32))

    def cielo(self, C, o, t):
        """el día entra por la derecha"""
        s = self.ca.sk
        r = MU.pon_cielo(o, s)
        c = MO.centro(r)
        q = np.nonzero((c[:, 0] > -140) & (c[:, 0] < o.W + 140) & (c[:, 1] > -140) & (c[:, 1] < o.H + 140))[0]
        if not hasattr(self, 'hc'):
            v = s['V'][s['ini'] + s['cnt'] // 2]
            a = np.degrees(np.arctan2(v[:, 0], v[:, 1]))
            self.hc = 78.15 + 3.4 * np.clip((70 - a) / 120, 0, 1) + .9 * azar(s['sem'])
        u = np.clip((t - self.hc[q]) / .30, 0, 1)
        n = np.where((u > 0) & (u < 1), 2, 1)
        p = np.repeat(np.arange(len(q)), n)
        dos = np.r_[False, p[1:] == p[:-1]]
        r = MO.toma({k: v for k, v in r.items() if k not in ('c_sol', 'c_frio')}, q[p])
        sol = dos | (u[p] >= 1)
        r['c0'] = r['c1'] = np.where(sol[:, None], np.clip(s['c_sol'][q[p]] * self.tinte(t + .8, 0) ** .5, 0, 252), s['c_frio'][q[p]]).astype(F32)
        dibuja(C, r, 0, len(p), MO.diente(), SS, U, prog=np.where(dos, 1 - (1 - u[p]) ** 1.6, 1).astype(F32))

    def lienzo(self, t):
        o, dis = CS.vista(t)
        D = self.ca.fondo(o)
        C = self.C.copy()
        luz = float(smooth(78.2, 83.0, t))
        self.cielo(C, o, t)
        self.ca.la.imprime(C, o, D, {'sur_frio': 1.0 - .55 * luz, 'sur_sol': .55 * luz}, .84)
        for r, i, h in self.ca.capas(o, D, dis):
            self.pared(C, r, i, h, t, o, luz)
        self.nombre_(C, o, t)
        self.marca.rojo(C, o, t)
        return C

    def fuerza(self, t):
        u = float(smooth(78.2, 81.5, t))
        a, b = dict(tiza=(.40, .34, .27), hueco=.74, borde=.92, tono=.30), dict(tiza=(.58, .48, .38), hueco=.70, borde=.88, tono=.45)
        return {k: tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u for k in a}


if __name__ == '__main__':
    import time
    import letras
    VER = os.environ.get('LHOTSE_VER', MO.SALIDA)
    a = time.time()
    e = Cierre()
    print('lista', f'{time.time() - a:.1f} s', flush=True)
    e.empieza(MO.lee_base('cierre', (60, 70, 104)))
    tira = []
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)), **e.fuerza(t))
        if len(sys.argv) < 3:
            im = letras.pon(im, t)
        im = np.clip(im, 0, 255)[..., ::-1].astype(np.uint8)
        cv2.imwrite(f'{VER}/cierre_{t:05.2f}.jpg', im, [1, 92])
        tira.append(cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        print(t, f'{time.time() - a:.1f} s', flush=True)
    tira += [tira[0] * 0] * (-len(tira) % 2)
    cv2.imwrite(f'{VER}/cierre_tira.jpg', np.vstack([np.hstack(tira[i:i + 2]) for i in range(0, len(tira), 2)]), [1, 90])
