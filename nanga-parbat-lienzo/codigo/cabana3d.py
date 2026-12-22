"""cabana3d.py — la cabaña de Fairy Meadows: arquitectura, ventana, luz y vista.

La casa mira al sur. La ventana grande enseña el Nanga Parbat (acimut 177,6°); el sol de la mañana (acimut 76°, este)
entra por la ventana lateral de la izquierda y cruza la habitación casi paralelo al muro del fondo.
Mundo: X = oeste, Y = sur, Z = arriba; origen en el suelo, bajo el centro de la ventana grande, en la cara del muro.
"""
import os

import bpy
import numpy as np
from mathutils import Vector

import datos
import exterior
import texturas
from taller import F32, TEX, Nodos, barra, liso, loft, madera, malla, matriz, rejilla, _ruido

R = 0.115                         # radio de los troncos
PASO_T = 0.208                    # alto de cada hilada
OESTE, ESTE, NORTE, ALTO = 2.60, -2.75, -6.9, 2.62
VENTANA = dict(x=-0.10, w=2.06, z0=0.85, h=1.30)            # la grande, al sur
LATERAL = dict(y=-1.62, w=1.40, z0=1.04, h=1.24)          # la del este, por donde entra el sol
SOL_AZ, SOL_EL = 76.0, 14.5


def direccion(az, el):
    """vector unitario hacia un acimut y una elevación, en ejes del mundo"""
    a, e = np.radians(az - 180.0), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])


# ---------------------------------------------------------------- troncos
def tronco(p0, p1, i, rng, haz, mat_i=None):
    """medio tronco (la mitad que mira a la habitación, `haz` = normal hacia dentro) con su relieve real"""
    rad = np.load(os.path.join(TEX, f'tronco_{i:02d}_radio.npy'))
    nt, nl = rad.shape
    p0, p1, haz = np.asarray(p0, float), np.asarray(p1, float), np.asarray(haz, float)
    L = np.linalg.norm(p1 - p0)
    W = (p1 - p0) / L
    up = np.array([0, 0, 1.0])
    n = max(int(L / 0.016), 6)
    s = np.linspace(0, L, n)
    du, giro = rng.uniform(0, max(5.6 - L, 0.001)), rng.random()
    th = np.linspace(-np.radians(112), np.radians(112), 66)
    tv = (th / (2 * np.pi) + giro) % 1.0
    jt = (tv * nt)
    j0 = np.floor(jt).astype(int) % nt
    f = (jt - np.floor(jt))[:, None]
    x = np.clip((s + du) / 5.6 * (nl - 1), 0, nl - 1.001)
    i0 = x.astype(int)
    g = (x - i0)[None, :]
    a = rad[j0][:, i0] * (1 - g) + rad[j0][:, i0 + 1] * g
    b = rad[(j0 + 1) % nt][:, i0] * (1 - g) + rad[(j0 + 1) % nt][:, i0 + 1] * g
    r = (a * (1 - f) + b * f).T                          # (n, 66)
    eje = p0 + W * s[:, None] + up * (0.006 * _ruido(rng, n, 4))[:, None] + haz * (0.007 * _ruido(rng, n, 4))[:, None]
    X = eje[:, None] + r[..., None] * (np.cos(th)[None, :, None] * haz + np.sin(th)[None, :, None] * up)
    F4 = rejilla(n, 66)
    if np.dot(np.cross(up, W), haz) > 0:
        F4 = F4[:, ::-1]
    U = (s + du) / 5.6
    vv = th / (2 * np.pi) + giro
    q = np.stack(np.meshgrid(U, vv, indexing='ij'), -1).reshape(-1, 2)
    return malla(f'tronco', X.reshape(-1, 3), F4, None, q[F4.ravel()], [mat_i or madera(f'tronco_{i:02d}', (0.93, 0.82, 0.70), 1.10, 0.32, (0.05, 0.96), 0.0, 0.34, 1.2, 0.34)])


