"""pov.py — las manos del anfitrión vistas desde sus propios ojos: la que mide con el pulgar, la que tacha, la que frota el hielo del cristal
y la que enseña la amonita y se cierra.

    python pov.py huesos [poses]                    en gris y al momento → salida/p.jpg
    python pov.py cose                              la manga, por todas las posturas
    python pov.py toma <pose> [muestras]            salida/pv_<pose>.exr / .npz

El cuerpo mira hacia +z y la cámara está en sus ojos: lo que en su cuerpo es −x, en la pantalla es la derecha.
"""
import json
import os
import sys
import time

from lodge import *

SA = '../../salida/'
FPX = 1650.0
CAMP = dict(W=1920, H=1080, lente=FPX / 1920 * 36, corr=(0.0, 0.0))


def ojos0(c, p, r):
    return c.punto('head') + (0, .075, .085)


#         (px, py) en pantalla y distancia: dónde pasa el mango por el puño; eje: hacia dónde apunta el pincel (de la virola a las cerdas), en cuerpo
E_ = lambda u, v, d: np.array((-(u - 960) / FPX * d, -(v - 540) / FPX * d, d))
AR, FR = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))
POV = {
    'mide0': dict(que='mide', sitio=(1190, 800, .392), eje=(.02, 1, .05), hacia=(.16, .20, 1.0), dorso=(-1.0, .22, -.10), desliza=.050),
    'mide1': dict(que='mide', sitio=(1190, 800, .392), eje=(.02, 1, .05), hacia=(.16, .20, 1.0), dorso=(-1.0, .22, -.10), desliza=.012),
    'pinta0': dict(que='pinta', sitio=(1010, 640, .335), hacia=(.42, .70, .57), dorso=(-.70, .08, -.70)),
    'pinta1': dict(que='pinta', sitio=(1010, 640, .335), hacia=(.28, .78, .56), dorso=(-.76, .10, -.64)),
    'frota0': dict(que='abierta', sitio=(1000, 600, .40), hacia=(.20, .95, .22), dorso=(.05, .22, -1.0), curva=(8, 12, 8), abre=(16, 8, 1, -6, -14), pulgar=(-14, 4, 4)),
    'frota1': dict(que='abierta', sitio=(1000, 600, .40), hacia=(-.12, .97, .20), dorso=(-.10, .20, -1.0), curva=(10, 14, 10), abre=(12, 6, 1, -4, -10), pulgar=(-10, 8, 6)),
    'palma': dict(que='abierta', sitio=(960, 610, .335), hacia=(.10, .42, .90), dorso=(.10, -.90, .42), curva=(16, 22, 14), abre=(14, 7, 1, -5, -12), pulgar=(-16, 6, 8)),
    'cierra1': dict(que='abierta', sitio=(960, 610, .335), hacia=(.08, .40, .91), dorso=(.12, -.90, .40), curva=(44, 58, 34), abre=(8, 4, 1, -3, -6), pulgar=(4, 22, 20)),
    'cierra2': dict(que='abierta', sitio=(960, 610, .335), hacia=(.05, .36, .93), dorso=(.20, -.90, .30), curva=(74, 92, 52), abre=(2, 1, 0, -1, -2), pulgar=(22, 40, 38)),
    'puno': dict(que='abierta', sitio=(960, 620, .335), hacia=(.00, .30, .95), dorso=(-.10, .95, -.25), curva=(80, 98, 56), abre=(0, 0, 0, 0, 0), pulgar=(26, 48, 44)),
}
#            el pincel del rotulista: mango torneado, virola y cerdas. y: 0 en la punta de atrás
MANGO = [(.0018, .0), (.0040, .004), (.0050, .030), (.0062, .085), (.0068, .120), (.0058, .150), (.0050, .160)]
VIROLA = [(.0052, .158), (.0062, .162), (.0064, .185), (.0068, .188)]
CERDAS = [(.0066, .186), (.0082, .200), (.0080, .212), (.0052, .222), (.0010, .228)]


def base_ortonormal(eje):
    e = np.asarray(eje, float) / np.linalg.norm(eje)
    u = np.cross(e, (0, 0, 1.0))
    u /= np.linalg.norm(u)
    return np.stack([u, e, np.cross(u, e)], 1)


