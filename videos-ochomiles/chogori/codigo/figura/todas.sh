#!/bin/bash
# todas.sh — cose las telas y revela las figuras. Es lo más lento (una hora larga con cuatro núcleos); lo que ya está en cache/ no se repite
set -e
cd "$(dirname "$0")"
F=../../cache/figuras; mkdir -p $F
r() { [ -f "$F/$1.exr" ] || python3 "${@:2:2}" 1920 "$F/$1.exr" "${@:4}"; }
[ -f $F/schoening.exr ] || { python3 schoening.py telas parka & python3 schoening.py telas pantalon & wait; }
r schoening    schoening.py render 40
[ -f $F/montgomerie.exr ] || { python3 montgomerie.py telas levita & python3 montgomerie.py telas pantalon & wait; }
r montgomerie  montgomerie.py render 40
r libreta      libreta.py render 40
[ -f $F/porteador.exr ] || python3 porteador.py telas
r porteador    porteador.py render 40
r cinco        cinco.py render 32
r bajan        cinco.py bajan 40                 # después de «cinco»: el sitio de cada uno sale de su caída
r repisa       repisa.py render 40
r serac        serac.py render 40
r serac_roto   serac.py render 40 roto
r diez_lejos   diez.py lejos 36
r diez         diez.py render 36
r memorial     memorial.py render 40
