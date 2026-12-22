"""composiciones.py — tres maneras de mirar la misma cabaña.

    A  «Junto a la ventana»     tres cuartos: ventana a la izquierda, lienzo a la derecha, el rayo entre los dos
    B  «La condición humana»    frontal: el lienzo delante de la ventana y la montaña asomando alrededor
    C  «Desde la mesa»          a ras del chai: primer término desenfocado, lienzo y ventana detrás

    python3 composiciones.py A 1920 1080 96 ../salida/A        → A.exr, A_z.exr y A_aux.npz (luego, componer.py)
    opciones: --lienzo imagen.png (otro estado del cuadro) · --zona x0 y0 x1 y1 (solo un trozo, para revisar)
"""
import os
import sys
import time

import numpy as np

import apuntes
import cabana3d as cb
import enseres as en
import texturas
from taller import matriz

SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida')
CUADRO = os.path.abspath(os.path.join(SALIDA, 'ilustracion.png'))
RELIEVE = os.path.abspath(os.path.join(SALIDA, 'ilustracion_relieve.png'))

OPC = dict(
    A=dict(caballete=(1.02, -2.12, 0), giro=-15, mesa=(-0.70, -1.72, 0), mesa_g=3, taburete=(0.18, -2.36, 0),
           cam=(-1.02, -5.80, 1.46), az=18.6, cab=-5.6, lente=34, f=1.8, enfoque=(0.92, -2.12, 1.2),
           vista=dict(esc=0.54, giro=10.0, alza=-19.0)),
    B=dict(caballete=(-0.10, -1.02, 0), giro=0, z0=0.60, mesa=(1.30, -1.46, 0), mesa_g=-6, taburete=(-1.02, -1.72, 0),
           cam=(-0.10, -5.70, 1.50), az=0.0, cab=-4.0, lente=40, f=1.8, enfoque=(-0.10, -1.02, 1.2),
           vista=dict(esc=0.43, giro=0.0, alza=-7.5)),
    C=dict(caballete=(1.42, -2.02, 0), giro=9, mesa=(1.06, -3.86, 0), mesa_g=-4, taburete=(-0.95, -1.95, 0), tel=1.2,
           cam=(1.62, -4.82, 1.07), az=-17.5, cab=0.2, lente=25, f=2.2, enfoque=(1.42, -2.02, 1.2),
           vista=dict(esc=0.50, giro=-22.0, alza=-15.0)),
)


def bodegon(M, rng, orden='A'):
    """la mesa puesta: chai, pinceles, paleta, tizas y tubos"""
    h = en.mesa(M, rng)
    m = lambda x, y, g=0: M @ matriz((x, y, h), g)
    d = dict(A=dict(chai=(0.30, 0.02, 35), frasco=(-0.02, 0.15), paleta=(-0.24, -0.09, 12), tizas=(0.16, -0.17, 10), tubos=((0.36, -0.17, 200), (0.27, -0.215, 172), (0.10, 0.05, 150))),
             B=dict(chai=(-0.28, 0.02, 150), frasco=(-0.02, 0.14), paleta=(0.22, -0.07, -10), tizas=(-0.16, -0.17, 10), tubos=((-0.36, -0.17, 20), (0.02, -0.21, 12), (0.42, 0.15, 60))),
             C=dict(chai=(-0.02, -0.03, 205), frasco=(-0.34, 0.12), paleta=(0.30, 0.02, -16), tizas=(-0.26, -0.12, 10), tubos=((-0.42, -0.08, 40), (0.06, 0.17, 12), (0.42, 0.20, 60))))[orden]
    v = en.taza(m(*d['chai']), rng)
    en.frasco(m(*d['frasco']), rng)
    en.paleta(m(*d['paleta']), rng)
    en.tizas(m(*d['tizas']), rng)
    for (x, y, g), c in zip(d['tubos'], ((0.030, 0.050, 0.190), (0.42, 0.24, 0.08), (0.060, 0.12, 0.050))):
        en.tubo_oleo(m(x, y, g), rng, c)
    return v


def recuerdos(rng, orden='A'):
    """la pared del oeste y los papeles del muro del fondo"""
    y = {'A': -1.74, 'B': -1.25, 'C': -1.10}[orden]
    M = matriz((cb.OESTE - 0.018, y, 1.83), -90)           # local x → sur… hacia la ventana; local −y → dentro
    en.colgador(M, rng, 1.05, (-0.30, 0.06, 0.21, 0.42))
    en.piolet(M @ matriz((0.135, -0.075, 0.018), 0, 0, 0), rng)
    en.cuerda(M @ matriz((-0.30, -0.035, 0.030)), rng)
    mp, la, co = apuntes.prepara()
    x0 = cb.VENTANA['x'] + cb.VENTANA['w'] / 2 + 0.115
    M = matriz((0, -0.012, 0))
    en.hojas_boceto(M, rng, [(mp, x0 + 0.42, 1.66, 0.36, 0.43, 1.5), (la, x0 + 0.40, 1.25, 0.33, 0.22, -2.2), (co, x0 + 0.76, 1.42, 0.24, 0.16, 2.6)])


