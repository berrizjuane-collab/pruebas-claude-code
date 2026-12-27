"""alpinista.py — las gafas de glaciar y la tela ya simulada. Viene de videos-ochomiles/annapurna/."""
import ropa as HZ
from gente import *

QUIEN = {}                                                 # quién es cada cual: formas del cuerpo y colores


def lee_tela(ruta):
    d = np.load(ruta, allow_pickle=True)
    P = d['P']
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, f)) for f in d['F']], d['R']


def gafas(c, sube=0.0, idx=4):
    """gafas de glaciar: dos cristales redondos, orejeras de cuero y una goma. sube: 0 en los ojos, 1 sobre el gorro"""
    dy, dz, inc = 0.078 * sube, 0.000 * sube, -24 * sube
    R = rot((1, 0, 0), inc)
    ex = ojo_ref(c)[0]
    P = lambda q: en_cabeza(c, np.asarray(q) @ R.T + (0, dy, dz))
    par, cr = [], []
    t = np.linspace(0, 2 * np.pi, 41)[:-1]
    for s in (-1, 1):
        G = rot((0, 1, 0), 14 * s)
        ce = np.array((s * (ex + 0.002), -0.002, 0.034))
        ar = np.c_[0.0245 * np.cos(t), 0.0245 * np.sin(t), 0 * t] @ G.T + ce
        par.append(K.tubo(P(np.vstack([ar, ar[:2]])), 0.0026, 8, False))
        cr.append((P(np.vstack([ar, ce + G @ (0, 0, 0.004)])), [[i, (i + 1) % 40, 40] for i in range(40)]))
        # la orejera: del aro a la sien
        a2 = np.c_[0.0245 * np.cos(t), 0.0245 * np.sin(t), 0 * t] @ G.T + ce
        b2 = np.c_[0.026 * np.cos(t), 0.024 * np.sin(t), 0 * t - 0.022 - 0.012 * np.cos(t) * s] @ G.T + ce
        par.append((P(np.vstack([a2, b2])), [[i, (i + 1) % 40, 40 + (i + 1) % 40, 40 + i] for i in range(40)]))
    par.append(K.tubo(P([(-0.012, 0.002, 0.036), (0, 0.006, 0.040), (0.012, 0.002, 0.036)]), 0.0025, 8))
    # la goma, alrededor del cráneo
    a = np.linspace(-np.pi * 0.36, -np.pi * 1.64, 40)
    g = np.c_[0.093 * np.cos(a + np.pi / 2) * -1, 0.004 + 0.02 * (1 - np.abs(np.linspace(-1, 1, 40))), -0.070 + 0.105 * np.sin(a + np.pi / 2)]
    V, F = K.une(par)
    if sube:
        e = ojo_ref(c)
        ce_, az = np.array((0, 0.045, -0.075)), np.linspace(0.32, 2 * np.pi - 0.32, 60)
        go = ce_ + np.c_[0.0985 * np.sin(az), 0.018 * np.cos(az) + 0.004, 0.119 * np.cos(az)]
        go = np.concatenate([go + (0, .0058, 0), go - (0, .0058, 0)])
        o = nueva('goma', bl(en_cabeza(c, go)), [[i, i + 1, 61 + i, 60 + i] for i in range(59)])
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.0018
        K.pon(o, K.material('goma', (0.05, 0.045, 0.045), 0.8, brillo=0.1), idx)
    o = nueva('montura', bl(V), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.0015
    K.pon(o, K.material('cuero3', (0.10, 0.055, 0.03), 0.5, brillo=0.4, relieve=((200, 0.001),)), idx)
    V, F = K.une(cr)
    K.pon(nueva('cristal', bl(V), F), K.material('cristal', (0.012, 0.016, 0.016), 0.08, brillo=0.9), idx)


def mochila(c, tela, baja=0.0):
    """a la espalda: sigue a la columna, y las correas descansan sobre el anorak"""
    b = 'spine03'
    esp = c.V[(np.abs(c.V[:, 0]) < 0.05) & (np.abs(c.V[:, 1] - 0.36) < 0.06)][:, 2].min()
    q = np.array((0, 0.150 - baja, esp - 0.128))
    R, T = c.Rg[b], c.Tg[b] + c.raiz
    K.mochila(q @ R.T + T, R @ rot((0, 1, 0), 180))
    V, F, _ = lee_tela(tela)
    cue = K.material('correas', (0.20, 0.115, 0.055), 0.65, brillo=0.3, relieve=((150, 0.002),), tinte=0.3)
    for s in (-1, 1):
        P = np.array([(.075, .56, esp - .02), (.092, .64, -.03), (.098, .645, .03), (.105, .58, .10), (.120, .46, .125), (.150, .34, .09), (.150, .27, .0), (.12, .22, esp - .02)]) * (s, 1, 1)
        P = suaviza(P, 8) @ c.Rg['spine02'].T + c.Tg['spine02'] + c.raiz
        P = pega(c, V, F, None, P, 0.010, 6)
        for k in range(6):
            P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
        P = pega(c, V, F, None, P, 0.006, 3)
        t = np.gradient(P, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        from scipy.spatial import cKDTree
        N = normales(V, F)[cKDTree(V).query(P)[1]]
        w = np.cross(t, N)
        w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-9
        for k in range(3):
            w[1:-1] = (w[1:-1] + w[:-2] + w[2:]) / 3
        W_ = np.concatenate([P - 0.017 * w, P + 0.017 * w])
        n = len(P)
        o = nueva('tirante', bl(W_), [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)])
        o.modifiers.new('g', 'SOLIDIFY').thickness = 0.005
        K.pon(o, cue, 5)