def postura_pov(c, n):
    """→ p, r, E (los ojos), pincel (origen, base) o None"""
    q = POV[n]
    p, r = planta(c, (0, 1.40, 0), -6, 0, 2.0, (12, 0, 0))
    c.posa(p, 1.0, r)
    E = ojos0(c, p, r)
    p['clavicle.R'] = [('g', Y, 14 if q['que'] != 'abierta' else 6), ('g', Z, -4)]
    c.posa(p, 1.0, r)
    rep = dedos(c, 'R', {k: (10, 12, 8) for k in (2, 3, 4, 5)})[1]
    S = E + E_(*q['sitio'])
    codo = (-.55, -.85, -.1)
    ha, do = np.array(q['hacia'], float), np.array(q['dorso'], float)
    ha /= np.linalg.norm(ha)
    if q['que'] == 'abierta':
        curva = {k: tuple(np.array(q['curva']) * (1 + .05 * (k - 3))) for k in (2, 3, 4, 5)}
        d = dedos(c, 'R', curva, abre=q['abre'], pulgar=q['pulgar'])[0]
        mu = S - ha * .085
        for _ in range(4):
            brazos(c, p, r, {'R': (mu, codo)})
            orienta(c, p, r, 'R', ha, do, rep)
            p.update(d)
            c.posa(p, 1.0, r)
            m = .5 * c.punto('wrist.R') + .5 * c.punto('finger3-1.R', True)
            mu = mu + (S - m)
        return p, r, E, None
    if q['que'] == 'mide':
        R = base_ortonormal(q['eje'])
        ej = R[:, 1]
        forma = {2: (62, 78, 40), 3: (70, 84, 42), 4: (76, 86, 42), 5: (80, 84, 40)}
        d = dedos(c, 'R', forma, abre=(0, 2, 0, -2, -4), pulgar=(0, 0, 0))[0]
        mu = S - ha * .09
        for _ in range(6):
            brazos(c, p, r, {'R': (mu, codo)})
            orienta(c, p, r, 'R', ha, do, rep)
            p.update(d)
            c.posa(p, 1.0, r)
            do_ = c.Rg['wrist.R'] @ rep
            m = .5 * (c.punto('finger2-1.R') + c.punto('finger4-1.R')) - do_ * .013 + ha * .024       # el hueco del puño
            mu = mu + 1.2 * (S - m)
        if os.environ.get('MIDE'):
            print(n, 'falta', np.round(1000 * (S - m)), 'mm')
        # el pulgar, estirado sobre el mango: es la regla. desliza: cuánto sube por él
        s = q['desliza']
        cab = c.punto('finger1-1.R')
        yema_ = S + ej * (.052 + s) - FR * .012 + np.array((.004, 0, 0))
        n1 = yema_ - cab
        p['finger1-1.R'] = [('a', n1 + ej * .02 - do_ * .02)]
        c.posa(p, 1.0, r)
        a = yema_ - c.punto('finger1-2.R')
        p['finger1-2.R'] = [('a', a - FR * .010 * (1 - s / .05))]
        c.posa(p, 1.0, r)
        p['finger1-3.R'] = [('a', ej + .10 * FR)]
        c.posa(p, 1.0, r)
        O = S - ej * .070
    else:
        # como se coge un lápiz: pinza de pulgar e índice, el corazón debajo, y la cola del mango en la horquilla
        mejor = None
        for g in np.arange(0, 1.7, .1):                                                      # se cierra la pinza hasta el grueso del mango
            forma = {2: tuple(np.array((30, 38, 16)) * (1 + .22 * g)), 3: (42 + 6 * g, 52 + 6 * g, 24), 4: (58, 66, 34), 5: (66, 68, 36)}
            d_ = dedos(c, 'R', forma, abre=(0, 3, 0, -2, -4), pulgar=tuple(np.array((14, 14, 16)) * (1 + .5 * g)))[0]
            p.update(d_)
            c.posa(p, 1.0, r)
            z = abs(np.linalg.norm(yema(c, 2, 'R', .4) - yema(c, 1, 'R', .4)) - .0125)
            if mejor is None or z < mejor[0]:
                mejor = z, d_
        d = mejor[1]
        mu = S - ha * .12
        for _ in range(6):
            brazos(c, p, r, {'R': (mu, codo)})
            orienta(c, p, r, 'R', ha, do, rep)
            p.update(d)
            c.posa(p, 1.0, r)
            mu = mu + (S - .5 * (yema(c, 2, 'R', .4) + yema(c, 1, 'R', .4)))
        if os.environ.get('MIDE'):
            print(n, 'falta', np.round(1000 * (S - .5 * (yema(c, 2, 'R', .4) + yema(c, 1, 'R', .4)))), 'mm')
        do_ = c.Rg['wrist.R'] @ rep
        rad = c.punto('finger2-1.R') - c.punto('finger4-1.R')
        rad /= np.linalg.norm(rad)
        hor = c.punto('finger2-1.R') + rad * .016 - do_ * .002
        R = base_ortonormal(S - hor)
        O = S - R[:, 1] * .172
        if os.environ.get('MIDE'):
            print(n, 'eje', np.round(R[:, 1], 2), 'pinza', np.round(1000 * np.linalg.norm(yema(c, 2, 'R', .4) - yema(c, 1, 'R', .4))), 'mm')
    return p, r, E, (O, R)


