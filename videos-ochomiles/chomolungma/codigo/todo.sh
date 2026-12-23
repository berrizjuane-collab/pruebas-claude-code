#!/bin/bash
# todo.sh — regenera el video entero desde cero.   bash todo.sh SALIDA.mp4
# Cada paso guarda lo suyo en cache/: si se corta, se vuelve a lanzar y sigue por donde iba.
set -e
cd "$(dirname "$0")"
: "${MAKEHUMAN_DATA:?falta MAKEHUMAN_DATA=…/makehuman/makehuman/data (github.com/makehumancommunity/makehuman)}"
SAL=$(realpath -m "${1:-../salida/chomolungma.mp4}")
mkdir -p cache/figuras cache/cuadros cache/tramos "$(dirname "$SAL")"

python3 guion.py                                                                # los datos, contra la web
[ -d motor/data ] || (cd motor && python3 descargar_dem.py && python3 terreno.py)       # el relieve: 0,5 GB de descarga
[ -f cache/musica.wav ] || python3 musica.py cache/musica.wav

[ -f cache/figuras/puja.png ] || { python3 figuras.py puja telas; python3 figuras.py puja render 1920 cache/figuras/puja.png 72; }
for f in tenzing:lineas mallory:render tabei:render doctor:render irvine:render baja0:render baja1:render; do
  n=${f%%:*}
  [ -f cache/figuras/$n.png ] || { python3 retratos.py $n telas; python3 retratos.py $n ${f##*:} 2112 cache/figuras/$n.png 64; }
done

for n in piedra caliza mar vivo cumbre mapa cielo cuerpo aire humo hielo blanco tabei foto volver lapiz; do
  [ -f cache/cuadros/$n.npz ] || python3 -W ignore guardar.py $n                # los cuadros, con todos sus trazos
done
for n in humo cielo foto volver; do
  [ -f cache/cuadros/${n}_vivo.npy ] || python3 -W ignore vivos.py $n           # lo que se mueve dentro de un cuadro quieto
done

python3 -W ignore video.py tramos                                               # los 2 685 fotogramas (unas 3 horas con 4 núcleos)
python3 -W ignore video.py monta "$SAL"
python3 -W ignore video.py miniatura "${SAL%.mp4}_miniatura.jpg"
