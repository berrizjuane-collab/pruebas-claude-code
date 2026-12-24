#!/bin/bash
# todas.sh — cose la ropa y revela las escenas en 3D → salida/*.exr. Es lo más lento: es lo más lento
set -e
cd "$(dirname "$0")"
S=../../salida; mkdir -p $S
r() { m=$1; n=$2; shift 2; [ -f $S/$n.exr ] || python $m.py monta $S/$n.exr "$@"; }
for q in lama mujer viejo anda; do for p in cuerpo falda; do python sama.py cose $q $p; done; done
for q in lama anda; do python sama.py cose $q manto; done
for q in viejo mujer; do python piedras.py cose $q; done
for q in abuelo nina; do python casa.py cose $q; done
python noche.py cose anorak
for q in a b c; do python tres.py cose $q anorak; done
for p in anorak pantalon; do python cima.py cose $p; done
python ultima.py cose
r sama    sama        1920 1080 24 muro
r sama    anda        1920 1080 20 anda
r piedras piedras     1920 1080 72
r piedras piedras_sin 1920 1080 72 sinmaza
r foto56  foto56       900  700 24                    # la foto del periódico: va antes que la casa
r casa    casa        1920 1080 110
r noche   noche       1920 1080 96
r tres    tres        1920 1080 72
r tienda  tienda      1920 1080 96
r cima    cresta      1920 1900 64 sin                # la montaña sola
r cima    solo        1920 1900 72 solo               # y quien está sentado
r ultima  ultima      1920 1080 72
r ultima  ultima_sin  1920 1080 72 sin
