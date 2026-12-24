#!/bin/bash
# todas.sh — cose la ropa y saca todos los renders definitivos de las personas (≈ 1 h en 4 núcleos). Lo que ya está hecho no se repite.
cd "$(dirname "$0")"
P=${PY:-python3}; S=../../salida; C=../../cache; mkdir -p $S $C
for q in franco gyalzen magnone; do [ -f $C/cima_${q}_anorak.npz ] || $P los_tres.py cose $q anorak; done
for q in terray couzy bouvier coupe leroux vialatte delante detras mulgrew kitty; do
  for t in anorak pantalon; do [ -f $C/exp_${q}_$t.npz ] || $P expedicion.py cose $q $t; done
done
r() { [ -f $S/$1.exr ] || { $P expedicion.py monta $2 $S/_$1.exr $3 $4 $5 $6 > $S/$1.log 2>&1 && mv $S/_$1.exr $S/$1.exr; [ -f $S/_$1.json ] && mv $S/_$1.json $S/$1.json; echo $1; }; }
for e in dos cuatro mulgrew kitty tormenta invierno cascos tres; do r f_$e $e 2304 1296 32; done
r f_n2 dos 907 1296 40 n2; r f_n3 tres 907 1296 40 n3; r f_n4 cuatro 907 1296 40 n4
q() { [ -f $S/$1.exr ] || { $P escenario.py $2 $S/_$1.exr $3 $4 $5 $6 > $S/$1.log 2>&1 && mv $S/_$1.exr $S/$1.exr; [ -f $S/_$1.json ] && mv $S/_$1.json $S/$1.json; echo $1; }; }
q f_mahakala mahakala 2304 1296 40; q f_barun barun 2304 1296 32; q f_solo solo 1100 1100 32
