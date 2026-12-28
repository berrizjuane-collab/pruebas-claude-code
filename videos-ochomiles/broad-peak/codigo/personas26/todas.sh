#!/bin/bash
# todas.sh — cose, viste y pinta a los diez de 2026, de cero: unas tres horas con cuatro núcleos.
# Se salta lo que ya esté hecho; para rehacer algo, borra su archivo.   PY=python3 A_LA_VEZ=2 ./todas.sh
cd "$(dirname "$0")"
PY=${PY:-python3}; N=${A_LA_VEZ:-2}
mkdir -p ../../cache/gente26
# 1. la ropa: tres cuerpos y dos prendas, simuladas durante la marcha
for q in h g m; do for p in _p _a; do [ -e ../../cache/gente26/anda_$q$p.npz ] || echo $q $p; done; done | xargs -P "$N" -L1 $PY cose26.py
# 2. cada instante clave de cada persona: el color, la malla y sus pinceladas
seq 0 $((N - 1)) | xargs -P "$N" -I{} $PY viste26.py clave {} "$N"
