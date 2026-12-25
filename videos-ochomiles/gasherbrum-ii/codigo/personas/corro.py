"""corro.py — la noche: quien toca, quien canta y quienes le contestan, sentados alrededor del fuego.

Cada persona se cose una vez y se guarda en varias posturas (la mano arriba o abajo, la boca cerrada o cantando). Entre una y otra se va por mezcla de
mallas, así que los golpes caen exactamente donde los pone la música.

    python corro.py cose quien        la ropa, simulada en todas las posturas
    python corro.py mira quien        una prueba con la luz del fuego
"""
import os
import sys
import time

import enseres as EN
import porteador as PO
from porteador import *

PISO = PO.SUELO
CANTO = {**par('CheekUp', .55), **par('UpperLidClosed', .50), **par('InnerBrowUp', .55), **par('MouthPullUp', .30), 'JawDrop': .62}
ALEGRE = {**par('CheekUp', .60), **par('MouthPullUp', .45), **par('UpperLidClosed', .30), **par('LowerLidUp', .4), 'JawDrop': .12}
SERENO = {**par('CheekUp', .30), **par('UpperLidClosed', .42), **par('MouthPullUp', .15), 'JawDrop': .04}

#       quién, cómo se sienta, qué hace, hacia dónde gira la cabeza, cuánto se echa adelante, manto (color, franja)
CORRO = dict(
    toca=dict(quien='balti', asiento=.40, hace='toca', cara=(10, 0), echa=16, manto=None),
    canta=dict(quien='balti2', asiento=.0, hace='canta', cara=(-6, 6), echa=10, manto=((.21, .175, .125), (.045, .030, .025))),
    joven=dict(quien='balti3', asiento=.0, hace='palmas', cara=(2, 0), echa=14, manto=None),
    ancho=dict(quien='balti4', asiento=.16, hace='palmas', cara=(-2, -14), echa=18, manto=((.075, .080, .100), (.30, .27, .21))),
    quinto=dict(quien='balti5', asiento=.0, hace='palmas', cara=(-4, 10), echa=12, manto=((.20, .060, .035), (.33, .27, .18))))
#       las posturas de cada oficio: (nombre, mando de la mano izquierda, de la derecha, boca)
POSES = dict(toca=[('aa', 0, 0, 0), ('ab', 0, 1, 0), ('ba', 1, 0, 0), ('aac', 0, 0, 1)], canta=[('calla', 0, 0, 0), ('canta', 1, 1, 1), ('calla_c', 0, 0, 1)], palmas=[('abre', 0, 0, 0), ('cierra', 1, 1, 0), ('abre_c', 0, 0, 1)])
TAMBOR = np.array((0.0, 0.0, .455))                                         # dónde está el bidón, visto desde quien lo toca


