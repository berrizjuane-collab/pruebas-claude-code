#!/bin/bash
# ver.sh modulo nombre W H muestras [extras] — prueba rápida de una figura, revelada a PNG
S=../../salida; m=$1; n=$2; shift 2
python $m.py monta $S/p_$n.exr "$@" > $S/p_$n.log 2>&1 || { grep -A3 -i "error" $S/p_$n.log | tail -8; exit 1; }
python revela.py $S/p_$n.exr $S/p_$n.png
