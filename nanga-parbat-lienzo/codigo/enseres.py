"""enseres.py — lo que hay dentro de la cabaña: caballete, lienzo, mesa, chai, pinceles, paleta, tizas, piolet, cuerda y pakol."""
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import texturas
from taller import F32, TEX, Nodos, barra, ejes, liso, loft, madera, malla, matriz, perfil, rejilla, torno, tubo, _ruido

LIENZO = dict(w=1.35, h=0.90, g=0.022, z0=0.76, inc=8.0)       # metros y grados


# ---------------------------------------------------------------- lienzo
def mat_cuadro(ruta, relieve=None, brillo=0.42, k_rel=0.0007):
    n = Nodos('cuadro')
    c = n.img(ruta, True, ext='EXTEND', filtro='Cubic')
    uv = n.nodo('ShaderNodeTexCoord').outputs['UV']
    mp = n.nodo('ShaderNodeMapping', {'Vector': uv, 'Scale': (LIENZO['w'] / 0.085, LIENZO['h'] / 0.085, 1)})
    t = n.img(os.path.join(TEX, 'lino_h.png'), False, mp.outputs[0], 'REPEAT')
    nm = n.bump(t, (texturas.ALT1 - texturas.ALT0) * 0.30, 0.8)
    if relieve:
        h = n.img(relieve, False, ext='EXTEND', filtro='Cubic')
        nm = n.bump(h, k_rel, 1.0, nm)
    r = n.rango(n.ruido(7.0, 5.0), 0.3, 0.7, 0.44, 0.62)
    return n.fin(n.principled(color=c, rug=r, normal=nm, spec=brillo))


def mat_lino():
    n = Nodos('lino crudo')
    co = n.nodo('ShaderNodeTexCoord').outputs['Object']
    mp = n.nodo('ShaderNodeMapping', {'Vector': co, 'Scale': (12, 12, 12)})
    c = n.nodo('ShaderNodeTexImage', {'Vector': mp.outputs[0]}, projection='BOX', projection_blend=0.1,
               image=bpy.data.images.load(os.path.join(TEX, 'lino_c.png'), check_existing=True))
    man = n.rango(n.ruido(16.0, 5.0), 0.50, 0.66)          # chorretones de imprimación oscura
    c = n.mezcla(n.mat_('MULTIPLY', man, 0.75), c.outputs[0], (0.020, 0.022, 0.032))
    return n.fin(n.principled(color=c, rug=0.9, spec=0.15))


def lienzo(M, ruta, relieve=None):
    """bastidor entelado; la cara pintada lleva la ilustración con su relieve de pincel"""
    w, h, g = LIENZO['w'], LIENZO['h'], LIENZO['g']
    nx, nz = 60, 40
    # cara: las orillas se redondean sobre el bastidor y el centro cede un pelo
    s = np.r_[0, 0.0012, 0.003, 0.006, np.linspace(0.02, w - 0.02, nx), w - 0.006, w - 0.003, w - 0.0012, w]
    t = np.r_[0, 0.0012, 0.003, 0.006, np.linspace(0.02, h - 0.02, nz), h - 0.006, h - 0.003, h - 0.0012, h]
    S, T = np.meshgrid(s, t, indexing='ij')
    d = np.minimum(np.minimum(S, w - S), np.minimum(T, h - T))
    red = 0.004 * (1 - np.sqrt(np.clip(1 - (1 - np.clip(d / 0.006, 0, 1)) ** 2, 0, 1)))
    cede = 0.0022 * np.sin(np.pi * S / w) * np.sin(np.pi * T / h)
    X = np.stack([S - w / 2, red + cede, T], -1).reshape(-1, 3)
    F4 = rejilla(len(s), len(t))[:, ::-1]
    uv = np.stack([S / w, T / h], -1).reshape(-1, 2)
    F4 = F4[:, ::-1]
    o = malla('cuadro', X, F4, None, uv[F4.ravel()], [mat_cuadro(ruta, relieve)], M=M)
    li = mat_lino()
    # cantos y dorso
    c = np.array([(-w / 2, 0.004, 0), (w / 2, 0.004, 0), (w / 2, 0.004, h), (-w / 2, 0.004, h)])
    b = c + (0, g, 0)
    V = np.r_[c, b]
    malla('cantos', V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mats=[li], suave=False, M=M)
    return o


# ---------------------------------------------------------------- caballete
def caballete(pos, giro, rng, ruta, relieve=None, z0=None):
    """caballete de estudio de haya. giro (grados): 0 = el lienzo mira al norte (hacia la cámara)"""
    M = matriz(pos, giro)
    ha = lambda i: madera(f'haya_{i % 2:02d}', (0.86, 0.78, 0.70), 1.12, 0.42, (0.0, 0.92), 0.65, 0.12, 0.7, 0.35)
    T = madera('testa_00', (0.75, 0.62, 0.5))
    lat = liso('latón', (0.62, 0.44, 0.17), 0.34, 1.0, var=0.25, esc=90)
    B = lambda n, a, b, an, g, i=0, **k: barra(n, a, b, an, g, [ha(i), T], rng, luv=(2.2, 0.20), M=M, **{'arriba': (0, -1, 0), 'desg': 0.0018, 'r': 0.0035, **k})
    inc = np.tan(np.radians(LIENZO['inc']))
    z0 = LIENZO['z0'] if z0 is None else z0
    y = lambda z: 0.055 + (z - z0) * inc                  # plano de las patas, detrás del lienzo
    top = z0 + 1.00
    for s in (-1, 1):
        B('pata', (s * 0.375, y(0) - 0.0, 0.0), (s * 0.060, y(top), top), 0.046, 0.026, s + 1)
    B('mástil', (0, y(0.30) + 0.028, 0.30), (0, y(z0 + 1.05) + 0.028, z0 + 1.05), 0.056, 0.024, 1)
    B('travesaño', (-0.345, y(0.36) - 0.022, 0.36), (0.345, y(0.36) - 0.022, 0.36), 0.050, 0.020, 0)
    B('travesaño', (-0.20, y(z0 + 0.60) + 0.050, z0 + 0.60), (0.20, y(z0 + 0.60) + 0.050, z0 + 0.60), 0.046, 0.020, 1)
    B('pata trasera', (0, y(z0 + 0.94) + 0.055, z0 + 0.94), (0, y(0) + 0.80, 0.0), 0.046, 0.026, 0, arriba=(1, 0, 0))
    # bandeja con labio
    yb = y(z0) - 0.055
    B('bandeja', (-0.44, yb - 0.002, z0 - 0.013), (0.44, yb - 0.002, z0 - 0.013), 0.098, 0.022, 0, arriba=(0, 0, 1))
    B('labio', (-0.44, yb - 0.049, z0 + 0.004), (0.44, yb - 0.049, z0 + 0.004), 0.030, 0.012, 1)
    B('taco', (0, yb + 0.020, z0 - 0.06), (0, yb + 0.055, z0 - 0.06), 0.07, 0.07, 1, arriba=(0, 0, 1))
    # el lienzo descansa en la bandeja, inclinado
    ML = M @ matriz((0, yb + 0.004, z0)) @ Matrix.Rotation(-np.radians(LIENZO['inc']), 4, 'X')
    o = lienzo(ML, ruta, relieve)
    # mordaza de arriba y palomillas
    zc = z0 + LIENZO['h'] * np.cos(np.radians(LIENZO['inc']))
    B('mordaza', (0, y(zc) - 0.085, zc + 0.020), (0, y(zc) + 0.020, zc + 0.020), 0.062, 0.034, 0, arriba=(0, 0, 1))
    B('mordaza', (0, y(zc) - 0.078, zc + 0.006), (0, y(zc) - 0.066, zc + 0.006), 0.062, 0.026, 1, arriba=(0, 0, 1))
    for (px, py, pz) in ((0, y(zc) - 0.030, zc + 0.052), (0.0, y(0.36) - 0.052, 0.36), (0.375 * 0.62, y(0.78) - 0.018, 0.78)):
        Mp = M @ matriz((px, py, pz), rx=90 if pz < 1.2 else 0)
        torno('palomilla', [0, 0.008, 0.009, 0.007, 0.005, 0], [0, 0, 0.004, 0.012, 0.016, 0.017], [lat], 20, M=Mp)
        for s in (-1, 1):
            tubo('palomilla', [(s * 0.004, 0, 0.010), (s * 0.014, 0, 0.017), (s * 0.021, 0, 0.026)], [0.003, 0.005, 0.003], [lat], 8, arriba=(0, 1, 0), aplasta=0.35, M=Mp)
    return M, ML, o


