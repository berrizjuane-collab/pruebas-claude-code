#!/usr/bin/env bash
# Copia la web, tal como se sirve, a ochomiles-web/dhaulagiri/ (sin código, identidad ni entregas).
#   bash codigo/herramientas/copiar_ochomiles.sh      (desde dhaulagiri/)
set -euo pipefail
cd "$(dirname "$0")/../.."
DST=../ochomiles-web/dhaulagiri
rm -rf "$DST" && mkdir -p "$DST"
cp -r index.html css js letreros fuentes laminas datos favicon.svg og.jpg "$DST"/
echo "copiado a $DST ($(du -sh "$DST" | cut -f1))"
