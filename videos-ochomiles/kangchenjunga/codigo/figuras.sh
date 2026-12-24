#!/bin/bash
# figuras.sh — todo lo que se hace en Blender: la ropa, cosida y simulada una vez, y cada postura. Lo que ya está hecho no se repite
cd "$(dirname "$0")/figura"
export HILOS=1
X=../../cache/exr; R=../../salida/log; mkdir -p "$X" "$R"
partes() { for i in $(seq 0 $(($1 - 1))); do echo "$2 $i $1"; done; }
{ for c in corro rojo pareja; do echo "python3 baile.py cose $c tunica"; echo "python3 baile.py cose $c falda"; done; echo "python3 baile.py cose enpie falda"
  echo "python3 fisura.py cose pantalon && python3 fisura.py cose anorak"
  for q in brown band; do echo "python3 parada.py telas $q anorak pantalon"; done
  echo "python3 tienda.py lona"; } | xargs -P 4 -I{} sh -c "{} > /dev/null"
{ partes 4 "MUESTRAS=10 python3 nieve.py todo 1200 $X/nieve"
  partes 4 "python3 danza.py todo 1360 $X/danza"
  partes 4 "MUESTRAS=11 python3 ellas.py todo 1280 $X/ellas"
  partes 4 "MUESTRAS=11 python3 fisura.py todo 1280 $X/fisura"
  partes 2 "MUESTRAS=16 python3 palabra.py todo 1440 $X/palabra"
  mkdir -p "$X/tienda" "$X/cumbre"
  for q in lisa huellas; do echo "python3 cumbre.py $q 1920 $X/cumbre/$q.exr 20"; done
  echo "python3 tienda.py hombre $X/tienda/hombre.png"
  echo "python3 tienda.py plato 1920 $X/tienda"
  echo "python3 parada.py render 1920 ../../salida/parada_3d.exr 48"; } | xargs -P 4 -I{} sh -c "{} > /dev/null"
