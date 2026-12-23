#!/bin/bash
# render.sh — el video entero, desde los datos: primero el lienzo con que acaba cada cuadro (en orden: cada uno se pinta sobre el anterior) y luego los fotogramas, de tres en tres cuadros
#   ./render.sh            todo
#   ./render.sh cinco …    solo esos cuadros (y luego junta)
set -e
cd "$(dirname "$0")"
K="${*:-norte teodolito libreta porteador cinco cuerda repisa serac diez_lejos diez cuenta esqueleto}"
[ $# -eq 0 ] && python3 video.py fin
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=2 OPENCV_FOR_THREADS_NUM=1
printf '%s\n' $K | xargs -P 3 -I{} sh -c 'python3 video.py escena {} > ../salida/montaje/{}.log 2>&1'
[ -f ../salida/musica.wav ] && python3 video.py junta ../chogori.mp4
