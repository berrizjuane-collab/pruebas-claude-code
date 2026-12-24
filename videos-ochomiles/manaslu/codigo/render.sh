#!/bin/bash
# render.sh — de las escenas en 3D al video: pinta los cuadros, prepara las capas, graba, pone la música y monta
set -e
cd "$(dirname "$0")"
S=../salida
for n in samagaon vecinos piedras maza casa noche tres tienda cresta bruma solo muro mano samagaon_f piedras_f casa_f noche_f tienda_f piedras_ff vecinos_ff; do
  [ -f $S/$n.npz ] || ./pinta_todo.sh $n
done
[ -f $S/capas/tienda_f.npy ] || python pelicula.py prepara          # lo que se mueve en cada cuadro, en capas
[ -f $S/musica.wav ] || python musica.py $S/musica.wav --entera
python musica_prueba.py $S/musica.wav
python pelicula.py todo                                             # en trozos de dos segundos; los que ya están no se repiten
python montaje.py une ../manaslu.mp4
python montaje.py miniatura ../miniatura.jpg
