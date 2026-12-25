#!/bin/bash
# todas.sh — cose la ropa sobre cada postura, la deja caer y revela las figuras con luz → ../../salida/*.exr
# Es la parte más lenta de preparar. Lo que ya está hecho no se repite.
set -e
cd "$(dirname "$0")"
S=../../salida; C=../../cache; P=${PYTHON:-python}
mkdir -p $S $C
r() { n=$1; shift; [ -f $S/$n.exr ] || { echo "$n"; env "$@" > $S/$n.log 2>&1; }; }

# la mujer del chal: primero la túnica, que es sobre lo que cae la tela
[ -f $C/an_tunica.npz ] || $P anciana.py tunica
[ -f $C/chal.npz ] || $P anciana.py chal
r anciana    $P anciana.py monta $S/anciana.exr 1920 1080 72
r an_cerrado PARPADO=1.0 $P anciana.py monta $S/an_cerrado.exr 1920 1080 40 zona .42 .58 .50 .66
r an_medio   PARPADO=.55 $P anciana.py monta $S/an_medio.exr   1920 1080 40 zona .42 .58 .50 .66
# y la misma cara cuando mira a otra parte, un poco más arriba
r an_aparte       MIRADA=.32,.09 $P anciana.py monta $S/an_aparte.exr       1920 1080 40 zona .42 .58 .50 .66
r an_aparte_medio PARPADO=.55 MIRADA=.32,.09 $P anciana.py monta $S/an_aparte_medio.exr 1920 1080 40 zona .42 .58 .50 .66

# cada escena con su gente («todo» cose a todos y revela) y, aparte, el mismo sitio sin nadie
r k5       $P medida.py todo k5 1920 1080 40
r k5_f     GENTE=0 $P medida.py monta k5 $S/k5_f.exr 1920 1080 32
r hidden   $P conway.py todo hidden 1920 1080 40
r hidden_f GENTE=0 $P conway.py monta hidden $S/hidden_f.exr 1920 1080 32
r cargas   $P pila.py todo cargas 1920 1080 40
r cargas_f GENTE=0 $P pila.py monta cargas $S/cargas_f.exr 1920 1080 32
r dos1     LUZ=0 PAR=1 $P dos.py todo dos 1920 1080 40 && { [ -f $S/dos1.exr ] || mv $S/dos.exr $S/dos1.exr; }
r dos2     LUZ=1 PAR=2 $P dos.py monta dos $S/dos2.exr 1920 1080 40
r dos3     LUZ=2 PAR=3 $P dos.py monta dos $S/dos3.exr 1920 1080 40
for k in 0 1 2; do r dos$((k + 1))_f LUZ=$k PAR=0 $P dos.py monta dos $S/dos$((k + 1))_f.exr 1920 1080 32; done
r hoja     $P hoja.py todo hoja 1920 1080 48
r cinco    PASO=1 $P cinco.py todo cinco 1920 1080 48
r cinco2   PASO=2 $P cinco.py monta cinco $S/cinco2.exr 1920 1080 44
r cinco3   PASO=3 $P cinco.py monta cinco $S/cinco3.exr 1920 1080 44
r cinco_f  PASO=1 GRUPO=nadie $P cinco.py monta cinco $S/cinco_f.exr 1920 1080 32

# Saudan: la ropa en cuatro momentos del viraje, y luego un dibujo por cada quinceavo de segundo
for k in 0 1 2 3; do [ -f $C/saudan${k}_anorak.npz ] || $P saudan.py cose $k > $S/saudan$k.log 2>&1; done
n=$(cd .. && $P -c 'import bajada; print(len(bajada.cuadros()))')
seq 0 3 $((n - 1)) | xargs -P 3 -I{} sh -c "$P saudan.py baja $S/saudan {} \$(({} + 3)) > $S/saudan_{}.log 2>&1"