def gotas(centro, rng, n=170, radio=0.75, z=0.0008):
    """salpicaduras secas en el suelo, alrededor del caballete"""
    pal = np.array([(0.55, 0.58, 0.64), (0.035, 0.055, 0.15), (0.30, 0.17, 0.075), (0.07, 0.12, 0.055), (0.60, 0.50, 0.30), (0.14, 0.21, 0.36), (0.75, 0.73, 0.68)])
    V, F, C = [], [], []
    m = 12
    for _ in range(n):
        r, a = radio * rng.random() ** 0.6, rng.uniform(0, 2 * np.pi)
        x, y = centro[0] + r * np.cos(a), centro[1] - 0.12 + 0.65 * r * np.sin(a)
        t = 0.0011 + 0.0032 * rng.random() ** 4
        th = np.arange(m) / m * 2 * np.pi
        rr = t * (1 + 0.22 * np.interp(th, np.linspace(0, 2 * np.pi, 6), np.r_[(q := rng.normal(0, 1, 5)), q[:1]]))
        e = len(V)
        V += [(x, y, z + 0.0005)] + [(x + p * np.cos(q_) * 1.15, y + p * np.sin(q_), z) for p, q_ in zip(rr, th)]
        F += [(e, e + 1 + i, e + 1 + (i + 1) % m) for i in range(m)]
        C += [pal[rng.integers(len(pal))] * rng.uniform(0.7, 1.1)] * (m + 1)
    n_ = Nodos('gotas')
    mt = n_.fin(n_.principled(color=n_.atr('tinta', True), rug=0.45))
    malla('gotas', V, None, F, None, [mt], attr=dict(tinta=np.array(C)))


# ---------------------------------------------------------------- mesa
def mesa(M, rng, largo=0.98, fondo=0.56, alto=0.735):
    """mesa de tablas toscas. Local: x a lo largo, y al fondo; el tablero queda en z = alto"""
    T = madera('testa_01', (0.55, 0.44, 0.34))
    y = -fondo / 2
    for i, a in enumerate((0.185, 0.150, 0.120, 0.105)):
        m = madera(f'tabla_{(4, 11, 7, 2)[i]:02d}', (0.70, 0.56, 0.45), 1.12, 0.42, (0.0, 0.86), 0.9, 0.16, 1.5, 0.45)
        barra('tablero', (-largo / 2 + rng.normal(0, 0.006), y + a / 2, alto - 0.018), (largo / 2 + rng.normal(0, 0.006), y + a / 2, alto - 0.018), a - 0.003, 0.036, [m, T], rng,
              r=0.005, desg=0.0036, comba=0.0010, M=M, paso=0.02)
        y += a
    p = madera('tabla_09', (0.62, 0.48, 0.38), 1.12, 0.35, (0.05, 0.95), 0.9, 0.1, 1.2, 0.5)
    X, Y = largo / 2 - 0.075, fondo / 2 - 0.060
    for sx in (-1, 1):
        for sy in (-1, 1):
            barra('pata mesa', (sx * (X + 0.012), sy * Y, 0), (sx * X, sy * Y, alto - 0.037), 0.062, 0.058, [p, T], rng, arriba=(0, 1, 0), r=0.008, desg=0.005, comba=0.003, M=M)
        barra('faldón', (sx * X, -Y, alto - 0.085), (sx * X, Y, alto - 0.085), 0.085, 0.022, [p, T], rng, arriba=(sx, 0, 0), M=M)
    for sy in (-1, 1):
        barra('faldón', (-X, sy * (Y + 0.012), alto - 0.085), (X, sy * (Y + 0.012), alto - 0.085), 0.085, 0.022, [p, T], rng, arriba=(0, sy, 0), M=M)
    return alto


