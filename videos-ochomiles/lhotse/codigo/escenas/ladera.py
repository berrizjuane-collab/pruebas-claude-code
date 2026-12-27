"""ladera.py — la pared del corredor, pintada una vez y vista desde cualquier sitio y con cualquier luz.

Las pinceladas están clavadas en el relieve: las de cerca en la malla de un metro de la cumbre, las de lejos en la grande. Cada una sabe de qué color
es a cada hora del día; entre una hora y otra solo cambia la luz, nunca el trazo.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2
import numpy as np

import cumbre as CU
import motor as MO
import mundo as MU
import relieve as R
import superficie as S
from base import F32, lum, smooth

c_ = MO.c_
#              acimut, altura del sol, (nieve, roca, mármol, oclusión): sombra y luz de cada materia
HORAS = dict(
    antes=(230, 35, (((24, 32, 62), (92, 110, 152)), ((8, 9, 18), (38, 40, 58)), ((40, 30, 22), (120, 90, 48)), (5, 7, 18))),
    alba=(230, 35, (((50, 58, 96), (168, 170, 186)), ((19, 20, 34), (92, 82, 80)), ((82, 60, 36), (196, 150, 80)), (14, 18, 42))),
    tarde=(252, 38, (((78, 98, 142), (240, 226, 202)), ((36, 37, 52), (168, 132, 96)), ((104, 74, 42), (222, 168, 84)), (22, 28, 54))),
)
HONDA = dict(alba=(230, 35, (((40, 50, 88), (150, 156, 182)), ((15, 16, 30), (76, 70, 76)), ((74, 54, 36), (178, 136, 78)), (12, 16, 38))))      # al alba, la primera capa va más oscura que los trazos


class Ladera:
    def __init__(self, horas=('antes', 'alba', 'tarde'), base='alba'):
        self.s = CU.Suelo()
        self.eje, self.largo = CU.eje()
        f = MO.CACHE + 'siembra_cumbre.npz'
        if not os.path.exists(f):
            m = CU.local()
            C, _ = CU.tinta(*HORAS['tarde'])
            caja = (CU.X0 + 4, CU.Y0 + 4, CU.X1 - 4, CU.Y1 - 4)
            h = MU.siembra(C, [(19, 0), (9.5, 9), (4.8, 9), (2.5, 9)], caja, seed=14, tierra=self.s)
            e = self.eje
            fi = MU.siembra(C, [(2.5, 0), (1.35, 9)], (e[:, 0].min() - 70, e[:, 1].min() - 70, e[:, 0].max() + 70, e[:, 1].max() + 70), seed=15, tierra=self.s)
            k = (fi['niv'] == 2) & (self.s.muestra(m['corr'], fi['Q'][:, 0, 0], fi['Q'][:, 0, 1]) < 62)
            fi = {q: v[k] for q, v in fi.items()}
            fi['niv'][:] = 5
            h = {q: np.concatenate([h[q], fi[q]]) for q in h}
            self._horas(h, C, lambda q: CU.tinta(*HORAS[q])[0], self.s.muestra)
            h['corr'] = self.s.muestra(m['corr'], h['Q'][:, 2, 0], h['Q'][:, 2, 1])
            h['roca'] = self.s.muestra(m['roca'], h['Q'][:, 2, 0], h['Q'][:, 2, 1])
            np.savez(f, **h)
        d = np.load(f)
        self.h = {k: d[k] for k in d.files}
        f = MO.CACHE + 'siembra_valle.npz'
        if not os.path.exists(f):
            C, _, _ = MU.tinta(*HORAS['tarde'])
            es = np.clip(S.malla_viva()['banda'] * smooth(-40, 60, MU._al_norte()), 0, 1)
            x, y = R.utm(S.CUMBRE[1], S.CUMBRE[0])
            h = MU.siembra(C, [(60, 0), (30, 9), (15, 9), (8, 10)], (x - 5200, y - 700, x + 700, y + 3300), seed=16, estrato=es)
            den = (h['Q'][:, 2, 0] > CU.X0 + 12) & (h['Q'][:, 2, 0] < CU.X1 - 12) & (h['Q'][:, 2, 1] > CU.Y0 + 12) & (h['Q'][:, 2, 1] < CU.Y1 - 12)
            h = {k: v[~den] for k, v in h.items()}
            self._horas(h, C, lambda q: MU.tinta(*HORAS[q])[0], MU._muestra)
            np.savez(f, **h)
        d = np.load(f)
        self.v = {k: d[k] for k in d.files}

    @staticmethod
    def _horas(h, C, tinta, mu):
        x, y = h['Q'][:, 0, 0], h['Q'][:, 0, 1]
        c0 = mu(C, x, y)
        de = h['col'] - c0
        l0 = lum(c0)[:, None]
        for q in HORAS:
            c = mu(tinta(q), x, y)
            h['c_' + q] = np.clip(c + de * np.clip((lum(c)[:, None] + 20) / (l0 + 20), .3, 1.1), 0, 252).astype(F32)

    def fondo(self, ojo, k=2):
        return self.s.fondo(ojo, k)

    def _mapas(self, q):
        if not hasattr(self, 'ma'):
            self.ma = {}
        if q not in self.ma:
            f = lambda C, k: cv2.GaussianBlur(np.asarray(C, F32), (0, 0), k)
            p = HONDA.get(q, HORAS[q])
            self.ma[q] = f(CU.tinta(*p)[0], 2.2), f(MU.tinta(*p)[0], 1.6)
        return self.ma[q]

    def imprime(self, C, ojo, D, luces, fuerza=.80, k=2):
        """la primera capa: manchas grandes del color de cada sitio, para que entre pincelada y pincelada nunca asome el cielo ni un agujero"""
        h, w = D.shape
        jj, ii = np.meshgrid((np.arange(0, w, k) + k / 2) * ojo.W / w, (np.arange(0, h, k) + k / 2) * ojo.H / h)
        ray = np.stack([(jj - ojo.cx) / ojo.f, (ojo.cy - ii) / ojo.f, np.ones_like(jj)], -1) @ ojo.M.T
        ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
        d = D[::k, ::k]
        p = ojo.o + ray * d[..., None]
        den = (p[..., 0] > CU.X0 + 2) & (p[..., 0] < CU.X1 - 2) & (p[..., 1] > CU.Y0 + 2) & (p[..., 1] < CU.Y1 - 2)
        T = 0
        for q, u in luces.items():
            if u > 0:
                a, b = self._mapas(q)
                T = T + u * np.where(den[..., None], self.s.muestra(a, p[..., 0], p[..., 1]), MU._muestra(b, p[..., 0], p[..., 1]))
        m = (d > 0).astype(F32)
        T = cv2.GaussianBlur((T * m[..., None]).astype(F32), (0, 0), 2.5) / np.maximum(cv2.GaussianBlur(m, (0, 0), 2.5), .02)[..., None] * fuerza
        T = cv2.resize(T, (C.shape[1], C.shape[0]), interpolation=cv2.INTER_LINEAR)
        a = np.clip((cv2.resize(cv2.GaussianBlur((D > 0).astype(F32), (0, 0), 1.2), (C.shape[1], C.shape[0]), interpolation=cv2.INTER_LINEAR) - .5) * 5, 0, 1)[..., None]
        C += (T - C) * a

    @staticmethod
    def color(h, i, luces):
        """luces: {hora: peso}; los pesos suman uno"""
        c = 0
        for q, w in luces.items():
            if w > 0:
                c = c + h['c_' + q][i] * w
        return c

    def trazos(self, ojo, D, luces, bruma=None, wmax=190, valle=True, wmin=1.3):
        """→ [(registro, índices, siembra)] de lejos a cerca"""
        o = []
        if valle:
            a = MU.visibles(ojo, self.v, D, 2, wmin=wmin, wmax=80, cerca=60)
            o.append((a, a['id'], self.v))
        b = MU.visibles(ojo, self.h, D, 2, wmin=wmin, wmax=wmax, cerca=3.0, tol=1.6)
        o.append((b, b['id'], self.h))
        for r, i, h in o:
            c = self.color(h, i, luces)
            if bruma is not None:
                d = np.linalg.norm(h['Q'][i, 2].astype(np.float64) - ojo.o, axis=1)
                c = bruma(c, d)
            r['c0'] = r['c1'] = np.clip(c, 0, 252).astype(F32)
        return o


def suave(ts, vs):
    """curva que pasa por las claves sin parones: hermite monótona"""
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(np.asarray(ts, float), np.asarray(vs, float), axis=0, extrapolate=True)


def previa(la, ojos, hora, ruta, n=3):
    """vista rápida sin pintar, para buscar la cámara"""
    fig = []
    CL, CG = CU.tinta(*HORAS[hora])[0], MU.tinta(*HORAS[hora])[0]
    for o in ojos:
        w, h = 640, 360
        e = MU.Ojo.__new__(MU.Ojo)
        k = w / o.W
        e.W, e.H, e.f, e.cx, e.cy, e.o, e.M = w, h, o.f * k, o.cx * k, o.cy * k, o.o, o.M
        D = la.s.fondo(e, 1)
        jj, ii = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
        ray = np.stack([(jj - e.cx) / e.f, (e.cy - ii) / e.f, np.ones_like(jj)], -1) @ e.M.T
        ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
        p = e.o + ray * D[..., None]
        den = (p[..., 0] > CU.X0 + 2) & (p[..., 0] < CU.X1 - 2) & (p[..., 1] > CU.Y0 + 2) & (p[..., 1] < CU.Y1 - 2) & (D > 0)
        fig.append(np.where(den[..., None], la.s.muestra(CL, p[..., 0], p[..., 1]), np.where((D > 0)[..., None], MU._muestra(CG, p[..., 0], p[..., 1]), c_(60, 84, 140))))
    fig += [fig[0] * 0] * (-len(fig) % n)
    cv2.imwrite(ruta, np.clip(np.vstack([np.hstack(fig[i:i + n]) for i in range(0, len(fig), n)]), 0, 255)[..., ::-1].astype(np.uint8), [1, 88])


def filo(ojo, D, sol, u, ancho=26.0, col=(255, 224, 166), cada=.22, seed=4):
    """el sol detrás de la montaña: pinceladas de luz sobre la arista, cada una en su rumbo de brújula, para que no bailen cuando la cámara se mueve"""
    k = ojo.W / D.shape[1]
    cs, _ = cv2.findContours((cv2.GaussianBlur((D > 0).astype(F32), (0, 0), 1.0) > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    P = [c[:, 0].astype(np.float64) for c in cs if len(c) > 60]
    if not P or u <= 0:
        return None
    o = []
    for c in P:
        k0 = (c[:, 0] > 1) & (c[:, 0] < D.shape[1] - 2) & (c[:, 1] > 1) & (c[:, 1] < D.shape[0] - 2)
        c = np.stack([np.convolve(np.pad(c[:, i], 3, 'edge'), np.ones(7) / 7, 'valid') for i in (0, 1)], 1)
        v = np.stack([((c[:, 0] + .5) * k - ojo.cx) / ojo.f, (ojo.cy - (c[:, 1] + .5) * k) / ojo.f, np.ones(len(c))], 1) @ ojo.M.T
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        az = np.degrees(np.arctan2(v[:, 0], v[:, 1]))
        g = np.degrees(np.arccos(np.clip(v @ sol, -1, 1)))
        b = np.floor(az / cada).astype(int)
        i0 = 0
        for i in range(1, len(c) + 1):
            if i == len(c) or b[i] != b[i0]:
                if i - i0 >= 3 and k0[i0:i].all():
                    r = np.random.default_rng([seed, abs(int(b[i0])), i0 % 7 * 0])
                    f = u * np.exp(-(g[i0] / ancho) ** 2) * r.uniform(.3, 1.15)
                    if f > .16 and r.random() < .8:
                        j = np.linspace(i0, i - 1, 5).astype(int)
                        e = r.uniform(-1.2, 2.2)
                        o.append((c[j] * k + (0, e), r.uniform(2.6, 5.6) * (.6 + .6 * f), f, r.integers(1, 2 ** 31)))
                i0 = i
    if not o:
        return None
    f = np.clip(np.array([q[2] for q in o]), 0, 1)
    return MO.registro(np.array([q[0] for q in o]), np.array([q[1] for q in o]), np.array(col, F32) * (.45 + .55 * f)[:, None], np.array([q[3] for q in o], np.uint32), .35)
