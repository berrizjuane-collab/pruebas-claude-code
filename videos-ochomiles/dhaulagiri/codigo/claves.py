"""claves.py — de los renders a las pinceladas: cada instante clave de los cuerpos que no pinta otro guion (la cordada, las manos y la mula), como cuadro pegado a su malla.

    python claves.py s6_nima_0 pv_palma mu_quieta …     → salida/<nombre>_t.npz
"""
import sys

import motor as MO
import piel as PI

CARA = [(2.3, 34, 7.0, .10), (1.55, 26, 5.6, .06), (1.15, 15, 4.2, .04)]                # los pinceles más finos, para las caras


def clave(n):
    if n.startswith('s6_'):
        PI.clave(MO.SALIDA + n, cerca=True, cara=1.2, punta=CARA)
    else:
        PI.clave(MO.SALIDA + n, cerca=True, punta=CARA[:1])


if __name__ == '__main__':
    for n in sys.argv[1:]:
        clave(n)
