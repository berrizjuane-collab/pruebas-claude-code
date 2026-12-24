#!/bin/sh
# prueba.sh escena t [ancho] [muestras]: un instante suelto, a PNG, en la carpeta de pruebas
S=${PRUEBAS:-/tmp}
timeout 115 python3 $1.py cuadro $2 ${3:-960} $S/$1_$2.exr ${4:-10} 2>&1 | grep -vE "Saved|Time|^$" | tail -12
python3 revela.py $S/$1_$2.exr $S/$1_$2.png 2>/dev/null
