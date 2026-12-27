"""fila.py — de 9,4 a 15,6 s. La raya de color de antes es el suelo que pisan: la cámara de nombre.py ha caído hasta aquí. Tres personas de hoy llegan
al anclaje, enganchan y se van a la izquierda: la luz se va con ellas. Lo que queda entre las dos últimas, a oscuras, es un corredor.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'personas'))
import cv2
import numpy as np

import motor as MO
import mundo as MU
import muro
import piel as PI
import raster as RA
import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import PLANO, dibuja

W, H, SS, U = MO.W, MO.H, MO.SS, MO.U
c_ = MO.c_
G = MO.CACHE + 'gente/'
SE_VA = 14.72                                                                            # cuándo empieza a irse la luz
CAM = dict(W=W, H=H, ojo=(-2.10, .06, 2.10), mira=(.36, -.13, -.22), lente=37, corr=(0, 0))


def camb(c, lente=1.0, medio=1):
    return RA.CamaraB(c['W'] // medio, c['H'] // medio, c['ojo'], c['mira'], c['lente'] * lente, c.get('corr', (0, 0)))


def tiempos(patron):
    f = sorted(glob.glob(G + patron))
    return [(float(re.search(r'_(\d\d\.\d\d)', q).group(1)), q) for q in f]


class Fila(MO.Escena):
    nombre = 'fila'

    def __init__(self, solo=None, hasta=99.0):
        super().__init__()
        ks = [t for t, _ in tiempos('fila_??.??_t.npz') if t <= hasta] if solo is None else [solo]
        ru = [f'{G}fila_{t:05.2f}' for t in ks]
        de = [(t, q[:-4]) for t, q in tiempos('fila_??.??.npz') if t <= hasta + .15]
        self.gente = PI.carga(ru, ks, de if solo is None and len(de) > len(ks) else None)
        self.gente.imprime = solo is None
        self.pared = self.roca(ks)
        self.cam = camb(CAM)
        self.fondo()

    def roca(self, ks):
        ru = G + 'fila_roca_t.npz'
        import roca
        L = roca.Losa(canto=self.canto)
        if not os.path.exists(ru):
            V, F, C = L.malla(2)
            F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
            cam = camb(CAM, 1 / 1.12)
            # por dónde corren las capas, en la pantalla
            xs, ys = np.meshgrid(np.linspace(-2.6, 2.6, 60), np.linspace(-2.1, 3.5, 60))
            z = L.frente(xs, ys)
            pl = np.linalg.lstsq(np.c_[xs.ravel(), ys.ravel(), np.ones(xs.size)], z.ravel(), rcond=None)[0]      # la pared, alisada: el pincel sigue los estratos, no cada bloque
            on = lambda x, y: np.stack([x, y, pl[0] * x + pl[1] * y + pl[2]], -1)
            xs, ys = np.meshgrid(np.linspace(-3.2, 4.2, 120), np.linspace(-2.6, 4.0, 120))
            xs, ys = xs.ravel(), ys.ravel()
            p = on(xs, ys)
            q = on(xs + np.cos(np.radians(9)) * .05, ys - np.sin(np.radians(9)) * .05)
            a, b = cam.pon(p), cam.pon(q)
            ok = (a[:, 2] > .3) & (a[:, 0] > -200) & (a[:, 0] < W + 200) & (a[:, 1] > -200) & (a[:, 1] < H + 200)
            from scipy.interpolate import griddata
            jj, ii = np.meshgrid(np.arange(0, W, 16), np.arange(0, H, 16))
            an = np.arctan2(b[ok, 1] - a[ok, 1], b[ok, 0] - a[ok, 0])
            ru_ = cv2.resize(griddata(a[ok, :2], an, (jj, ii), method='nearest').astype(F32), (W, H), interpolation=cv2.INTER_LINEAR)
            muro.pinta(G + 'fila_roca.exr', cam, V, F, ru, ru_)
        return muro.Muro(ru, [(t, f'{G}fila_{t:05.2f}_r.exr', camb(CAM)) for t in ks], expo=1.45)

    def fondo(self):
        """lo que se ve más allá del canto: la noche, la arista de verdad y, abajo, los que vienen"""
        from escenas.nombre import GIRO, LUZ, altura
        gx, gy = R.utm(*GIRO)
        gz = float(altura(gx, gy))
        # la ladera sube hacia el rumbo 128; la cámara mira a la derecha de eso
        g = np.radians(128 + np.degrees(np.arctan2(CAM['mira'][0] - CAM['ojo'][0], CAM['ojo'][2] - CAM['mira'][2])))
        hf = 2 * np.degrees(np.arctan(18 / CAM['lente']))
        lo, la = R.geo(gx, gy)
        m_ = R.geo(gx + np.sin(g) * 900, gy + np.cos(g) * 900)
        W2, H2 = 5 * W // 4, 5 * H // 4                                               # más ancho que el cuadro: la cámara llega girando
        hf = 2 * np.degrees(np.arctan(1.25 * np.tan(np.radians(hf) / 2)))
        ba = (CAM['mira'][1] - CAM['ojo'][1]) / np.hypot(CAM['mira'][0] - CAM['ojo'][0], CAM['mira'][2] - CAM['ojo'][2])
        v = S.Vista(W2 // 2, H2 // 2, (lo, la, gz + 45), (*m_, gz + 45 + 900 * ba), hf, dmax=40000)
        o = MU.Ojo(W2, H2, v.o, v.o + v.M[:, 2], hf)
        ru = MO.CACHE + 'fondo_fila.npz'
        if not os.path.exists(ru):
            f = Ctx(W2, H2, 41)
            yy = ((np.arange(H2, dtype=F32) + .5) / H2)[:, None] * np.ones((1, W2), F32)
            T = mix(c_(13, 18, 38), c_(50, 62, 100), smooth(-.1, .70, yy)[..., None])
            l = smooth(.05, .75, v.lejos(*LUZ))
            q = mix(c_(9, 12, 26), c_(50, 62, 96), l[..., None])
            q = q + (c_(26, 34, 62) - q) * smooth(600, 9000, v.D)[..., None]
            k = cv2.resize((v.D > 0).astype(F32), (W2, H2), interpolation=cv2.INTER_LINEAR)[..., None]
            T = T + (cv2.resize(np.where(v.D[..., None] > 0, q, 0).astype(F32), (W2, H2)) / np.maximum(k, .01) - T) * (k > .5)
            T = T * (.80 + .42 * f.fbm(2.0, 4))[..., None]
            r = np.random.default_rng(6)
            n = 90
            P = np.c_[r.random(n) * W2 * .45 + W2 * .55, r.random(n) * H2 * .5]
            m = r.pareto(2.0, n) + .4
            k = v.D[np.clip(P[:, 1] / 2, 0, H2 // 2 - 1).astype(int), np.clip(P[:, 0] / 2, 0, W2 // 2 - 1).astype(int)] <= 0
            e = np.stack([(P[k, 0] - o.cx) / o.f, (o.cy - P[k, 1]) / o.f, np.ones(k.sum())], -1) @ o.M.T
            np.savez(ru, ev=e, em=m[k], **MU.cielo(o, T, [(52, 66, None), (27, 56, 4.0), (14, 48, 6.0)], seed=18, largo=2.6))
        d = np.load(ru)
        self.sk = {k: d[k] if d[k].ndim else float(d[k]) for k in d.files if k not in ('ev', 'em')}
        self.ev, self.em = d['ev'], d['em']

    def capa_fondo(self, C, o, nace=None, t=0.0):
        """la noche del otro lado del canto. La pinta nombre.py al llegar y se queda en el lienzo; la escena suelta la pinta de golpe"""
        r = MU.pon_cielo(o, self.sk)
        q = np.arange(len(r['cnt'])) if nace is None else np.nonzero(nace <= t)[0]
        if len(q):
            dibuja(C, MO.toma(r, q), 0, len(q), MO.diente(), SS, U, prog=None if nace is None else np.clip((t - nace[q]) / .14, 0, 1).astype(F32))
        c = self.ev @ o.M
        n = int(len(c) * (1 if nace is None else np.clip((t - nace[nace < 90].max() + .15) / .2, 0, 1)))
        if n:
            P = np.stack([o.cx + o.f * c[:n, 0] / c[:n, 2], o.cy - o.f * c[:n, 1] / c[:n, 2]], -1)[:, None]
            r = MO.registro(P, np.clip(1.8 + 1.2 * self.em[:n], 2, 5.5), np.clip(c_(126, 136, 168) * np.clip(.42 + .4 * self.em[:n], .4, 1.6)[:, None], 0, 250), seco=.1)
            dibuja(C, r, 0, n, MO.diente(), SS, U)

    def lienzo(self, t):
        C = self.C.copy()
        if self.suelta:
            from escenas.nombre import Nombre
            self.capa_fondo(C, Nombre.ojo_final())
        self.escena(C, t, self.cam)
        return C

    suelta = False

    @staticmethod
    def canto(y):
        return 1.95 + .30 * y

    def alrededor(self, tierra):
        """la misma losa, más allá de lo que se ve al final: solo pasa por el cuadro mientras la cámara llega. Se deshace en la ladera"""
        if hasattr(self, 'al'):
            return self.al
        ru = MO.CACHE + 'losa_ancha.npz'
        if not os.path.exists(ru):
            import roca
            L = roca.Losa(x=(-9.5, 5.0), y=(-6.5, 8.5), paso=.016, canto=self.canto)
            r = np.random.default_rng(9)
            m = lambda a, x, y: a[np.clip((L.y[1] - y) / L.paso, 0, a.shape[0] - 1).astype(int), np.clip((x - L.x[0]) / L.paso, 0, a.shape[1] - 1).astype(int)]
            B = np.clip(L.C, .004, 1) ** (1 / 2.2) * 255
            cam = camb(CAM)
            d = self.pared.d
            c = cam.pon(d['Q'][:, 2])
            med = d['Q'][:, 2].astype(np.float64)
            from scipy.spatial import cKDTree
            k = np.nonzero(d['niv'] <= 3)[0]
            ra = self.pared.col[0][k] / np.maximum(m(np.stack([blur(B[..., e], 4) for e in range(3)], -1), med[k, 0], med[k, 1]), 12)      # cuánta luz le llega a cada sitio de la losa pintada
            ar = cKDTree(med[k])
            amb = np.median(ra[(c[k, 0] > .55 * W) & (c[k, 1] < .3 * H)], 0)
            amb = .5 * amb + .5 * amb.mean() * np.array((1.06, 1.0, .90))
            out = []
            for n, (w, mar) in enumerate(((.17, 9), (.085, 9), (.042, 1.6)), 1):
                ce = .66 * w
                nx, ny = int((L.x[1] - L.x[0]) / ce), int((L.y[1] - L.y[0]) / ce * 1.5)
                x, y = np.meshgrid(np.arange(nx), np.arange(ny))
                x, y = L.x[0] + (x.ravel() + r.random(nx * ny)) * ce, L.y[0] + (y.ravel() + r.random(nx * ny)) * ce / 1.5
                bor = np.minimum.reduce([x - L.x[0], y - L.y[0], L.y[1] - y])
                q = (x < self.canto(y) + .12 * r.random(len(x))) & (r.random(len(x)) < smooth(.0, 5.0, bor) ** 2)
                p = cam.pon(np.stack([x, y, L.frente(x, y)], 1))
                q &= ~((p[:, 0] > .02 * W) & (p[:, 0] < .98 * W) & (p[:, 1] > .02 * H) & (p[:, 1] < .98 * H))
                x, y = x[q], y[q]
                N = len(x)
                g, l = np.radians(-9 + r.normal(0, 4, N)), w * r.uniform(5, 12, N)
                u = np.linspace(-.5, .5, 5)[None] * l[:, None]
                X, Y = x[:, None] + np.cos(g)[:, None] * u, y[:, None] + np.sin(g)[:, None] * u
                X = np.minimum(X, self.canto(Y) + .05)
                Q = np.stack([X, Y, L.frente(X, Y) + .01 * n], -1)
                di, i = ar.query(Q[:, 2], k=40)
                a = np.exp(-di[:, :1] / 2.6)
                lz = ra[i].mean(1) * a + amb * (1 - a)
                co = m(B, Q[:, 2, 0], Q[:, 2, 1]) * lz
                l_ = lum(m(B, Q[:, 2, 0], Q[:, 2, 1]))
                la = tierra.de_noche(tierra.O[:2] + (Q[:, 2] @ tierra.E)[:, :2]) * np.clip(.70 + .30 * l_ / np.median(l_), .55, 1.45)[:, None]
                co = co + (la - co) * smooth(.9, 4.2, di[:, :1])                              # al alejarse de lo pintado, coge el color de la ladera
                cu = 46 * np.exp(-di[:, 0] / 4.2) * r.uniform(.62, 1.15, len(co))              # a cuántos metros se da cada brochazo
                if n > 1:
                    e = np.abs(co - m(np.stack([blur(B[..., e_], (6, 3)[n - 2]) for e_ in range(3)], -1), Q[:, 2, 0], Q[:, 2, 1]) * lz).mean(1)
                    e = (e > 5) | (di[:, 0] < .3)
                    Q, co, x, cu, la = Q[e], co[e], x[e], cu[e], la[e]
                    N = len(x)
                g_ = lum(co)[:, None]
                co = g_ + (co - g_) * np.where(co[:, 2:] > 1.12 * co[:, :1], .42, 1)                # la nieve en sombra es gris azulada, no azul
                ru_ = r.normal(0, 5, (N, 1)) + r.normal(0, 3, (N, 3))
                co, la = np.clip(co + ru_, 4, 250), np.clip(la + ru_, 4, 250)
                out.append(dict(Q=Q, cuando=cu * (1, .85, .5)[n - 1], w=(w * r.uniform(.75, 1.25, N)).astype(F32), col=co.astype(F32), lad=la.astype(F32), niv=np.full(N, n, np.uint8), sem=r.integers(0, 2 ** 31, N).astype(np.uint32), seco=np.full(N, (.35, .6, .5)[n - 1], F32)))
            np.savez(ru, **{k: np.concatenate([o[k] for o in out]) for k in out[0]})
        d = np.load(ru)
        self.al = {k: d[k] for k in d.files}
        c = camb(CAM).pon(self.pared.d['Q'][:, 2])                                          # y la pintada se queda sin bordes rectos
        f = np.maximum(np.abs(c[:, 0] / W - .5), np.abs(c[:, 1] / H - .5)) - .5
        r = np.random.default_rng(2)
        self.dentro = r.random(len(f)) > smooth(.0, .055, f)
        # la losa crece desde la gente hacia fuera, brochazo a brochazo; el canto espera a que detrás empiece la noche
        q = self.pared.d['Q'][:, 2]
        self.cu = 74 * np.exp(-np.hypot(q[:, 0] - .3, q[:, 1]) / 4.2) * r.uniform(.62, 1.15, len(q))
        for cu, q in ((self.cu, q), (self.al['cuando'], self.al['Q'][:, 2])):
            k = self.canto(q[:, 1]) - q[:, 0] < .25 + 1.6 * r.random(len(q)) ** 2
            cu[k] = np.minimum(cu[k], r.uniform(14, 23, k.sum()))
        # y nace con el color de la ladera; al acercarse, a cada trazo le llega su propia luz: la noche se cierra de fuera hacia las linternas
        q, l = self.pared.d['Q'][:, 2].astype(np.float64), lum(self.pared.d['col'])
        self.lad = (tierra.de_noche(tierra.O[:2] + (q @ tierra.E)[:, :2]) * np.clip(.70 + .30 * l / np.median(l), .55, 1.45)[:, None]).astype(F32)
        self.luz_, self.al['luz'] = (8 + 2.6 * np.minimum(np.hypot(q[:, 0] - .3, q[:, 1]), 4) + r.uniform(0, 4, len(q)) for q in (q, self.al['Q'][:, 2]))
        return self.al

    @staticmethod
    def enciende(col, lad, luz, d_):
        return (col + (lad - col) * np.clip((d_ / luz - 1) / .12, 0, 1)[:, None]).astype(F32)

    def losa(self, C, t, cam, lejos, d_=0.0, tierra=None):
        r = self.pared.en(t, cam)
        if lejos > 0:
            a = self.alrededor(tierra)
            n = len(a['w'])
            p = cam.pon(a['Q'].reshape(-1, 3)).reshape(n, 5, 3)
            q = np.nonzero((a['cuando'] > d_) & (p[..., 2].min(1) > .25) & (p[:, 2, 0] > -300) & (p[:, 2, 0] < W + 300) & (p[:, 2, 1] > -300) & (p[:, 2, 1] < H + 300))[0]
            w = np.minimum(a['w'][q] * cam.f / p[q, 2, 2], 150).astype(F32)
            o = np.argsort(a['niv'][q], kind='stable')
            q, w = q[o], w[o]
            c = self.enciende(a['col'][q], a['lad'][q], a['luz'][q], d_)
            e = dict(P=p[q, :, :2].reshape(-1, 2).astype(F32), ini=np.arange(len(q), dtype=np.int64) * 5, cnt=np.full(len(q), 5, np.int32), w0=w, w1=w, c0=c, c1=c, tipo=np.zeros(len(q), np.uint8),
                     fase=a['niv'][q], sem=a['sem'][q], seco=a['seco'][q], masc=np.zeros(len(q), np.int8))
            dibuja(C, e, 0, len(q), MO.diente(), SS, U, prog=np.clip((a['cuando'][q] - d_) / (.10 * a['cuando'][q]), 0, 1).astype(F32))
            q = np.nonzero(self.dentro & (self.cu > d_))[0]
            r, pr = MO.toma(r, q), np.clip((self.cu[q] - d_) / (.10 * self.cu[q]), 0, 1)
            r['c0'] = r['c1'] = self.enciende(r['c0'], self.lad[q], self.luz_[q], d_)
        self.apaga(r, t, False)
        self.pinta_(C, r, lejos, (1.6, 2.8), pr if lejos > 0 else 1.0)

    def escena(self, C, t, cam, lejos=0.0):
        """la losa, la gente y sus luces, vistas por cam. lejos: 0 desde su sitio … 1 desde donde no son más que puntos"""
        self.losa(C, t, cam, lejos)
        self.grupo(C, t, cam, lejos)

    def grupo(self, C, t, cam, lejos=0.0):
        r, V, Z = self.gente.en(t, cam)
        lu = self.lentes(V, Z, cam, lejos)
        if t > SE_VA:
            self.apaga(r, t, True)
            lu = [(*l, 1 - float(self.oscuro(t, l[0][0], .5))) for l in lu]
        self.halo(C, t, lu)
        if len(r['cnt']):
            self.gente.mancha(C, r)
            self.pinta_(C, r, lejos)
        self.brillo(C, lu)

    @staticmethod
    def oscuro(t, x, az):
        """la luz se va por la izquierda: a qué trazos ya los ha dejado a oscuras"""
        return smooth(0, 1, (t - SE_VA - .58 * (1 - np.clip(np.asarray(x) / W, 0, 1.05)) - .13 * az) / .15)

    def apaga(self, r, t, gente):
        """cada pincelada se vuelve a dar en frío. La gente se queda en silueta y el hueco entre las dos últimas personas, con la luna: ahí va a haber un corredor"""
        if t <= SE_VA:
            return
        c, l = MO.centro(r), lum(r['c0'])[:, None]
        a = self.oscuro(t, c[:, 0], ((r['sem'].astype(np.uint64) * 40503 >> np.uint64(5)) % 1000) / 1000)[:, None]
        if gente:
            f = c_(11, 13, 24) + l * c_(.055, .062, .085)
        else:
            x, y = c[:, 0], c[:, 1]
            q = smooth(0, 40, np.minimum(x - 20, 1125 - x)) * smooth(330, 640, y)
            f = c_(17, 20, 34) + l * c_(.12, .14, .19) + (c_(30, 38, 54) + l * c_(.10, .11, .11)) * q[:, None]
        r['c0'] = r['c1'] = (r['c0'] + (f - r['c0']) * a).astype(F32)

    @staticmethod
    def pinta_(C, r, lejos, um=(.75, 1.25), pr=1.0):
        """de lejos solo se dan los brochazos que se verían; los demás van naciendo al acercarse"""
        if lejos <= 0:
            dibuja(C, r, 0, len(r['cnt']), MO.diente(), SS, U)
            return
        az = ((r['sem'].astype(np.uint64) * 2654435761 >> np.uint64(7)) % 1000).astype(F32) / 1000
        g = r['w0'] / (um[0] + um[1] * az) - 1
        g = np.maximum(g, 1 - 4 * lejos) * pr                                                # al llegar están todos
        q = np.nonzero(g > .02)[0]
        if len(q):
            r = MO.toma(r, q)
            dibuja(C, r, 0, len(q), MO.diente(), SS, U, prog=np.clip(g[q] * 1.8, 0, 1).astype(F32))

    def lentes(self, V, Z, cam, lejos=0.0):
        """las linternas encendidas que se ven: (sitio en la pantalla, radio, cuánto mira hacia aquí, número)"""
        g, out = self.gente, []
        for k, n in enumerate(g.noms):
            if not n[0].startswith('lente'):
                continue
            i = np.unique(g.F[g.I == k])
            p = V[i].mean(0)
            q = cam.pon(p[None])[0]
            if q[2] < .1 or not (-160 < q[0] < W + 160 and -160 < q[1] < H + 160):
                continue
            e = V[i] - p
            no = np.linalg.svd(e, full_matrices=False)[2][2]
            v = cam.o - p
            ca = abs(no @ v) / np.linalg.norm(v)
            r = max(np.linalg.norm(e, axis=1).max() * cam.f / q[2], 2, min(1, 3 * lejos) * 17.6 * (3.4 / q[2]) ** .416)
            ve = lejos > .3 or Z[np.clip(int(q[1] / 2), 0, Z.shape[0] - 1), np.clip(int(q[0] / 2), 0, Z.shape[1] - 1)] > q[2] - .06
            out.append((q[:2], r, ca, k, ve))
        return out

    def halo(self, C, t, lu):
        """el resplandor es una veladura sobre lo que hay detrás: toques cortos y secos que aclaran lo que ya estaba, muchos junto a la luz y pocos lejos"""
        for q, r, ca, k, ve, *ap in lu:
            ap = ap[0] if ap else 1.0
            if ap < .04:
                continue
            rr = np.random.default_rng(100 + k)
            n = 420
            rad = r * (1.0 + 9.5 * rr.random(n) ** 1.25) * (.62 + .50 * ca)
            a = rr.random(n) * 2 * np.pi
            P = np.stack([q[0] + np.cos(a) * rad, q[1] + np.sin(a) * rad], 1)
            u = a + np.pi / 2 + rr.normal(0, .38, n)
            la = np.minimum(rad * rr.uniform(.14, .32, n), 1.3 * r) + .25 * r
            P3 = np.stack([P + np.stack([np.cos(u), np.sin(u)], 1) * (la * z)[:, None] - np.stack([np.cos(a), np.sin(a)], 1) * (la * la / (2.4 * rad + 1) * abs(z))[:, None] for z in (-1, 0, 1)], 1)
            j, i = np.clip(P[:, 0] * SS, 0, W * SS - 1).astype(int), np.clip(P[:, 1] * SS, 0, H * SS - 1).astype(int)
            k_ = np.clip(1 - rad / (rad.max() * 1.02), 0, 1) ** 2.1 * (.80 + .10 * np.sin(8 * t + a * 3))
            o_ = np.argsort(-rad)
            col = np.clip(C[i, j] + c_(255, 176, 88) * k_[:, None] * ap, 0, 252).astype(F32)
            dibuja(C, MO.registro(P3[o_], (r * rr.uniform(.30, .62, n))[o_], col[o_], rr.integers(0, 2 ** 31, n).astype(np.uint32), np.clip(.97 - .6 * k_[o_], .4, .97).astype(F32)), 0, n, MO.diente(), SS, U)

    def brillo(self, C, lu):
        for q, r, ca, k, ve, *ap in lu:
            r = r * (ap[0] if ap else 1.0)
            if not ve or r < .6:
                continue
            for w_, col, s_ in ((2.5, c_(255, 214, 142), 7), (1.75, c_(255, 250, 234), 3)):
                z = MO.registro(q[None, None], np.array([r * w_]), col, np.array([s_ + k], np.uint32), 0)
                z['tipo'][:] = PLANO
                dibuja(C, z, 0, 1, MO.diente(), SS, U)


    def fuerza(self, t):
        return NOCHE


NOCHE = dict(tiza=(.30, .26, .20), hueco=.8, borde=.9, tono=.3)

if __name__ == '__main__':
    import time
    solo = float(sys.argv[2]) if len(sys.argv) > 2 else None
    e = Fila(solo)
    e.suelta = not os.path.exists(MO.CACHE + 'base_fila.npy')
    e.empieza(np.ones((H * SS, W * SS, 3), F32) * c_(16, 17, 28) if e.suelta else MO.lee_base('fila'))
    for t in [float(x) for x in sys.argv[1].split(',')]:
        a = time.time()
        im = MO.acaba(MO.reduce2(e.lienzo(t)), **NOCHE)
        cv2.imwrite(f"{os.environ.get('LHOTSE_VER', MO.SALIDA)}/fila_{t:05.2f}.jpg", np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 93])
        print(t, f'{time.time() - a:.1f} s', flush=True)
