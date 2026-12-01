#!/usr/bin/env bash
# Copia la web, tal como se sirve, a ochomiles-web/shishapangma/ (sin código, identidad ni entregas).
#   bash codigo/herramientas/copiar_ochomiles.sh      (desde shishapangma/)
set -euo pipefail
cd "$(dirname "$0")/../.."
DST=../ochomiles-web/shishapangma
rm -rf "$DST" && mkdir -p "$DST"
cp -r index.html css js plantillas fuentes laminas datos favicon.svg og.jpg "$DST"/
echo "copiado a $DST ($(du -sh "$DST" | cut -f1))"
