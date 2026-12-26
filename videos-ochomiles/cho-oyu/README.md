# Cho Oyu · El otro lado

Video de 89,5 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `cho-oyu.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

La pregunta es para qué sirve una montaña: para subirla o para llegar al otro lado. Al Cho Oyu lo cruzaron durante siglos antes de que nadie
quisiera subirlo, y cuando por fin lo subieron, la cima resultó ser otra travesía. Así que todo el video es un solo cruce, de izquierda (el
Tíbet) a derecha (Nepal): cruza el viento, cruza la sal, cruza un pueblo, cruza el calor de unos cuerpos a unas manos. Una vez, en 2006,
alguien no llega, y durante unos segundos el video tampoco se mueve.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco, y **la pintura no se queda quieta: corre**. El dibujo permanece y los trazos que lo forman lo
atraviesan, como el agua atraviesa la ola quieta de un río. Todo obedece a un solo viento, que sopla de principio a fin y se para una única vez.

- **Dos colores para dos lados.** Turquesa y sal al norte, ámbar y musgo al sur. Lo que cruza la frontera cambia de color en ese punto.
- **Ninguna escena empieza de cero.** El lomo de un yak se vuelve la cresta por la que asoma la gente; el hielo de 1952 es la lona que se rasga en
  1954; la nieve vacía de 2006 resulta ser la meseta de la cima. El Everest del final lo pintan los trazos de todos los que han cruzado.
- **La música también cruza.** Cambia de tonalidad en cada cruce (re, fa, la, do, mi, sol) y no vuelve. En cada cambio hay una nota que no se mueve
  mientras debajo cambia el suelo. En 2006 el bajo sale hacia la siguiente y se queda a medio camino.

| Archivo | Qué hace |
|---|---|
| `guion.py` | escenas, pulso y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/cho-oyu/` |
| `relieve.py`, `superficie.py`, `monte.py`, `everest.py` | el terreno real y los dos paisajes que salen de él |
| `rio.py`, `taller.py`, `aire.py` | los trazos que corren, el viento y las líneas de corriente |
| `pintor.py`, `raster.py`, `acabado.py`, `base.py` | el pincel, el orden del pintor y el grano |
| `yak.py` | un yak hecho solo de pelo |
| `mani.py` | prestado de otro video de la serie: ruido, cámara y escena para los estudios de `personas/` |
| `personas/`, `gente.py`, `gentes.py` | cuerpos, ropa simulada y luz (Blender), y cómo se vuelven pinceladas |
| `lona.py` | la tienda por dentro y el rasgón |
| `esc_*.py` | las ocho escenas y sus transiciones |
| `letras.py` | la tipografía; las letras grandes están hechas de viento |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `pelicula.py`, `miniatura.py`, `prueba.py` | grabación, montaje, miniatura y fotogramas sueltos |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 10 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py && python3 comprueba.py     # tiempos de lectura; textos y cifras contra la web
python3 superficie.py                        # descarga el relieve y el color de satélite (una vez)
personas/todas.sh                            # cose y revela a las personas: es lo más lento
python3 pelicula.py prepara                  # pinta cada cuadro una vez y guarda sus trazos
python3 musica.py ../salida/musica.wav
python3 pelicula.py todo 4                   # los 2 685 fotogramas, con cuatro procesos
python3 pelicula.py monta                    # imagen y música, en dos pasadas para no pasar de 100 MB
python3 miniatura.py ../miniatura.jpg
```

Para retocar una escena, `python3 pelicula.py mira 14.2 76.9` enseña esos instantes. Lo descargado va a `cache/` y lo intermedio a `salida/`;
ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/cho-oyu/`. Los clanes sherpas van como tradición oral, que es como los cuenta la web.
- **2006.** Solo se dicen los hechos. No hay disparos, ni policías, ni cuerpos, ni una cara: Kelsang Namtso era una persona real, y en la fila su
  sitio lo ocupa su nombre. Que al final el viento lo levante y lo lleve al otro lado **es una licencia poética, no un hecho**: ella no llegó.
- **Montañas.** La forma y las alturas del Cho Oyu y del Everest salen del relieve real. Los canales más finos de las laderas son detalle esculpido
  sobre esa forma. La pared de hielo de 1952 es una composición: las fuentes solo dicen que estaba por encima de los 6 650 m.
- **Color.** No es el natural: separa los dos lados.
- **Personas.** Son interpretaciones, no retratos. Ni las caras de Tichy, Jöchler, Pasang Dawa Lama y Angnima ni los colores de la ropa salen de
  fotografías.
- **Sonido.** El volumen, los picos, la afinación y la sincronía están medidos. Nadie lo ha juzgado de oído antes de entregarlo.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
  proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2020.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La pose, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Unbounded, Literata y Red Hat Mono, SIL Open Font License, las mismas de la web.
- **Instrumentos:** MuseScore_General, licencia MIT. Los cencerros, la cuerda pulsada, los corazones, los pasos y el viento son síntesis propia.
- **Música:** composición original. No cita ni imita ninguna pieza tibetana ni sherpa.
