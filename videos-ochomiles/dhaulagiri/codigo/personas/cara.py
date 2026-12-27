"""cara.py — la cara: piel fotografiada, músculos que se contraen, dientes, lengua y ojos con córnea.

Hasta ahora las caras de la serie llevaban un solo color de piel y una sola forma por gesto, y se notaba. Aquí:
  · la piel sale de fotografías (MakeHuman, dominio público) y de su misma luz se saca el relieve: poros, arrugas, barba afeitada;
  · el gesto no es una mueca hecha, son unidades musculares (la mejilla que sube, el párpado de abajo que se cierra con la risa);
  · dentro de la boca hay dientes y lengua.

Datos de MakeHuman: malla, formas y músculos, del repositorio; pieles, dientes y lengua, del paquete makehuman-data 1.1.1 del
archivo de Ubuntu. El proyecto publica hoy todos sus materiales gráficos como CC0 1.0 (LICENSE.md, apartado C).
"""
import os
import subprocess

import cv2
import numpy as np

import cuerpo as CU
from gente import *

DEB = 'http://archive.ubuntu.com/ubuntu/pool/universe/m/makehuman/makehuman-data_1.1.1-1_all.deb'
DIR = os.path.join(CU.CACHE, 'deb')
PIEL = ('middleage_darkskinned_female', 'middleage_darkskinned_male', 'middleage_lightskinned_female', 'middleage_lightskinned_male', 'old_darkskinned_female', 'old_darkskinned_male', 'old_lightskinned_female',
        'old_lightskinned_male', 'young_lightskinned_female', 'young_lightskinned_male')
PIEZAS = (*(f'skins/textures/{q}_diffuse.png' for q in PIEL), *(f'skins/textures/{q}_diffuse2.png' for q in ('middleage_lightskinned_male', 'old_lightskinned_female', 'old_lightskinned_male', 'young_lightskinned_female', 'young_lightskinned_male')),
          'teeth/teeth_base/teeth_base.mhclo', 'teeth/teeth_base/teeth_base.npz', 'teeth/materials/teeth.png', 'tongue/tongue01/tongue01.mhclo', 'tongue/tongue01/tongue01.npz', 'tongue/tongue01/tongue01_diffuse.png')


def deb(nom):
    """la primera vez baja el paquete (250 MB), saca las piezas que hacen falta y lo tira"""
    f = os.path.join(DIR, nom)
    if not os.path.exists(f):
        os.makedirs(DIR, exist_ok=True)
        k = f'{os.getpid()}'
        p, x = os.path.join(DIR, k + '.deb'), os.path.join(DIR, 'x' + k)
        subprocess.run(['curl', '-sfL', '-o', p, DEB], check=True)
        subprocess.run(['dpkg-deb', '-x', p, x], check=True)
        for q in PIEZAS:
            os.replace(os.path.join(x, 'usr/share/makehuman/data', q), os.path.join(DIR, os.path.basename(q)))
        subprocess.run(['rm', '-r', p, x], check=True)
        if not os.path.exists(f):
            raise FileNotFoundError(f'{nom} no está entre las PIEZAS')
    return f


# ------------------------------------------------------------------ los músculos
_BVH = None


def musculos():
    """{unidad: {hueso: vector de giro, en los ejes del cuerpo}}"""
    global _BVH
    if _BVH is None:
        import json
        nom = json.load(open(CU.trae('poseunits/face-poseunits.json')))['framemapping']
        ca, L, mo = [], open(CU.trae('poseunits/face-poseunits.bvh')).read().split('\n'), None
        b = None
        for i, l in enumerate(L):
            p = l.split()
            if p[:1] in (['ROOT'], ['JOINT']):
                b = p[1]
            elif p[:1] == ['CHANNELS']:
                ca += [(b, q) for q in p[2:]]
            elif p[:1] == ['MOTION']:
                mo = i + 3
                break
        M = np.array([[float(x) for x in l.split()] for l in L[mo:mo + len(nom)]])
        C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)                     # del BVH (z arriba) al cuerpo (y arriba)
        por = {}
        for j, (b, q) in enumerate(ca):
            if q.endswith('rotation'):
                por.setdefault(b, []).append((q[0], j))
        _BVH = {}
        for k, n in enumerate(nom):
            d = {}
            for b, qs in por.items():
                R = np.eye(3)
                for e, j in qs:
                    R = R @ rot({'X': X, 'Y': Y, 'Z': Z}[e], M[k, j])
                R = C @ R @ C.T
                v, _ = cv2.Rodrigues(R)
                if np.linalg.norm(v) > 1e-3:
                    d[b] = v[:, 0]
            _BVH[n] = d
    return _BVH