def barro_pared(nombre, a, b, z0, z1, haz, huecos, rng, prof=0.040):
    """el barro entre troncos: un plano rugoso metido `prof` por detrás de la cara; huecos = [(s0, s1, z0, z1)]"""
    a, b, haz = np.asarray(a, float), np.asarray(b, float), np.asarray(haz, float)
    L = np.linalg.norm(b - a)
    W = (b - a) / L
    nu, nv = int(L / 0.03), int((z1 - z0) / 0.03)
    s, z = np.linspace(0, L, nu), np.linspace(z0, z1, nv)
    S, Z = np.meshgrid(s, z, indexing='ij')
    d = texturas.fb(rng, nu, nv, 9, 3) * 0.016 - 0.008
    X = a + W * S[..., None] + np.array([0, 0, 1.0]) * Z[..., None] - haz * (prof + d)[..., None]
    F4 = rejilla(nu, nv)
    c = (S.ravel()[F4].mean(1), Z.ravel()[F4].mean(1))
    ok = np.ones(len(F4), bool)
    for (s0, s1, h0, h1) in huecos:
        ok &= ~((c[0] > s0) & (c[0] < s1) & (c[1] > h0) & (c[1] < h1))
    F4 = F4[ok]
    if np.dot(np.cross(W, (0, 0, 1.0)), haz) < 0:
        F4 = F4[:, ::-1]
    uv = np.stack([S, Z], -1).reshape(-1, 2)[F4.ravel()] / 2.6
    return malla(nombre, X.reshape(-1, 3), F4, None, uv, [madera('barro', (1.0, 0.96, 0.90), 1.0, 0.2, (0.2, 1.0), 0.0, 0.0, 1.0, 0.25)])


def muros(rng):
    # muro sur (ventana grande): hiladas a lo largo de X, centro en y = +R
    v, l_ = VENTANA, LATERAL
    k = 0
    for i in range(13):
        z = R * 0.92 + PASO_T * i
        if z > ALTO + 0.1:
            break
        t = [(ESTE - 0.3, OESTE + 0.3)]
        if v['z0'] - 0.06 < z < v['z0'] + v['h'] + 0.06:
            t = [(ESTE - 0.3, v['x'] - v['w'] / 2 - 0.02), (v['x'] + v['w'] / 2 + 0.02, OESTE + 0.3)]
        for a, b in t:
            tronco((a, R, z), (b, R, z), k % 9, rng, (0, -1, 0)); k += 1
    # muros laterales: hiladas a lo largo de Y, a media altura de las otras (encajan en la esquina)
    for x, haz, hueco in ((ESTE - R, (1, 0, 0), l_), (OESTE + R, (-1, 0, 0), None)):
        for i in range(14):
            z = PASO_T * i
            if z > ALTO + 0.1:
                break
            t = [(NORTE - 0.1, 0.25)]
            if hueco and hueco['z0'] - 0.06 < z < hueco['z0'] + hueco['h'] + 0.06:
                t = [(NORTE - 0.1, hueco['y'] - hueco['w'] / 2 - 0.02), (hueco['y'] + hueco['w'] / 2 + 0.02, 0.25)]
            for a, b in t:
                tronco((x, a, z), (x, b, z), k % 9, rng, haz); k += 1
    hs = [(v['x'] - v['w'] / 2 - ESTE + 0.3, v['x'] + v['w'] / 2 - ESTE + 0.3, v['z0'], v['z0'] + v['h'])]
    barro_pared('barro sur', (ESTE - 0.3, 0, 0), (OESTE + 0.3, 0, 0), -0.05, ALTO + 0.1, (0, -1, 0), hs, rng)
    he = [(l_['y'] - l_['w'] / 2 - NORTE, l_['y'] + l_['w'] / 2 - NORTE, l_['z0'], l_['z0'] + l_['h'])]
    barro_pared('barro este', (ESTE, NORTE, 0), (ESTE, 0.2, 0), -0.05, ALTO + 0.1, (1, 0, 0), he, rng)
    barro_pared('barro oeste', (OESTE, NORTE, 0), (OESTE, 0.2, 0), -0.05, ALTO + 0.1, (-1, 0, 0), [], rng)
    # muro norte, a la espalda de la cámara: tablas en penumbra
    m = madera('tabla_03', (0.62, 0.48, 0.36), 1.1)
    for i in range(27):
        x = ESTE + 0.1 + 0.2 * i
        barra('muro norte', (x, NORTE, -0.02), (x, NORTE, ALTO + 0.1), 0.196, 0.03, [m, m], rng, arriba=(0, 1, 0), paso=0.4)