# ---------------------------------------------------------------- chai
def taza(M, rng):
    """taza de peltre esmaltado con el borde azul, desportillada, llena de chai con leche"""
    r, h = 0.0415, 0.082
    zz = np.linspace(0, 1, 26)
    ext_r = r * (0.955 + 0.045 * np.clip(zz * 6, 0, 1) ** 0.5)
    pr = [(0.0, 0.0022), (r * 0.80, 0.0020), (r * 0.86, 0.0), (r * 0.92, 0.0004)] + [(a, 0.0015 + b * (h - 0.003)) for a, b in zip(ext_r, zz)]
    th = np.linspace(-0.4, np.pi * 1.25, 10)
    pr += [(r + 0.0005 + 0.0019 * np.cos(a), h + 0.0019 * np.sin(a)) for a in th]
    pr += [(a - 0.0017, b) for a, b in zip(ext_r[::-1], np.linspace(h - 0.003, 0.004, 26))] + [(0.0, 0.0035)]
    pr = np.array(pr)
    bo = np.clip(1 - np.abs(pr[:, 1] - h) / 0.0042, 0, 1) ** 0.4
    ab = np.clip(1 - pr[:, 1] / 0.006, 0, 1)
    n = Nodos('esmalte')
    o = n.obj()
    b, a = n.atr('borde'), n.atr('abajo')
    bl = n.mezcla(n.rango(n.ruido(60.0, 5.0, o), 0.45, 0.75), (0.80, 0.77, 0.69), (0.66, 0.61, 0.51))
    c = n.mezcla(n.rango(b, 0.35, 0.60), bl, (0.020, 0.045, 0.140))
    z = n.ruido(95.0, 3.0, o)
    salta = n.rango(n.mat_('ADD', z, n.mat_('ADD', n.mat_('MULTIPLY', b, 0.085), n.mat_('MULTIPLY', a, 0.10))), 0.655, 0.672)
    c = n.mezcla(salta, c, (0.022, 0.017, 0.015))
    t = n.rango(n.ruido(14.0, 6.0, o, 0.6), 0.50, 0.78)      # cercos de té
    c = n.mezcla(n.mat_('MULTIPLY', t, 0.35), c, (0.30, 0.19, 0.10))
    ru = n.mat_('ADD', 0.16, n.mat_('MULTIPLY', salta, 0.55))
    mt = n.fin(n.principled(color=c, rug=ru, spec=0.55, capa=0.35, capa_rug=0.07, normal=n.bump(n.mat_('SUBTRACT', 1.0, salta), 0.0005)))
    torno('taza', pr[:, 0], pr[:, 1], [mt], 96, dict(borde=bo, abajo=ab), M)
    # asa
    k = np.linspace(0, 1, 26)
    P = np.array([(r - 0.002, 0.066), (r + 0.014, 0.069), (r + 0.0265, 0.058), (r + 0.0255, 0.040), (r + 0.013, 0.026), (r - 0.002, 0.024)])
    tt = np.linspace(0, 1, len(P))
    from scipy.interpolate import CubicSpline
    C = CubicSpline(tt, P)(k)
    asa = np.stack([C[:, 0], np.zeros(26), C[:, 1]], -1)
    tubo('asa', asa, 0.0052 * (1 + 0.35 * np.abs(2 * k - 1) ** 6), [mt], 14, arriba=(0, 1, 0), aplasta=0.52, M=M, attr=dict(borde=np.zeros(26), abajo=np.zeros(26)))
    # el chai: menisco, nata en la orilla y burbujas
    q = np.linspace(0, 1, 24)
    ri = (r - 0.0021) * q
    zi = 0.0705 + 0.0012 * np.exp(-(1 - q) * r / 0.0016)
    n = Nodos('chai')
    o = n.obj()
    bd = n.atr('orilla')
    bur = n.nodo('ShaderNodeTexVoronoi', {'Vector': o, 'Scale': 420.0}, feature='F1').outputs['Distance']
    m = n.mat_('MULTIPLY', n.rango(bd, 0.70, 0.96), n.rango(n.ruido(70.0, 3.0, o), 0.40, 0.58))
    c = n.mezcla(n.rango(n.ruido(40.0, 5.0, o, 1.2), 0.35, 0.70), (0.400, 0.205, 0.088), (0.330, 0.155, 0.062))
    c = n.mezcla(m, c, (0.68, 0.48, 0.29))
    h_ = n.mat_('MULTIPLY', m, n.rango(bur, 0.0, 0.5, 1.0, 0.0))
    mt2 = n.fin(n.principled(color=c, rug=n.mat_('ADD', 0.07, n.mat_('MULTIPLY', m, 0.3)), spec=0.5, sss=0.25, sss_r=(0.006, 0.003, 0.0015), sss_e=0.5, normal=n.bump(h_, 0.0010)))
    torno('chai', ri[::-1], zi[::-1], [mt2], 80, dict(orilla=q[::-1]), M)
    return np.array(M @ Vector((0, 0, 0.0715)))[:3]


# ---------------------------------------------------------------- pinceles
def _cerdas():
    n = Nodos('cerdas')
    o = n.nodo('ShaderNodeTexCoord').outputs['UV']
    mp = n.nodo('ShaderNodeMapping', {'Vector': o, 'Scale': (4.0, 420.0, 1.0)})
    h = n.ruido(1.0, 2.0, mp.outputs[0])
    p = n.atr('punta')
    c = n.mezcla(n.rango(h, 0.3, 0.7), (0.46, 0.33, 0.19), (0.24, 0.155, 0.08))
    c = n.mezcla(n.rango(n.mat_('ADD', p, n.mat_('MULTIPLY', n.mat_('SUBTRACT', h, 0.5), 0.5)), 0.35, 0.60), c, n.atr('tinta', True))
    return n.fin(n.principled(color=c, rug=0.62, normal=n.bump(h, 0.0011), brillo=0.25, spec=0.35))


def pincel(M, rng, L=0.27, plano=True, gordo=1.0, laca=(0.012, 0.011, 0.012), tinta=(0.55, 0.60, 0.70)):
    """pincel de cerda; local: la punta del mango en z = 0 y el pelo arriba (z = L)"""
    if '_CER' not in globals() or globals()['_CER'][1] != bpy.data.materials.get('cerdas'):
        globals()['_CER'] = (0, _cerdas())
    cer = globals()['_CER'][1]
    lm = liso(f'laca {laca}', laca, 0.24, spec=0.5, var=0.25, esc=45, capa=0.4, capa_rug=0.12)
    me = liso('virola', (0.70, 0.68, 0.64), 0.26, 1.0, var=0.18, esc=120, bump=0.0002)
    z = L * np.array([0, 0.004, 0.02, 0.10, 0.30, 0.55, 0.74, 0.82])
    rr = gordo * np.array([0.0004, 0.0013, 0.0019, 0.0025, 0.0023, 0.0033, 0.0046, 0.0041])
    zi = np.linspace(0, z[-1], 40)
    c = np.stack([np.zeros(40), np.zeros(40), zi], -1)
    X = np.array([1.0, 0, 0])
    tubo('mango', c, np.interp(zi, z, rr), [lm], 14, arriba=(0, 1, 0), M=M)
    # virola
    k = np.linspace(0, 1, 14)
    z0, z1 = z[-1] - 0.004, L * 0.90
    a = gordo * (0.0043 + (0.0026 if plano else -0.0004) * k ** 1.5)
    b = gordo * (0.0043 + (-0.0022 if plano else -0.0004) * k ** 1.5)
    for q in (3, 4, 5):
        a[q] += 0.00025
        b[q] += 0.00025
    th = np.arange(20) / 20 * 2 * np.pi
    P = np.stack([np.cos(th)[None] * a[:, None], np.sin(th)[None] * b[:, None]], -1)
    C = np.stack([0 * k, 0 * k, z0 + (z1 - z0) * k], -1)
    U, V = np.repeat(X[None], 14, 0), np.repeat(np.array([[0, 1.0, 0]]), 14, 0)
    v, f4, f3, uv, mi = loft(C, U, V, P)
    malla('virola', v, f4, f3, uv, [me], np.zeros_like(mi), M=M)
    # pelo
    k = np.linspace(0, 1, 16)
    pa = a[-1] * (0.96 + 0.16 * np.sin(np.pi * np.clip(k, 0, 1)) - (0.14 if plano else 0.80) * k ** 2.6)
    pb = b[-1] * (0.95 + 0.20 * np.sin(np.pi * k) - 0.62 * k ** 1.8)
    P = np.stack([np.cos(th)[None] * pa[:, None], np.sin(th)[None] * pb[:, None]], -1)
    P = P * (1 + rng.normal(0, 0.05, (1, 20, 1)) + rng.normal(0, 0.03, (16, 20, 1)) * k[:, None, None])
    C = np.stack([rng.normal(0, 0.0012) * k ** 2, rng.normal(0, 0.0012) * k ** 2, z1 - 0.001 + (L - z1) * k], -1)
    U, V = np.repeat(X[None], 16, 0), np.repeat(np.array([[0, 1.0, 0]]), 16, 0)
    v, f4, f3, uv, mi = loft(C, U, V, P)
    v[len(k) * 20 - 20:len(k) * 20, 2] += rng.normal(0, 0.0007, 20)
    pt = np.r_[np.repeat(k, 20), 0, 1]
    malla('pelo', v, f4, f3, uv, [cer], np.zeros_like(mi), attr=dict(punta=pt, tinta=np.repeat(np.array(tinta, float)[None], len(v), 0)), M=M)


