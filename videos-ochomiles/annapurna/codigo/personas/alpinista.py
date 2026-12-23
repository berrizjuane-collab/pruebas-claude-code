"""alpinista.py — dos hombres de 1950 y su equipo: la ropa se cose en la pose de cada escena, y cada pieza se apoya en la de abajo.

Interpretaciones, no retratos: ni las caras ni los colores salen de fotografías.
"""
import herzog as HZ
from gente import *

CARA = 'expression/units/caucasian/'
QUIEN = dict(
    herzog=dict(formas=dict(HZ.FORMAS, **{CARA + 'mouth-open': 0.25}), anorak=(0.50, 0.275, 0.075), pantalon=(0.105, 0.115, 0.150), gorro=(0.33, 0.045, 0.055), bufanda=(0.38, 0.33, 0.27), guante=(0.42, 0.20, 0.075)),
    lachenal=dict(formas={'macrodetails/caucasian-male-young': 0.95, 'macrodetails/caucasian-male-old': 0.05, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0.5,
                          'macrodetails/universal-male-young-averagemuscle-minweight': 0.5, CARA + 'mouth-open': 0.55, CARA + 'eyebrows-left-inner-up': 0.6, CARA + 'eyebrows-right-inner-up': 0.6,
                          'nose/nose-hump-incr': 0.2, 'cheek/l-cheek-volume-decr': 0.7},
                  anorak=(0.115, 0.190, 0.245), pantalon=(0.215, 0.165, 0.105), gorro=(0.58, 0.50, 0.36), bufanda=(0.42, 0.12, 0.07), guante=(0.30, 0.27, 0.22)))


def lee_tela(ruta):
    d = np.load(ruta, allow_pickle=True)
    P = d['P']
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, f)) for f in d['F']], d['R']


def guante_puesto(c, l, color, idx=4):
    """la manopla de cuero sobre la mano ya posada, con su puño por encima de la manga"""
    sg = 1 if l == 'L' else -1
    ce, w = c.cab[f'wrist.{l}'], c.W
    fb = [f for f in c.G['body'] if all(c.V[i, 0] * sg > 0.462 for i in f)]
    i, F = recorta(c.V, fb, np.zeros(len(c.V), bool))
    P = c.piel(i)
    P = P + 0.0065 * normales(P, F)
    m = c.cab[f'finger3-1.{l}']
    e1 = (m - ce) / np.linalg.norm(m - ce)
    an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']
    an = an - e1 * (an @ e1)
    an /= np.linalg.norm(an)
    e3 = np.cross(e1, an)
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    k = []
    for z, rx, ry in ((0.020, .040, .031), (-0.012, .043, .036), (-0.040, .048, .042), (-0.070, .053, .048), (-0.076, .054, .049), (-0.076, .049, .044), (-0.040, .046, .040), (0.010, .033, .025)):
        q = ce + e1 * z + np.outer(rx * np.cos(a) * (1 + .05 * np.sin(3 * a + z * 60)), an) + np.outer(ry * np.sin(a) * (1 + .06 * np.sin(2 * a + 1)), e3)
        k.append(q)
    q = np.concatenate(k) @ c.Rg[f'wrist.{l}'].T + c.Tg[f'wrist.{l}'] + c.raiz
    V, F = K.une([(P, F), (q, [[i * 32 + j, i * 32 + (j + 1) % 32, (i + 1) * 32 + (j + 1) % 32, (i + 1) * 32 + j] for i in range(7) for j in range(32)])])
    o = nueva('guante', V, F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = 0.004
    o = K.remalla(o, 0.0040, 5)
    o.data.vertices.foreach_set('co', bl(K.puntos(o)).astype(np.float32).ravel())
    return K.pon(o, K.material('guante', color, 0.62, brillo=0.32, relieve=((130, 0.002), (45, 0.004)), tinte=0.25), idx)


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


def cosido(c, p, r, nombre, cual):
    HZ.TELA = f'../../cache/{nombre}_%s.npz'
    HZ.cose(c, p, r, cual)


def cuello(c, tela, m):
    """la capucha recogida alrededor del cuello: rellena la boca del anorak, que al encorvarse se abre"""
    from collections import Counter
    P, F, R = lee_tela(tela)
    n = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f)))
    b = np.unique([k for k, v in n.items() if v == 1])
    b = b[(R[b, 1] > 0.60) & (np.abs(R[b, 0]) < 0.16)]
    a = np.arctan2(R[b, 0], R[b, 2] - R[b, 2].mean())
    t = np.linspace(-np.pi, np.pi, 73)[:-1]
    L = np.array([np.average(P[b], 0, np.exp(-(np.angle(np.exp(1j * (a - x))) / 0.14) ** 2) + 1e-9) for x in t])
    ce = c.punto('neck01')
    eje = c.punto('neck02') - ce
    eje /= np.linalg.norm(eje)
    par = []
    for k, (cierra, sube, g) in enumerate(((0.02, 0.004, 0.022), (0.20, 0.014, 0.026), (0.38, 0.020, 0.024))):
        q = L + (ce + 0.03 * eje - L) * cierra + eje * (sube + 0.006 * np.sin(3 * t + k * 2)[:, None])
        par.append(K.tubo(np.vstack([q, q[:1]]), g * (1 + 0.16 * np.sin(7 * np.linspace(0, 6.28, 73) + k) + 0.10 * np.sin(11 * np.linspace(0, 6.28, 73) + 3 * k)), 12, False))
    V, F = K.une(par)
    K.pon(nueva('cuello', bl(V), F), m, 2, 1)