def pincel(O, R, color):
    ma = K.material('mangop', (.20, .035, .022), .35, brillo=.5, relieve=((90, .0005),), tinte=.25)
    vi = K.material('virola', (.55, .52, .47), .28, metal=.9, relieve=((300, .0004),))
    ce = K.material('cerdas', color, .6, brillo=.35, relieve=((900, .0009), (260, .0010)), tinte=.12)
    for nom, P, m, idx in (('mango', MANGO, ma, 5), ('virola', VIROLA, vi, 6), ('cerdas', CERDAS, ce, 7)):
        q = perfil(P, 6)
        V, F = torno(np.vstack([[(0, q[0, 1])], q, [(0, q[-1, 1])]]), 40)
        if nom == 'cerdas':                                                                  # la pintura no carga pareja
            a = np.arctan2(V[:, 2], V[:, 0])
            V = V * np.c_[1 + .07 * np.sin(5 * a + 1), np.ones(len(V)), 1 + .07 * np.sin(5 * a + 1)] + np.c_[np.zeros(len(V)), .0035 * np.sin(3 * a) * (V[:, 1] > .21), np.zeros(len(V))]
        K.pon(nueva(nom, bl(V @ R.T + O), F), m, idx, 1)


def amonita(S, R, r=.0325, vueltas=3.6, abre=.105):
    """un shaligram: piedra negra de río abierta en dos, con la espiral y sus costillas. S: centro; R: columnas (x, normal, z)"""
    n, m = 1700, 22
    a = np.linspace(-vueltas * 2 * np.pi, 0, n)
    ra = r * np.exp(abre * a)
    an = ra * (np.exp(abre * 2 * np.pi) - 1) / np.exp(abre * 2 * np.pi)                       # cada vuelta apoya en la anterior
    b = np.arange(m) / m * 2 * np.pi
    A, B = np.meshgrid(np.arange(n), b, indexing='ij')
    co = 1 + .09 * np.cos(a * 13)[A] * np.clip(np.cos(B) + .6 * np.sin(B), -.2, 1)            # costillas
    rr = (ra - .5 * an)[A] + .53 * an[A] * np.cos(B) * co
    alto = (.0072 * (.42 + .58 * ra / r) - .50 * an)[A] + .50 * an[A] * np.sin(B) * co          # las vueltas de dentro, casi a la altura de la de fuera: la espiral entera a la vista
    V = np.stack([rr * np.cos(a)[A], alto + .0011 * (np.cos(a * 13)[A] * np.clip(np.sin(B), 0, 1)), rr * np.sin(a)[A]], -1).reshape(-1, 3)
    F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)]
    k = K.material('amonita', rug=.36, atributo='tono', brillo=.60, relieve=((260, .0003), (70, .0004)), tinte=.2)
    o = nueva('amonita', bl(V @ R.T + S), F)
    cr = np.clip(.5 + .5 * np.cos(a * 13)[A], 0, 1) ** 1.8 * np.clip(.15 + 1.1 * np.sin(B), 0, 1)              # la cresta de cada costilla, gastada por el río
    bo = np.clip(np.abs(np.cos(B)) * 1.25 - .35, 0, 1) ** 1.5                                  # y el surco entre vuelta y vuelta, negro
    K.colorea(o, ((np.array((.030, .030, .036)) + np.array((.40, .37, .31)) * cr[..., None]) * (1 - .88 * bo[..., None])).reshape(-1, 3))
    K.pon(o, k, 8)
    # la piedra donde vino, partida por arriba
    u, v = np.meshgrid(np.linspace(0, np.pi, 60), np.arange(96) / 96 * 2 * np.pi, indexing='ij')
    q = np.random.default_rng(5).normal(size=(6, 3)) * 1.6
    D = np.stack([np.sin(u) * np.cos(v), np.cos(u), np.sin(u) * np.sin(v)], -1).reshape(-1, 3)
    g = 1 + .05 * np.sin(D @ q.T + np.arange(6)).sum(1)
    P = D * g[:, None] * (r * 1.24, r * .55, r * 1.17) - (0, r * .16, 0)
    co_ = .0010 + .0008 * np.sin(P[:, 0] * 210 + 1) * np.sin(P[:, 2] * 170)                       # el corte
    P[:, 1] = -np.logaddexp(-P[:, 1] / .0011, -co_ / .0011) * .0011
    F = [[i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j] for i in range(59) for j in range(96)]
    K.pon(nueva('piedra', bl(P @ R.T + S), F), K.material('canto', (.040, .040, .045), .50, brillo=.4, relieve=((180, .0006), (40, .0012)), tinte=.3), 9)