def suelo_techo(rng):
    y0, y1 = NORTE - 0.05, 0.12
    x, i = ESTE - 0.1, 0
    while x < OESTE + 0.1:
        a = rng.uniform(0.155, 0.215)
        corte = rng.uniform(y0 + 1.2, y1 - 1.0)
        for p, q in ((y0, corte - 0.002), (corte + 0.002, y1)):
            j = rng.integers(0, 14)
            m = madera(f'tabla_{j:02d}', (0.82, 0.70, 0.59), 1.12, 0.40, (0.0, 0.88), 0.75, 0.42, 1.3, 0.45)
            t = madera('testa_00', (0.5, 0.42, 0.35))
            barra('suelo', (x + a / 2, p, -0.02 + rng.normal(0, 0.0012)), (x + a / 2, q, -0.02 + rng.normal(0, 0.0012)), a - 0.004, 0.04, [m, t], rng,
                  r=0.004, desg=0.0022, comba=0.0008, paso=0.05)
        x += a
        i += 1
    neg = liso('bajo suelo', (0.012, 0.010, 0.008), 1.0)
    malla('bajo suelo', [(ESTE - 1, NORTE - 1, -0.10), (OESTE + 1, NORTE - 1, -0.10), (OESTE + 1, 0.2, -0.10), (ESTE - 1, 0.2, -0.10)], [(0, 1, 2, 3)], mats=[neg])
    a, b, c, d = ESTE - 0.34, OESTE + 0.34, NORTE - 0.34, 0.20                 # zócalo: que no entre luz por debajo de las tablas
    malla('zócalo', [(a, c, -0.12), (a, d, -0.12), (b, d, -0.12), (b, c, -0.12), (a, c, 0.05), (a, d, 0.05), (b, d, 0.05), (b, c, 0.05)],
          [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mats=[neg])
    # techo: vigas y tablas
    for i, x in enumerate(np.linspace(ESTE + 0.55, OESTE - 0.5, 5)):
        tronco((x, NORTE, ALTO - 0.05), (x, 0.2, ALTO - 0.05), (i * 2 + 1) % 9, rng, (0, 0, -1)) if False else None
        m = madera(f'tabla_{(3 * i) % 14:02d}', (0.66, 0.54, 0.43), 1.1, 0.3, (0.1, 1.0), 0.6, 0.0, 1.0, 0.45)
        barra('viga', (x, NORTE, ALTO - 0.10), (x, 0.15, ALTO - 0.10), 0.15, 0.17, [m, m], rng, r=0.012, desg=0.006, comba=0.006)
    y = NORTE - 0.1
    while y < 0.2:
        a = rng.uniform(0.17, 0.22)
        m = madera(f'tabla_{rng.integers(0, 14):02d}', (0.70, 0.58, 0.47), 1.1, 0.3, (0.1, 1.0), 0.6, 0.0, 1.0, 0.45)
        barra('techo', (ESTE - 0.2, y + a / 2, ALTO + 0.02), (OESTE + 0.2, y + a / 2, ALTO + 0.02), a - 0.006, 0.03, [m, m], rng, paso=0.12)
        y += a


# ---------------------------------------------------------------- ventanas
def vidrio():
    n = Nodos('vidrio viejo')
    o = n.obj()
    fr = n.nodo('ShaderNodeFresnel', {'IOR': 1.48})
    nm = n.bump(n.ruido(3.2, 2.0, o), 0.010)              # vidrio soplado: ondula
    n.pon(fr.inputs['Normal'], nm)
    refl = n.nodo('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': 0.0, 'Normal': nm})
    tr = n.nodo('ShaderNodeBsdfTransparent', {'Color': (0.955, 0.975, 0.965)})
    s = n.nodo('ShaderNodeMixShader', {0: n.mat_('MULTIPLY', fr.outputs[0], 1.0), 1: tr.outputs[0], 2: refl.outputs[0]})
    # polvo y vaho en los bordes de cada cristal
    b = n.atr('borde')
    d = n.mat_('MULTIPLY', n.rango(b, 0.35, 1.0), n.rango(n.ruido(11.0, 6.0, o), 0.30, 0.75, 0.10, 0.65))
    d = n.mat_('ADD', n.mat_('MULTIPLY', d, 0.75), n.rango(n.ruido(3.5, 9.0, o, 0.3, 0.62), 0.30, 0.85, 0.008, 0.045))
    suc = n.nodo('ShaderNodeMixShader', {0: 0.45, 1: n.nodo('ShaderNodeBsdfTranslucent', {'Color': (0.62, 0.60, 0.55)}).outputs[0],
                                         2: n.nodo('ShaderNodeBsdfDiffuse', {'Color': (0.50, 0.47, 0.42)}).outputs[0]})
    return n.fin(n.nodo('ShaderNodeMixShader', {0: d, 1: s.outputs[0], 2: suc.outputs[0]}).outputs[0])