def vidrio_claro():
    n = Nodos('vidrio claro')
    g = n.nodo('ShaderNodeBsdfGlass', {'Color': (0.96, 0.99, 0.975), 'Roughness': 0.0, 'IOR': 1.47, 'Normal': n.bump(n.ruido(28.0, 2.0), 0.0008)})
    t = n.nodo('ShaderNodeBsdfTransparent', {'Color': (0.90, 0.94, 0.92)})
    lp = n.nodo('ShaderNodeLightPath')
    s = n.nodo('ShaderNodeMixShader', {0: n.mat_('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']), 1: g.outputs[0], 2: t.outputs[0]})
    return n.fin(s.outputs[0])


def frasco(M, rng, pinceles=9):
    """frasco de conserva con pinceles y dos dedos de aguarrás turbio"""
    H, r = 0.112, 0.0385
    ext = [(0, 0.0015), (r * 0.80, 0.0012), (r * 0.93, 0.0), (r * 0.99, 0.003), (r, 0.010), (r, 0.078), (r * 0.97, 0.088), (r * 0.86, 0.096),
           (r * 0.84, 0.099), (r * 0.885, 0.101), (r * 0.84, 0.103), (r * 0.885, 0.1055), (r * 0.85, 0.108), (r * 0.86, 0.1112), (r * 0.835, H)]
    inn = [(r * 0.795, 0.1112), (r * 0.79, 0.097), (r * 0.90, 0.088), (r * 0.935, 0.078), (r * 0.935, 0.010), (r * 0.88, 0.0058), (0, 0.0052)]
    p = np.array(ext + inn)
    vm = vidrio_claro()
    torno('frasco', p[:, 0], p[:, 1], [vm], 64, None, M)
    n = Nodos('aguarrás')
    mt = n.fin(n.principled(color=(0.17, 0.20, 0.235), rug=0.06, spec=0.5))
    ra = r * 0.930
    torno('aguarrás', [0, ra * 0.93, ra, ra, ra * 0.98, 0], [0.0065, 0.0068, 0.012, 0.0400, 0.0394, 0.0390], [mt], 56, None, M)
    lacas = [(0.012, 0.011, 0.012), (0.20, 0.028, 0.018), (0.36, 0.23, 0.11), (0.020, 0.050, 0.130), (0.40, 0.27, 0.14), (0.014, 0.060, 0.045), (0.30, 0.19, 0.09)]
    tintas = [(0.72, 0.74, 0.78), (0.10, 0.15, 0.32), (0.045, 0.085, 0.050), (0.42, 0.26, 0.12), (0.80, 0.74, 0.60), (0.24, 0.32, 0.50), (0.12, 0.17, 0.08)]
    for i in range(pinceles):
        a = 2 * np.pi * (i + rng.uniform(-0.3, 0.3)) / pinceles
        b0, b1 = 0.016, r * 0.70
        P0 = np.array([-np.cos(a) * b0, -np.sin(a) * b0, 0.0075])
        P1 = np.array([np.cos(a + 0.4) * b1, np.sin(a + 0.4) * b1, 0.105])
        d = (P1 - P0) / np.linalg.norm(P1 - P0)
        q = Vector(d).to_track_quat('Z', 'X').to_matrix().to_4x4()
        Mp = M @ Matrix.Translation(Vector(P0)) @ q @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
        pincel(Mp, rng, rng.uniform(0.215, 0.300), rng.random() < 0.62, rng.uniform(0.8, 1.45), lacas[i % len(lacas)], tintas[(i * 3) % len(tintas)])


# ---------------------------------------------------------------- paleta
OLEOS = [(0.86, 0.84, 0.78), (0.74, 0.66, 0.46), (0.42, 0.25, 0.09), (0.20, 0.085, 0.040), (0.035, 0.055, 0.20), (0.13, 0.22, 0.42), (0.075, 0.13, 0.055), (0.022, 0.024, 0.034)]


def mezclas_png(ruta, W=1500, H=1000, seed=11):
    """las mezclas de la paleta, pintadas con el mismo pintor del cuadro → RGBA y relieve"""
    import cv2
    from pintor import PINCEL, Registro, dibuja
    from base import Ctx
    ctx = Ctx(W, H, seed)
    U = ctx.U
    rng = np.random.default_rng(seed)
    s = lambda c: texturas.a_srgb(np.array(c)) * 255
    P, cnt, w, col, sec = [], [], [], [], []
    zonas = [(0.30, 0.52, 0.16, 0, 5), (0.46, 0.60, 0.13, 0, 4), (0.62, 0.55, 0.14, 1, 2), (0.74, 0.44, 0.10, 6, 1), (0.42, 0.42, 0.10, 0, 1), (0.57, 0.70, 0.09, 4, 3), (0.26, 0.38, 0.08, 7, 5)]
    for (cx, cy, r, a, b) in zonas:
        a0 = rng.uniform(-0.5, 0.9)
        for i in range(210):
            t = np.clip(rng.normal(0.5 + 2.6 * (i / 210 - 0.5) * 0.5, 0.22), 0, 1)
            c = s(OLEOS[a]) * (1 - t) + s(OLEOS[b]) * t
            q, e = rng.normal(0, r * 0.42, 2)
            an = a0 + rng.normal(0, 0.20) + 2.2 * q
            k = np.linspace(-0.5, 0.5, 7)
            L = rng.uniform(0.05, 0.16) * W
            p = np.stack([(cx + q) * W + L * k * np.cos(an) - 0.5 * L * k ** 2 * np.sin(an), (cy + e * 0.8) * H + L * k * np.sin(an) + 0.5 * L * k ** 2 * np.cos(an)], -1)
            P.append(p); cnt.append(7); w.append(rng.uniform(20, 44) * U); col.append(c + rng.normal(0, 5)); sec.append(rng.uniform(0.1, 0.9))
    R = Registro()
    R.anade(np.concatenate(P), cnt, w, np.array(w) * 0.8, np.array(col), np.array(col), PINCEL, 1, rng.integers(0, 2 ** 31, len(cnt)), np.array(sec), 0)
    j = R.junta()
    z = ctx.normal(1.0)
    z = (z / z.std()).astype(F32)
    n, b, G = np.zeros((H, W, 3), F32), np.full((H, W, 3), 255.0, F32), np.zeros((H, W), F32)
    dibuja(n, j, 0, len(R), z, 1, U, None, G)
    dibuja(b, j, 0, len(R), z, 1, U)
    al = np.clip(1 - (b - n).mean(-1) / 255.0, 0, 1)
    c = np.clip(n / np.maximum(al, 0.05)[..., None], 0, 255)
    cv2.imwrite(ruta + '_c.png', np.dstack([c[..., ::-1], al * 255]).astype(np.uint8))
    g = np.clip(G / (np.percentile(G, 99.5) + 1e-6), 0, 1)
    cv2.imwrite(ruta + '_h.png', (g * al * 65535).astype(np.uint16))


