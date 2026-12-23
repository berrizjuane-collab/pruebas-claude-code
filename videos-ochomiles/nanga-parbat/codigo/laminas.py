"""laminas.py — pinta de una vez los cuadros de la pieza y los deja en salida/montaje, listos para montarse.

    python3 laminas.py                  → los que falten
    python3 laminas.py meseta cumbre    → solo esos, otra vez
"""
import os
import subprocess
import sys

SOBRE = dict(castillo='prado', pelada='rupal', companero='noche')          # los que se pintan encima de otro
TODAS = ['prado', 'rupal', 'gaylay', 'campo', 'meseta', 'cumbre', 'noche', 'manos', 'glaciar', 'suben', 'castillo', 'pelada', 'companero']

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'una':
        import figuras
        import montes
        from motor import H, MONT, W, Lamina
        k = sys.argv[2]
        L = Lamina(k, lambda: {**montes.ESCENAS, **figuras.ESCENAS}[k](W, H), SOBRE.get(k), rehaz=True)
        montes.guarda(os.path.join(MONT, k + '.jpg'), L.ac.aplica(L.limpio()))
    else:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'salida', 'montaje')
        q = [k for k in TODAS if k in sys.argv[1:]] or [k for k in TODAS if not os.path.exists(os.path.join(d, k + '.pkl'))]
        for t in ([k for k in q if k not in SOBRE], [k for k in q if k in SOBRE]):
            subprocess.run(['xargs', '-P', '3', '-I{}', sys.executable, os.path.abspath(__file__), 'una', '{}'], input='\n'.join(t), text=True, check=bool(t))
