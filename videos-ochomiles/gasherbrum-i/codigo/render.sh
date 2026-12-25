#!/bin/bash
# render.sh — de las figuras reveladas al video: pinta los cuadros, compone la música, graba y monta. Lo que ya está hecho no se repite.
set -e
cd "$(dirname "$0")"
C=../cache; S=../salida; P=${PYTHON:-python}
pinta() { for n in "$@"; do [ -f $C/ac_$n.npz ] || $P cuadros.py pinta $n; done; }

pinta oscuro celosia anciana alba k5 hidden cargas dos1 dos2 dos3 hoja cinco1 cinco2 cinco3        # cada cuadro, trazo a trazo y en su orden
for n in celosia anciana; do [ -f $C/${n}_p4.npz ] || $P cuadros.py parpadea $n; done               # los ojos: parpadea y mira a otro lado
for n in celosia anciana k5 hidden cargas dos1 dos2 dos3 hoja cinco1 cinco2 cinco3; do
  [ -f $C/mapa_$n.npz ] || $P cuadros.py mapas $n                                                  # qué es cada píxel: cielo, suelo, persona…
done
[ -f $C/bultos.npz ] || $P bultos.py                                                               # la pila de 1958, bulto a bulto
[ -f $C/saudan_000.npz ] || $P bajada.py                                                           # los dibujos de la bajada con esquís
[ -f $S/musica.wav ] || $P musica.py $S/musica.wav
$P musica_prueba.py $S/musica.wav
$P pelicula.py todo                                                                                # 55 tomas, cuatro a la vez
$P pelicula.py junta ../gasherbrum-i.mp4
$P pelicula.py miniatura ../miniatura.jpg