def asentada(c, p, r, nombre, cual, cuadros=22, sosten=0.30, encoge=0.07):
    """para posturas muy plegadas (sentado, encogido): la prenda nace ya en la pose y solo se asienta; no puede engancharse por el camino"""
    m = HZ.corta(c, p, r, cual, [1.0])
    vacia()
    V, F, P, pin = m[cual]
    o = nueva(cual, bl(P[0]), F)
    cu = nueva('cuerpo', bl(m['cuerpo'][2][0]), m['cuerpo'][1])
    cu.modifiers.new('c', 'COLLISION')
    cu.collision.thickness_outer, cu.collision.cloth_friction = 0.003, 8
    k = tela(o, np.maximum(pin, sosten), masa=0.30, tenso=12, dobla=0.12, crece=encoge, fin=cuadros, calidad=6, choque=0.004, propio=0)
    k.settings.pin_stiffness = 0.35
    simula(cuadros)
    np.savez(f'../../cache/{nombre}_{cual}.npz', P=resultado(o), F=np.array(F), R=V)
    print('tela', nombre, cual, flush=True)


def viste_a(c, quien, nombre, mira=None, baja=0.0, capucha=False, gaf=None, guantes=True, bulto=True, frio=0.5, bufanda=True, botas=True, crampones=True):
    """de la piel hacia fuera. c ya posado"""
    q = QUIEN[quien]
    ta = f'../../cache/{nombre}_%s.npz'
    zona = lambda V: ((V[:, 1] > 0.625) & (np.abs(V[:, 0]) < 0.085)) | (np.abs(V[:, 0]) > (0.41 if not guantes else 9))
    _, malla = piel(c, 'clara', zona, frio=frio, barba=0.65)
    abajo = lambda v: np.c_[np.sign(v[:, 0]) * 0.18, np.full(len(v), -1.0), np.full(len(v), 0.25)]
    pe = (0.075, 0.042, 0.024) if quien == 'herzog' else (0.050, 0.030, 0.020)
    K.pelo('barba', c, malla, K.barba, 1.5e6, 0.0062, abajo, 0.00008, pe, 1, 0.45)
    cejas(c, malla, tuple(0.65 * x for x in pe))
    ojos(c, mira, baja)
    if capucha:
        an = K.material('capucha', q['anorak'], 0.78, brillo=0.2, relieve=((700, 0.0005), (55, 0.0035)), tinte=0.16)
        casquete(c, K.material('gorro', q['gorro'], 0.95, brillo=0.1, relieve=((380, 0.0016), (90, 0.0025)), tinte=0.22, pelusa=0.4), 2, baja=-0.30, frente=0.62, holgura=0.007, canal=0.0014)
        casquete(c, an, 2, baja=-0.95, frente=1.50, holgura=0.024, pliegue=0.0035, seed=5, bulto=lambda az, el: 0.012 * np.exp(-((el - 0.2) / 0.5) ** 2) * max(0, -np.cos(az)))
    else:
        o = K.gorro(c)
        o.data.materials.clear()
        o.data.materials.append(K.material('gorro', q['gorro'], 0.95, brillo=0.1, relieve=((380, 0.0016), (90, 0.0025)), tinte=0.22, pelusa=0.4))
    if bufanda:
        o = K.bufanda(c)
        o.data.materials.clear()
        o.data.materials.append(K.material('bufanda', q['bufanda'], 0.95, brillo=0.1, relieve=((420, 0.0016), (70, 0.003)), tinte=0.2, pelusa=0.4))
    if gaf is not None:
        gafas(c, gaf)
    cuello(c, ta % 'anorak', K.material('cuello', q['anorak'], 0.78, brillo=0.2, relieve=((700, 0.0005), (55, 0.0035)), tinte=0.16))
    viste(ta % 'anorak', K.material('anorak', q['anorak'], 0.78, brillo=0.22, relieve=((700, 0.0005), (55, 0.0035)), tinte=0.16), 2)
    viste(ta % 'pantalon', K.material('pantalon', q['pantalon'], 0.9, brillo=0.12, relieve=((600, 0.0008), (60, 0.003)), tinte=0.2, pelusa=0.3), 3)
    if botas:
        K.bota(c, 'L'), K.bota(c, 'R')
    if guantes:
        guante_puesto(c, 'L', q['guante']), guante_puesto(c, 'R', q['guante'])
    if bulto:
        mochila(c, ta % 'anorak')
    return malla
