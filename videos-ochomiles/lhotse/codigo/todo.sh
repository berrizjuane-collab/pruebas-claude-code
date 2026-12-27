#!/bin/bash
# todo.sh — la pieza entera desde cero, en su orden. Lo que ya está en cache/ no se repite: se puede parar y seguir.
#   N=3 ./todo.sh        cuántos fotogramas se pintan a la vez; cada proceso pide unos 2 GB de memoria
set -e
cd "$(dirname "$0")"
PY=${PY:-python3} N=${N:-3}
G=../cache/gente
mkdir -p $G ../salida
hay() { compgen -G "$G/$1" > /dev/null; }

echo "1 · textos, tiempos y datos"
$PY guion.py
$PY comprueba.py

echo "2 · el Lhotse de verdad: relieve y color de satélite"
$PY relieve.py
$PY superficie.py

echo "3 · la gente: coser la ropa, darle luz y pintar cada instante. Es lo más lento: varias horas"
hay fila_roca.exr || $PY personas/fila.py base
for k in 0 1 2; do hay "fila_$k.npz" || $PY personas/fila.py cose $k; done
$PY personas/fila.py pinta 0 1
$PY personas/fila.py malla 0 1

hay suizos_nieve.exr || $PY personas/suizos.py base
for k in 0 1; do hay "suizos_${k}_a.npz" || $PY personas/suizos.py cose $k; done
$PY personas/suizos.py pinta 0 1
$PY personas/suizos.py malla 0 1

hay cima_roca.exr || $PY personas/cumbre4.py base
for k in 0 1 2 3; do
  hay "cima_$k*.npz" || $PY personas/cumbre4.py cose $k
  $PY personas/cumbre4.py $k pinta 0 1
  $PY personas/cumbre4.py $k malla 0 1
done

for k in 0 1; do
  hay "esqui_${k}_a.npz" || $PY personas/esqui.py $k cose $k
  $PY personas/esqui.py $k pinta 0 1
  $PY personas/esqui.py $k malla 0 1
done

hay trepa_a.npz || $PY personas/trepa.py cose 0
$PY personas/trepa.py pinta 0 1
$PY personas/trepa.py malla 0 1

echo "4 · lo que cada escena deja pintado para la siguiente"
$PY pelicula.py bases
$PY pelicula.py mira 78.5 84

echo "5 · la música"
[ -e ../salida/musica.wav ] || $PY musica.py ../salida/musica.wav

echo "6 · los 2 652 fotogramas, el montaje y la miniatura"
$PY pelicula.py todo $N
$PY pelicula.py monta
$PY miniatura.py ../miniatura.jpg
