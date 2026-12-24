# Kangchenjunga · «Guardar»

Video de la serie de los catorce ochomiles. **Está en fase de propuesta**: falta que Juan elija antes de pintarlo entero.

- `propuesta/guion.md`: la idea, el guion con sus tiempos, los tres enfoques y la recomendación.
- `propuesta/1_paisaje_cinco_luces.png` y `.mp4`: el paisaje, terminado y pintándose.
- `propuesta/2_personas_la_parada.png` y `.mp4`: Joe Brown y George Band, a pocos pasos de la cima.
- `propuesta/3_musica_fragmento.mp3`: 69 segundos de la partitura.
- `codigo/`: con lo que se ha hecho todo.

## Regenerar la propuesta

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo && mkdir -p ../salida
python3 guion.py && python3 comprueba.py                                      # tiempos, lectura y datos contra la web
python3 montes.py luces 1920 1080 ../salida/luces.png                         # descarga el relieve la primera vez
for q in brown band; do for p in anorak pantalon; do python3 figura/parada.py telas $q $p; done; done   # unos 25 min
python3 figura/parada.py render 1920 ../salida/parada_3d.exr 48
python3 cuadros.py parada 1920 1080 ../salida/parada_3d.exr ../salida/parada.png
python3 reproduce.py luces ../salida/luces.npz ../salida/luces.mp4 6          # el cuadro, pintándose
python3 reproduce.py parada ../salida/parada.npz ../salida/parada.mp4 6
python3 musica.py muestra ../salida/muestra.wav
```

| Archivo | Qué hace |
|---|---|
| `guion.py`, `comprueba.py` | tiempos y textos; cada texto, contra su frase en `ochomiles-web/kangchenjunga/` |
| `relieve.py`, `superficie.py` | el macizo real: relieve y color de satélite |
| `nubes.py` | el mar de nubes, como un segundo relieve |
| `montes.py`, `cuadros.py` | la imagen objetivo de cada cuadro, sin y con personas |
| `figura/` | cuerpos, ropa cosida y simulada, equipo de 1955 y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py`, `reproduce.py` | de la imagen objetivo a los trazos, y de los trazos al video |
| `musica.py`, `sonido.py` | partitura, instrumentos, mezcla y medidas |

El pintor, el acabado y la base de las figuras vienen de los otros videos de la serie, con cambios.

## Créditos

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados. Las organizaciones a
  cargo del programa Copernicus no son responsables del uso que se hace aquí de sus datos.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2022.
- **Cuerpos:** malla base de MakeHuman (CC0). **Instrumentos muestreados:** MuseScore_General (MIT); el resto es síntesis propia.
- **Datos y textos:** `ochomiles-web/kangchenjunga/`.