def monta(op, cuadro=CUADRO, relieve=RELIEVE, seed=1953, sol=15.0, cielo=2.0, relleno=1.15, tel=1.45):
    o = OPC[op]
    cb.nueva()
    paños = cb.habitacion(seed)
    rng = np.random.default_rng(seed + ord(op))
    Mc, Ml, obj = en.caballete(o['caballete'], o['giro'], rng, cuadro, relieve, o.get('z0'))
    en.gotas(o['caballete'], rng)
    chai = bodegon(matriz(o['mesa'], o['mesa_g']), rng, op)
    recuerdos(rng, op)
    zt = en.taburete(matriz(o['taburete'], 20), rng)
    en.pakol(matriz((o['taburete'][0] + 0.01, o['taburete'][1], zt - 0.004), 40), rng)
    cb.luces(sol, cielo, relleno)
    ram = cb.ramas()
    cb.vista(o.get('tel', tel), ojo=(o['cam'][0], o['cam'][1], o['cam'][2]), **o['vista'])
    a, c = np.radians(o['az']), np.radians(o['cab'])
    mira = np.array(o['cam']) + (np.sin(a) * np.cos(c), np.cos(a) * np.cos(c), np.sin(c))
    cb.camara(o['cam'], mira, o['lente'], o['f'], float(np.linalg.norm(np.array(o['enfoque']) - np.array(o['cam']))))
    return dict(paños=paños, chai=chai, Ml=np.array(Ml), op=op, ramas=ram)


def saca(ruta, W, H, spp, info, umbral=0.02):
    """render principal (con desenfoque de lente) + profundidad limpia + datos para el rayo y el vapor"""
    import bpy
    import haz
    cb.ajustes(W, H, spp, umbral)
    sc = bpy.context.scene
    t0 = time.time()
    cb.render(ruta + '.exr')
    t1 = time.time() - t0
    d = sc.camera.data.dof
    d.use_dof, sc.cycles.use_denoising, sc.cycles.samples, sc.cycles.max_bounces = False, False, 1, 0
    cb.render(ruta + '_z.exr')
    d.use_dof = True
    cam = haz.Camara(sc.camera, W, H)
    cajas = [haz.caja(info['Ml'], (-0.675, -0.002, 0), (0.675, 0.026, 0.90))]
    np.savez(ruta + '_aux.npz', cam=np.array(cam.__dict__, dtype=object), paños=haz.paños_de(info['paños'][1], (-1, 0, 0)), cajas=np.array(cajas),
             chai=info['chai'], ramas=np.array(info['ramas'], dtype=object), sol=cb.direccion(cb.SOL_AZ, cb.SOL_EL))
    return t1


if __name__ == '__main__':
    op, W, H, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), os.path.abspath(sys.argv[5].replace('.exr', ''))
    t0 = time.time()
    if op == 'mesa':                                         # prueba de cerca de los enseres
        info = monta('A')
        x, y = OPC['A']['mesa'][:2]
        cb.camara((x + 0.15, y - 0.95, 1.16), (x + 0.02, y - 0.02, 0.80), 36, 5.6)
    elif op == 'gorro':
        info = monta('A')
        x, y = OPC['A']['taburete'][:2]
        cb.camara((x - 0.42, y - 0.95, 0.98), (x, y, 0.47), 50, 8.0)
    elif op == 'pared':
        info = monta('A')
        cb.camara((1.55, -3.45, 1.60), (2.58, -1.72, 1.52), 46, 6.0)
    elif '--lienzo' in sys.argv:                             # la misma escena con otro estado del cuadro (p. ej. el lienzo oscuro)
        info = monta(op, os.path.abspath(sys.argv[sys.argv.index('--lienzo') + 1]), None)
    else:
        info = monta(op)
    print('montada', round(time.time() - t0, 1), 's')
    if '--zona' in sys.argv:                                 # prueba a tamaño real de un trozo: x0 y0 x1 y1 en fracciones, y0 arriba
        import bpy
        z = [float(q) for q in sys.argv[sys.argv.index('--zona') + 1:][:4]]
        cb.ajustes(W, H, spp)
        r_ = bpy.context.scene.render
        r_.use_border = r_.use_crop_to_border = True
        r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = z[0], z[2], 1 - z[3], 1 - z[1]
        cb.render(out + '.exr')
        sys.exit()
    print('render', round(saca(out, W, H, spp, info), 1), 's')
