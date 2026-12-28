"""montanero.py — manoplas, guantes, polainas, gafas de ventisca y el piolet de aluminio. Viene de videos-ochomiles/manaslu/."""

from comun import *


# ---------------------------------------------------------------- la marcha


# ---------------------------------------------------------------- la tela
# ---------------------------------------------------------------- piezas rígidas que acompañan a un hueso
_MANO = {}


def manopla(c, l, m, idx=4, largo=1.0):
    """manopla grande: se modela una vez con el puño cerrado y después sigue a la muñeca y al antebrazo"""
    k = (c.nombre, l)
    if k not in _MANO:
        import copy
        q = copy.copy(c)
        p = {}
        mano(q, p, l, (46, 52, 30), pulgar=(16, 18, 14))
        q.posa(p)
        sg = 1 if l == 'L' else -1
        ce = c.cab[f'wrist.{l}']
        e = c.cab[f'finger3-1.{l}'] - ce
        e = e / np.linalg.norm(e)
        va = ((c.V - ce) @ e > -.05) & (c.V[:, 0] * sg > .30)
        i, F = recorta(c.V, [f for f in c.G['body'] if all(va[j] for j in f)], np.zeros(len(c.V), bool))
        P = q.piel(i)
        P = P + .013 * normales(P, F)
        an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']
        an = an - e * (an @ e)
        an /= np.linalg.norm(an)
        e3 = np.cross(e, an)
        a = np.linspace(0, 2 * np.pi, 33)[:-1]
        aro = []
        for z, rx, ry in ((.030, .046, .038), (-.004, .046, .040), (-.045 * largo, .054, .050), (-.105 * largo, .062, .058), (-.112 * largo, .063, .059), (-.112 * largo, .056, .052), (-.05, .046, .042), (.02, .034, .028)):
            aro.append(ce + e * z + np.outer(rx * np.cos(a) * (1 + .05 * np.sin(3 * a + z * 60)), an) + np.outer(ry * np.sin(a) * (1 + .06 * np.sin(2 * a + 1)), e3))
        V, F = K.une([(P, F), (np.concatenate(aro), [[i_ * 32 + j, i_ * 32 + (j + 1) % 32, (i_ + 1) * 32 + (j + 1) % 32, (i_ + 1) * 32 + j] for i_ in range(7) for j in range(32)])])
        o = nueva('tmp', V, F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .006
        o = K.remalla(o, .0052, 9)
        P, F = K.puntos(o), [list(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
        t = ss(.006, -.035, (P - ce) @ e)[:, None]
        _MANO[k] = (P, F, t)
    P, F, t = _MANO[k]
    qm = P @ c.Rg[f'wrist.{l}'].T + c.Tg[f'wrist.{l}'] + c.raiz
    qa = P @ c.Rg[f'lowerarm02.{l}'].T + c.Tg[f'lowerarm02.{l}'] + c.raiz
    return K.pon(nueva('manopla', bl(qm * (1 - t) + qa * t), F), m, idx)


_GUANTE = {}


def guante(c, l, m, idx=4):
    """guante recio de cinco dedos: se modela una vez sobre la mano en reposo y después lo mueven los huesos de los dedos"""
    k = (c.nombre, l)
    if k not in _GUANTE:
        from scipy.spatial import cKDTree
        sg = 1 if l == 'L' else -1
        ce = c.cab[f'wrist.{l}']
        e = c.cab[f'finger3-1.{l}'] - ce
        e = e / np.linalg.norm(e)
        va = ((c.V - ce) @ e > -.05) & (c.V[:, 0] * sg > .30)
        i, F = recorta(c.V, [f for f in c.G['body'] if all(va[j] for j in f)], np.zeros(len(c.V), bool))
        P = c.V[i].copy()
        P = P + .0062 * normales(P, F)
        an = c.cab[f'finger5-1.{l}'] - c.cab[f'finger2-1.{l}']
        an = an - e * (an @ e)
        an /= np.linalg.norm(an)
        e3 = np.cross(e, an)
        a = np.linspace(0, 2 * np.pi, 33)[:-1]
        aro = []
        for z, rx, ry in ((.018, .041, .030), (-.004, .038, .031), (-.026, .039, .034), (-.050, .049, .045), (-.105, .061, .057), (-.112, .063, .059), (-.112, .056, .052), (-.05, .042, .038), (.012, .030, .022)):
            aro.append(ce + e * z + np.outer(rx * np.cos(a) * (1 + .05 * np.sin(3 * a + z * 60)), an) + np.outer(ry * np.sin(a) * (1 + .06 * np.sin(2 * a + 1)), e3))
        n = len(aro)
        V, F = K.une([(P, F), (np.concatenate(aro), [[i_ * 32 + j, i_ * 32 + (j + 1) % 32, (i_ + 1) * 32 + (j + 1) % 32, (i_ + 1) * 32 + j] for i_ in range(n - 1) for j in range(32)])])
        o = nueva('tmp', V, F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .005
        o = K.remalla(o, .0034, 5)
        P, F = K.puntos(o), [list(f.vertices) for f in o.data.polygons]
        bpy.data.objects.remove(o)
        d, q = cKDTree(c.V[:13380]).query(P, k=5)
        w = 1 / (d + .004) ** 2
        W = (c.W[:13380][q] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
        _GUANTE[k] = (P, F, W)
    P, F, W = _GUANTE[k]
    return K.pon(nueva('guante', bl(c.piel(V=P, W=W)), F), m, idx, 1)


def mascara(c, sube=1.0, espejo=(.30, .10, .025)):
    """gafas de ventisca: un cristal curvo con su marco y su cinta. sube: 1 = sobre el gorro, 0 = en los ojos. Viene de videos-ochomiles/manaslu/"""
    R = rot(X, -30 * sube)
    P = lambda q: en_cabeza(c, np.asarray(q) @ R.T + (0, .072 * sube - .004 * (1 - sube), .010 * sube + .012 * (1 - sube)))
    a, v = np.radians(np.linspace(-66, 66, 45)), np.linspace(-1, 1, 13)
    A, V_ = np.meshgrid(a, v)
    al = .033 * (1 - .16 * (np.abs(A) / 1.15) ** 3) - .010 * np.exp(-(A / .16) ** 2) * (V_ < 0)
    r_ = 1 + .05 * (1 - V_ ** 2)
    Q = np.stack([.083 * np.sin(A) * r_, al * V_, -.052 + .092 * np.cos(A) * r_], -1)
    g = np.arange(A.size).reshape(A.shape)
    F = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4).tolist()
    K.pon(nueva('cristal', bl(P(Q.reshape(-1, 3))), F), K.material('espejo', espejo, .16, brillo=.8, metal=.6), 4, 1)
    bo = np.concatenate([Q[0], Q[:, -1], Q[-1][::-1], Q[:, 0][::-1]])
    V, F = K.tubo(P(np.vstack([bo, bo[:2]])), .0058, 10, False)
    K.pon(nueva('marco', bl(V), F), K.material('marco', (.035, .036, .042), .55, brillo=.35), 4, 1)
    az = np.linspace(1.10, 2 * np.pi - 1.10, 60)
    ba = (1 - sube) * .036
    go = np.array((0, .047 - ba, -.075)) + np.c_[.1015 * np.sin(az), (.020 * np.cos(az) + .012) * (.3 + .7 * sube), .122 * np.cos(az)]
    go = np.concatenate([go + (0, .013, 0), go - (0, .013, 0)])
    o = nueva('goma', bl(en_cabeza(c, go)), [[i, i + 1, 61 + i, 60 + i] for i in range(59)])
    o.modifiers.new('g', 'SOLIDIFY').thickness = .002
    K.pon(o, K.material('goma', (.05, .05, .06), .8, brillo=.1), 4)


def polaina(c, l, m):
    """lona del empeine a media pantorrilla; se arruga en el tobillo"""
    n, a = 40, np.arange(40) / 40 * 2 * np.pi
    pi = c.V[:13380]
    sg = 1 if l == 'L' else -1
    pi = pi[(pi[:, 1] < -.30) & (pi[:, 0] * sg > 0)]
    ys = np.linspace(-.775, -.52, 26)
    V = []
    for y in ys:
        q = pi[(np.abs(pi[:, 1] - np.clip(y, -.70, -.45)) < .042) & (pi[:, 2] < .10)]
        x0, x1, z0, z1 = q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()
        abre = 1 + .55 * ss(-.70, -.785, y)
        rx, rz = .5 * (x1 - x0) + .017, .5 * (z1 - z0) + .018
        ar = .0045 * np.sin(y * 150 + 1.7 * np.sin(2 * a)) * ss(-.60, -.70, y)
        ex = .009 * ss(-.62, -.57, y) * ss(-.52, -.55, y) + .012 * ss(-.62, -.68, y)                 # se ciñe arriba, con su cordón
        rx, rz = rx + ex, rz + ex
        V.append(np.c_[.5 * (x0 + x1) + (rx + ar) * np.cos(a), np.full(n, y), .5 * (z0 + z1) + (rz * np.where(np.sin(a) > 0, abre, 1.0) + ar) * np.sin(a)])
    V = np.concatenate(V)
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(25) for j in range(n)]
    t = ss(-.735, -.66, V[:, 1])[:, None]
    f = lambda b: V @ c.Rg[b].T + c.Tg[b] + c.raiz
    o = nueva('polaina', bl(f(f'foot.{l}') * (1 - t) + f(f'lowerleg02.{l}') * t), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .003
    return K.pon(o, m, 3, 1)


def piolet_moderno(pie, eje, frente, col=(.10, .22, .42), largo=.70):
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    f = np.asarray(frente, float) - e * (np.asarray(frente, float) @ e)
    f /= np.linalg.norm(f)
    top = np.asarray(pie, float) + e * .865
    pie = top - e * largo
    ld = np.cross(e, f)
    ma_ = K.caja(pie + e * largo * .5, (.013, largo, .024), np.stack([ld, e, f], 1))
    K.pon(nueva('mango', bl(ma_[0]), ma_[1]), K.material('mango', col, .4, metal=.4, brillo=.5), 5)
    t = np.linspace(0, 1, 16)[:, None]
    par = [K.tubo(top + f * .175 * t - e * .055 * t ** 2.2, np.linspace(.010, .0025, 16), 8), K.tubo(top - f * .105 * t - e * .014 * t ** 2, np.linspace(.010, .006, 16), 8), K.tubo([pie, pie - e * .05], [.010, .002], 8)]
    par.append(K.caja(top - f * .106 - e * .014, (.060, .006, .03), np.stack([ld, e, f], 1)))
    V, F = K.une(par)
    K.pon(nueva('cruz', bl(V), F), K.material('acero', (.42, .42, .45), .32, metal=.9), 5)


# ---------------------------------------------------------------- sacar la malla y el color