def gesto(**u):
    """gesto(JawDrop=.4, LeftCheekUp=.7…) → trozo de pose para Cuerpo.posa"""
    m, s = musculos(), {}
    for n, w in u.items():
        for b, v in m[n].items():
            s[b] = s.get(b, 0) + w * v
    return {b: [('l', v / np.linalg.norm(v), np.degrees(np.linalg.norm(v)))] for b, v in s.items() if np.linalg.norm(v) > 1e-6}


def par(n, w, dif=0.0):
    """la misma unidad en los dos lados; dif: cuánto más el izquierdo (ninguna cara es simétrica)"""
    return {('Left' + n if not n.startswith('Mouth') else 'MouthLeft' + n[5:]): w * (1 + dif), ('Right' + n if not n.startswith('Mouth') else 'MouthRight' + n[5:]): w * (1 - dif)}


# ------------------------------------------------------------------ la piel
def _uv():
    """caras del cuerpo con sus coordenadas de textura"""
    T, F, g = [], [], None
    for l in open(CU.trae('3dobjs/base.obj')):
        if l.startswith('vt '):
            T.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '):
            g = l.split()[1]
        elif l.startswith('f ') and g == 'body':
            F.append([tuple(int(x) - 1 for x in q.split('/')[:2]) for q in l.split()[1:]])
    return np.array(T), F


def _rasteriza(tri, uv, val, N):
    from numba import njit

    @njit(cache=True)
    def f(t, uv, val, N):
        o = np.full((N, N, 3), np.nan, np.float32)
        for a, b, c in t:
            x0, y0, x1, y1, x2, y2 = uv[a, 0], uv[a, 1], uv[b, 0], uv[b, 1], uv[c, 0], uv[c, 1]
            D = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(D) < 1e-9:
                continue
            for y in range(max(0, int(min(y0, y1, y2)) - 1), min(N, int(max(y0, y1, y2)) + 3)):
                for x in range(max(0, int(min(x0, x1, x2)) - 1), min(N, int(max(x0, x1, x2)) + 3)):
                    p = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / D
                    q = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / D
                    if p > -.12 and q > -.12 and p + q < 1.12:
                        for k in range(3):
                            o[y, x, k] = p * val[a, k] + q * val[b, k] + (1 - p - q) * val[c, k]
        return o
    return f(tri, uv, val, N)


def arrugas(c, nom, fuerza=1.0, N=2048, seed=1, mejilla=.55):
    """las patas de gallo y los pliegues de la risa, dibujados en la piel desde la geometría de esta cara → imagen (altura)"""
    T, F = _uv()
    e = ojo_ref(c)
    F = [f for f in F if all(c.V[i, 1] > e[1] - 0.14 for i, _ in f)]
    P = np.array([c.V[i] - e * (0, 1, 1) for f in F for i, _ in f], np.float32)
    uv = np.array([T[t] for f in F for _, t in f]) * (N, -N) + (0, N)
    tri = np.array([(k, k + a, k + a + 1) for k in range(0, len(P), 4) for a in (1, 2)])
    M = _rasteriza(tri, uv.astype(np.float64), P.astype(np.float64), N)
    x, y, z = np.abs(M[..., 0]) - e[0], M[..., 1], M[..., 2]
    sg = np.sign(M[..., 0])
    h, r = np.zeros((N, N), np.float32), np.random.default_rng(seed)
    pulso = cv2.GaussianBlur(r.standard_normal((N, N)).astype(np.float32), (0, 0), 9)
    pulso /= pulso.std()
    for lado in (-1, 1):
        q = sg == lado
        # el abanico: nace en la comisura del ojo y se abre hacia la sien
        for a in np.radians(np.array((-38, -22, -7, 9, 26)) + r.normal(0, 3.5, 5)):
            L = r.uniform(.017, .027)
            u, v = x - .0165, y + .0035
            s, t = u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)
            t = t - 9 * s * s * np.sign(a) + .00035 * pulso
            h += q * r.uniform(.6, 1) * np.exp(-(t / (.00055 + .012 * np.clip(s, 0, 1) * .05)) ** 2) * ss(.001, .006, s) * ss(L, .45 * L, s)
        # las bolsas que levanta la mejilla
        for dy, w in ((-.0135, .8), (-.0185, .5)):
            t = y - (dy + 9 * (x - .001) ** 2) + .0004 * pulso
            h += q * w * np.exp(-(t / .0007) ** 2) * ss(.018, .008, np.abs(x)) * (z > -.03)
        # el paréntesis de la mejilla, por fuera del surco de la nariz
        t = np.hypot(x + .030, (y + .055) * .72) - .0455 + .0006 * pulso
        h += q * mejilla * np.exp(-(t / .0010) ** 2) * ss(-.034, -.044, y) * ss(-.082, -.066, y) * (z > -.03)
    for dy, w in ((.046, .7), (.056, 1.0), (.066, .8)):                                    # la frente
        t = y - dy - .0018 * np.cos((x + e[0]) * 60) + .0011 * pulso
        h += .45 * w * np.exp(-(t / .0008) ** 2) * ss(.055, .035, x + e[0]) * (z > -.04)
    h = np.nan_to_num(np.clip(h, 0, 1)) * fuerza
    ruta = os.path.join(CU.CACHE, f'arrugas_{nom}.png')
    cv2.imwrite(ruta, (65535 * (1 - cv2.GaussianBlur(h, (0, 0), .8))).astype(np.uint16))
    return ruta


