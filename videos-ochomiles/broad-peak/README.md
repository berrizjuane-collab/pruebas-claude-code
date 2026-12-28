# Broad Peak · la montaña de la segunda vez

Video de 101 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `broad-peak.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

La pregunta es cuánto pesan veintitrés metros. En esta montaña casi todo ocurre dos veces: Diemberger llega a la cima, baja, y vuelve
a subir para acompañar a Buhl; regresa veintisiete años después; Berbeka se queda en la antecima en 1988 y vuelve en 2013. Todo lo que
aparece nace estrecho y acaba ancho, también las letras, y la cumbre está siempre a la derecha del cuadro.

Hay algo que ocurre una sola vez: la avalancha del 30 de julio de 2026, en la que murieron diez alpinistas. La película tiene veintitrés
compases, uno por cada metro. Esa escena no cuenta como compás: el pulso se detiene doce segundos y después sigue donde estaba.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco y cada escena se pinta encima de la anterior. Hay dos maneras de mover la pintura:

1. **Pinceladas clavadas en la montaña.** El relieve es real y cada trazo tiene su sitio en el terreno: al girar la cámara, el cuadro gira.
2. **Pinceladas pegadas a la ropa.** Las personas son cuerpos con anatomía, ropa cosida y simulada y equipo de su época. Se pinta cada
   medio segundo de marcha y los trazos quedan pegados a la tela, así que caminan con ella.

| Archivo | Qué hace |
|---|---|
| `guion.py` | compases, escenas y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/broad-peak/` |
| `relieve.py`, `superficie.py`, `mundo.py` | la montaña real: relieve, nieve y roca, y las pinceladas clavadas en ella |
| `fondos.py`, `fondos_cuadro.py` | los paisajes de cámara fija |
| `personas/` | cuerpos, caras, ropa, equipo, pasos y luz (Blender) |
| `piel.py` | de una persona a sus pinceladas, y cómo la siguen |
| `pintor.py`, `cuadro.py`, `acabado.py`, `motor.py` | el pincel, el orden del pintor y el grano |
| `hielo.py`, `escarcha.py`, `ala.py` | el hielo, la escarcha y el parapente |
| `esc_*.py` | las once escenas y sus transiciones |
| `ladera.py`, `pala.py`, `fila.py` | 2026: la ladera, su nieve de cerca, y quién va dónde y desde dónde se mira |
| `personas26/`, `piel26.py` | 2026: los diez, su paso, su ropa y sus pinceladas |
| `nombres.py` | 2026: los diez nombres, escritos trazo a trazo |
| `letras.py`, `rotula.py` | la tipografía, que se ensancha |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `calderon.py` | 2026: abre la música por la línea del compás 23 y la vuelve a cerrar doce segundos después |
| `pelicula.py`, `miniatura.py` | grabación, montaje y miniatura |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 12 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py && python3 comprueba.py     # tiempos de lectura; textos y cifras contra la web
python3 superficie.py                        # descarga el relieve y el color de satélite (una vez)
personas/todas.sh                            # cose, revela y pinta a las personas: es lo más lento
personas26/todas.sh                          # lo mismo con los diez de 2026
for f in cruce cima57 cima84 vuelo22 arista88 arista13; do python3 fondos_cuadro.py $f; done
python3 musica.py ../salida/musica.wav       # los veintitrés compases
python3 calderon.py ../salida/musica.wav ../salida/musica_2026.wav
python3 pelicula.py bases                    # encadena los lienzos: el final de cada escena es la tela de la siguiente
python3 pelicula.py todo 4                   # los 3 030 fotogramas, con cuatro procesos
python3 pelicula.py monta                    # imagen y música, en dos pasadas para no pasar de 100 MB
python3 miniatura.py ../miniatura.jpg
```

El video publicado se montó con `python3 pelicula.py injerta viejo.mp4`, a partir de la versión de 89 segundos: hasta la despedida de
2013 pasan los mismos bits del video ya aprobado y solo se codifica lo que viene después.

Para retocar una escena, `python3 pelicula.py mira 14.2 76.9` enseña esos instantes. Lo descargado va a `cache/` y lo intermedio a
`salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/broad-peak/`. No se usa la distancia de 1,5 km entre la cumbre Central y la
  Principal que aparece allí, porque no cuadra con las coordenadas ni con el kilómetro que da la misma página.
- **Montañas.** La forma y las alturas salen del relieve real. En la arista, la longitud, el desnivel y el perfil también; la nieve menuda,
  las cornisas, las rocas y la luz son composición.
- **Personas.** Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías. El color sirve para
  reconocer a cada uno: ocre, Diemberger; azul, Buhl; azul verdoso, Julie Tullis; arrebol, Berbeka.
- **Los diez de 2026.** Nadie de la fila es nadie en concreto. No se ve ninguna cara, y ni la ropa ni el orden de marcha salen de
  fotografías o testimonios. Los nombres van por orden alfabético, al mismo tamaño, y su sitio no dice quién era quién. El lugar es
  aproximado: la ruta normal entre los campos 2 y 3, a la altura que dan las fuentes. La luz es de mañana, sin una hora concreta, porque
  las fuentes no coinciden.
- **Lo que no se enseña.** Las muertes se cuentan sin cuerpos ni caídas: en el Chogolisa se ve romperse la nieve; en 2013 solo quedan las
  huellas y dos luces; en 2026 la nieve se ensancha hasta ser el lienzo, y ellos siguen andando. Tampoco hay causas ni opiniones.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space
  GmbH 2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2023.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La pose, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Archivo y Newsreader, SIL Open Font License, las mismas de la web.
- **Instrumentos:** MuseScore_General, licencia MIT. El hielo, el viento, los pasos y el vidrio son síntesis propia.
- **Música:** composición original.
