"""elenco.py — la gente y los animales, ya pintados, listos para salir a escena.

`actor` carga a alguien con sus claves. `Cinta` guarda, trazo a trazo, cada fotograma de un paso (o de un gesto corto): se pinta una vez y luego se pone
donde haga falta, del tamaño que haga falta, del derecho o en el agua.
"""
import glob
import json
import os

import cv2
import numpy as np
from scipy.spatial import cKDTree

import andar as AN
import mirada as MI
import motor as MO
import piel as PI
import raster as RA
from base import F32, blur, mix, smooth

TO = MO.CACHE + 'tomas/'
c_ = lambda *a: np.array(a, F32)
CLAVE = dict(khata=dict(cerca=True, expo=1.12, finos=(1, 2, 7)), orilla=dict(esc=.62, expo=1.10, finos=(1, 2), cara=.8, aprieta=.6), camina=dict(esc=.60, expo=1.10, cara=.8, aprieta=.6), yak_orilla=dict(esc=.62, expo=1.15, finos=(4,)), yak_anda=dict(esc=.62, expo=1.15, finos=(4,)), yak_anda2=dict(esc=.62, expo=1.15, finos=(4,)))
OJOS = dict(khata=dict(iris=(70, 44, 30), remate=True))


def tiempos(cual, k):
    """los instantes que hay en el disco → {t: ruta} de las mallas y de las claves pintadas"""
    f = lambda e: {int(os.path.basename(r)[len(cual) + 1:].split('.')[0].split('_')[0]) / k: r[:-len(e)] for r in glob.glob(f'{TO}{cual}_[0-9]*{e}') if not r.endswith('_t.npz') and '_.exr' not in r}
    return f('.npz'), f('.exr')


def prepara(cual, k=1000):
    """pinta las claves que falten"""
    ma, co = tiempos(cual, k)
    for t, r in sorted(co.items()):
        if not os.path.exists(r + '_t.npz'):
            AN.clave(r, **CLAVE.get(cual, dict(esc=.60, expo=1.10, finos=(1,))))
    return ma, co


def espalda(cajon):
    """el cuerpo y la ropa se simulan aparte, y en algún paso la piel de la espalda asoma por detrás del cuello: esa piel pasa a ser tela"""
    m = next(iter(cajon.values()))[0]
    no = [n[0] for n in json.loads(str(m['noms']))]
    if 'anorak' not in no:
        return cajon
    V, F, I = RA.cuerpo(m['V']), m['F'], m['I']
    c, f = V[F].mean(1), I == no.index('piel')
    top = c[f][:, 1].max()
    cab = c[f & (c[:, 1] > top - .22)].mean(0)
    e = (V[np.unique(F[np.isin(I, [no.index(n) for n in no if n.startswith('ojo')])])].mean(0) - cab) * (1, 0, 1)
    de, ho = (c - cab) @ (e / np.linalg.norm(e)), top - c[:, 1]                # cuánto por delante de la cabeza y cuánto por debajo de la coronilla
    q = f & ((ho > .20) & (de < -.055) | (ho > .255) & (de < -.02))
    if max(q[z['tri'][:, 2]].sum() for _, z in cajon.values()) < 40:             # unas pocas son la nuca
        return cajon
    o = {}
    for t, (m, z) in cajon.items():
        s = ~q[z['tri'][:, 2]]
        o[t] = dict(m, I=np.where(q, no.index('anorak'), m['I']).astype(m['I'].dtype)), {k: v[s] if np.ndim(v) else v for k, v in z.items()}
    return o


