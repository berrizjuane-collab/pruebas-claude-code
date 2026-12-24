#!/bin/bash
# todas.sh — cose y revela a toda la gente de la película, de cero. Es lo más lento: unas tres horas con cuatro núcleos.
# Se salta lo que ya esté hecho; para rehacer algo, borra su archivo.   PY=python3 A_LA_VEZ=2 ./todas.sh
cd "$(dirname "$0")"
PY=${PY:-python3}; N=${A_LA_VEZ:-2}
SA=../../salida; CA=../../cache
mkdir -p $SA $CA
haz() { [ -e "$1" ] || echo "${*:2}"; }                       # archivo que deja, y con qué se hace
tanda() { xargs -P "$N" -I{} sh -c "$PY {} || echo 'MAL: {}'"; }

{ # 1. la ropa: se cose sobre el cuerpo en reposo y se simula durante toda la marcha
  for q in anorak pantalon; do
    for p in kurt57 buhl57; do haz $CA/m_cruce_${p}_$q.npz cruce.py cose $p $q; done
    for p in kurt57 buhl57; do haz $CA/m_cumbre57_${p}_$q.npz cumbre.py cose 57 $p $q; done
    for p in kurt84 julie84; do haz $CA/m_cumbre84_${p}_$q.npz cumbre.py cose 84 $p $q; done
    for a in 88 13; do haz $CA/m_arista${a}_$q.npz arista.py cose $a $q; done
  done
} | tanda

{ # 2. la nieve que pisan, y cada instante clave: el color (Cycles) y la malla
  haz $SA/cruce_suelo.exr cruce.py suelo 1920 1080 16
  for a in 88 13; do haz $SA/arista${a}_suelo.exr arista.py suelo $a 1920 1080 14; done
  for k in $(seq 0 24); do haz $SA/cruce_$(printf %02d $k).npz cruce.py monta $k 1920 1080 12; done
  for a in 57 84; do for k in 0 1 2 3 4; do haz $SA/cumbre${a}_0$k.npz cumbre.py monta $a $k 1920 1080 24; done; done
  for k in 0 1 2 3; do haz $SA/arista88_0$k.npz arista.py monta 88 $k 1920 1080 18; done
  for k in $(seq 5 22); do haz $SA/arista13_$(printf %02d $k).npz arista.py monta 13 $k 1920 1080 16; done
  for k in 0 1 2 3 4; do haz $SA/lejos13_0$k.npz arista.py lejos $k 1920 1080 20; done
  haz $SA/piloto.npz piloto.py monta 900 900 24
} | tanda

# 3. de cada instante, sus pinceladas, ya pegadas a la malla
[ -e $CA/piloto.npz ] || $PY piloto.py pinta
F=$(for f in cruce cumbre57 cumbre84 arista88 arista13 lejos13; do for z in $SA/${f}_[0-9][0-9].npz; do n=$(basename $z .npz); [ -e $SA/${n}_t.npz ] || echo $n; done; done)
[ -z "$F" ] || PY=$PY ../pinta_todo.sh $F
