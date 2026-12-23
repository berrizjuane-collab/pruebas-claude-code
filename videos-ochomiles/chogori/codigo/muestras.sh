#!/usr/bin/env bash
# regenera todo lo que hay en muestras/ y docs/propuesta.md
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../salida ../cache/figuras ../muestras
python3 ../docs/genera_guion.py
[ -f ../cache/superficie.npz ] || python3 superficie.py
( cd figura
  python3 schoening.py telas parka & python3 schoening.py telas pantalon & wait
  [ -f ../../cache/figuras/schoening.exr ] || python3 schoening.py render 1920 ../../cache/figuras/schoening.exr 40 )
python3 paisajes.py norte 1920 1080 ../salida/norte.png
python3 cuadros.py cuerda 1920 1080 ../cache/figuras/schoening.exr ../salida/cuerda.png
python3 reproduce.py norte ../salida/norte.npz ../muestras/pintandose_paisaje.mp4 5 720 &
python3 reproduce.py cuerda ../salida/cuerda.npz ../muestras/pintandose_personas.mp4 6 720 & wait
ffmpeg -y -loglevel error -i ../salida/norte.png -q:v 2 ../muestras/paisaje_norte.jpg
ffmpeg -y -loglevel error -i ../salida/cuerda.png -q:v 2 ../muestras/personas_cuerda.jpg
python3 musica.py fragmento ../salida/fragmento.wav
ffmpeg -y -loglevel error -i ../salida/fragmento.wav -c:a libmp3lame -b:a 256k -metadata title="Chogori · 8-6-1-1 (fragmento)" ../muestras/musica_fragmento.mp3
