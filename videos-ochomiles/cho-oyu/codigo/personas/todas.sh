#!/bin/sh
# todas.sh — cose la ropa, revela a cada persona y lo deja en ../../cache/*.exr. Es lo más lento de todo.
set -e
cd "$(dirname "$0")"
mkdir -p ../../cache
varios() { for q in $2; do python3 "$1" cose $q & done; wait; }
varios tienda.py "tichy pasang angnima"                 # otoño de 1954, dentro de la tienda
varios cumbre.py "tichy jochler pasang"                 # la meseta de la cima
varios anda.py "anda baja"                              # los que andan: Pasang contra el viento y los que se dan la vuelta. La tela se simula durante seis pasos
varios clanes.py "guia madre abuelo"                    # los clanes
varios clanes.py "moza nina carga"
# el frío y el calor se revelan por separado, para que el color pueda pasar de unos cuerpos a otro
for q in "frio" "calor" "frio alivio" "calor alivio"; do python3 tienda.py pinta 1920 1080 24 $q; done
python3 cumbre.py pinta 1920 1080 24
python3 cumbre.py espalda 760 1000 16                   # Hillary y Lowe, de espaldas
for q in guia madre abuelo moza nina carga; do python3 clanes.py pinta $q 760 1000 24; done
python3 anda.py pinta anda "$(seq -s, 0 14)" 20
python3 anda.py pinta baja "$(seq -s, 0 19)" 20
