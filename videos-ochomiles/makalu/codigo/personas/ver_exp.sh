#!/bin/bash
# ver_exp.sh escena W H muestras [vista] — prueba rápida, revelada a PNG en salida/
S=../../salida; e=$1; v=${5:-}
P=${PY:-python3}
$P expedicion.py monta $e $S/e_$e$v.exr $2 $3 $4 $v > $S/e_$e$v.log 2>&1 || { grep -B2 -A6 -i "Traceback\|Error" $S/e_$e$v.log | tail -14; exit 1; }
$P revela.py $S/e_$e$v.exr $S/e_$e$v.png | tail -1
