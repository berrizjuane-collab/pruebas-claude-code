#!/bin/bash
# La película entera: música, tramos en paralelo y montaje. Hace falta haber pintado antes los cuadros (cuadros.py) y las personas (personas/todas.sh).
#   ./render.sh            graba lo que falte y monta
#   ./render.sh 3 4        vuelve a grabar esos tramos y monta
set -e
cd "$(dirname "$0")"
PY=${PY:-python3} NUCLEOS=${NUCLEOS:-4}
$PY guion.py                                                    # cada texto, contra la web; si algo no está en ella, no se graba
mkdir -p ../salida/montaje
M=../salida/musica.wav                                           # se rehace si han cambiado la partitura o los tiempos
[ $M -nt musica.py ] && [ $M -nt guion.py ] && [ $M -nt sonido.py ] || $PY musica.py $M
# lo que usan varios tramos se calcula una sola vez, antes de repartir
$PY - <<'P'
from motor import acabado, mascara
for n in 'paisaje mahakala barun tormenta dos tres cuatro n2 n3 n4 mulgrew kukuczka kitty cascos invierno montana'.split():
    acabado(n)
for n in 'mahakala barun tormenta invierno'.split():
    mascara(n, (1,), 8)
P
for i in "$@"; do rm -f "$(printf '../salida/montaje/%02d.mkv' "$i")"; done
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for i in 13 12 14 11 0 1 2 3 4 5 6 7 8 9 10; do
  [ -f "$(printf '../salida/montaje/%02d.mkv' "$i")" ] || echo "$i"
done | xargs -r -P "$NUCLEOS" -n 1 $PY video.py tramo
$PY video.py junta ../makalu.mp4
