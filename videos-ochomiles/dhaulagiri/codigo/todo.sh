#!/bin/bash
# todo.sh — de cero a dhaulagiri.mp4. Lo descargado y lo pintado queda en ../cache; los renders y los fotogramas, en ../salida. En 4 núcleos son varias horas; no está medido de un tirón.
#
#   ./todo.sh                 todo
#   ./todo.sh pelicula        solo desde la grabación, si ya están los cuadros
set -e
cd "$(dirname "$0")"
export PY="${PY:-python3}" DH_CACHE="$PWD/../cache" PYTHONPATH="$PWD:$PWD/personas"
mkdir -p ../cache ../salida
gente() { (cd personas && "$PY" "$@"); }

if [ "$1" != pelicula ]; then
    # 1. la montaña de verdad, y los cuadros que se pintan mirándola
    "$PY" relieve.py && "$PY" superficie.py
    "$PY" vistas.py pinta valle tarde tarde8 tarde64 ocaso enero pared annapurna arista alba
    "$PY" vistas.py dia tarde tarde8 tarde64                                    # las mismas pinceladas, con la luz de la mañana…
    "$PY" vistas.py sombra                                                      # …y a qué hora le llega a cada una la sombra del monte
    "$PY" -c "import cv2, numpy as np, os; c = os.environ['DH_CACHE']; cv2.imwrite(c + '/t_valle.png', np.load(c + '/T_valle.npy')[..., ::-1])"
    "$PY" pinta_cresta.py

    # 2. la gente: primero se cose y se simula la ropa; después, los instantes clave
    I=../../cache/t_valle.png O=../../salida
    gente lodge.py cose
    for p in ofrece vuelve encoge acerca; do gente lodge.py toma $p $O/lo_$p 1920 1080 44 todo $I; done
    gente lodge.py toma ofrece $O/lo_cuarto 1920 1080 40 cuarto $I
    gente lodge.py toma ofrece $O/lo_media 1920 1080 32 todo $I 1090.6,656.5,2.6
    gente lodge.py toma ofrece $O/lo_macro 1920 1080 32 todo $I 1138.9,699.4,6.4
    for p in quieta alta baja oreja guina; do gente mula.py toma $O/mu_$p 1920 1080 40 $p; done
    gente mula.py toma $O/mu_z5 1920 1080 32 quieta 1269.9,448.4,5
    gente mula.py toma $O/mu_z22 1920 1080 32 quieta 1329.8,430.75,22
    gente pov.py cose A
    gente pov.py cose B
    gente pov.py toma mide0,mide1,pinta0,pinta1,frota0,frota1,palma,cierra1,cierra2,puno 36
    gente frances.py cose
    gente frances.py toma mira 1920 1080 36
    gente frances.py toma pasmo 1920 1080 36
    gente frances.py toma mira 1920 1080 36 790,464,4
    gente frances.py toma mira 1920 1080 36 790,464,11
    gente copas.py mesa
    gente copas.py todas 0,0,0,0,0,0 24
    gente copas.py vuelta 0,1,2,3,4,5 24
    gente volador.py toma mosca p0,f0,f1,v0,v1,v2 40
    gente volador.py toma yeti a0,q0 40
    for q in nima nawang albin ernst peter kurt; do gente seis.py cose $q; gente seis.py toma $q 0,1,2,3,4,5 40; done
    for l in sol umbra; do gente siete.py $l $O/si_$l.exr 1920 1080 150; done

    # 3. de los renders a las pinceladas
    for q in sala media macro mula; do "$PY" pinta_lodge.py $q; done
    "$PY" pinta_lodge.py gente ofrece vuelve encoge acerca
    for q in fondo nivel gente mesa copas; do "$PY" pinta_prisma.py $q; done
    for q in glaciar paso sombras; do "$PY" pinta_vuelo.py $q; done
    "$PY" pinta_vuelo.py calcos mosca_p0,mosca_f0,mosca_f1,mosca_v0,mosca_v1,mosca_v2,yeti_a0,yeti_q0
    "$PY" pinta_helada.py copas
    "$PY" pinta_helada.py escarcha
    "$PY" claves.py mu_{quieta,alta,baja,oreja,guina} pv_{mide0,mide1,pinta0,pinta1,frota0,frota1,palma,cierra1,cierra2,puno}
    "$PY" esc_mar.py && gente pov.py toma gira 36 && "$PY" claves.py pv_gira        # la mano a medio girar, entre la palma y el puño
    for q in nima nawang albin ernst peter kurt; do "$PY" claves.py s6_${q}_{0,1,2,3,4,5}; done
    "$PY" esc_mosca.py                                                          # con lo que acaba la escena 4 empieza la 5
fi

# 4. la música, los 2 401 fotogramas y el montaje
"$PY" guion.py && "$PY" comprueba.py
"$PY" musica.py ../salida/musica.wav
"$PY" pelicula.py todo 4
"$PY" pelicula.py monta ../dhaulagiri.mp4
"$PY" miniatura.py ../miniatura.jpg
