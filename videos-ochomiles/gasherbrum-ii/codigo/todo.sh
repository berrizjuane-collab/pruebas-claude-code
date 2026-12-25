#!/bin/bash
# todo.sh — la pieza entera desde cero, en su orden. Lo que ya está en cache/ no se repite: se puede parar y seguir.
#   ./todo.sh            N=4 procesos a la vez; en los pasos 4 y 6 cada uno pide unos 2,5 GB de memoria
set -e
cd "$(dirname "$0")"
PY=${PY:-python3} N=${N:-4}
export OPENBLAS_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/personas"
mkdir -p ../cache/tomas ../salida
hay() { [ -e "$RAIZ/cache/$1" ]; }
RAIZ=$(cd .. && pwd)

echo "1 · textos y montañas"
$PY guion.py && $PY comprueba.py
$PY relieve.py                                                     # descarga el relieve: de Askole a los Gasherbrum
$PY superficie.py && $PY valle.py                                  # y el color de satélite

echo "2 · paisajes"
for n in d1 d2 d3 d4 d5 d6 d7 d8 abajo cima invierno noche; do hay v_$n.npz || $PY fondos.py $n; done
for n in hueco lona suelta vuelta; do hay v_$n.npz || $PY finales.py $n; done

echo "3 · piedras, carga y ropa"
cd personas
hay lona.npz || $PY carga.py lona
hay piedra_t_9.npz || $PY piedras.py amt 0 1 2 3 4 5 6 7 8 9
hay p_balti_kameez.npz || $PY porteador.py telas
hay p_ligero_kameez.npz || $PY porteador.py ligero cose
for q in toca canta joven ancho quinto; do hay c_${q}_kameez.npz || $PY corro.py cose $q; done
hay c_nudo_kameez.npz || $PY nudo.py cose
for q in halina anna ini56 inv11 moro; do hay m_${q}_anorak.npz || $PY cordada.py cose $q; done
hay guante_moro.npz || $PY dedos.py
cd ..

echo "4 · la gente, clave a clave: es lo más lento"
$PY tomas.py haz anda,orb,dia,cor,lum,tambor,ini,hal,ana,inv,mor,nud,vue $N

hay base_cuerda.npy || $PY pelicula.py mira 24.7 26 45.4 66.6       # lo que cada escena pinta una sola vez: el campamento, sus enlaces y el hueco bajo la nieve

echo "5 · música"
[ -e ../salida/musica.wav ] || $PY musica.py ../salida/musica.wav

echo "6 · los 2 640 fotogramas, el montaje y la miniatura"
NUMBA_NUM_THREADS=1 $PY pelicula.py todo $N
$PY pelicula.py monta
$PY miniatura.py ../miniatura.jpg