GRUPO = dict(A=('mide0', 'mide1', 'pinta0', 'pinta1'), B=('frota0', 'frota1', 'palma', 'cierra1', 'cierra2', 'puno'))


def cose_pov(g):
    """la manga derecha, del hombro a la vuelta del puño: es lo único que se ve desde aquí"""
    c = hombre()
    PS = [postura_pov(c, n)[:2] for n in GRUPO[g]]
    bra = MANGA(c)
    a, b = c.cab['lowerarm01.R'], c.cab['wrist.R']
    ante = lambda V: np.where(V[:, 0] < 0, ((V - a) @ (b - a)) / np.linalg.norm(b - a) ** 2, -9)
    cose_poses(c, PS, 'camisa', CA + f'pv_camisa_{g}_.npz', lambda V, W: ((ante(V) > .62) & (bra(V, W) > .4)) | (V[:, 0] > 0) | (bra(V, W) < .30),
               lambda V, W: .016 * (1 - bra(V, W)) + .017 * bra(V, W), lambda V, W: np.maximum((bra(V, W) < .55) * 1.0, ((ante(V) > .52) & (bra(V, W) > .5)) * .95),
               masa=.22, dobla=.12, tenso=13, crece=.07)
    os.replace(CA + f'pv_camisa_{g}_.npz', CA + f'pv_camisa_{g}.npz')


COLOR = dict(mide=(.74, .70, .60), pinta=(.42, .035, .022))


def dobla(V):
    """lleva todas las piezas ya evaluadas a otra postura: V trae los mismos puntos y en el mismo orden que `exporta`"""
    dg = bpy.context.evaluated_depsgraph_get()
    k = 0
    for o in sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: o.name):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.clear()
        o.data = me
        n = len(me.vertices)
        M = np.linalg.inv(np.array(o.matrix_world))
        me.vertices.foreach_set('co', (V[k:k + n] @ M[:3, :3].T + M[:3, 3]).astype(np.float32).ravel())
        me.update()
        k += n
    assert k == len(V), (k, len(V))


