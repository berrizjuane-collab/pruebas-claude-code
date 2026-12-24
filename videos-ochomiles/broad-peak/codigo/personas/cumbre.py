"""cumbre.py — dos veces en la misma cima, con el mismo encuadre: 1957 (Diemberger y Buhl) y 1984 (Diemberger y Julie Tullis).

    python3 cumbre.py vista 57|84                       poses en gris
    python3 cumbre.py cose 57|84 quien anorak|pantalon
    python3 cumbre.py monta 57|84 k W H muestras
"""
from montanero import *

DUR, CLAVE = 7.6, 1.9
CAM = dict(ojo=(0.0, 1.60, 2.95), mira=(0.0, 1.405, 0), lente=70.0, corr=(-.105, 0.0))
suelo = lambda x, z: 0.0
g_f = lambda q: q + '_lightskinned_female_diffuse.png'

QUIEN['kurt84'] = dict(formas={JM: .15, VM: .85, UM: .55, UV_: .45, 'head/head-oval': .35, **lados('cheek/%s-cheek-bones-incr', .35)}, edad=1.15,
                       gesto=FRIO(JawDrop=.05, **par('MouthPullUp', .30, .06)), piel=dict(foto=f_('middleage'), tinte=(.88, .69, .57), sangre=.60, sombra=.45, relieve=.0016), vello=(.85, .0090, (.25, .205, .165)), iris=(.07, .06, .04),
                       ropa='pluma', anorak=(.47, .245, .050), pantalon=(.06, .07, .10), gorro=(.05, .075, .13), guante=(.055, .05, .055), mascara=(.10, .085, .07))
QUIEN['julie84'] = dict(formas={JF: .45, VF: .55, UF: .8, UFV: .2, 'head/head-oval': .55, **lados('cheek/%s-cheek-bones-incr', .25)}, edad=.55,
                        gesto=FRIO(JawDrop=.08, **par('MouthPullUp', .62, .10)), piel=dict(foto=g_f('middleage'), tinte=(.92, .73, .62), sangre=.60, sombra=.10, relieve=.0011), vello=(0, .001, (.10, .06, .03)), iris=(.05, .08, .09),
                        ropa='pluma', anorak=(.030, .118, .165), pantalon=(.030, .118, .165), gorro=(.50, .47, .42), guante=(.055, .05, .055), pelo=(.125, .070, .034), mascara=(.22, .10, .03))

# de cerca, y con el sol ya bajo, los ojos se abren un poco más que en la marcha
CERCA = lambda **k: gesto(**{**par('UpperLidClosed', .15), **par('LowerLidUp', .34), **par('CheekUp', .24), **k})
QUIEN['buhl57'] = dict(QUIEN['buhl57'], gesto=CERCA(JawDrop=.045, **par('InnerBrowUp', .45)), piel=dict(QUIEN['buhl57']['piel'], sangre=.55))
QUIEN['kurt57'] = dict(QUIEN['kurt57'], gesto=CERCA(JawDrop=.03, **par('MouthPullUp', .42, .08)), piel=dict(QUIEN['kurt57']['piel'], sangre=.50))
QUIEN['kurt84']['gesto'] = CERCA(JawDrop=.05, **par('MouthPullUp', .30, .06))
QUIEN['julie84']['gesto'] = CERCA(JawDrop=.07, **par('MouthPullUp', .62, .10))

for _q, _k in (('kurt84', 1.2), ('julie84', .6)):
    QUIEN[_q] = dict(QUIEN[_q], formas={**QUIEN[_q]['formas'], **rasgos(_k)})

SOLES = {'57': dict(sol=((.80, -.085, -.60), 6.2, (1.0, .42, .17), .6), cielo=((.20, .30, .66), .46)),
         '84': dict(sol=((-.42, -.52, -.74), 3.9, (1.0, .955, .87), .6), cielo=((.34, .52, .92), .58))}