def paleta(M, rng):
    """paleta de arriñonada con su agujero, montones de óleo y mezclas. Local: plana en z = 0, 0.38 × 0.27 m"""
    mz = os.path.join(TEX, 'mezclas')
    if not os.path.exists(mz + '_h.png'):
        mezclas_png(mz)
    th = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    r = 1 + 0.10 * np.cos(2 * th + 0.3) - 0.16 * np.exp(-((np.angle(np.exp(1j * (th - 4.35)))) / 0.42) ** 2) + 0.03 * np.cos(3 * th)
    ex = np.stack([0.185 * r * np.cos(th), 0.128 * r * np.sin(th)], -1)
    ho = np.stack([-0.118 + 0.019 * np.cos(th[::4]), -0.052 + 0.013 * np.sin(th[::4])], -1)
    cu = bpy.data.curves.new('paleta', 'CURVE')
    cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = '2D', 'BOTH', 0.0018, 0.0012, 3
    for p in (ex, ho):
        s = cu.splines.new('POLY')
        s.points.add(len(p) - 1)
        s.points.foreach_set('co', np.c_[p, np.zeros(len(p)), np.ones(len(p))].astype(F32).ravel())
        s.use_cyclic_u = True
    o = bpy.data.objects.new('paleta', cu)
    o.matrix_world = M @ matriz((0, 0, 0.003))
    bpy.context.scene.collection.objects.link(o)
    n = Nodos('madera paleta')
    co = n.nodo('ShaderNodeTexCoord').outputs['Object']
    mp = n.nodo('ShaderNodeMapping', {'Vector': co, 'Location': (0.5, 0.9, 0), 'Scale': (1 / 2.4, 1 / 0.20, 1)})
    c = n.img(os.path.join(TEX, 'haya_01_c.png'), True, mp.outputs[0])
    c = n.mezcla(1.0, n.nodo('ShaderNodeGamma', {'Color': c, 'Gamma': 1.35}).outputs[0], (0.86, 0.70, 0.54), 'MULTIPLY')
    m2 = n.nodo('ShaderNodeMapping', {'Vector': co, 'Location': (0.5, 0.5, 0), 'Scale': (1 / 0.40, 1 / 0.267, 1)})
    im = n.nodo('ShaderNodeTexImage', {'Vector': m2.outputs[0]}, image=bpy.data.images.load(mz + '_c.png', check_existing=True), extension='CLIP')
    h = n.img(mz + '_h.png', False, m2.outputs[0], 'CLIP')
    c = n.mezcla(im.outputs['Alpha'], c, im.outputs['Color'])
    n.fin(n.principled(color=c, rug=n.rango(im.outputs['Alpha'], 0, 1, 0.42, 0.30), spec=0.45, normal=n.bump(h, 0.0012)))
    cu.materials.append(n.mat)
    # montones de óleo en el arco de arriba
    k = Nodos('óleo')
    mt = k.fin(k.principled(color=k.atr('tinta', True), rug=0.24, spec=0.5, capa=0.25, capa_rug=0.1))
    for i, c in enumerate(OLEOS):
        a = np.radians(158 - 142 * i / (len(OLEOS) - 1))
        x, y = 0.150 * np.cos(a), 0.018 + 0.080 * np.sin(a)
        R_, H_ = rng.uniform(0.0115, 0.0165), rng.uniform(0.007, 0.0115)
        nr, nt = 16, 44
        q, t = np.meshgrid(np.linspace(0, 1, nr), np.arange(nt) / nt * 2 * np.pi, indexing='ij')
        g0 = rng.uniform(0, 6.28)
        rr = R_ * q * (1 + 0.24 * np.cos(2 * t + g0) + 0.13 * np.cos(3 * t - g0) + 0.06 * np.cos(5 * t + 2 * g0))
        z = H_ * (1 - q ** 2.2) * (1 + 0.20 * np.cos(t + 9 * q + g0)) + 0.0016 * np.sin(2 * t + 16 * q + g0) * q * (1 - q) * 4
        z = z + H_ * 0.55 * np.exp(-(q / 0.18) ** 2)
        X = np.stack([x + rr * np.cos(t) + 0.004 * np.exp(-(q / 0.2) ** 2), y + rr * np.sin(t), 0.0058 + np.maximum(z, -0.001)], -1).reshape(-1, 3)
        cc = np.array(c) * (0.92 + 0.16 * rng.random((nr * nt, 1)) * 0.5)
        malla('óleo', X, rejilla(nr, nt, 0, True), None, None, [mt], attr=dict(tinta=cc), M=M)


def tubo_oleo(M, rng, color):
    """tubo de estaño medio gastado, con su banda de color"""
    L, r = 0.098, 0.0125
    n, m = 40, 36
    t = np.linspace(0, 1, n)
    th = np.arange(m) / m * 2 * np.pi
    f = np.clip(1 - t, 0.02, 1) ** 0.8                       # de redondo (hombro) a plano (pliegue)
    a = r * (1 + 0.45 * (1 - f))
    b = r * f * 0.88
    ab = 1 + 0.10 * np.interp(t, np.linspace(0, 1, 9), rng.normal(0, 1, 9))
    P = np.stack([np.cos(th)[None] * a[:, None], np.sin(th)[None] * (b * ab)[:, None]], -1)
    P[..., 1] += 0.0009 * np.sin(7 * th + 3)[None] * np.sin(np.pi * t)[:, None]
    P[0] *= 0.35
    P[1] *= 0.8
    C = np.stack([-L * t + 0.004 * (t < 0.03), 0.0010 * np.sin(5 * t), 0.0118 * f + 0.0015], -1)
    U, V = np.repeat(np.array([[0, 1.0, 0]]), n, 0), np.repeat(np.array([[0, 0, 1.0]]), n, 0)
    v, f4, f3, uv, mi = loft(C, U, V, P)
    mt = Nodos('tubo')
    u = mt.nodo('ShaderNodeSeparateXYZ', {0: mt.nodo('ShaderNodeTexCoord').outputs['UV']}).outputs[0]
    band = mt.mat_('MULTIPLY', mt.rango(u, 0.0195, 0.0200), mt.rango(u, 0.0705, 0.0700))
    z = mt.ruido(70.0, 5.0)
    c = mt.mezcla(band, (0.62, 0.61, 0.59), mt.mezcla(mt.rango(z, 0.62, 0.70), (0.66, 0.62, 0.52), (0.40, 0.38, 0.34)))
    b2 = mt.mat_('MULTIPLY', mt.rango(u, 0.0240, 0.0245), mt.rango(u, 0.0365, 0.0360))
    c = mt.mezcla(b2, c, color)
    met = mt.mat_('SUBTRACT', 1.0, band)
    mm = mt.fin(mt.principled(color=c, metal=met, rug=mt.rango(z, 0.3, 0.7, 0.28, 0.5), normal=mt.bump(mt.ruido(150.0, 4.0), 0.0009)))
    malla('tubo', v, f4, f3, uv, [mm], np.zeros_like(mi), M=M)
    ne = liso('tapón', (0.018, 0.017, 0.017), 0.45, var=0.2)
    Mt = M @ matriz((0.003, 0, 0.0133), ry=90)
    torno('tapón', [0, 0.0058, 0.0062, 0.0052, 0], [0, 0, 0.003, 0.012, 0.0122], [ne], 24, M=Mt)