def ventana(M, w, h, z0, rng, hojas=2, travesaños=(0.66,), montantes=0, repisa=True):
    """ventana de madera pintada. M: matriz local→mundo; local: x = ancho (centrado), y = hacia fuera, z = arriba"""
    z1 = z0 + h
    P = lambda i: madera(f'pintada_{i % 4:02d}', (0.80, 0.84, 0.82), 1.05, 0.42, (0.0, 1.0), 0.65, 0.22, 1.0, 0.18)
    T = madera('testa_01', (0.6, 0.5, 0.4))
    luv = (1.9, 0.20)
    B = lambda n, a, b, an, g, i, **k: barra(n, a, b, an, g, [P(i), T], rng, luv=luv, M=M, **k)
    nat = madera('tabla_05', (0.78, 0.62, 0.48), 1.1, 0.40, (0.0, 0.9), 0.8, 0.30, 1.2, 0.35)
    # guarnición (delante de los troncos), jambas y dintel
    an = 0.115
    B('guarnición', (-w / 2 - an / 2, -0.012, z0 - 0.02), (-w / 2 - an / 2, -0.012, z1 + 0.01), an, 0.034, 0, arriba=(0, -1, 0), r=0.004, desg=0.003)
    B('guarnición', (w / 2 + an / 2, -0.012, z0 - 0.02), (w / 2 + an / 2, -0.012, z1 + 0.01), an, 0.034, 1, arriba=(0, -1, 0), r=0.004, desg=0.003)
    B('dintel', (-w / 2 - an - 0.03, -0.018, z1 + 0.065), (w / 2 + an + 0.03, -0.018, z1 + 0.065), 0.125, 0.046, 2, arriba=(0, -1, 0), r=0.004, desg=0.003)
    for sx in (-1, 1):
        B('jamba', (sx * (w / 2 + 0.012), 0.10, z0), (sx * (w / 2 + 0.012), 0.10, z1), 0.235, 0.024, 3 + sx, arriba=(-sx, 0, 0))
    B('cabecero', (-w / 2, 0.10, z1 + 0.012), (w / 2, 0.10, z1 + 0.012), 0.235, 0.024, 1, arriba=(0, 0, -1))
    B('peana', (-w / 2, 0.14, z0 - 0.012), (w / 2, 0.14, z0 - 0.012), 0.16, 0.024, 2)
    if repisa:                                            # alféizar ancho de madera sin pintar
        barra('alféizar', (-w / 2 - an - 0.07, -0.045, z0 - 0.034), (w / 2 + an + 0.07, -0.045, z0 - 0.034), 0.235, 0.042, [nat, T], rng, M=M, r=0.006, desg=0.005, comba=0.002)
    # marco fijo y hojas
    yb = 0.150
    f = 0.045
    for sx in (-1, 1):
        B('marco', (sx * (w / 2 - f / 2), yb, z0), (sx * (w / 2 - f / 2), yb, z1), f, 0.055, 1 + sx, arriba=(0, -1, 0))
    for z in (z0 + f / 2, z1 - f / 2):
        B('marco', (-w / 2, yb, z), (w / 2, yb, z), f, 0.055, int(z * 10), arriba=(0, -1, 0))
    paños = []
    W = (w - 2 * f) / hojas
    e = 0.048
    for i in range(hojas):
        x0, x1 = -w / 2 + f + i * W + 0.002, -w / 2 + f + (i + 1) * W - 0.002
        a0, a1 = z0 + f + 0.002, z1 - f - 0.002
        y = yb - 0.012
        B('larguero', (x0 + e / 2, y, a0), (x0 + e / 2, y, a1), e, 0.036, i, arriba=(0, -1, 0), r=0.004)
        B('larguero', (x1 - e / 2, y, a0), (x1 - e / 2, y, a1), e, 0.036, i + 1, arriba=(0, -1, 0), r=0.004)
        B('peinazo', (x0 + e, y, a0 + e * 0.6), (x1 - e, y, a0 + e * 0.6), e * 1.2, 0.036, i + 2, arriba=(0, -1, 0), r=0.004)
        B('peinazo', (x0 + e, y, a1 - e / 2), (x1 - e, y, a1 - e / 2), e, 0.036, i + 3, arriba=(0, -1, 0), r=0.004)
        zz = [a0 + e * 1.2] + [a0 + t * (a1 - a0) for t in travesaños] + [a1 - e]
        xx = [x0 + e] + [x0 + e + (x1 - x0 - 2 * e) * (q + 1) / (montantes + 1) for q in range(montantes)] + [x1 - e]
        for z in zz[1:-1]:
            B('travesaño', (x0 + e, y, z), (x1 - e, y, z), 0.024, 0.028, i, arriba=(0, -1, 0))
        for x in xx[1:-1]:
            B('montante', (x, y, a0 + e), (x, y, a1 - e), 0.024, 0.028, i + 1, arriba=(0, -1, 0))
        for a, b in zip(xx[:-1], xx[1:]):
            for c, d in zip(zz[:-1], zz[1:]):
                paños.append((a, b, c, d))
        # falleba de hierro en el encuentro de las hojas
        if i == 0 and hojas == 2:
            hi = liso('hierro', (0.060, 0.055, 0.052), 0.55, 0.85, var=0.35, esc=60, bump=0.0006)
            barra('falleba', (x1 - e / 2, y - 0.026, z0 + 0.42 * h), (x1 - e / 2, y - 0.026, z0 + 0.60 * h), 0.013, 0.008, [hi, hi], rng, arriba=(0, -1, 0), M=M, r=0.002, comba=0)
            barra('falleba', (x1 - e / 2 - 0.004, y - 0.036, z0 + 0.51 * h), (x1 - e / 2 + 0.055, y - 0.040, z0 + 0.495 * h), 0.013, 0.010, [hi, hi], rng, arriba=(0, -1, 0), M=M, r=0.003, comba=0)
    mv = vidrio()
    for (a, b, c, d) in paños:
        a, b, c, d = a - 0.004, b + 0.004, c - 0.004, d + 0.004
        n1, n2 = 14, 14
        s, t = np.meshgrid(np.linspace(0, 1, n1), np.linspace(0, 1, n2), indexing='ij')
        X = np.stack([a + (b - a) * s, np.full_like(s, yb - 0.010), c + (d - c) * t], -1).reshape(-1, 3)
        q = np.minimum(np.minimum(s * (b - a), (1 - s) * (b - a)), np.minimum(t * (d - c) * 0.75, (1 - t) * (d - c)))
        bo = np.clip(1 - q / 0.075, 0, 1).ravel()
        malla('cristal', X, rejilla(n1, n2), None, None, [mv], attr=dict(borde=bo), M=M)
    return [(np.array(M @ Vector((a, yb, c)))[:3], np.array(M @ Vector((b, yb, d)))[:3]) for (a, b, c, d) in paños]


