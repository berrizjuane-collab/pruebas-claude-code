#!/bin/bash
# todo.sh — la pieza entera desde cero, en su orden. Lo que ya está en cache/ no se repite: se puede parar y seguir.
#   ./todo.sh            N=2 procesos a la vez en el paso 6; cada uno pide entre 2 y 3 GB de memoria
set -e
cd "$(dirname "$0")"
PY=${PY:-python3} N=${N:-2}
RAIZ=$(cd .. && pwd)
mkdir -p ../cache/tomas ../salida
hay() { [ -e "$RAIZ/cache/$1" ]; }

echo "1 · textos y montañas"
$PY guion.py && $PY comprueba.py
hay malla_fina.npz || $PY relieve.py                               # descarga el relieve y el color de satélite, de Langtang al Everest
hay puas.npz || $PY puas.py                                        # los perfiles de las catorce, cada uno de su relieve

echo "2 · la orilla vacía y los demás cuadros"
hay campo_p.exr || (cd personas && $PY tienda.py campo ../../cache/campo_p.exr 24)
for n in cara cresta norte; do hay v_$n.npz || $PY montes.py $n; done

echo "3 · la ropa, que cae mientras dura cada gesto"
cd personas
hay pa_khata_seda.npz || $PY pastora.py cose khata
hay pa_orilla_chuba.npz || $PY pastora.py cose orilla
hay pa_camina_chuba.npz || $PY pastora.py cose camina
CORDADAS="c64a c64b c64c c64d p87a p87b p87a_fin p87b_fin e99a e99b e99c e99s e99g e99c_va s16a s16b"
for q in $CORDADAS; do hay m_${q}_anorak.npz || $PY cordadas.py cose $q; done

echo "4 · la gente y los yaks, clave a clave: es lo más lento"
$PY pastora.py tomas khata 72.8,74.4,74.8,75.2,75.6,76.0,76.4,76.8,77.2,77.8,78.6,79.0,79.4,79.8,80.2,80.8 20      # las claves, con su color…
$PY pastora.py tomas khata 72.6:80.8:.2                            # …y las mallas de en medio
$PY pastora.py tomas orilla 10.2,17.0 20
$PY pastora.py tomas orilla 9.6,15.7,15.9,16.1,16.3,16.5,18.3,18.55,18.8,19.0,19.2,21.2
$PY pastora.py tomas camina 1.75,2.1,2.45,2.8,3.15 20
$PY pastora.py tomas camina 1.75:3.5:.175
for q in orilla anda anda2; do $PY rebano.py tomas $q 12 && $PY rebano.py tomas $q; done
for q in $CORDADAS; do $PY cordadas.py tomas $q; done
cd ..

# lo que cada escena pinta una sola vez: sus figuras a pincel, sus enlaces y los lienzos por los que pasa
hay remiendos.npz || $PY pelicula.py mira 9.5 19.8 20.4 21 27.5 36 43.4 48.5 56 72 80.5

echo "5 · música"
[ -e ../salida/musica.wav ] || $PY musica.py ../salida/musica.wav

echo "6 · los 2 646 fotogramas, el montaje y la miniatura"
NUMBA_NUM_THREADS=${NUMBA_NUM_THREADS:-2} $PY pelicula.py todo $N
$PY pelicula.py monta
$PY miniatura.py ../miniatura.jpg
