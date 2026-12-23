#!/bin/bash
# todas.sh — modela, viste e ilumina todas las figuras de la pieza (Blender por dentro, sin abrirlo). Deja los EXR en salida/, de donde los toma el pintor.
# Se salta lo que ya está hecho: para rehacer algo, borra su archivo.
cd "$(dirname "$0")"
S=../../salida; C=../../cache; mkdir -p $S $C
export OMP_NUM_THREADS=1
cose() { local f=$C/$1.npz; shift; [ -f "$f" ] || echo "$@"; }
{
  for k in anorak pantalon; do
    cose noche_buhl_$k buhl.py cose buhl $k; cose noche_nadie_$k buhl.py cose nadie $k
    cose 1934_gaylay_$k gaylay.py cose gaylay $k; cose 1934_merkl_$k gaylay.py cose merkl $k
    cose 2018_bielecki_$k suben.py cose bielecki $k; cose 2018_urubko_$k suben.py cose urubko $k
    for i in 0 1 2 3; do cose anda_${i}_$k anda.py cose $i $k; done
  done
  cose manos_manga manos.py cose manga
} | xargs -P4 -r -L1 python3 > $S/cose.log 2>&1
unset OMP_NUM_THREADS
revela() { [ -f "$S/$1.exr" ] || python3 "${@:2}" > $S/$1.log 2>&1 || echo "FALLA $1"; }
for i in 0 1 2 3; do revela anda_$i anda.py monta $S/anda_$i.exr 640 640 32 $i; done
revela gaylay gaylay.py monta $S/gaylay.exr 1920 1080 40
revela manos manos.py monta $S/manos.exr 1920 1080 40
revela campo campo.py monta $S/campo.exr 1920 1080 40
revela cumbre cumbre.py monta $S/cumbre.exr 1920 1080 40
revela suben suben.py monta $S/suben.exr 1920 1080 40
revela bota bota.py monta $S/bota.exr 1920 1080 40
revela buhl buhl.py monta $S/buhl.exr 1920 1080 48
revela nadie buhl.py monta $S/nadie.exr 1920 1080 8 nadie
echo hecho
