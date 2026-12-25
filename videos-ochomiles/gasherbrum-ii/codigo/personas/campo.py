"""campo.py — las cosas del campamento: la montaña apoyada en el suelo, los bultos amontonados y el fardo del que sale el tambor."""
import os
import sys
import time

import camaras as CM
import corro as CO
import enseres as EN
import porteador as PO
from porteador import *


def _camara(cam):
    camara(cam['ojo'], cam['mira'], cam['lente'], cam['W'], cam['H'], cam.get('corr', (0, 0)))


def monte(ruta, cam, luz, muestras=24):
    """la carga sola, en los ejes de quien la lleva. luz: 'fuego', 'noche' o 'alba'"""
    t0 = time.time()
    vacia()
    EN.monta('monte', AN_bulto(0.0))
    _camara(cam)
    alumbra(luz)
    exporta(ruta + '.npz', cam)
    if muestras:
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'{time.time() - t0:.0f} s', flush=True)


def AN_bulto(t):
    import andar as AN
    return AN.bulto(t)


def alumbra(luz):
    n = bpy.context.scene.world.node_tree.nodes['Background']
    if luz == 'fuego':
        CO.fuego_luz(CM.de_carga(CM.FUEGO + (0, .40, 0)), 2.6, 1.3, giro=CM.gira(CM.CARGA_G))
    elif luz == 'noche':
        sol((.55, -.42, .58), 1.05, (.42, .58, 1.0), 4)
        n.inputs[0].default_value, n.inputs[1].default_value = (.10, .17, .42, 1), .20
    elif luz == 'alba':
        sol((-.90, -.36, -.22), 5.0, (1.0, .66, .40), 1.0)
        n.inputs[0].default_value, n.inputs[1].default_value = (.27, .38, .80, 1), .50


PILA = [('fardo', -2.42, -2.35, 24, dict(seed=3)), ('caja', -1.86, -2.72, -14, dict(lineas=(('Nº 061', 190, 235), ('25 KG', 150, 430)))), ('bidon', -2.95, -2.05, 0, {}), ('fardo', 2.22, -1.62, -30, dict(seed=9, rayas=False)), ('bidon', 1.98, -2.25, 0, {}), ('bidon', 2.62, -1.95, 0, {})]


def pila(ruta, cam, muestras=20):
    """los bultos del día, amontonados alrededor. En los ejes del campamento"""
    t0 = time.time()
    vacia()
    for q, x, z, g, k in PILA:
        T = (CM.gira(g), np.array((x, CM.PISO, z)))
        getattr(EN, q)(T, (0, dict(fardo=.33, caja=.29, bidon=.30)[q], 0), **k)
    _camara(cam)
    CO.fuego_luz(CM.FUEGO + (0, .40, 0), 2.6, 1.3)
    exporta(ruta + '.npz', cam)
    if muestras:
        pases(ruta + '.exr', muestras)
    print(os.path.basename(ruta), f'{time.time() - t0:.0f} s', flush=True)


def tambor(ruta, cam, muestras=24):
    """el bidón solo, boca abajo donde lo va a tocar: es el que llega volando. En los ejes de quien toca"""
    vacia()
    h = CO.ALTO_T if hasattr(CO, 'ALTO_T') else .60
    G = np.diag((1.0, -1.0, -1.0))
    EN.bidon((G, np.array((0, CO.PISO + h / 2 + .003, CO.TAMBOR[2]))), (0, 0, 0), nombre='tambor')
    _camara(cam)
    R, p = CM.sitio('toca')
    CO.fuego_luz((CM.FUEGO + (0, .34, 0) - p) @ R, giro=R)
    exporta(ruta + '.npz', cam)
    pases(ruta + '.exr', muestras)