def tizas(M, rng, n=5):
    """barras de tiza, las del último gesto del cuadro"""
    col = [(0.84, 0.82, 0.76), (0.80, 0.79, 0.75), (0.52, 0.58, 0.68), (0.80, 0.70, 0.52), (0.86, 0.85, 0.80)]
    for i in range(n):
        L, r = rng.uniform(0.030, 0.066), 0.0050
        mt = liso(f'tiza {i % 5}', col[i % 5], 0.97, spec=0.1, var=0.08, esc=160, bump=0.0009)
        t = np.r_[0, 0.02, 0.05, np.linspace(0.1, 0.9, 8), 0.95, 0.98, 1]
        c = np.stack([L * (t - 0.5), 0 * t, 0 * t + r], -1)
        rr = r * np.r_[0.72, 0.93, 1.0, 1 + rng.normal(0, 0.02, 8), 1.0, 0.86, 0.55]
        tubo('tiza', c, rr, [mt], 18, M=M @ matriz((rng.uniform(-0.035, 0.035), rng.uniform(-0.030, 0.030) + 0.012 * (i - 2), 0), rng.uniform(-28, 28)))


# ---------------------------------------------------------------- memoria del lugar: piolet, cuerda, pakol
def colgador(M, rng, ancho=1.05, ganchos=(-0.42, -0.27, 0.10, 0.40)):
    """tabla con perchas de madera torneada. Local: x a lo largo de la pared, y hacia fuera de la habitación"""
    m = madera('tabla_08', (0.66, 0.52, 0.42), 1.12, 0.38, (0.0, 0.9), 0.85, 0.15, 1.2, 0.4)
    T = madera('testa_01', (0.55, 0.45, 0.35))
    barra('colgador', (-ancho / 2, -0.012, 0), (ancho / 2, -0.012, 0), 0.095, 0.024, [m, T], rng, arriba=(0, -1, 0), M=M, r=0.004, desg=0.003)
    for x in ganchos:
        t = np.linspace(0, 1, 14)
        c = np.stack([0 * t + x, -0.02 - 0.092 * t, 0.026 * t], -1)
        tubo('percha', c, 0.0085 * (1 + 0.45 * np.exp(-((t - 0.93) / 0.10) ** 2) - 0.12 * np.sin(np.pi * t)) * np.r_[np.ones(13), 0.5], [m], 14, M=M)
    clavo = liso('clavo', (0.05, 0.045, 0.042), 0.6, 0.8, var=0.3)
    for x in (-ancho / 2 + 0.05, ancho / 2 - 0.05):
        torno('clavo', [0, 0.005, 0.006, 0.0055], [0.003, 0.0025, 0.001, 0], [clavo], 14, M=M @ matriz((x, -0.024, rng.normal(0, 0.01)), rx=90))


def piolet(M, rng):
    """piolet clásico de mango de fresno, de los años de la primera ascensión (1953). Local: cabeza en z = 0, pico hacia −x"""
    ac = Nodos('acero viejo')
    o = ac.obj()
    ox = ac.rango(ac.ruido(26.0, 7.0, o, 0.5), 0.50, 0.68)
    c = ac.mezcla(ox, (0.36, 0.355, 0.35), (0.105, 0.050, 0.026))
    acero = ac.fin(ac.principled(color=c, metal=ac.mat_('SUBTRACT', 1.0, ac.mat_('MULTIPLY', ox, 0.75)), rug=ac.rango(ox, 0, 1, 0.30, 0.78), normal=ac.bump(ac.ruido(120.0, 5.0, o), 0.0006)))
    fr = madera('haya_00', (0.74, 0.52, 0.34), 1.2, 0.5, (-0.25, 0.75), 0.6, 0.0, 0.7, 0.3)
    # mango ovalado
    n = 60
    t = np.linspace(0, 1, n)
    th = np.arange(24) / 24 * 2 * np.pi
    a = np.interp(t, [0, 0.05, 0.5, 0.9, 1], [0.0165, 0.0160, 0.0155, 0.0150, 0.0135])
    b = np.interp(t, [0, 0.05, 0.5, 0.9, 1], [0.0105, 0.0110, 0.0115, 0.0110, 0.0100])
    P = np.stack([np.cos(th)[None] * a[:, None], np.sin(th)[None] * b[:, None]], -1)
    L = 0.70
    C = np.stack([0.002 * np.sin(3 * t), 0 * t, -0.012 - L * t], -1)
    U, V = np.repeat(np.array([[1.0, 0, 0]]), n, 0), np.repeat(np.array([[0, 1.0, 0]]), n, 0)
    v, f4, f3, uv, mi = loft(C, U, V, P, luv=(2.2, 0.20), duv=(0.3, 0.2))
    malla('mango piolet', v, f4, f3, uv, [fr], np.zeros_like(mi), M=M)
    # regatón y pincho
    z = np.array([0, 0.003, 0.03, 0.075, 0.08, 0.083, 0.10, 0.125, 0.15, 0.157])
    r = np.array([0.0150, 0.0158, 0.0150, 0.0125, 0.0122, 0.0098, 0.0085, 0.0060, 0.0028, 0.0004])
    tubo('regatón', np.stack([0 * z, 0 * z, -L + 0.045 - z], -1), r, [acero], 20, arriba=(0, 1, 0), aplasta=0.80, M=M)

    # cabeza: secciones rectangulares redondeadas que cambian a lo largo
    def pieza(s, z, h, g, sx):
        k = len(s)
        c = np.stack([sx * s, 0 * s, z], -1)
        T_ = np.gradient(c, axis=0)
        T_ /= np.linalg.norm(T_, axis=1)[:, None]
        U_ = np.repeat(np.array([[0, 1.0, 0]]), k, 0)
        V_ = np.cross(T_, U_) * sx
        u = np.array([(-1, 1), (1, 1), (1, -1), (-1, -1)], float) / 2
        q = np.concatenate([np.linspace(u[i], u[(i + 1) % 4], 6)[:-1] for i in range(4)])
        q = np.sign(q) * np.abs(q * 2) ** 1.0 / 2
        m_ = np.max(np.abs(q), 1)
        d = np.linalg.norm(q, axis=1)
        q = q * (1 - 0.16 * smooth_(0.55, 0.70, d))[:, None]
        P_ = q[None] * np.stack([g, h], -1)[:, None]
        v, f4, f3, uv, mi = loft(c, U_, V_, P_)
        malla('cabeza', v, f4, f3, uv, [acero], np.zeros_like(mi), M=M)
    smooth_ = lambda a_, b_, x: np.clip((x - a_) / (b_ - a_), 0, 1) ** 2 * (3 - 2 * np.clip((x - a_) / (b_ - a_), 0, 1))
    s = np.linspace(-0.004, 0.188, 60)
    h = np.interp(s, [0, 0.02, 0.06, 0.12, 0.17, 0.188], [0.030, 0.027, 0.023, 0.017, 0.0085, 0.0010])
    die = 0.0016 * np.clip(np.abs(((s - 0.118) / 0.0095) % 1 - 0.5) * 4 - 0.6, 0, 1) * (s > 0.118) * (s < 0.180)
    g = np.interp(s, [0, 0.03, 0.12, 0.188], [0.0230, 0.0105, 0.0072, 0.0030])
    pieza(s, 0.004 - 1.05 * np.maximum(s, 0) ** 2 + die * 0.5, h - die, g, -1.0)
    s = np.linspace(-0.004, 0.118, 40)
    h = np.interp(s, [0, 0.025, 0.05, 0.10, 0.118], [0.030, 0.022, 0.012, 0.0045, 0.0010])
    g = np.interp(s, [0, 0.025, 0.05, 0.085, 0.118], [0.0230, 0.0200, 0.0290, 0.0480, 0.0580])
    pieza(s, 0.004 - 1.5 * np.maximum(s, 0) ** 2, h, g, 1.0)
    torno('casquillo', [0.0165, 0.0190, 0.0185, 0.0165], [-0.040, -0.036, -0.004, 0.0], [acero], 24, M=M @ Matrix.Scale(0.72, 4, (0, 1, 0)))
    # correa de cuero
    cu = liso('cuero', (0.105, 0.050, 0.024), 0.58, var=0.35, esc=70, bump=0.0009)
    k = np.linspace(0, 1, 70)
    a_ = 2 * np.pi * k
    c = np.stack([0.014 + 0.055 * np.sin(a_) * (0.35 + 0.65 * np.sin(np.pi * k) ** 1.0), -0.018 - 0.010 * np.sin(np.pi * k), -0.050 - 0.150 * (1 - np.cos(a_))], -1)
    U, V = ejes(c, (0, -1, 0))
    q = np.array([(-0.0085, 0.0011), (0.0085, 0.0011), (0.0085, -0.0011), (-0.0085, -0.0011)])
    v, f4, f3, uv, mi = loft(c, U, V, q)
    malla('correa', v, f4, f3, uv, [cu], np.zeros_like(mi), M=M)
    for zc in (-0.052, -0.10):
        t_ = np.linspace(0, 2 * np.pi, 30)
        c = np.stack([0.0172 * np.cos(t_), 0.0125 * np.sin(t_), zc + 0.002 * np.sin(t_)], -1)
        v, f4, f3, uv, mi = loft(c, *ejes(c, (0, 0, 1))[::-1], q * (0.9, 1.0))
        malla('correa', v, f4, f3, uv, [cu], np.zeros_like(mi), M=M)