class Sentado:
    def __init__(self, cual):
        self.cual = cual
        self.q = q = CORRO[cual]
        c = self.c = Cuerpo(QUIEN[q['quien']]['formas'])
        c.nombre = self.quien = q['quien']
        self.poses = {n: (a, b, m) for n, a, b, m in POSES[q['hace']]}

    def pose(self, izq=0.0, der=0.0, boca_=0.0, s=1.0):
        c, q, h = self.c, self.q, self.q['asiento']
        e = q['echa'] + (2 if q['hace'] == 'toca' else 0) * (izq + der) - 7 * boca_ * (q['hace'] == 'canta')
        p = {'root': [('g', X, -13 if h < .1 else -5)]}
        for u, k in (('spine05', .26), ('spine04', .26), ('spine03', .20), ('spine02', .15), ('spine01', .13)):
            p[u] = [('l', X, k * (e + (13 if h < .1 else 5)))]
        gx, gy = q['cara']
        gx = gx - 13 * boca_
        for u, k in (('neck01', .22), ('neck02', .24), ('neck03', .22), ('head', .32)):
            p[u] = [('l', X, k * (gx - .72 * e)), ('l', Y, k * gy), ('l', Z, k * 5 * boca_ * (-1 if q['hace'] == 'canta' else 1))]
        ge = {k: v for k, v in QUIEN[c.nombre]['gesto'].items()}
        a, b = (SERENO if q['hace'] in ('canta', 'toca') else ALEGRE), CANTO
        for k in set(a) | set(b):
            ge[k] = a.get(k, 0) * (1 - boca_) + b.get(k, 0) * boca_
        p.update(gesto(**{k: v for k, v in ge.items() if isinstance(v, (int, float))}) if any(isinstance(v, (int, float)) for v in ge.values()) else ge)
        rep = {}
        for l in 'LR':
            if q['hace'] == 'toca':
                k_ = izq if l == 'L' else der                                    # en el aire, los dedos sueltos; en el parche, la palma plana
                rep[l] = mano(c, p, l, tuple(np.array((14, 20, 12)) * (1 - k_) + np.array((3, 7, 4)) * k_), abre=(5, 5, 0, -5, -9), pulgar=(2, 10, 6))
            elif q['hace'] == 'canta' and l == 'R':
                rep[l] = mano(c, p, l, tuple(np.array((34, 34, 20)) * (1 - der) + np.array((20, 18, 10)) * der), abre=(2, 2, 0, -2, -4), pulgar=(6, 12, 8))
            else:
                rep[l] = mano(c, p, l, (10, 13, 8), abre=(3, 3, 0, -3, -6), pulgar=(-2, 6, 6))
        c.posa(p, s)
        hip = .5 * (c.punto('upperleg01.L') + c.punto('upperleg01.R'))
        r = np.array((0, PISO + .115 + h, 0)) - hip
        me = {}
        for l, sg in (('L', 1), ('R', -1)):
            if q['hace'] == 'toca':
                me[l] = (np.array((sg * .30, PISO + .085, .40)), np.array((sg * .60, 1.0, .55)))
            elif h > .1:
                me[l] = (np.array((sg * .15, PISO + .085, .40)), np.array((sg * .55, 1.0, .5)))
            else:                                                               # piernas cruzadas
                me[l] = (np.array((-sg * .085, PISO + .075 + .05 * (l == 'L'), .30 + .07 * (l == 'R'))), np.array((sg * 1.0, .32, .55)))
        p = piernas(c, p, r, me)
        c.posa(p, 1.0, r)
        hb = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))                # entre los hombros
        me, ori = {}, {}
        for l, sg, k in (('L', 1, izq), ('R', -1, der)):
            if q['hace'] == 'toca':
                to = PISO + .615                                              # el parche
                lo = np.array((sg * .070, to + .030, .325)) if l == 'R' else np.array((sg * .115, to + .034, .345))
                hi = lo + np.array((sg * .045, .175, -.045))
                w = hi * (1 - k) + lo * k
                d = np.array((-sg * .30, .62, 1.0)) * (1 - k) + np.array((-sg * .22, -.035, 1.0)) * k
                me[l], ori[l] = (w, np.array((sg * 1.0, -.35, -.5))), (d, np.array((sg * .15, 1.0, -.45 * (1 - k))))
            elif q['hace'] == 'canta':
                ro = np.array((sg * .27, PISO + .205 + h, .155))                       # sobre la rodilla
                if l == 'R':
                    oi = c.punto('head') + c.Rg['head'] @ np.array((-.118, .010, .045))
                    w = ro * (1 - k) + (oi + (-.050, -.115, .0)) * k
                    me[l] = (w, np.array((sg * 1.0, -.55, .05)))
                    ori[l] = (np.array((sg * .05, -.25, 1.0)) * (1 - k) + np.array((.30, 1.0, .12)) * k, np.array((sg * .1, 1.0, .2)) * (1 - k) + np.array((-.75, .10, -.75)) * k)
                else:
                    w = ro * (1 - k) + np.array((.235, hb[1] - .22, hb[2] + .36)) * k
                    me[l] = (w, np.array((sg * 1.0, -.7, -.1)))
                    ori[l] = (np.array((sg * .05, -.25, 1.0)) * (1 - k) + np.array((.42, .22, 1.0)) * k, np.array((sg * .1, 1.0, .2)) * (1 - k) + np.array((.25, -1.0, .15)) * k)
            else:
                y, z = hb[1] - .155, hb[2] + .27                                        # delante del pecho
                w = np.array((sg * .215, y - .035, z - .055)) * (1 - k) + np.array((sg * .043, y + (.012 if l == 'R' else -.012), z)) * k
                me[l] = (w, np.array((sg * 1.0, -.85, -.35)))
                ori[l] = (np.array((sg * (.10 * (1 - k) - .10), .80, .75)), np.array((sg * 1.0, .10, .10 + .25 * (1 - k))))
        p = brazos(c, p, r, me)
        for l in 'LR':
            p = orienta(c, p, r, l, *ori[l], rep[l])
        c.posa(p, 1.0, r)
        self.p, self.r = p, r
        return p, r


