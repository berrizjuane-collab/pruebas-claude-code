#!/bin/bash
# convierte en pinceladas los estudios de personas que se le digan: ./pinta_todo.sh nombre…   (tres a la vez)
# los retratos y los planos cortos llevan un pincel más fino en la cara («cerca»); en el cruce, de cuerpo entero, el normal
cd "$(dirname "$0")"
printf '%s\n' "$@" | xargs -P "${A_LA_VEZ:-3}" -I{} sh -c 'case {} in cruce_*) m=;; *) m=cerca;; esac; timeout 600 '"${PY:-python3}"' piel.py ../salida/{} 1.0 $m > ../salida/pinta_{}.log 2>&1 && echo "{} ok" || echo "{} MAL"' | tee -a ../salida/pinta_todo.log