def cuerda(M, rng, vueltas=8, r=0.0056):
    """rollo de cuerda de cáñamo de tres cabos, colgado. Local: cuelga de (0, 0, 0) hacia −z, pegado a la pared (y = 0)"""
    n = Nodos('cáñamo')
    uv = n.nodo('ShaderNodeTexCoord').outputs['UV']
    mp = n.nodo('ShaderNodeMapping', {'Vector': uv, 'Scale': (260.0, 900.0, 1.0), 'Rotation': (0, 0, 0.5)})
    f = n.ruido(1.0, 3.0, mp.outputs[0])
    c = n.mezcla(n.rango(f, 0.3, 0.7), (0.50, 0.385, 0.235), (0.285, 0.200, 0.110))
    c = n.mezcla(n.mat_('MULTIPLY', n.rango(n.ruido(9.0, 4.0), 0.48, 0.75), 0.55), c, (0.16, 0.115, 0.075))
    mt = n.fin(n.principled(color=c, rug=0.88, spec=0.2, brillo=0.25, normal=n.bump(f, 0.0009)))
    N = int(vueltas * 200)
    ph = np.linspace(0, 2 * np.pi * vueltas, N)
    w = ph / (2 * np.pi)
    B = 0.205 + 0.020 * _ruido(rng, N, vueltas * 1.5)
    A = 0.098 + 0.016 * _ruido(rng, N, vueltas * 1.5)
    zz = -B * (1 - np.cos(ph))
    est = 0.20 + 0.80 * np.clip(-zz / 0.20, 0, 1) ** 0.75          # arriba las vueltas se juntan en la percha
    x = A * np.sin(ph) * est + 0.010 * _ruido(rng, N, vueltas * 2.0)
    y = -0.020 - 0.030 * ((w * 0.61803) % 1.0) * 0 - 0.024 * (0.5 + 0.5 * np.sin(w * 2.4)) + 0.004 * _ruido(rng, N, vueltas * 3)
    C = np.stack([x, y, zz], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    m = int(s[-1] / 0.0034)
    si = np.linspace(0, s[-1], m)
    C = np.stack([np.interp(si, s, C[:, i]) for i in range(3)], -1)

    def cabos(C, si, nombre):
        U, V = ejes(C, (0, -1, 0.01))
        for k in range(3):
            a = 2 * np.pi * (si / 0.036 + k / 3)
            tubo(nombre, C + U * (np.cos(a) * r * 0.50)[:, None] + V * (np.sin(a) * r * 0.50)[:, None], r * 0.545, [mt], 9, arriba=(0, -1, 0.01), M=M)
    cabos(C, si, 'cuerda')
    # ligadura que ciñe el rollo
    v = 6.2
    t = np.linspace(0, 1, 420)
    a = 2 * np.pi * v * t
    C = np.stack([0.030 * np.cos(a), -0.032 + 0.036 * np.sin(a), -0.088 - 0.066 * t + 0.003 * np.sin(a)], -1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    m = int(s[-1] / 0.0034)
    si = np.linspace(0, s[-1], m)
    cabos(np.stack([np.interp(si, s, C[:, i]) for i in range(3)], -1), si, 'ligadura')


def pakol(M, rng):
    """el gorro de lana de Gilgit-Baltistán: plato plano que descansa sobre un rulo retorcido"""
    n = Nodos('lana')
    o = n.obj()
    z = n.ruido(210.0, 6.0, o)
    c = n.mezcla(n.rango(n.ruido(420.0, 3.0, o), 0.35, 0.65), (0.150, 0.098, 0.058), (0.255, 0.180, 0.115))
    c = n.mezcla(n.mat_('MULTIPLY', n.rango(n.ruido(14.0, 5.0, o), 0.40, 0.75), 0.45), c, (0.095, 0.062, 0.038))
    mt = n.fin(n.principled(color=c, rug=0.96, spec=0.08, brillo=0.10, brillo_rug=0.6, normal=n.bump(z, 0.0016)))
    fase = rng.uniform(0, 6.28, 5)
    onda = lambda th: 1 + 0.016 * np.cos(2 * th + fase[0]) + 0.008 * np.cos(5 * th + fase[1])
    # el rulo: la lana enrollada sobre sí misma, con sus vueltas en espiral
    t = np.linspace(0, 2 * np.pi, 30)
    R_, Z_ = 0.0985 + 0.0215 * np.cos(t), 0.0215 + 0.0215 * np.sin(t)

    def rulo(rr, zz, th):
        a = np.arctan2(zz - 0.0215, rr - 0.0985)
        g = 1 + 0.055 * np.abs(np.sin(9 * th + 1.3 * a + fase[2])) ** 0.6 + 0.03 * np.sin(3 * th + fase[3])
        return (0.0985 + (rr - 0.0985) * g) * onda(th), 0.0215 + (zz - 0.0215) * g
    torno('rulo', R_, Z_, [mt], 220, None, M, deforma=rulo)
    # el plato: casi plano, algo hundido en el centro y con el canto redondo
    p = np.array([(0.0, 0.0500), (0.04, 0.0505), (0.075, 0.0530), (0.098, 0.0545), (0.110, 0.0520), (0.1135, 0.0465), (0.110, 0.0410), (0.098, 0.0385), (0.080, 0.036)])
    s = np.linspace(0, len(p) - 1, 60)
    from scipy.interpolate import CubicSpline
    q = CubicSpline(np.arange(len(p)), p)(s)

    def plato(rr, zz, th):
        return rr * onda(th + 0.3), zz + (0.0022 * np.cos(2 * th + fase[4]) + 0.0012 * np.cos(5 * th + fase[1])) * np.minimum(rr / 0.10, 1) ** 2
    torno('plato', np.maximum(q[:, 0], 0), q[:, 1], [mt], 160, None, M, deforma=plato)


def taburete(M, rng, alto=0.46):
    """taburete de tres patas, el asiento pulido por el uso: el sitio de quien pinta"""
    n = Nodos('asiento')
    co = n.nodo('ShaderNodeTexCoord').outputs['Object']
    mp = n.nodo('ShaderNodeMapping', {'Vector': co, 'Location': (0.42, 0.55, 0), 'Scale': (1 / 2.4, 1 / 0.36, 1)})
    b = os.path.join(TEX, 'tabla_06')
    c = n.mezcla(1.0, n.nodo('ShaderNodeGamma', {'Color': n.img(b + '_c.png', True, mp.outputs[0]), 'Gamma': 1.15}).outputs[0], (0.80, 0.66, 0.54), 'MULTIPLY')
    z = n.rango(n.ruido(13.0, 5.0, co), 0.40, 0.70)
    c = n.mezcla(n.mat_('MULTIPLY', z, 0.45), c, (0.07, 0.045, 0.03))
    mt = n.fin(n.principled(color=c, rug=n.rango(z, 0, 1, 0.30, 0.55), spec=0.45, normal=n.bump(n.img(b + '_h.png', False, mp.outputs[0]), 0.02)))
    R_ = 0.160
    p = np.array([(0, -0.030), (R_ * 0.90, -0.030), (R_ * 0.985, -0.024), (R_, -0.014), (R_ * 0.995, -0.005), (R_ * 0.965, 0.0), (R_ * 0.80, -0.0025), (R_ * 0.4, -0.006), (0, -0.007)])
    torno('asiento', p[:, 0], p[:, 1] + alto, [mt], 72, None, M, deforma=lambda rr, zz, th: (rr * (1 + 0.008 * np.cos(2 * th + 1) + 0.005 * np.cos(5 * th)), zz))
    pt = madera('tabla_10', (0.70, 0.56, 0.44), 1.12, 0.4, (0.0, 0.85), 0.7, 0.05, 1.0, 0.4)
    for i in range(3):
        a = np.radians(35 + 120 * i)
        t = np.linspace(0, 1, 24)
        c0, c1 = np.array([0.095 * np.cos(a), 0.095 * np.sin(a), alto - 0.028]), np.array([0.185 * np.cos(a), 0.185 * np.sin(a), 0.0])
        tubo('pata taburete', c0 + (c1 - c0) * t[:, None], 0.0165 * (1 - 0.22 * t) * (1 + 0.02 * _ruido(rng, 24, 5)), [pt], 18, arriba=(0, 1, 0), M=M, luv=(2.4, 0.20))
        b0 = c0 + (c1 - c0) * 0.60
        a2 = a + np.radians(120)
        b1 = np.array([0.095 * np.cos(a2), 0.095 * np.sin(a2), alto - 0.028]) * 0.40 + np.array([0.185 * np.cos(a2), 0.185 * np.sin(a2), 0.0]) * 0.60
        tubo('travesaño taburete', b0 + (b1 - b0) * np.linspace(0, 1, 12)[:, None], 0.0095, [pt], 12, M=M, luv=(2.4, 0.20))
    return alto


def hojas_boceto(M, rng, rutas):
    """apuntes clavados en los troncos: hojas algo abarquilladas. Local: x a lo largo de la pared, y hacia fuera"""
    ch = liso('chincheta', (0.55, 0.40, 0.14), 0.3, 1.0, var=0.2)
    for i, (ru, x, z, w, h, g) in enumerate(rutas):
        n1 = 26
        s, t = np.meshgrid(np.linspace(-0.5, 0.5, n1), np.linspace(-0.5, 0.5, n1), indexing='ij')
        cur = 0.018 * (np.abs(s) * 2) ** 2.4 * (1.2 - (t + 0.5)) + 0.016 * np.clip(-t * 2, 0, 1) ** 2 + 0.002
        X = np.stack([s * w, -0.004 - cur, t * h], -1).reshape(-1, 3)
        uv = np.stack([s + 0.5, t + 0.5], -1).reshape(-1, 2)
        F4 = rejilla(n1, n1)
        n = Nodos(f'papel {i}')
        c = n.img(ru, True, ext='EXTEND')
        c = n.mezcla(n.mat_('MULTIPLY', n.rango(n.ruido(11.0, 5.0), 0.45, 0.75), 0.30), c, (0.42, 0.31, 0.18))
        d = n.nodo('ShaderNodeBsdfDiffuse', {'Color': c})
        tl = n.nodo('ShaderNodeBsdfTranslucent', {'Color': c})
        mt = n.fin(n.nodo('ShaderNodeMixShader', {0: 0.25, 1: d.outputs[0], 2: tl.outputs[0]}).outputs[0])
        Mh = M @ matriz((x, 0, z), ry=g)
        malla('apunte', X, F4, None, uv[F4.ravel()], [mt], M=Mh)
        torno('chincheta', [0, 0.0035, 0.0050, 0.0050], [0.0032, 0.0028, 0.0010, 0], [ch], 16, M=Mh @ matriz((0, -0.007, h * 0.46), rx=90))