def ventanas(rng):
    v, l_ = VENTANA, LATERAL
    a = ventana(matriz((v['x'], 0, 0)), v['w'], v['h'], v['z0'], rng)
    b = ventana(matriz((ESTE, l_['y'], 0), 90), l_['w'], l_['h'], l_['z0'], rng, hojas=2, travesaños=(0.5,))
    return a, b


# ---------------------------------------------------------------- luz y vista
def luces(sol=11.0, cielo=1.0, relleno=1.0, el=SOL_EL, az=SOL_AZ):
    sc = bpy.context.scene
    d = -direccion(az, el)
    L = bpy.data.lights.new('sol', 'SUN')
    L.energy, L.color, L.angle = sol, (1.0, 0.80, 0.56), np.radians(0.6)
    o = bpy.data.objects.new('sol', L)
    o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    # cielo: azul arriba, claro en el horizonte, y el rebote verde del prado por debajo
    w = bpy.data.worlds.new('cielo')
    sc.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    co = t.nodes.new('ShaderNodeTexCoord')
    sp = t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(co.outputs['Generated'], sp.inputs[0])
    mr = t.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -1, 1
    t.links.new(sp.outputs[2], mr.inputs['Value'])
    cr = t.nodes.new('ShaderNodeValToRGB')
    t.links.new(mr.outputs[0], cr.inputs[0])
    e = cr.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.060, 0.085, 0.030, 1)
    e[1].position, e[1].color = 1.0, (0.16, 0.30, 0.62, 1)
    for p, c in ((0.47, (0.115, 0.150, 0.060)), (0.52, (0.62, 0.72, 0.86)), (0.62, (0.52, 0.66, 0.90)), (0.78, (0.28, 0.45, 0.78))):
        x = e.new(p)
        x.color = (*c, 1)
    bg = t.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 2.1 * cielo
    t.links.new(cr.outputs[0], bg.inputs['Color'])
    out = t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(bg.outputs[0], out.inputs[0])
    # portales: le dicen a Cycles por dónde entra el cielo
    v, l_ = VENTANA, LATERAL
    for (pos, tam, mira) in (((v['x'], 0.24, v['z0'] + v['h'] / 2), (v['w'], v['h']), (0, -1, 0)),
                             ((ESTE - 0.24, l_['y'], l_['z0'] + l_['h'] / 2), (l_['w'], l_['h']), (1, 0, 0))):
        A = bpy.data.lights.new('portal', 'AREA')
        A.shape, A.size, A.size_y = 'RECTANGLE', *tam
        A.cycles.is_portal = True
        oa = bpy.data.objects.new('portal', A)
        oa.location = pos
        oa.rotation_euler = Vector(mira).to_track_quat('-Z', 'Z' if abs(mira[2]) < 0.5 else 'Y').to_euler()
        sc.collection.objects.link(oa)
    if relleno:                                           # la puerta abierta a la espalda y el rescoldo de la estufa
        for nom, pos, tam, mira, en, col in (('puerta', (-0.9, NORTE + 0.25, 1.35), (1.1, 1.9), (0.12, 1, -0.05), 30.0, (0.80, 0.89, 1.0)),
                                             ('visillo', (ESTE + 0.06, -4.25, 1.62), (1.15, 1.20), (1, 0.55, -0.06), 105.0, (0.90, 0.95, 1.0)),
                                             ('estufa', (1.9, NORTE + 0.8, 0.55), (0.5, 0.4), (-0.25, 1, 0.22), 7.0, (1.0, 0.46, 0.17))):
            A = bpy.data.lights.new(nom, 'AREA')
            A.shape, A.size, A.size_y, A.energy, A.color = 'RECTANGLE', *tam, en * relleno, col
            oa = bpy.data.objects.new(nom, A)
            oa.location = pos
            oa.rotation_euler = Vector(mira).to_track_quat('-Z', 'Z').to_euler()
            oa.visible_camera = oa.visible_glossy = False
            sc.collection.objects.link(oa)


