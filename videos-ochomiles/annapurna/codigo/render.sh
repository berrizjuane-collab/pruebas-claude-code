#!/bin/bash
# render.sh [escenas…] — graba las escenas de cuatro en cuatro. Antes hay que tener los lienzos: python3 video.py fin
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENCV_FOR_THREADS_NUM=1
q=("$@"); [ ${#q[@]} = 0 ] && q=(bajada cuenco montana rios shiva cumbre mujeres cifra cita mapas guantes sur lungta invierno)
printf '%s\n' "${q[@]}" | xargs -P 4 -I{} sh -c 'python3 video.py escena {} > ../salida/montaje/{}.log 2>&1; echo {} $?'
