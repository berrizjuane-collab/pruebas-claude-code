#!/bin/bash
# todas.sh — modela, viste e ilumina todas las figuras y objetos de la pieza (Blender por dentro, sin abrirlo).
# Deja los EXR en salida/, que es de donde los toma el pintor. Primero se cose la ropa en la pose de cada escena; luego se revela.
cd "$(dirname "$0")"
S=../../salida; mkdir -p $S ../../cache
export S
{
  for k in anorak pantalon; do
    echo "python3 herzog.py cose $k"
    for q in herzog lachenal; do echo "python3 cordada.py cose $q $k"; echo "python3 grieta.py cose $q $k"; done
  done
  echo "python3 arrozal.py cose blusa"; echo "python3 arrozal.py cose falda"; echo "python3 shiva.py cose manto"
  for i in 0 1 2 3; do echo "python3 mujeres.py cose $i"; done
  for i in 0 1 2 3 4; do echo "python3 mujeres.py tiende $i"; done
} | ./cola.sh 4
{
  echo "python3 cucharon.py $S/cuenco_vacio.exr 1920 1080 36 vacio"
  echo "python3 cucharon.py $S/cuenco_lleno.exr 1920 1080 36 lleno"
  echo "python3 arrozal.py monta $S/arrozal.exr 1920 1080 32"
  echo "python3 shiva.py monta $S/shiva.exr 1920 1080 36"
  echo "python3 cordada.py monta $S/cordada.exr 1920 1080 32"
  echo "python3 herzog.py monta $S/herzog.exr 1920 1080 40"
  echo "python3 alud.py $S/alud.exr 1920 1080 24"
  echo "python3 grieta.py monta $S/grieta.exr 1920 1080 28"
  echo "python3 mujeres.py monta $S/mujeres.exr 1920 1080 24"
} | ./cola.sh 1