def ramas_png(ruta, n=1024, seed=21):
    """sombra de pinos entre el sol y la ventana del este: 1 = pasa la luz, 0 = rama. Cubre 5 × 5 m.
    Las ramas cruzan casi horizontales, y por eso el aire las cuenta como haces separados, uno debajo de otro."""
    import cv2
    r = np.random.default_rng(seed)
    a = np.zeros((n, n), np.uint8)
    e = n / 5.0
    P = lambda x, y: (int((x + 2.5) * e), int((y + 2.5) * e))
    cv2.line(a, P(1.02, 2.5), P(0.90, -2.5), 255, int(0.17 * e), cv2.LINE_AA)       # un tronco, a un lado
    for (y0, inc, comba, gr, den) in ((-1.55, 0.05, 0.03, 0.17, 1.0), (-1.05, -0.04, 0.05, 0.15, 1.0), (-0.585, 0.035, 0.03, 0.150, 1.0), (-0.255, -0.050, 0.045, 0.105, 1.0),
                                      (0.020, 0.030, 0.030, 0.070, 0.75), (0.265, -0.025, 0.040, 0.120, 1.0), (0.560, 0.045, 0.030, 0.085, 0.8), (0.95, -0.03, 0.05, 0.16, 1.0), (1.45, 0.02, 0.04, 0.18, 1.0)):
        x = np.linspace(-2.4, 2.4, 260)
        f = r.uniform(0, 6.28, 3)
        y = y0 + inc * x + comba * x ** 2 * 0.5 + 0.018 * np.sin(2.6 * x + f[0]) + 0.010 * np.sin(6.1 * x + f[1])
        cv2.polylines(a, [np.stack([(x + 2.5) * e, (y + 2.5) * e], -1).astype(np.int32)], False, 255, int(0.022 * e), cv2.LINE_AA)
        claro = np.clip(0.62 + 0.55 * np.sin(3.3 * x + f[2]) + 0.35 * np.sin(8.7 * x + f[0]), 0.08, 1.15)   # penachos y claros
        for xi, yi, c in zip(x, y, claro):
            for _ in range(int(9 * den * c) + 1):
                an, l_ = r.uniform(0.15, 2.99), gr * r.uniform(0.45, 1.25) * (0.5 + 0.6 * c)
                q = P(xi + r.uniform(-0.01, 0.01), yi)
                cv2.line(a, q, (int(q[0] + l_ * np.cos(an) * e * 0.8), int(q[1] + l_ * np.sin(an) * e)), 255, 2, cv2.LINE_AA)
    a = cv2.GaussianBlur(255 - a, (0, 0), 0.016 * e)
    cv2.imwrite(ruta, a)
    return a