def con_uv(o, F, T):
    """F: caras como [(vértice, uv)…] en el mismo orden que las de la malla"""
    l = o.data.uv_layers.new(name='uv')
    l.data.foreach_set('uv', np.array([T[t] for f in F for _, t in f], np.float32).ravel())


def m_foto(nom, imagen, tinte=(1, 1, 1), rug=0.5, sss=0.0, brillo=0.4, relieve=0.0, mancha=None, coat=0.0, gamma=1.0, grano=()):
    """material con foto; relieve: altura en metros que se saca de la luz de la propia foto"""
    m = K.material(nom, rug=rug, sss=sss, brillo=brillo, relieve=grano)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']
    i = n.new('ShaderNodeTexImage')
    i.image, i.interpolation = bpy.data.images.load(imagen, check_existing=True), 'Cubic'
    g = n.new('ShaderNodeGamma')
    g.inputs[1].default_value = gamma
    x = n.new('ShaderNodeMix')
    x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
    x.inputs['Factor'].default_value = 1.0
    x.inputs[7].default_value = (*tinte, 1)
    l.new(i.outputs[0], g.inputs[0]); l.new(g.outputs[0], x.inputs[6])
    sal = x.outputs[2]
    if mancha:                                                                      # color por vértice que multiplica: sangre, frío, sombra de barba
        a = n.new('ShaderNodeAttribute')
        a.attribute_name = mancha
        y = n.new('ShaderNodeMix')
        y.data_type, y.blend_type = 'RGBA', 'MULTIPLY'
        y.inputs['Factor'].default_value = 1.0
        l.new(sal, y.inputs[6]); l.new(a.outputs['Color'], y.inputs[7])
        sal = y.outputs[2]
    l.new(sal, b.inputs['Base Color'])
    if relieve:
        w = n.new('ShaderNodeRGBToBW')
        u = n.new('ShaderNodeBump')
        u.inputs['Distance'].default_value, u.inputs['Strength'].default_value = relieve, 1.0
        l.new(i.outputs[0], w.inputs[0]); l.new(w.outputs[0], u.inputs['Height'])
        if b.inputs['Normal'].links:
            l.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal'])
        l.new(u.outputs[0], b.inputs['Normal'])
    if coat:
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = coat, 0.03
    return m


