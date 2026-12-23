# Nanga Parbat · la montaña desnuda

Vídeo de 89 segundos, 1920×1080 a 30 fps, con música original. **De momento, solo la propuesta**: el vídeo completo se hace cuando se apruebe.

- `propuesta/guion.md`: los tres enfoques, el guion con sus tiempos, las transiciones y la música.
- `propuesta/1_paisaje_rupal.png` y `.mp4`: la pared del Rupal, terminada y pintándose.
- `propuesta/2_personas_buhl.png` y `.mp4`: la noche de Buhl, terminada y pintándose.
- `propuesta/3_musica_fragmento.mp3`: 47 segundos de la música, con sus tres etapas condensadas.
- `codigo/`: todo lo necesario para volver a generarlo.

## Cómo está hecho

| Archivo | Qué hace |
|---|---|
| `guion.py` | tiempos y textos, con comprobación de lectura |
| `comprueba.py` | contrasta cada dato con `ochomiles-web/nanga-parbat/` |
| `relieve.py`, `superficie.py` | el macizo real: relieve y color de satélite |
| `montes.py`, `paisajes.py`, `figuras.py` | la imagen objetivo de cada cuadro |
| `personas/` | cuerpos, ropa cosida y simulada, roca y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py` | de la imagen objetivo a los trazos |
| `reproduce.py` | vuelve a pintar un cuadro trazo a trazo, en el orden de la mano |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |

El pintor, el acabado y la base de las figuras vienen de `videos-ochomiles/annapurna/`, con cambios: el pincel puede dejar
una zona sin pintar, la roca se pinta a lo largo de su foliación y la ropa se asienta ya en la pose.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py && python3 comprueba.py      # tiempos, textos y datos
python3 superficie.py                         # descarga el relieve y el color de satélite (una vez)
python3 montes.py rupal 1920 1080 ../salida/rupal.png
cd personas
for q in buhl nadie; do for t in anorak pantalon; do python3 buhl.py cose $q $t; done; done
python3 buhl.py monta ../../salida/nadie.exr 1920 1080 2 nadie
python3 buhl.py monta ../../salida/buhl.exr 1920 1080 48
cd ..
python3 figuras.py noche 1920 1080 ../salida/noche.png
python3 reproduce.py noche ../salida/noche.npz ../salida/noche.mp4
python3 musica.py ../salida/musica_fragmento.wav
```

Lo descargado va a `cache/` y lo intermedio a `salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/nanga-parbat/`. Las peri y el castillo de cristal se cuentan como cuento, y el
  compañero invisible, como lo que Buhl contó que sintió.
- **Montañas.** La forma sale del relieve real y la cima tiene la altura de la web. El detalle por debajo de 30 m, la luz y el
  cielo son invención.
- **Buhl.** Es una interpretación, no un retrato: ni la cara, ni la postura exacta, ni los colores de la ropa salen de fotografías.
  La repisa tampoco es un lugar identificado.

## Créditos

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space
  GmbH 2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2021.
- **Anatomía de partida:** malla base de MakeHuman, CC0. La pose, la ropa, la roca y la pintura son propias.
- **Instrumentos:** flauta, arpa y cuerdas de MuseScore_General, licencia MIT. El laúd, el tambor, el cristal, la voz, el viento y
  los trazos son síntesis propia.