def ramas(dist=4.2, k=0.93, dx=0.0, dz=0.0, az=SOL_AZ, el=SOL_EL):
    """celosía de ramas perpendicular al sol: solo hace sombra. Devuelve su marco para que haz.py use la misma"""
    ruta = os.path.join(TEX, 'ramas.png')
    if not os.path.exists(ruta):
        ramas_png(ruta)
    s = direccion(az, el)
    l_ = LATERAL
    c = np.array([ESTE, l_['y'], l_['z0'] + l_['h'] / 2]) + s * dist
    u = np.cross((0, 0, 1.0), s)
    u /= np.linalg.norm(u)
    v = np.cross(s, u)
    c = c + u * dx + v * dz
    V = [c - 2.5 * u - 2.5 * v, c + 2.5 * u - 2.5 * v, c + 2.5 * u + 2.5 * v, c - 2.5 * u + 2.5 * v]
    n = Nodos('ramas')
    im = n.img(ruta, False, ext='EXTEND')
    t = n.nodo('ShaderNodeBsdfTransparent', {'Color': n.mezcla(k, (1, 1, 1), im)})
    o = malla('ramas', V, [(0, 1, 2, 3)], None, [(0, 0), (1, 0), (1, 1), (0, 1)], [n.fin(t.outputs[0])], suave=False)
    for q in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        setattr(o, q, False)
    return dict(c=c, u=u, v=v, n=s, k=k, ruta=ruta)