def cara(c, foto, tinte=(1, 1, 1), arruga=None, sangre=0.5, sombra=0.0, zona=None, sub=3, relieve=0.0010, gamma=1.0, idx=1):
    """→ malla (V, F, W) en reposo para que nazcan el pelo y la barba"""
    T, Fu = _uv()
    ve = np.ones(len(c.V), bool) if zona is None else zona(c.V)
    Fu = [f for f in Fu if all(ve[i] for i, _ in f)]
    ids = np.unique([i for f in Fu for i, _ in f])
    m = {int(a): k for k, a in enumerate(ids)}
    F = [[m[i] for i, _ in f] for f in Fu]
    V, W = c.V[ids], c.W[ids]
    o = nueva('piel', bl(c.piel(ids)), F)
    con_uv(o, Fu, T)
    # la sangre que sube con el frío y la risa, y la sombra de la barba
    e = ojo_ref(c)
    x, y, z = np.abs(V[:, 0]), V[:, 1] - e[1], V[:, 2] - e[2]
    d = lambda p, s: np.exp(-(((np.c_[x, y, z] - p) / s) ** 2).sum(1))
    C = np.ones((len(V), 3))
    ce = V[:, 1] > c.cab['neck02'][1]
    k = sangre * ce * (d((0, -.036, .050), (.015, .016, .024)) + 0.85 * d((.046, -.030, .012), (.022, .017, .03)) + 0.8 * d((.086, -.010, -.075), (.014, .03, .03)) + 0.35 * d((0, .045, .03), (.05, .02, .03)))
    C = C * (1 + (np.array((1.04, 0.60, 0.58)) - 1) * np.clip(k, 0, 1)[:, None])
    if sombra:
        C = C * (1 + (np.array((0.42, 0.38, 0.40)) - 1) * (sombra * K.barba(V - (e - np.array((0.031, 0.8115, 0.120))) * (0, 1, 1)))[:, None])
    K.colorea(o, C, 'mancha')
    ma = m_foto('piel', deb(foto), tinte, rug=0.46, sss=0.22, brillo=0.42, relieve=relieve, mancha='mancha', gamma=gamma, grano=((1100, 0.00025), (320, 0.0005)))
    if arruga:
        n, l = ma.node_tree.nodes, ma.node_tree.links
        b, i, u, y_, r_ = n['Principled BSDF'], n.new('ShaderNodeTexImage'), n.new('ShaderNodeBump'), n.new('ShaderNodeMix'), n.new('ShaderNodeMapRange')
        i.image = bpy.data.images.load(arruga)
        i.image.colorspace_settings.name = 'Non-Color'
        u.inputs['Distance'].default_value, u.inputs['Strength'].default_value = 0.0011, 1.0
        l.new(i.outputs[0], u.inputs['Height']); l.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal']); l.new(u.outputs[0], b.inputs['Normal'])
        y_.data_type, y_.blend_type = 'RGBA', 'MULTIPLY'
        y_.inputs['Factor'].default_value = 1.0
        r_.inputs['To Min'].default_value = 0.62
        l.new(i.outputs[0], r_.inputs['Value']); l.new(b.inputs['Base Color'].links[0].from_socket, y_.inputs[6]); l.new(r_.outputs[0], y_.inputs[7]); l.new(y_.outputs[2], b.inputs['Base Color'])
    K.pon(o, ma, idx, sub)
    V, F, W, _ = subdivide(V, F, W, np.zeros((len(V), 1)), 1)
    return V, F, W