def limpia_filos(cajon, tapan=('seda', 'mano'), r=5, lejos=70.0):
    """donde la seda pasa por delante de la ropa, la pincelada de al lado se tomó con algo del color ajeno (y la del filo de la seda, con algo de ropa). Quieta no se
    nota; en cuanto la seda se mueve, queda su contorno punteado. A cada una se le quita la parte de color que no es suya"""
    o = {}
    for t, (m, z) in cajon.items():
        c = json.loads(str(m['cam']))
        cam = RA.CamaraB(c['W'], c['H'], c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))
        V, F, I = RA.cuerpo(m['V']).astype(F32), m['F'], m['I']
        no = [x[0].split('.')[0] for x in json.loads(str(m['noms']))]
        T = RA.traza(cam, V, F)[1]
        delante = np.isin(I, [i for i, x in enumerate(no) if x in tapan])
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        de = np.where(T >= 0, delante[T], False)
        cerca = {True: cv2.dilate(((T >= 0) & ~de).astype(np.uint8), k) > 0, False: cv2.dilate(de.astype(np.uint8), k) > 0}      # el filo: de la seda hacia dentro y de la ropa hacia fuera
        P = cam.pon((V[F[z['tri']]] * z['bar'][..., None]).sum(2))[..., :2]
        x, y = np.clip(P[..., 0].astype(int), 0, cam.W - 1), np.clip(P[..., 1].astype(int), 0, cam.H - 1)
        p, q = P[:, PI.N // 2], z['tri'][:, PI.N // 2]
        su = delante[q]
        en = np.where(su, cerca[True][y, x].any(1), cerca[False][y, x].any(1))
        g = np.unique(np.array(no), return_inverse=True)[1][I[q]]
        col = z['col'].astype(F32).copy()
        limpias = ~en
        en &= ~np.isin(I[q], [i for i, x in enumerate(no) if x == 'mano'])      # a los dedos no: esa luz es suya
        for h in np.unique(g[en]):
            i, s_ = np.nonzero(en & (g == h))[0], np.nonzero(limpias & (g == h))[0]
            a_ = np.nonzero(limpias & (su != su[i[0]]))[0]                       # las del otro lado del filo
            if len(s_) < 8 or len(a_) < 8:
                continue
            (d1, j1), (d2, j2) = cKDTree(p[s_]).query(p[i], k=8), cKDTree(p[a_]).query(p[i], k=8)
            suyo, ajeno = np.median(col[s_][j1], 1), np.median(col[a_][j2], 1)
            v = ajeno - suyo
            m2 = (v * v).sum(1)
            al = ((col[i] - suyo) * v).sum(1) / np.maximum(m2, 1)
            u = (d1[:, 0] < lejos) & (d2[:, 0] < lejos) & (m2 > 40 ** 2) & (al > .15)
            resto = (col[i] - suyo - al[:, None] * v) * (1 - .8 * np.clip(al, 0, 1))[:, None]
            col[i[u]] = np.clip(suyo + resto, 0, 255)[u]
        o[t] = m, dict(z, col=col.astype(z['col'].dtype))
    return o


def actor(cual, k=1000, fila=None, ciclo=0.0, avance=(0, 0, 0)):
    """→ Banda (con mallas intermedias) y cámara con la que se tomó. fila: [(t, t de la clave)] si alguna se repite; ciclo: lo que dura, si es un paso que se repite"""
    ma, co = prepara(cual, k)
    cajon = {}
    for t, r in sorted(co.items()):
        m, z = AN.lee(r)
        if cual in OJOS:
            z['col'], z['w'] = MI.ojos(m, z, z['col'], **OJOS[cual])
        cajon[t] = (m, z)
    cajon = espalda(cajon)
    if cual == 'khata':
        cajon = limpia_filos(cajon)
    n0 = len(next(iter(cajon.values()))[0]['V'])
    finas = [(t, RA.cuerpo(np.load(r + '.npz')['V']).astype(F32)) for t, r in sorted(ma.items())]
    malas = [t for t, v in finas if len(v) != n0]
    if malas:
        print(cual, 'mallas que no casan:', malas)
        finas = [f for f in finas if len(f[1]) == n0]
    cl = sorted(cajon)
    if ciclo:                                                                   # un paso que se repite: se cierra (la tela no vuelve exactamente a su sitio) y se encadena
        T0 = min(cl)
        av = c_(*avance)
        V0, V1 = dict(finas)[T0], dict(finas).get(round(T0 + ciclo, 4))
        D = (V1 - V0 - av) if V1 is not None else 0
        finas = [(t, v - D * F32((t - T0) / ciclo)) for t, v in finas if T0 - 1e-6 <= t < T0 + ciclo - 1e-6]
        finas = [(t + j * ciclo, v + av * F32(j)) for j in (-1, 0, 1, 2) for t, v in finas]
        fila = [(t + j * ciclo, t) for j in (-1, 0, 1, 2) for t in cl]
    fila = fila or [(t, t) for t in cl]
    A = AN.Banda(cajon, fila, finas if len(finas) > 1 else None)
    c = json.loads(str(next(iter(cajon.values()))[0]['cam']))
    return A, RA.CamaraB(c['W'], c['H'], c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))