def toma_pov(n, muestras=36):
    t0 = time.time()
    gira = n == 'gira'                                                                       # la mano a medio girar entre casi cerrada y puño: la malla la calcula esc_mar.py
    n = 'cierra2' if gira else n
    q = POV[n]
    c = hombre()
    p, r, E, pi = postura_pov(c, n)
    vacia()
    bg = bpy.context.scene.world.node_tree.nodes['Background'].inputs
    fuera_ = q['que'] != 'abierta'
    bg[0].default_value, bg[1].default_value = ((.30, .42, .70, 1), .55) if fuera_ else ((.20, .24, .32, 1), .16)
    if fuera_:                                                                                # al aire: el sol de la tarde que alumbra la montaña, por la izquierda
        sol(np.array((-.62, -.52, .30)), 3.6, (1.0, .84, .62), .6)
    elif n.startswith('frota'):                                                               # de noche, junto al cristal: el frío delante y la lámpara detrás
        area(tuple(E + (.25, .35, 1.4)), tuple(E + (0, 0, .45)), 1.0, 9, (.50, .66, 1.0))
        area(tuple(E + (-.9, .35, -.1)), tuple(E + (0, -.05, .45)), .5, 7.5, (1.0, .62, .32))
    else:
        area(tuple(E + (.8, .50, .55)), tuple(E + (0, -.10, .42)), .6, 13, (.86, .92, 1.0))
        area(tuple(E + (-.8, .15, .1)), tuple(E + (0, -.10, .42)), .5, 5.0, (1.0, .66, .36))
    manos_v(c, 'R', cal=.10 if fuera_ else 0.0)
    g = next(k for k, v in GRUPO.items() if n in v)
    P, F, _ = lee('pv_camisa_' + g, GRUPO[g].index(n))
    o = nueva('camisa', bl(alisa_borde(P, F)), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = .0016
    K.pon(o, K.material('camisa', (.54, .485, .39), .95, brillo=.08, relieve=((700, .0004), (60, .0008)), tinte=.12, pelusa=.25), 2, 1)
    puno(c, 'R')
    if pi:
        pincel(*pi, COLOR[q['que']])
    if n in ('palma', 'cierra1', 'cierra2'):
        do_ = c.Rg['wrist.R'] @ dedos(c, 'R', {k: (10, 12, 8) for k in (2, 3, 4, 5)})[1]
        m = .45 * c.punto('wrist.R') + .55 * c.punto('finger3-1.R', True) - do_ * .030
        ver = E - m                                                                            # la inclina hacia los ojos, que se vea la espiral; al cerrar, la recuesta
        ver = ver / np.linalg.norm(ver)
        lado = ver + do_ * (ver @ -do_)
        g = np.radians(dict(palma=38, cierra1=24, cierra2=9)[n])
        no = -do_ * np.cos(g) + lado / np.linalg.norm(lado) * np.sin(g)
        amonita(m - do_ * dict(palma=.013, cierra1=.007, cierra2=.002)[n], base_ortonormal(no))
    cam = dict(CAMP, ojo=tuple(E), mira=tuple(E + (0, 0, 1.0)))
    if gira:
        n = 'gira'
        dobla(np.load(SA + 'pv_gira_V.npy'))
    if q['que'] == 'pinta':                                                                  # al escribir, la mano sube y arrastra el brazo: hace falta el brazo entero
        cam.update(H=1500, corr=(.3453, -.2083))
    elif not fuera_:                                                                          # estas también suben: que no se vea dónde acaba el retrato
        cam.update(H=1520, corr=(0.0, -220 / 1920))
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], corr=cam['corr'])
    exporta(SA + f'pv_{n}.npz', cam)
    from montanero import marco
    marco(SA + f'pv_{n}.npz')
    pases(os.path.abspath(SA + f'pv_{n}.exr'), muestras)
    d = dict(np.load(SA + f'pv_{n}.npz'))
    extra = dict(ojos=E)
    if pi:
        extra['punta'] = pi[0] + pi[1][:, 1] * .226
    np.savez(SA + f'pv_{n}.npz', **d, **extra)
    print(n, f'{time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'cose':
        cose_pov(sys.argv[2])
    elif q == 'toma':
        for n in sys.argv[2].split(','):
            toma_pov(n, int(sys.argv[3]) if len(sys.argv) > 3 else 36)
    else:
        sys.path.insert(0, '..')
        import cv2
        import raster as RA
        c = hombre()
        F = np.array([q for f in c.G['body'] for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))])
        W_ = peso(c, [f'{b}.R' for b in BRAZO] + [b for b in c.orden if b.endswith('.R') and b.startswith(('finger', 'metacarpal'))]) > .5
        F = F[W_[F].all(1)]
        o = []
        for n in (sys.argv[2].split(',') if len(sys.argv) > 2 else POV):
            p, r, E, pi = postura_pov(c, n)
            V = c.piel().astype(np.float32)
            G = F
            if pi:
                q = np.array(MANGO + VIROLA + CERDAS)
                Vp, Fp = torno(np.vstack([[(0, 0)], q, [(0, q[-1, 1])]]), 24)
                Fp = np.array([t for f in Fp for t in ((f[0], f[1], f[2]), (f[0], f[2], f[-1]))])
                G = np.vstack([F, Fp + len(V)])
                V = np.vstack([V, Vp @ pi[1].T + pi[0]]).astype(np.float32)
            cam = RA.CamaraB(640, 360, tuple(E), tuple(E + (0, 0, 1.0)), CAMP['lente'], (0, 0))
            im = np.clip(RA.gris(cam, V, G, (.5, .6, -.5)), 0, 255).astype(np.uint8).copy()
            cv2.putText(im, n, (8, 24), 0, .7, (255, 255, 255), 1)
            o.append(im)
        while len(o) % 3:
            o.append(o[0] * 0)
        cv2.imwrite(SA + 'p.jpg', np.vstack([np.hstack(o[i:i + 3]) for i in range(0, len(o), 3)]))