# ------------------------------------------------------------------ dentro de la boca
def calza(c, nom):
    """una pieza de MakeHuman (.mhclo) calzada sobre este cuerpo → V en reposo, W, caras con uv, uv"""
    q, esc, L = [], [1, 1, 1], open(deb(nom + '.mhclo')).read().split('\n')
    dentro = False
    for l in L:
        p = l.split()
        if l.startswith(('x_scale', 'y_scale', 'z_scale')):
            k = 'xyz'.index(l[0])
            esc[k] = abs(c.V[int(p[1]), k] - c.V[int(p[2]), k]) * 10 / float(p[3])
        elif l.startswith('verts'):
            dentro = True
        elif dentro and len(p) == 9:
            q.append([float(x) for x in p])
        elif dentro and len(p) == 1:
            q.append([float(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
        elif dentro and p:
            break
    q = np.array(q)
    ii = q[:, :3].astype(int)
    V = np.einsum('ni,nij->nj', q[:, 3:6], c.V[ii]) + q[:, 6:] * esc / 10
    W = np.einsum('ni,nij->nj', q[:, 3:6], c.W[ii])
    d = np.load(deb(nom + '.npz'), allow_pickle=True)
    return V, W, [[(int(a), int(b)) for a, b in zip(f, u)] for f, u in zip(d['fvert'], d['fuvs'])], d['texco']


def boca(c):
    for nom, foto, ti, ru in (('teeth_base', 'teeth.png', (0.80, 0.71, 0.57), 0.40), ('tongue01', 'tongue01_diffuse.png', (0.8, 0.62, 0.60), 0.35)):
        V, W, F, T = calza(c, nom)
        if nom == 'teeth_base':                                                            # un poco más adentro: con la risa los labios se estiran sobre ellos
            V = V + (0, 0.0012, -0.0038)
            V[:, 0] *= 0.96
        o = nueva(nom, bl(c.piel(V=V, W=W / np.maximum(W.sum(1, keepdims=True), 1e-6))), [[i for i, _ in f] for f in F])
        con_uv(o, F, T)
        K.pon(o, m_foto(nom, deb(foto), ti, rug=ru, sss=0.1, brillo=0.5), 1, 1)


# ------------------------------------------------------------------ los ojos
BLANCO = (0.52, 0.45, 0.42)


def ojo(c, mira=None, iris=(0.085, 0.040, 0.018), baja=0.0):
    r = np.random.default_rng(7)
    for l in 'lr':
        i = np.unique([k for f in c.G[f'helper-{l}-eye'] for k in f])
        P = c.piel(i)
        o0 = P.mean(0)
        R = np.linalg.norm(P - o0, axis=1).max() * 0.985
        g = c.Rg['head'] @ Z
        m = g - baja * (c.Rg['head'] @ Y) if mira is None else np.asarray(mira, float) - o0
        m = m / np.linalg.norm(m)
        # el ojo no se sale de su sitio: como mucho 24° respecto a la cara
        an = np.degrees(np.arccos(np.clip(m @ g, -1, 1)))
        if an > 24:
            m = rot(np.cross(g, m), 24) @ g
        na, nb = 64, 96
        a, b = np.meshgrid(np.linspace(0, np.pi, na) ** 1.0, np.arange(nb) / nb * 2 * np.pi, indexing='ij')
        u = np.cross(m, Y)
        u /= np.linalg.norm(u)
        w = np.cross(u, m)
        a, b = a.ravel(), b.ravel()
        V = o0 + R * (np.cos(a)[:, None] * m + np.sin(a)[:, None] * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * w)) * (1 + 0.040 * ss(0.44, 0.16, a))[:, None]
        F = [[i * nb + j, i * nb + (j + 1) % nb, (i + 1) * nb + (j + 1) % nb, (i + 1) * nb + j] for i in range(na - 1) for j in range(nb)]
        ra = np.interp(b, np.arange(nb + 1) / nb * 2 * np.pi, np.r_[r.random(nb), 0.5])
        bl_ = np.array(BLANCO) * (1 - 0.25 * ss(0.5, 1.3, a))[:, None] * (1, 1, 1)
        ir = np.array(iris) * (0.55 + 1.1 * ra * ss(0.18, 0.34, a) + 0.5 * ss(0.30, 0.22, a))[:, None]
        ir = ir * (1 - 0.75 * ss(0.38, 0.46, a))[:, None]                                    # el anillo oscuro que rodea el iris
        C = bl_ + (ir - bl_) * ss(0.485, 0.455, a)[:, None]
        C = C + (np.array((0.003, 0.003, 0.004)) - C) * ss(0.215, 0.185, a)[:, None]
        ob = nueva('ojo', bl(V), F)
        K.colorea(ob, C)
        ma = K.material('ojo', rug=0.35, atributo='tono', brillo=0.4)
        q = ma.node_tree.nodes['Principled BSDF'].inputs
        q['Coat Weight'].default_value, q['Coat Roughness'].default_value, q['Coat IOR'].default_value = 0.55, 0.05, 1.40
        K.pon(ob, ma, 1)
        for k in (1, 2):                                                                   # pestañas de arriba y de abajo
            G = c.G[f'helper-{l}-eyelashes-{k}']
            i2, F2 = recorta(c.V, G, np.zeros(len(c.V), bool))
            arr = np.mean(c.V[i2][:, 1]) > c.V[i][:, 1].mean()
            if arr:
                K.pon(nueva('pestañas', bl(c.piel(i2)), F2), K.material('pestañas', (0.02, 0.012, 0.010), 0.7), 1)
