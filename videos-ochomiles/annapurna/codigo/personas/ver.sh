#!/bin/bash
# ver.sh estudio salida W H muestras [recorte]: modela y revela una prueba
timeout 420 python3 $1.py monta ../../salida/$2.exr $3 $4 $5 ${@:6} 2>&1 | grep -i "error\|Trace\|line" | tail -8
python3 revela.py ../../salida/$2.exr ../../salida/$2_v.png 2>&1 | tail -1