def cose_corro(ma, piezas=('shalwar', 'kameez')):
    """del cuerpo en reposo a la primera postura, y de ahí a las demás, parándose en cada una"""
    c = ma.c
    noms = [n for n in ma.poses if not n.endswith('c') or n == 'canta']
    ini, va, quieto = 30, 9, 9
    PR = [ma.pose(*ma.poses[n]) for n in noms]
    for j, (p, r) in enumerate(PR):
        PR[j] = ({k: v for k, v in p.items()}, r.copy())
    fr = [ini + quieto + j * (va + quieto) for j in range(len(noms))]             # el fotograma en que se guarda cada postura
    fin = fr[-1] + 1
    debajo = []
    for cual in piezas:
        t0 = time.time()
        V, F, W, pin = patron(c, cual)
        def anima(V, W):
            P, T = [], []
            for s in np.linspace(0, 1, 9):
                c.posa(PR[0][0], s, PR[0][1] * (.15 + .85 * s))
                P.append(c.piel(V=V, W=W)); T.append(1 + s * (ini - 1))
            for j in range(1, len(PR)):
                c.posa(PR[j - 1][0], 1.0, PR[j - 1][1])
                a = c.piel(V=V, W=W)
                P.append(a); T.append(fr[j - 1])
                c.posa(PR[j][0], 1.0, PR[j][1])
                P.append(c.piel(V=V, W=W)); T.append(fr[j - 1] + va)
            P.append(P[-1]); T.append(fin)
            return P, T
        PV = anima(V, W)
        v, f, w, _ = patron(c, 'cuerpo')
        PO_ = anima(v, w)
        vacia()

        def claves_t(o, P, T):
            o.shape_key_add(name='0')
            sk = o.data.shape_keys
            for k, q in enumerate(P):
                kb = sk.key_blocks[0] if k == 0 else o.shape_key_add(name=str(k))
                kb.data.foreach_set('co', bl(q).astype(np.float32).ravel())
                kb.interpolation = 'KEY_LINEAR'
            sk.use_relative = False
            for kb, fo in zip(sk.key_blocks, T):
                sk.eval_time = kb.frame
                sk.keyframe_insert('eval_time', frame=fo)
            an = sk.animation_data.action
            try:
                cu = an.fcurves
            except AttributeError:
                cu = an.layers[0].strips[0].channelbags[0].fcurves
            for u in cu:
                for kp in u.keyframe_points:
                    kp.interpolation = 'LINEAR'
        o = nueva(cual, bl(PV[0][0]), F)
        claves_t(o, *PV)
        for v_, f_, (P_, T_) in [(v, f, PO_)] + [(a[0], b, (a, t)) for a, b, t in debajo]:
            b = nueva('cuerpo', bl(P_[0]), f_)
            claves_t(b, P_, T_)
            b.modifiers.new('c', 'COLLISION')
            b.collision.thickness_outer, b.collision.cloth_friction = .004, 10
        su = nueva('suelo', bl(np.array(((-2, PISO + .012, -2), (2, PISO + .012, -2), (2, PISO + .012, 2), (-2, PISO + .012, 2)), float)), [[0, 3, 2, 1]], False)
        su.modifiers.new('c', 'COLLISION')
        if ma.q['asiento'] > .1:
            h = ma.q['asiento'] - .015
            Vb, Fb = K.caja(np.array((0, PISO + h / 2, -.07)), (.40, h, .34))
            as_ = nueva('asiento', bl(Vb), Fb, False)
            as_.modifiers.new('c', 'COLLISION')
        mat = dict(shalwar=dict(masa=.22, tenso=10, dobla=.12, crece=.05), kameez=dict(masa=.40, tenso=12, dobla=.22, crece=.03))[cual]
        mo = tela(o, pin, **{**dict(calidad=6, choque=.004, propio=0, fin=fin), **mat})
        mo.settings.pin_stiffness = .55
        mo.settings.air_damping = 3.0
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 1, fin
        S_, tod = {}, []
        for fo in range(1, fin + 1):
            sc.frame_set(fo)
            q = resultado(o)
            tod.append(q)
            if fo in fr:
                S_[noms[fr.index(fo)]] = q
        np.savez(f'{CA}c_{ma.cual}_{cual}.npz', F=np.array(F), R=V, **S_)
        cb = [np.stack([q[..., 0], q[..., 2], -q[..., 1]], -1) for q in tod]
        pas = sorted({*range(0, ini, 4), *[a - 1 for a in fr], *[a + va - 1 for a in fr[:-1]], fin - 1})
        debajo.append(([cb[k] for k in pas], F, [k + 1 for k in pas]))
        print('tela', ma.cual, cual, len(V), 'puntos ·', fin, 'fotogramas ·', f'{time.time() - t0:.0f} s', flush=True)