CAMPOS = ('w0', 'w1', 'c0', 'c1', 'sem', 'seco', 'fase')


class Cinta:
    """los trazos de cada fotograma. ts: instantes; sigue(t): píxel (de la toma) que hace de pie de la figura en ese instante"""

    def __init__(self, cual, ts, sigue=None, nombre=None, k=1000, ciclo=0.0, hace=True, **op):
        f = f'{MO.CACHE}cinta_{nombre or cual}.npz'
        if not os.path.exists(f):
            A, cam = actor(cual, k, ciclo=ciclo, **op)
            P, ini, cnt, de, X, pie, pz = [], [], [], [0], {c: [] for c in CAMPOS}, [], []
            np_ = 0
            for t in ts:
                R, V, Z = A.en(float(t), cam)
                g = sigue(t, A, cam, V)
                pie.append(g)
                P.append((R['P'] - np.asarray(g, F32)).astype(np.float16 if False else F32))
                ini.append(R['ini'] + np_); cnt.append(R['cnt'])
                np_ += len(R['P'])
                de.append(de[-1] + len(R['cnt']))
                for c in CAMPOS:
                    X[c].append(R[c] if c != 'fase' else np.ones(len(R['cnt']), np.uint8))
                pz.append(R['pieza'].astype(np.int16))
            noms = json.dumps(A.noms)
            np.savez(f, P=np.concatenate(P).astype(np.float32), ini=np.concatenate(ini), cnt=np.concatenate(cnt), de=np.array(de), pie=np.array(pie, F32), pieza=np.concatenate(pz), noms=noms, **{c: np.concatenate(v) for c, v in X.items()})
            print('cinta', nombre or cual, len(ts), 'fotogramas,', de[-1] // len(ts), 'trazos cada uno', flush=True)
        d = np.load(f)
        self.d = {q: d[q] for q in d.files}
        self.n = len(self.d['de']) - 1
        self.noms = json.loads(str(self.d['noms']))

    def en(self, i, x, y, esc=1.0, espejo=False, tinte=None, fino=1.0):
        """el fotograma i con el pie en (x, y). espejo: mira hacia el otro lado; tinte: función de los colores (n, 3), piezas → colores"""
        d = self.d
        i = int(i) % self.n
        a, b = d['de'][i], d['de'][i + 1]
        p0, p1 = d['ini'][a], d['ini'][b - 1] + d['cnt'][b - 1]
        P = d['P'][p0:p1] * esc
        if espejo:
            P = P * c_(-1, 1)
        P = P + c_(x, y)
        R = dict(P=P.astype(F32), ini=(d['ini'][a:b] - p0).astype(np.int64), cnt=d['cnt'][a:b], tipo=np.zeros(b - a, np.uint8), masc=np.zeros(b - a, np.int8))
        for c in CAMPOS:
            R[c] = d[c][a:b].copy()
        R['w0'], R['w1'] = R['w0'] * esc * fino, R['w1'] * esc * fino
        if tinte is not None:
            R['c0'], R['c1'] = tinte(R['c0'], d['pieza'][a:b]), tinte(R['c1'], d['pieza'][a:b])
        return R


BASICOS = ('P', 'ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')


def tez(c, g=.62, t=(1.22, 1.04, .92)):
    """la cara de quien anda contra el sol sale casi negra: se le devuelve la luz que rebota en la nieve"""
    return np.clip(255 * (np.clip(c, 0, 255) / 255) ** g * c_(*t), 0, 255).astype(F32)


def limpio(R):
    return {k: R[k] for k in BASICOS}


class Figura:
    """alguien plantado en un sitio de la pantalla. esc: aumento sobre su toma"""

    def __init__(self, cual, esc, **op):
        self.A, self.cam = actor(cual, **op)
        self.esc = esc
        self.o = self.cam.pon(np.zeros((1, 3), F32))[0, :2]

    def en(self, t, x, y=542.0, esc=1.0, pie=None):
        """pie: dónde pisa en su mundo (x, z), si no está en el cero"""
        R, _, _ = self.A.en(float(t), self.cam)
        o = self.o if pie is None else self.cam.pon(np.array([[pie[0], 0.0, pie[1]]], F32))[0, :2]
        e = self.esc * esc
        return limpio(dict(R, P=((R['P'] - o) * e + c_(x, y)).astype(F32), w0=R['w0'] * e, w1=R['w1'] * e))


def crece(R, u, tramo=.12):
    """una figura a medio pintar, en el orden del pintor. u: 0 nada, 1 entera → registro y avance de cada pincelada"""
    n = len(R['cnt'])
    p = np.clip((u * (1 + tramo) - np.arange(n) / n) / tramo, 0, 1).astype(F32)
    j = np.nonzero(p > 0)[0]
    return MO.toma(R, j), p[j]


def al_agua(R, t, y0=540.0, viento=1.0, azul=(16, 44, 104), k=.42, corre=1.0):
    """los mismos trazos, en el agua: del revés, movidos por la ola y más azules cuanto más hondo"""
    import agua as AG
    P = R['P'].copy()
    d = np.maximum(y0 - P[:, 1], 0)
    P[:, 1] = y0 + d
    ox, oy, _ = AG.onda(P[:, 0], d.astype(F32), t, viento)
    P[:, 0] += ox * corre * 1.4
    P[:, 1] = np.maximum(P[:, 1] - oy * corre * .8, y0 - 2)
    o = dict(R, P=P.astype(F32))
    h = np.repeat(0, 0)
    m = d[(R['ini'] + R['cnt'] // 2).astype(int)]
    q = np.clip(k * (.75 + .9 * m / 540), 0, .92)[:, None].astype(F32)
    for c in ('c0', 'c1'):
        o[c] = (R[c] * c_(.84, .90, .98) * (1 - q) + c_(*azul) * q).astype(F32)
    return o


def paso(L, T, rumbo=90.0, x0=0.0, z0=0.0):
    """dónde pisa quien anda a paso constante: avanza en línea recta, sin que los pies resbalen"""
    a = np.radians(rumbo)
    return lambda t, A, cam, V: cam.pon(np.array([[x0 + np.sin(a) * L * t / T, 0.0, z0 + np.cos(a) * L * t / T]], F32))[0, :2]


def anda(cual, L, T, rumbo=90.0, fps=30):
    """la cinta de un caminante: dos pasos enteros, un fotograma de película cada una"""
    n = int(round(2 * T * fps))
    a = np.radians(rumbo)
    t0 = {1.4: 2.8, .7: 1.4, .9: 1.8}[T]
    return Cinta(cual, t0 + np.arange(n) / fps, paso(L, T, rumbo), ciclo=2 * T, avance=(np.sin(a) * 2 * L, 0, np.cos(a) * 2 * L))
