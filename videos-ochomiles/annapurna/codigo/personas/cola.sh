#!/bin/bash
# cola.sh n: ejecuta las órdenes de la entrada estándar, n a la vez
xargs -P "$1" -I{} bash -c '{}'