def prenda_c(ma, cual, nom):
    d = np.load(f'{CA}c_{ma.cual}_{cual}.npz')
    n = nom if nom in d.files else {'aac': 'aa', 'abre_c': 'abre', 'calla_c': 'calla'}[nom]
    P = d[n]
    return np.stack([P[:, 0], P[:, 2], -P[:, 1]], -1), [list(map(int, q)) for q in d['F']], d['R']


def manto_abierto(ma):
    """una manta de lana sobre los hombros, abierta por delante: cae por la espalda y se queda en el suelo"""
    import mantos as MA
    c = ma.c
    a, b, m = ma.poses[next(iter(ma.poses))]
    p, r = ma.pose(a, b, m)
    ruta = f'{CA}c_{ma.cual}_manto.npz'
    hu = lambda W, V: (sum(W[:, c.ib[k]] for k in ('spine01', 'spine02', 'spine03', 'spine04', 'spine05', 'clavicle.L', 'clavicle.R', 'upperarm01.L', 'upperarm01.R', 'upperarm02.L', 'upperarm02.R', 'shoulder01.L', 'shoulder01.R') if k in c.ib) > .5) & (V[:, 1] < c.punto('neck01')[1] + .03)
    top = c.punto('neck01')[1] + .015
    MA.manto(c, p, r, ruta, hu, lambda th: top - .055 * np.exp(-(th / 1.0) ** 2) * 0 - .03 * np.abs(np.sin(th)) ** 2, lambda th: np.full_like(th, PISO + .03) + .10 * np.exp(-(th / .8) ** 2), holgura=.045,
             pliegue=lambda th, y, t: .016 * np.sin(th * 9 + 2 * np.sin(th * 2)) * (1 - t) ** .7 + .06 * (1 - t) ** 2, sujeta=lambda co: ((co[:, 2] > .965) & (np.abs(co[:, 0]) > .5)) * .9, cae=.30, cuadros=34, corta_=lambda co: np.abs(co[:, 0]) < .62 - .12 * co[:, 2], masa=.5, tenso=14, dobla=1.2)