def gente(cual):
    if cual == '57':
        b = DePie('buhl57', suelo, -.285, .10, -14, lean=20, cabeza=-9, gira=-10, ladea=5, apoyo='R', piolet=(.36, -.03), alto=.955, fase=.3)
        k = DePie('kurt57', suelo, .275, -.10, -8, lean=4, cabeza=-1, gira=-17, ladea=2, apoyo='L', hombro=(b, 'R'))
        return {'kurt57': k, 'buhl57': b}
    j = DePie('julie84', suelo, -.255, .06, -10, lean=5, cabeza=-2, gira=8, ladea=-4, apoyo='R', piolet=(.36, .02), fase=.35)
    k = DePie('kurt84', suelo, .275, -.10, -8, lean=4, cabeza=-1, gira=-17, ladea=2, apoyo='L', hombro=(j, 'R'))
    return {'kurt84': k, 'julie84': j}


def monta(cual, k, W, H, muestras, solo=None, ruta=None, malla=False):
    sc = vacia()
    s = SOLES[cual]
    bg = sc.world.node_tree.nodes['Background'].inputs
    bg[0].default_value, bg[1].default_value = (*s['cielo'][0], 1), s['cielo'][1]
    t = min(k * CLAVE, DUR)
    G = gente(cual)
    for q, ma in G.items():
        if solo in (None, q):
            m = viste_marcha(ma, f'cumbre{cual}_' + q, t, None, gaf=1.0, pies=cual == '57')
            if QUIEN[q].get('pelo'):
                import pelo
                pelo.melena(ma.c, m, [f'{CA}_cuello_{q}_{os.getpid()}.npz'], QUIEN[q]['pelo'], largo=.24, n=9000, viento=(.22, .05, .05), sin_flequillo=True, vol=.018, bajo=.022)
    # la nieve de la cumbre, por debajo del cuadro, devuelve luz a las barbillas
    K.pon(nueva('suelo', bl(np.array([(-4, .55, -4), (4, .55, -4), (4, .25, 3), (-4, .25, 3)], float)), [[0, 1, 2, 3]], False), K.material('nieve', (.82, .85, .90), .9), 20)
    bpy.data.objects['suelo'].visible_camera = False
    sol(*s['sol'])
    camara(CAM['ojo'], CAM['mira'], CAM['lente'], W, H, CAM['corr'])
    ruta = ruta or f'{SA}cumbre{cual}_{k:02d}'
    exporta(ruta + '.npz', dict(CAM, W=W, H=H))
    if malla:
        return
    marco(ruta + '.npz')
    pases(ruta + '.exr', muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_marcha(gente(sys.argv[2])[sys.argv[3]], f'cumbre{sys.argv[2]}_' + sys.argv[3], sys.argv[4], 0.0, DUR, CLAVE)
    elif sys.argv[1] == 'malla':                                                # solo la geometría, para un render que ya está hecho
        for k in sys.argv[3:]:
            monta(sys.argv[2], int(k), 1920, 1080, 0, malla=True)
    elif sys.argv[1] == 'monta':
        monta(sys.argv[2], *(int(a) for a in sys.argv[3:7]))
    else:
        import cv2
        sys.path.insert(0, '..')
        import raster as RA
        from pose57 import malla_rapida, _patron
        cam = RA.CamaraB(960, 540, **CAM)
        f = []
        for cual in sys.argv[2:]:
            V, F, k = [], [], 0
            for q, ma in gente(cual).items():
                pat = {'p': _patron(ma.c, 'pantalon')['pantalon'], 'a': _patron(ma.c, 'anorak')['anorak']}
                v, ff = malla_rapida(ma, 0.0, pat)
                V.append(v); F.append(ff + k); k += len(v)
            f.append(RA.gris(cam, np.concatenate(V), np.concatenate(F)))
        cv2.imwrite(SA + 'cumbre_vista.jpg', np.hstack(f).astype(np.uint8), [1, 88])
