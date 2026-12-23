# Nanga Parbat · la montaña desnuda

Video de 89 segundos, 1920×1080 a 30 fps, con música original. Es uno de la serie de los catorce ochomiles.

- `nanga-parbat.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras de la primera fase.

La idea es una resta. *Nanga* quiere decir «desnuda», y la pieza se desnuda como la montaña: empieza como un cuento, con más de
medio millón de trazos y todos los instrumentos, y cada escena pierde algo que ya no vuelve entero. El último cuadro es la montaña del
primer segundo hecha con **treinta y un trazos**, tantos como muertos hubo antes de la primera cumbre.

## Cómo está hecho

Hay un único lienzo. Cada cuadro se pinta trazo a trazo, de la brocha ancha a la punta, y para dejar sitio al siguiente no se funde
ni se corta: se despinta. Los trazos que se sueltan caen, vuelan o se convierten en la imagen que viene.

| Segundo | Lo que se va | En qué se convierte |
|---|---|---|
| 13 | el castillo se rompe | en el alud que barre el prado; detrás está la pared del Rupal |
| 21 | la pared se cae a tiras | en treinta y una marcas, y las marcas en personas, en luces, en nieve |
| 37 | el viento tumba las marcas | queda una más, la treinta y dos: echa a andar y es Buhl |
| 45 | Buhl | en el mástil del piolet que deja en la cumbre |
| 48 | la sombra del piolet da la vuelta como una manecilla | y borra el día: debajo está la noche |
| 60 | el hueco del compañero se llena de luz | y la luz, en unas manos que reciben el piolet; el mástil, en el filo del glaciar |
| 70 | el filo del hielo se empina | y es la ladera por la que suben dos linternas |
| 78 | todo cae | menos treinta y un trazos |

La música hace lo mismo: un giro de laúd en 10/8 que con cada pérdida se queda sin un instrumento y sin una nota, hasta una sola línea.
Entonces otra voz tararea, casi inaudible, la nota que faltaba. La partitura está explicada al principio de `codigo/musica.py`.

| Archivo | Qué hace |
|---|---|
| `guion.py` | tiempos, compases y todos los textos, con comprobación de lectura |
| `comprueba.py` | contrasta cada texto con `ochomiles-web/nanga-parbat/` y cuenta los trazos del último cuadro |
| `relieve.py`, `superficie.py` | el macizo real: relieve y color de satélite |
| `montes.py`, `paisajes.py`, `flores.py`, `figuras.py` | la imagen objetivo de cada cuadro |
| `personas/` | cuerpos, ropa cosida y simulada, equipo de época y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py`, `laminas.py` | de la imagen objetivo a los trazos |
| `trazos31.py` | los treinta y un trazos del final, sobre las aristas del relieve |
| `motor.py`, `escenas.py` | el lienzo, las ocho escenas y las siete transiciones |
| `letras.py` | la tipografía |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `video.py`, `render.sh`, `miniatura.py` | grabación, montaje y miniatura |

El pintor, el acabado y la base de las figuras vienen de `videos-ochomiles/annapurna/`, con cambios.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 12 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py                             # tiempos y lectura
python3 superficie.py                        # descarga el relieve y el color de satélite (una vez)
personas/todas.sh                            # cose y revela las figuras: es lo más lento
python3 laminas.py                           # pinta los trece cuadros
python3 comprueba.py                         # textos contra la web y los 31 trazos
python3 musica.py ../salida/musica.wav
python3 video.py fin                         # cómo queda el lienzo tras cada escena
./render.sh                                  # graba las ocho escenas, de cuatro en cuatro
python3 video.py junta ../nanga-parbat.mp4
python3 miniatura.py ../miniatura.jpg
```

Para retocar una escena: `python3 video.py mira noche 48.6 52` enseña esos segundos de la pieza y `./render.sh noche` la graba. Si el
cambio altera cómo termina, hay que repetir `fin` y grabar también la siguiente. Lo descargado va a `cache/` y lo intermedio a
`salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/nanga-parbat/`. Las peri y el castillo de cristal se cuentan como cuento, y el
  compañero invisible, como lo que Buhl contó que sintió.
- **Montañas.** La forma sale del relieve real y la cima tiene la altura de la web. El detalle por debajo de 30 m, la luz y el
  cielo son invención.
- **Personas.** Son interpretaciones, no retratos: ni las caras, ni las posturas, ni los colores de la ropa salen de fotografías.
  Tampoco son lugares identificados la repisa de Buhl, el campo de 1937 ni la ladera de 2018, y las tiendas dibujadas no son un recuento.
- **El piolet y la bota.** Son objetos de su época, imaginados; no reproducen los originales.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space
  GmbH 2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2021.
- **Anatomía de partida:** malla base de MakeHuman, CC0. La pose, la ropa, el equipo, la roca y la pintura son propios.
- **Tipografías:** Fraunces, Work Sans y Gulzar, SIL Open Font License, las mismas de la web.
- **Instrumentos:** flauta, arpa, cuerdas, contrabajo y viola de MuseScore_General, licencia MIT. El laúd, el tambor, el cristal, la
  voz, el viento, el alud y los trazos son síntesis propia.
- **Música:** composición original.
