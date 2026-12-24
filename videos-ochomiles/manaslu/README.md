# Manaslu · la vuelta

Video de la serie de los catorce ochomiles, **en fase de propuesta**: todavía no hay video final. Lo que hay para ver está en `propuesta/`:

- `guion.md`: los tres enfoques, la recomendación, el guion con tiempos y lo que falta por probar.
- `1_paisaje_samagaon.png` y `2_personas_1954.png`: dos ilustraciones terminadas.
- `3_musica_fragmento.mp3`: la obra en pequeño, 53 s.
- `4_muestra.mp4`: quince segundos con imagen, giro, letra y música.

## Cómo está hecho

| Archivo | Qué hace |
|---|---|
| `codigo/guion.py`, `comprueba.py` | tiempos y textos; cada frase, contra `ochomiles-web/manaslu/` |
| `codigo/relieve.py`, `superficie.py`, `cumbre.py` | el macizo real: relieve, color de satélite y las dos puntas, que el radar no ve |
| `codigo/mani.py`, `samagaon.py` | el muro de piedras talladas y el paisaje |
| `codigo/personas/sama.py`, `sama_monta.py`, `mantos.py` | los que cierran el paso: cuerpos, ropa simulada, luz (Blender) |
| `codigo/vecinos.py` | de esa escena al cuadro |
| `codigo/cuadro.py`, `pintor.py`, `acabado.py`, `reproduce.py` | de la imagen objetivo a los trazos, y volver a pintarlos en su orden |
| `codigo/giro.py` | la nube: dos cuadros en los mismos trazos |
| `codigo/letras.py` | cada letra, a su distancia |
| `codigo/musica.py`, `musica_prueba.py`, `sonido.py` | partitura, instrumentos, mezcla y comprobación |
| `codigo/muestra.py` | monta la muestra |

El pintor, el acabado y la base de las figuras vienen de los videos del Annapurna y del Nanga Parbat, con cambios.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y MuseScore_General. Lo descargado va a `cache/` y lo intermedio a `salida/`; ninguna de las dos se sube.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo && mkdir -p ../salida
python guion.py && python comprueba.py
python superficie.py                                       # relieve y color de satélite, una vez
python mani.py 1920 1080 ../salida/mani.exr 16
cd personas
for q in lama mujer viejo anda; do for p in cuerpo falda; do python sama.py cose $q $p; done; done
for q in lama anda; do python sama.py cose $q manto; done
python sama.py monta ../../salida/sama.exr 1920 1080 24 muro
python sama.py monta ../../salida/anda.exr 1920 1080 20 anda
cd ..
python samagaon.py 1920 1080 ../salida/samagaon.png
python vecinos.py 1920 1080 ../salida/vecinos.png
python musica.py ../salida/fragmento.wav && python musica_prueba.py ../salida/fragmento.wav
python muestra.py prepara
python muestra.py tramo 0 450 ../salida/m0.mp4             # se puede repartir en tramos
python muestra.py une ../salida/muestra.mp4 ../salida/m0.mp4
```