def viste_corro(ma, nom, tambor=True, manto=True):
    """la persona entera en una de sus posturas"""
    c, q = ma.c, QUIEN[ma.quien]
    ma.pose(*ma.poses[nom])
    rostro_h(c, ma.quien, None, .10 if ma.q['hace'] == 'toca' else .0)
    zona = lambda V: np.abs(V[:, 0]) > np.abs(c.cab['wrist.L'][0]) - .075
    piel(c, 'balti', zona, frio=.15, sub=2)
    gorro3(c, ma.quien, q['gorro'])
    o = K.bufanda(c)
    o.data.materials.clear()
    o.data.materials.append(K.material('bufanda', q['panuelo'], .95, brillo=.1, relieve=((420, .0016), (70, .003)), tinte=.25, pelusa=.4))
    lana = lambda n, col, **k: K.material(n, col, .92, **{**dict(brillo=.10, relieve=((620, .0008), (60, .0022)), tinte=.16, pelusa=.25), **k})
    Vc, Fc, Wc, _ = patron(c, 'chaleco')
    Pc = c.piel(V=Vc, W=Wc)
    for cual, idx in (('shalwar', 3), ('kameez', 2)):
        P, F, R = prenda_c(ma, cual, nom)
        P = alisa(P, F, 3, .5)
        if cual == 'kameez':
            k = (np.abs(R[:, 0]) < .21) & (R[:, 1] > .0) & (R[:, 1] < .66)
            P[k] = remete(P[k], Pc, Fc)
            tapa = (np.abs(R[:, 0]) < .135) & (R[:, 1] > .13) & (R[:, 1] < .58) & ~((R[:, 2] > .02) & (np.abs(R[:, 0]) < .065))
            tapa |= (R[:, 1] > .598) & (np.abs(R[:, 0]) < .115)
            F = [g for g in F if not all(tapa[i] for i in g)]
        P = alisa_borde(P, F)
        o = nueva(cual, bl(P), F)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .0025
        K.pon(o, lana(cual, q[cual]), idx, 1)
    o = nueva('chaleco', bl(Pc), Fc)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .007
    K.pon(o, lana('chaleco', q['chaleco'], relieve=((300, .0016), (80, .003)), pelusa=.35), 4, 1)
    cue, med = K.material('media', (.30, .27, .23), .95, brillo=.08, relieve=((500, .0014),), pelusa=.4), K.material('media', (.27, .25, .23), .95, brillo=.08, relieve=((500, .0014),), pelusa=.4)
    for l in 'LR':
        zapato(c, l, cue, med)
    if manto and ma.q['manto'] and os.path.exists(f'{CA}c_{ma.cual}_manto.npz'):
        d = np.load(f'{CA}c_{ma.cual}_manto.npz')
        P, F, R = d['P'], [list(map(int, f)) for f in d['F']], d['R']
        P = alisa_borde(P, F, 10)
        o = nueva('manto', P, F)
        a, b = (np.array(x) for x in ma.q['manto'])
        y = R[:, 1] - PISO
        fr = sum(ss(.012, .007, np.abs(y - h)) for h in (.10, .14, .22, .52)) + ss(.030, .024, np.abs(y - .18)) + ss(.05, .03, np.abs(np.abs(R[:, 0]) - .66))
        K.colorea(o, a + (b - a) * np.clip(fr, 0, 1)[:, None])
        o.modifiers.new('g', 'SOLIDIFY').thickness = .006
        K.pon(o, K.material('manta', rug=.95, atributo='tono', brillo=.08, relieve=((360, .0016), (50, .004)), pelusa=.5), 6, 1)
    if ma.q['hace'] == 'toca' and tambor:
        h = .60
        G = rot(X, 180)
        EN.bidon((G, np.array((0, PISO + h / 2 + .003, TAMBOR[2]))), (0, 0, 0), nombre='tambor')
    if ma.q['asiento'] > .1:
        h = ma.q['asiento'] - .015
        EN.caja((np.eye(3), np.array((0, PISO + h / 2, -.07))), (0, 0, 0), (.44, h, .34), lineas=(('25 KG', 170, 320),))


