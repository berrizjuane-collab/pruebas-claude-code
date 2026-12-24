# Makalu · un solo trazo

Video de 88 segundos, 1920×1080 a 30 fps, con música original. Es uno de la serie de los catorce ochomiles.

- `makalu.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras de la primera fase.

*Mahā Kāla* es «el gran negro», y *kāla* también es el tiempo. El video entero es **una única pincelada negra**, enorme y lenta. La
historia de las personas ocurre en los huecos que dejan las cerdas al pasar. En mayo de 1955 el hueco es tan ancho que caben nueve y el
sol; luego se cierra. Al final la cámara se aleja, y todo lo que hemos visto cabía en un trazo, uno de los miles que forman la montaña.
Y cae el siguiente.

## Cómo está hecho

El trazo es un sitio: mide 5632×40000 píxeles y tiene relieve, cerdas y brillo. Cada escena ocupa un trozo de él, y la cámara baja de una
a otra sin cortar. Ninguna se abre como otra:

| Segundo | Cómo se abre o se cierra el negro |
|---|---|
| 0 | un pincel sube por la arista hasta la cima y cae por la derecha: es la montaña. La cámara cae detrás de él |
| 7 | rendijas sueltas, una por golpe de metal; al final, dos ojos |
| 14 | al pincel se le acaba la pintura y el valle asoma entre las cerdas |
| 21 | el viento tumba el trazo entero; el negro se traga a la cordada |
| 28 | un desgarrón de arriba abajo; al cerrarse gotea un hilo de luz, que cae delante de la cámara |
| 35 | el hilo llega al día siguiente y dos manos invisibles apartan las cerdas |
| 41 | tres pasadas dejan cuatro tiras; se sigue la cuerda, y cada tira sube hasta su cara |
| 48 | todo se cierra de golpe y todo se abre a la vez |
| 55 | el negro cruza de lado a lado; una rendija crece desde abajo, desde la luz del campamento |
| 60 | la cámara se va de lado y un pelo de luz se ensancha |
| 63 | caída libre, y la luz entra por arriba |
| 67 | la rendija se cierra sobre un casco; cuando se abre, hay otros dos. No se cierra: se apaga |
| 72 | las cerdas dan latigazos y la rendija no para de estrecharse |
| 76 | la cámara se aleja más de trescientas veces: el trazo es uno de los del cuadro |

La música tiene dos relojes. El de la montaña da un golpe cada 6,9 s, siempre exacto: trece golpes. El de las personas late nueve veces en
ese hueco, y nueve es dos más tres más cuatro, los que subieron cada día. Debajo suena un do grave que no cambia nunca. La partitura está
explicada al principio de `codigo/musica.py`.

| Archivo | Qué hace |
|---|---|
| `guion.py` | golpes, latidos y todos los textos; comprueba que dé tiempo a leerlos y que cada dato esté, palabra por palabra, en la web |
| `relieve.py`, `superficie.py`, `gran_negro.py` | el macizo real: relieve, color de satélite y la montaña en llamas |
| `personas/` | cuerpos, ropa cosida y simulada, equipo de época, chorten y máscara (Blender) |
| `tres.py`, `cuadros.py` | la imagen objetivo de cada cuadro, y su pintura |
| `cuadro.py`, `pintor.py`, `acabado.py`, `base.py` | de la imagen objetivo a los trazos |
| `negro.py` | el gran trazo: cerdas, relieve y luz |
| `motor.py`, `escenas.py` | la cámara, las doce escenas de dentro del trazo y cómo se abre cada una |
| `monte.py` | el primer plano y el final |
| `letras.py` | la tipografía |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `video.py`, `render.sh`, `miniatura.py` | grabación, montaje y miniatura |
| `ilustra.py`, `reproduce.py` | las muestras de la propuesta |

El pintor y el taller de figuras vienen de `videos-ochomiles/nanga-parbat/`, con cambios.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 12 GB de memoria y otros tantos de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py                             # tiempos, lectura y datos contra la web
personas/todas.sh                            # cose y revela las figuras: es lo más lento
for c in paisaje montana mahakala barun tormenta dos tres cuatro n2 n3 n4 mulgrew kukuczka kitty cascos invierno; do
  python3 cuadros.py $c 2304                 # pinta los dieciséis cuadros
done
./render.sh                                  # música, grabación en paralelo y montaje
python3 miniatura.py ../miniatura.jpg
```

Para retocar algo: `python3 video.py mira hoja.jpg 48.6 52` enseña esos segundos y `./render.sh 7` vuelve a grabar el tramo 7 y monta. Lo
descargado va a `cache/` y lo intermedio a `salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/makalu/`. El beyul del Barun se cuenta como lo que es, una tradición budista.
- **Mahakala.** Una interpretación hecha con respeto, a medio ver y sin copiar ninguna imagen de culto. La música no cita ni imita cantos
  ni mantras.
- **La montaña.** La forma sale del relieve real, que no trae la punta de la cima (unos 240 m): está reconstruida con un cono hasta los
  8 485 m de la web. El detalle por debajo de 30 m, la luz y el fuego del cielo son invención.
- **Personas.** Son interpretaciones, no retratos: ni las caras, ni los gestos, ni los colores de la ropa salen de fotografías. En mayo de
  1955 no subieron juntos; el cuadro de los nueve junta tres días. Los dos cascos de 1997 son un símbolo, no un objeto encontrado.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2022.
- **Cuerpos y piel:** MakeHuman. El proyecto publica hoy sus recursos como CC0; las pieles se descargan del paquete `makehuman-data` 1.1.1
  de Ubuntu, que iba etiquetado como AGPL-3. En este repositorio no se incluye ninguno de esos archivos.
- **Tipografías:** Rozha One y Karla, SIL Open Font License, las mismas de la web.
- **Instrumentos:** cuerdas, metales, piano y armónica de MuseScore_General, licencia MIT. El golpe, el zumbido, las voces, el silbido, las
  palmas, las cerdas y el viento son síntesis propia.
- **Música:** composición original.
