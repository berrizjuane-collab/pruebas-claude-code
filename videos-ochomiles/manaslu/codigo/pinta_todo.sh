#!/bin/bash
# pinta los cuadros que se le pidan, uno detrás de otro
cd "$(dirname "$0")"
for n in "$@"; do a=$(date +%s); python cuadros.py pinta $n && echo "$n listo en $(( $(date +%s) - a )) s"; done