def fuego_luz(donde, k=1.0, luna=1.0, giro=None):
    """la hoguera: una bola de luz a dos palmos del suelo; y la noche, que casi no alumbra"""
    l = bpy.data.lights.new('fuego', 'POINT')
    l.energy, l.color, l.shadow_soft_size = 108 * k, (1.0, .45, .15), .16
    o = bpy.data.objects.new('fuego', l)
    o.location = bl(np.array([donde], float))[0]
    bpy.context.scene.collection.objects.link(o)
    luna_a = np.array((.35, -.62, .70))
    sol(luna_a if giro is None else luna_a @ giro, .80 * luna, (.42, .58, 1.0), 6)
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.10, .17, .42, 1), .12


def toma(cual, ruta, nom, cam, muestras=16, luz={}, **k):
    """una postura, desde una cámara y con el fuego donde está de verdad"""
    import camaras as CM
    t0 = time.time()
    ma = Sentado(cual)
    vacia()
    viste_corro(ma, nom, **k)
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))
    R, p = CM.sitio(cual)
    fuego_luz((CM.FUEGO + (0, .34, 0) - p) @ R, giro=R, **luz)
    t1 = time.time()
    exporta(ruta + '.npz', cam)
    if muestras:
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'montar {t1 - t0:.0f} s · pintar {time.time() - t1:.0f} s', flush=True)


if __name__ == '__main__':
    S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'salida', '')                      # las pruebas
    ma = Sentado(sys.argv[2])
    if sys.argv[1] == 'cose':
        cose_corro(ma)
        if ma.q['manto']:
            manto_abierto(ma)
    elif sys.argv[1] == 'huesos':                                                # la postura, en gris y al momento
        sys.path.insert(0, os.path.join(AQUI, '..'))
        import raster as RA
        F = np.array([q for f in ma.c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        fil = []
        for az in (0, 50, 90):
            a = np.radians(az)
            cam = RA.CamaraB(330, 420, (np.sin(a) * 5, .0, np.cos(a) * 5), (0, -.32, .12), 130)
            fil.append(np.hstack([(ma.pose(*ma.poses[n]), RA.gris(cam, ma.c.piel().astype(np.float32), F, (np.sin(a) * .5 - .5, .7, np.cos(a) * .7 + .3)))[1] for n in ma.poses]))
        cv2.imwrite(S + f'hu_{ma.cual}.jpg', np.clip(np.vstack(fil), 0, 255).astype(np.uint8))
    elif sys.argv[1] == 'mira':
        import revela
        for nom in sys.argv[3].split(','):
            vacia()
            viste_corro(ma, nom)
            a = np.radians(float(sys.argv[4]) if len(sys.argv) > 4 else 25)
            camara((np.sin(a) * 4, .10, np.cos(a) * 4), (0, -.30, .15), 92, 640, 640)
            fuego_luz((.0, PISO + .32, 1.15))
            pases(S + f'co_{ma.cual}_{nom}.exr', 12)
            C, I, Z_ = revela.lee(S + f'co_{ma.cual}_{nom}.exr')
            a = np.clip(C[..., 3:4], 0, 1)
            cv2.imwrite(S + f'co_{ma.cual}_{nom}.jpg', np.clip(revela.tono(np.where(a > .02, C[..., :3] / np.maximum(a, .02), 0)) * a + np.array((26, 30, 52)) * (1 - a), 0, 255)[..., ::-1].astype(np.uint8))
