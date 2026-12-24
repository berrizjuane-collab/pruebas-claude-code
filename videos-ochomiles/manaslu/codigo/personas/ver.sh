#!/bin/bash
# ver.sh modulo nombre W H muestras [extras] — prueba rápida de una figura, revelada a PNG
S=../../salida; m=$1; n=$2; shift 2
python $m.py monta $S/p_$n.exr "$@" > $S/p_$n.log 2>&1 || { grep -B4 -A6 -iE "error|Traceback" $S/p_$n.log | tail -14; exit 1; }
python revela.py $S/p_$n.exr ${VER:-$S}/p_$n.png 2>/dev/null