def vista(fuerza=2.4, esc=1.0, giro=0.0, alza=0.0, ojo=(0.0, -3.0, 1.4), D=260.0):
    """telón lejano con el Nanga Parbat real en HDR. giro (grados) lo desplaza hacia la derecha; esc lo agranda"""
    d = exterior.cuadro_ventana()
    L = np.asarray(d['L'], F32)
    h, w = L.shape[:2]
    im = bpy.data.images.new('exterior', w, h, float_buffer=True, is_data=False)
    im.colorspace_settings.name = 'Linear Rec.709'
    px = np.ones((h, w, 4), F32)
    px[..., :3] = L[::-1]
    im.pixels.foreach_set(px.ravel())
    im.update()
    f, cx, cy = float(d['f']) / esc, float(d['cx']), float(d['cy'])
    x0, x1 = (0 - cx) / f * D, (w - cx) / f * D
    z1, z0 = cy / f * D, (cy - h) / f * D
    n = Nodos('telón')
    c = n.img(im.name, True) if False else None
    t = n.nodo('ShaderNodeTexImage', image=im, extension='EXTEND', interpolation='Cubic')
    e = n.nodo('ShaderNodeEmission', {'Color': t.outputs[0], 'Strength': fuerza})
    # más allá del borde de la imagen sigue el prado
    n.fin(e.outputs[0])
    b = z0 * 6
    V = [(x0, D, b), (x1, D, b), (x1, D, z0), (x0, D, z0), (x1, D, z1), (x0, D, z1), (x1, D, z1 * 3), (x0, D, z1 * 3)]
    F = [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7)]
    uv = [(0, 0), (1, 0), (1, 0), (0, 0), (0, 0), (1, 0), (1, 1), (0, 1), (0, 1), (1, 1), (1, 1), (0, 1)]
    M = matriz((ojo[0], ojo[1], ojo[2] + alza), -giro)
    o = malla('telón', V, F, None, uv, [n.mat], M=M)
    for k in ('visible_diffuse', 'visible_shadow', 'visible_volume_scatter'):
        setattr(o, k, False)
    return o


# ---------------------------------------------------------------- cámara y render
def camara(pos, mira, lente=32.0, f=2.2, enfoque=None, alabeo=0.0, sx=0.0, sy=0.0):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('cámara')
    o = bpy.data.objects.new('cámara', c)
    sc.collection.objects.link(o)
    o.location = pos
    q = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y')
    o.rotation_euler = q.to_euler()
    if alabeo:
        o.rotation_euler.rotate_axis('Z', np.radians(alabeo))
    c.lens, c.sensor_width, c.shift_x, c.shift_y = lente, 36.0, sx, sy
    c.clip_end = 2000
    if f:
        c.dof.use_dof = True
        c.dof.aperture_fstop = f
        c.dof.focus_distance = enfoque if enfoque else float(np.linalg.norm(np.array(mira) - np.array(pos)))
        c.dof.aperture_blades = 9
        c.dof.aperture_rotation = 0.3
    sc.camera = o
    return o


def ajustes(W, H, spp, umbral=0.02, rebotes=6):
    sc = bpy.context.scene
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'
    c.device = 'CPU'
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = spp, True, umbral
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = rebotes, 4, 4, 6, 16
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.sample_clamp_direct = 6.0, 0.0
    c.blur_glossy = 0.8
    c.use_light_tree = True
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    r.film_transparent = False
    r.threads_mode = 'AUTO'
    r.use_persistent_data = True
    sc.view_settings.view_transform = 'Raw' if 'Raw' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'


def render(ruta, pases=('Z',)):
    sc = bpy.context.scene
    vl = sc.view_layers[0]
    vl.use_pass_z = 'Z' in pases
    im = sc.render.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format = 'OPEN_EXR_MULTILAYER'
    im.color_depth = '16'
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def nueva():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import taller
    taller._MATS.clear()


def habitacion(seed=1953):
    texturas.prepara()
    rng = np.random.default_rng(seed)
    muros(rng)
    suelo_techo(rng)
    return ventanas(rng)


if __name__ == '__main__':
    import sys
    import time
    t0 = time.time()
    nueva()
    pan = habitacion()
    print('construida', round(time.time() - t0, 1), 's', sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'), 'vértices')
    luces()
    vista()
    camara((-0.6, -4.3, 1.45), (0.25, 0.0, 1.35), 26, 2.8, 3.0)
    ajustes(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
    t0 = time.time()
    render(sys.argv[4])
    print('render', round(time.time() - t0, 1), 's')
