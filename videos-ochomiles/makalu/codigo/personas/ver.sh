#!/bin/bash
# ver.sh modulo nombre W H muestras [extras] — prueba rápida de una figura, revelada a PNG
S=../../salida; m=$1; n=$2; shift 2
P=${PY:-python3}
if [ "$m" = cabezas ]; then A="$S/p_$n.exr"; else A="monta $S/p_$n.exr"; fi
$P $m.py $A "$@" > $S/p_$n.log 2>&1 || { grep -A3 -i "error" $S/p_$n.log | tail -12; exit 1; }
$P revela.py $S/p_$n.exr $S/p_$n.png
