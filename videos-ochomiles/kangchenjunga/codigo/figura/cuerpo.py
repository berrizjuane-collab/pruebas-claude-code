"""cuerpo.py — un cuerpo humano con anatomía de verdad: malla, edades, rasgos y esqueleto de MakeHuman (recursos CC0).

La malla se modela sumando «objetivos» (desplazamientos esculpidos), se posa girando huesos y se entrega en metros con z hacia arriba.
Los recursos no están en el repo: se bajan solos de https://github.com/makehumancommunity/makehuman
"""
import json
import os
import urllib.request

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('KANG_CACHE', os.path.join(AQUI, '..', '..', 'cache'))
MH = os.path.join(CACHE, 'mh')
URL = 'https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/'


def trae(ruta):
    """un recurso de MakeHuman (CC0): se baja una vez y se queda en cache/mh"""
    f = os.path.join(MH, ruta)
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        urllib.request.urlretrieve(URL + ruta, f + f'.{os.getpid()}')
        os.replace(f + f'.{os.getpid()}', f)
    return f


def _obj(ruta):
    v, uv, f, fuv, g, grupos, gi = [], [], [], [], [], [], -1
    for l in open(ruta, encoding='utf-8'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            uv.append([float(x) for x in p[1:3]])
        elif p[0] == 'g':
            if p[1] not in grupos:
                grupos.append(p[1])
            gi = grupos.index(p[1])
        elif p[0] == 'f':
            q = [c.split('/') for c in p[1:]]
            f.append([int(c[0]) - 1 for c in q])
            fuv.append([int(c[1]) - 1 if len(c) > 1 and c[1] else 0 for c in q])
            g.append(gi)
    return np.array(v), np.array(uv), f, fuv, np.array(g), grupos


def giro(eje, grados):
    e = np.asarray(eje, float)
    e = e / np.linalg.norm(e)
    a = np.radians(grados)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def lleva(a, b):
    """el giro más corto que lleva la dirección a sobre la b"""
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-9 else giro(c, np.degrees(np.arctan2(s, a @ b)))


class Cuerpo:
    """en el espacio de MakeHuman (decímetros, y arriba, mira hacia +z, su izquierda es +x); `metros()` convierte al salir"""

    def __init__(self, objetivos):
        self.V, self.uv, self.F, self.Fuv, self.G, self.grupos = _obj(trae('3dobjs/base.obj'))
        for nombre, peso in objetivos.items():
            if peso:
                self._suma(nombre, peso)
        r = json.load(open(trae('rigs/default.mhskel')))
        self.huesos = r['bones']
        J = {k: self.V[i].mean(0) for k, i in r['joints'].items()}
        self.cabeza = {b: J[d['head']] for b, d in self.huesos.items()}
        self.cola = {b: J[d['tail']] for b, d in self.huesos.items()}
        w = json.load(open(trae('rigs/default_weights.mhw')))['weights']
        self.pesos = {b: (np.array([a[0] for a in l]), np.array([a[1] for a in l])) for b, l in w.items()}
        self.orden = []
        def baja(p):
            for b, d in self.huesos.items():
                if d['parent'] == p:
                    self.orden.append(b)
                    baja(b)
        baja(None)
        self.R = {b: np.eye(3) for b in self.huesos}      # giro acumulado, en ejes del mundo
        self.t = {b: np.zeros(3) for b in self.huesos}    # x' = R x + t
        self.V0 = self.V.copy()

    def _suma(self, nombre, peso):
        for l in open(trae(f'targets/{nombre}.target'), encoding='utf-8'):
            if l[0] != '#' and l.strip():
                i, x, y, z = l.split()
                self.V[int(i)] += peso * np.array((float(x), float(y), float(z)))

    # --- pose
    def pos(self, b, cola=False):
        return self.R[b] @ (self.cola if cola else self.cabeza)[b] + self.t[b]

    def dir(self, b):
        d = self.pos(b, True) - self.pos(b)
        return d / np.linalg.norm(d)

    def gira(self, b, R):
        """gira el hueso b y todo lo que cuelga de él alrededor de su articulación, en ejes del mundo"""
        c = self.pos(b)
        cad = {b}
        for h in self.orden:
            if self.huesos[h]['parent'] in cad:
                cad.add(h)
        for h in cad:
            self.t[h] = R @ (self.t[h] - c) + c
            self.R[h] = R @ self.R[h]

    def apunta(self, b, hacia, hasta=None):
        """gira b para que la línea b→hasta mire hacia una dirección"""
        d = (self.pos(hasta) - self.pos(b)) if hasta else self.dir(b)
        self.gira(b, lleva(d, hacia))

    def tuerce(self, b, grados, hasta=None):
        self.gira(b, giro((self.pos(hasta) - self.pos(b)) if hasta else self.dir(b), grados))

    def posa(self):
        S, W = np.zeros_like(self.V0), np.zeros(len(self.V0))
        for b, (i, w) in self.pesos.items():
            S[i] += w[:, None] * (self.V0[i] @ self.R[b].T + self.t[b])
            W[i] += w
        self.V = np.where(W[:, None] > 1e-6, S / np.maximum(W, 1e-6)[:, None], self.V0)
        return self

    def tramo(self, f):
        """los vértices a una fracción f del camino entre la postura de reposo y la actual: para que la ropa se mueva con el cuerpo"""
        from scipy.spatial.transform import Rotation as Ro
        R1, t1 = self.R, self.t
        self.R, self.t = {}, {}
        for b in self.orden:
            p = self.huesos[b]['parent']
            Rp, tp, R1p = (self.R[p], self.t[p], R1[p]) if p else (np.eye(3), np.zeros(3), np.eye(3))
            L = Ro.from_rotvec(Ro.from_matrix(R1p.T @ R1[b]).as_rotvec() * f).as_matrix()
            self.R[b] = Rp @ L
            self.t[b] = Rp @ self.cabeza[b] + tp - self.R[b] @ self.cabeza[b]
        V = self.posa().V
        self.R, self.t = R1, t1
        self.posa()
        return V

    # --- salida
    @staticmethod
    def metros(V):
        V = np.asarray(V)
        return np.stack([V[..., 0], -V[..., 2], V[..., 1]], -1) * 0.1

    def caras(self, *grupos):
        ids = {self.grupos.index(g) for g in grupos}
        return [k for k, g in enumerate(self.G) if g in ids]

    def ojos(self):
        """ojos de alta resolución (córnea, iris, esclerótica), encajados sobre la malla ya posada"""
        v, uv, f, fuv, _, _ = _obj(trae('eyes/high-poly/high-poly.obj'))
        esc, filas, leyendo = {}, [], False
        for l in open(trae('eyes/high-poly/high-poly.mhclo'), encoding='utf-8'):
            p = l.split()
            if not p or p[0][0] == '#':
                continue
            if p[0] in ('x_scale', 'y_scale', 'z_scale'):
                esc['xyz'.index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
            elif p[0] == 'verts':
                leyendo = True
            elif leyendo:
                if len(p) == 9:
                    filas.append([float(x) for x in p])
                elif len(p) == 1 and p[0].lstrip('-').isdigit():
                    i = int(p[0])
                    filas.append([i, i, i, 1, 0, 0, 0, 0, 0])
                else:
                    break
        a = np.array(filas)
        idx, w, d = a[:, :3].astype(int), a[:, 3:6], a[:, 6:9]
        s = np.array([abs(self.V0[esc[k][0], k] - self.V0[esc[k][1], k]) / esc[k][2] for k in range(3)])
        P0 = (self.V0[idx] * w[..., None]).sum(1) + d * s
        out = np.empty_like(P0)
        for lado, b in ((1, 'eye.L'), (-1, 'eye.R')):
            m = P0[:, 0] * lado > 0
            out[m] = P0[m] @ self.R[b].T + self.t[b]
        return out, uv, f, fuv


def edad(anos, etnia='asian', sexo='female', musculo=0.5, peso=0.5, alto=0.5):
    """los objetivos generales de MakeHuman para una edad entre 25 y 90 años"""
    v = np.clip((anos - 25) / 65, 0, 1)
    o = {}
    for tramo, k in (('young', 1 - v), ('old', v)):
        o[f'macrodetails/{etnia}-{sexo}-{tramo}'] = k
        for m, km in (('averagemuscle', 1 - abs(musculo - .5) * 2), ('maxmuscle', max(0, musculo - .5) * 2), ('minmuscle', max(0, .5 - musculo) * 2)):
            for p, kp in (('averageweight', 1 - abs(peso - .5) * 2), ('maxweight', max(0, peso - .5) * 2), ('minweight', max(0, .5 - peso) * 2)):
                if k * km * kp > 0:
                    o[f'macrodetails/universal-{sexo}-{tramo}-{m}-{p}'] = k * km * kp
                    if alto != .5:
                        h = 'maxheight' if alto > .5 else 'minheight'
                        o[f'macrodetails/height/{sexo}-{tramo}-{m}-{p}-{h}'] = k * km * kp * abs(alto - .5) * 2
    return o


def curva_dedos(c, lado, dedos):
    """flexiona los dedos 2–5 hacia la palma: {dedo: (nudillo, media, punta, separación)} en grados"""
    s = '.' + lado
    a, b = c.pos('metacarpal1' + s, True), c.pos('metacarpal4' + s, True)      # nudillos del índice y del meñique
    m = c.pos('wrist' + s)
    palma = np.cross(b - m, a - m) * (1 if lado == 'L' else -1)                # normal que sale por la palma (del lado del pulgar, no de los nudillos)
    palma /= np.linalg.norm(palma)
    for d, (k1, k2, k3, sep) in dedos.items():
        if sep:
            c.gira(f'finger{d}-1{s}', giro(palma, -sep * (1 if lado == 'L' else -1)))
        for f, k in zip((1, 2, 3), (k1, k2, k3)):
            h = f'finger{d}-{f}{s}'
            eje = np.cross(c.dir(h), palma) if f == 1 else eje0
            if f == 1:
                eje0 = eje / np.linalg.norm(eje)
            c.gira(h, giro(eje0, k))
    return palma


def pinza(c, lado, indice=(44, 56, 28), corazon=(8, 2, 0), hueco=0.06, pulgar=(15, 18)):
    """pinza de precisión: busca a la vez la flexión del índice y la postura del pulgar para que las yemas se encuentren"""
    from scipy.optimize import minimize
    s = '.' + lado
    R0, t0 = dict(c.R), dict(c.t)
    pal = normal_palma(c, lado)
    d1 = c.dir('finger1-1' + s)
    e2 = pal
    e1 = np.cross(d1, pal)
    e1 /= np.linalg.norm(e1)

    def pon(x, todo=False):
        c.R, c.t = dict(R0), dict(t0)
        curva_dedos(c, lado, {2: (*x[:3], 0), **({3: (x[0] + corazon[0], x[1] + corazon[1], x[2] + corazon[2], 0)} if todo else {})})
        c.gira('finger1-1' + s, giro(d1, x[7]) @ giro(e1, x[3]) @ giro(e2, x[4]))
        eje = c.R['finger1-1' + s] @ np.linalg.inv(R0['finger1-1' + s]) @ np.cross(d1, np.cross(pal, d1) * (1 if lado == 'L' else -1))
        eje /= np.linalg.norm(eje)
        c.gira('finger1-2' + s, giro(eje, x[5]))
        c.gira('finger1-3' + s, giro(eje, x[6]))
        return c.pos('finger1-3' + s, True) - c.pos('finger2-3' + s, True)
    ref = np.array((*indice, 0, 0, *pulgar, 0), float)
    ancho = np.array((12, 14, 10, 25, 25, 15, 15, 25), float)

    def coste(x):
        h = pon(x)
        frente = c.dir('finger1-3' + s) @ c.dir('finger2-3' + s)               # las yemas se miran: falanges cruzadas, no paralelas
        return 400 * (np.linalg.norm(h) - hueco) ** 2 + 0.35 * (((x - ref) / ancho) ** 2).sum() + 1.5 * (frente - 0.2) ** 2
    r = min((minimize(coste, ref + np.array((0, 0, 0, a, b, 0, 0, 0)), method='Powell', options=dict(maxiter=12)) for a in (-20, 20) for b in (-20, 20)), key=lambda q: q.fun)
    pon(r.x, True)
    return np.linalg.norm(c.pos('finger1-3' + s, True) - c.pos('finger2-3' + s, True)), r.x.round(0)


def normal_palma(c, lado):
    s = '.' + lado
    m = c.pos('wrist' + s)
    n = np.cross(c.pos('metacarpal4' + s, True) - m, c.pos('metacarpal1' + s, True) - m) * (1 if lado == 'L' else -1)
    return n / np.linalg.norm(n)


def alcanza(c, lado, muneca, codo, mano, palma):
    """cinemática inversa del brazo: la muñeca a un punto, el codo hacia una dirección, la mano apuntando y la palma mirando a donde se diga"""
    s = '.' + lado
    H, E, M = (c.pos(b + s) for b in ('upperarm01', 'lowerarm01', 'wrist'))
    a, b = np.linalg.norm(E - H), np.linalg.norm(M - E)
    v = np.asarray(muneca, float) - H
    d = np.clip(np.linalg.norm(v), abs(a - b) * 1.02, (a + b) * 0.995)
    v /= np.linalg.norm(v)
    p = np.asarray(codo, float) - v * (np.asarray(codo, float) @ v)
    p /= np.linalg.norm(p)
    cs = (a * a + d * d - b * b) / (2 * a * d)
    E2 = H + a * (v * cs + p * np.sqrt(max(0, 1 - cs * cs)))
    c.apunta('upperarm01' + s, E2 - H, 'lowerarm01' + s)
    c.apunta('lowerarm01' + s, H + v * d - E2, 'wrist' + s)

    def ang(eje, x, y):
        eje = eje / np.linalg.norm(eje)
        x, y = x - eje * (x @ eje), y - eje * (y @ eje)
        return np.degrees(np.arctan2(np.cross(x, y) @ eje, x @ y))
    for _ in range(3):                                                       # el antebrazo prona o supina; la muñeca remata
        eje = c.pos('wrist' + s) - c.pos('lowerarm01' + s)
        t = ang(eje, normal_palma(c, lado), np.asarray(palma, float))
        c.gira('lowerarm01' + s, giro(eje, t * 0.25))
        c.gira('lowerarm02' + s, giro(eje, t * 0.5))
        c.gira('wrist' + s, giro(eje, t * 0.25))
        c.apunta('wrist' + s, mano, 'finger3-1' + s)
    return np.linalg.norm(c.pos('wrist' + s) - muneca)


def pisa(c, lado, tobillo, rodilla, pie):
    """lo mismo para la pierna: el tobillo a un punto, la rodilla hacia una dirección, el pie apuntando"""
    s = '.' + lado
    H, R, T = c.pos('upperleg01' + s), c.pos('lowerleg01' + s), c.pos('foot' + s)
    a, b = np.linalg.norm(R - H), np.linalg.norm(T - R)
    v = np.asarray(tobillo, float) - H
    d = np.clip(np.linalg.norm(v), abs(a - b) * 1.05, (a + b) * 0.995)
    v /= np.linalg.norm(v)
    p = np.asarray(rodilla, float) - v * (np.asarray(rodilla, float) @ v)
    p /= np.linalg.norm(p)
    cs = (a * a + d * d - b * b) / (2 * a * d)
    R2 = H + a * (v * cs + p * np.sqrt(max(0, 1 - cs * cs)))
    c.apunta('upperleg01' + s, R2 - H, 'lowerleg01' + s)
    c.apunta('lowerleg01' + s, H + v * d - R2, 'foot' + s)
    c.apunta('foot' + s, pie)
    return np.linalg.norm(c.pos('foot' + s) - tobillo)
