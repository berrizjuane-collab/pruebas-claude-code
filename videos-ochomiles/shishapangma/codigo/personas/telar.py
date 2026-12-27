"""telar.py — la ropa que acompaña a un gesto: se corta sobre el cuerpo en reposo, cae hasta la primera postura y sigue simulándose hasta la última.

    teje(q, 'blusa', V, F, W, pin, tiempos, ruta)      q: quien hace el gesto (.c, .pose(t)); guarda la prenda en cada uno de los tiempos
"""
import time

from gente import *


def patron(c, quita, holgura, n=2, alis=5, grupo='helper-tights', antes=None):
    """un trozo del cuerpo en reposo, separado de la piel: → V, F, W"""
    q = quita(c.V, c.W)
    F = [f for f in c.G[grupo] if not any(q[i] for i in f)]
    idx = np.unique([i for f in F for i in f])
    m = {int(a): k for k, a in enumerate(idx)}
    F = [[m[i] for i in f] for f in F]
    V, F, W, _ = subdivide(c.V[idx].copy(), F, c.W[idx], np.zeros((len(idx), 1)), n)
    nn = normales(alisa(V, F, 6), F)
    h = holgura(V, W)
    V = (alisa(V, F, alis) if alis else V) + (h[:, None] if np.ndim(h) else h) * nn
    if antes is not None:
        V = antes(V, W)
    return V, F, W


def _anima(o, P, cuando):
    """las posturas, como claves de forma absolutas en los fotogramas `cuando`"""
    o.shape_key_add(name='0')
    sk = o.data.shape_keys
    for k, V in enumerate(P):
        kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
        kb.data.foreach_set('co', bl(V).astype(np.float32).ravel())
        kb.interpolation = 'KEY_LINEAR'
    sk.use_relative = False
    for kb, f in zip(sk.key_blocks, cuando):
        sk.eval_time = kb.frame
        sk.keyframe_insert('eval_time', frame=f)
    an = sk.animation_data.action
    try:
        cu = an.fcurves
    except AttributeError:
        cu = an.layers[0].strips[0].channelbags[0].fcurves
    for u in cu:
        for kp in u.keyframe_points:
            kp.interpolation = 'LINEAR'


def choca(nom, P, F, cuando, grueso=.004, roce=12):
    o = nueva(nom, bl(P[0]), F)
    if len(P) > 1:
        _anima(o, P, cuando)
    o.modifiers.new('c', 'COLLISION')
    o.collision.thickness_outer, o.collision.cloth_friction = grueso, roce
    return o


def teje(q, nom, V, F, W, pin, tiempos, ruta, entra=9, paso_e=3, asienta=10, fps=25.0, cosido=.45, piel_=-.003, otras=(), **mat):
    """entra: posturas del reposo a la primera; tiempos: los instantes que se guardan (crecientes). otras: prendas ya tejidas (rutas) contra las que choca"""
    ini = time.time()
    c = q.c
    idx, Fc = recorta(c.V, c.G['body'], np.zeros(len(c.V), bool))
    Vc = c.V[idx] + piel_ * normales(c.V[idx], Fc)
    Wc = c.W[idx]
    tiempos = np.asarray(tiempos, float)
    pos, cu_, cuando = [], [], []
    p, r = q.pose(tiempos[0])
    for k, s in enumerate(np.linspace(0, 1, entra)):
        c.posa(p, s, r)
        pos.append(c.piel(V=V, W=W)); cu_.append(c.piel(V=Vc, W=Wc)); cuando.append(1.0 + paso_e * k)
    f0 = cuando[-1] + asienta
    pos.append(pos[-1]); cu_.append(cu_[-1]); cuando.append(f0)
    guarda = [int(round(f0))]
    for a, b in zip(tiempos[:-1], tiempos[1:]):
        n = max(1, int(round((b - a) * fps / 2)))
        for t in np.linspace(a, b, n + 1)[1:]:
            q.pose(t)
            pos.append(c.piel(V=V, W=W)); cu_.append(c.piel(V=Vc, W=Wc)); cuando.append(f0 + (t - tiempos[0]) * fps)
        guarda.append(int(round(f0 + (b - tiempos[0]) * fps)))
    fin = guarda[-1]
    vacia()
    o = nueva(nom, bl(pos[0]), F)
    _anima(o, pos, cuando)
    choca('cuerpo', cu_, Fc, cuando)
    m = tela(o, pin, **{**dict(masa=.30, tenso=14, dobla=.3, crece=.04, calidad=4, choque=.005, propio=0, fin=fin), **mat})
    m.settings.pin_stiffness = cosido
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, fin
    res = {}
    for f in range(1, fin + 1):
        sc.frame_set(f)
        if f in guarda:
            res[f] = resultado(o)
        if f % 20 == 0:
            print('  ', nom, f, 'de', fin, f'{time.time() - ini:.0f} s', flush=True)
    np.savez(ruta, P=np.array([res[g] for g in guarda], np.float32), F=np.array(F), R=V, t=tiempos)
    print('tela', nom, len(V), 'puntos ·', fin, 'fotogramas ·', len(guarda), 'estados ·', f'{time.time() - ini:.0f} s', flush=True)


def de(ruta, t):
    """la prenda en el instante t, entre los dos estados guardados más cercanos → P (en ejes de Blender), F, reposo"""
    d = np.load(ruta)
    k = float(np.interp(t, d['t'], np.arange(len(d['t']))))
    i = min(int(k), len(d['t']) - 1)
    j = min(i + 1, len(d['t']) - 1)
    return d['P'][i] * (1 - (k - i)) + d['P'][j] * (k - i), [list(map(int, f)) for f in d['F']], d['R']
