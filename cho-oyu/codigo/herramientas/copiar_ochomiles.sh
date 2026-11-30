#!/usr/bin/env bash
# Copia la web, tal como se sirve, a ochomiles-web/cho-oyu/ (sin código, identidad ni entregas).
#   bash codigo/herramientas/copiar_ochomiles.sh      (desde cho-oyu/)
set -euo pipefail
cd "$(dirname "$0")/../.."
DST=../ochomiles-web/cho-oyu
rm -rf "$DST" && mkdir -p "$DST"
cp -r index.html css js plantillas fuentes laminas datos favicon.svg og.jpg "$DST"/
echo "copiado a $DST ($(du -sh "$DST" | cut -f1))"
