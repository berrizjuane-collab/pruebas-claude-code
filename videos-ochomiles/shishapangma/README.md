# Shishapangma · Sin salida al mar

Video de 88 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `shishapangma.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

El Paiku Tso es un lago cerrado, del que no sale ningún río. De ahí viene la regla de la pieza: encima de la orilla se pinta lo que pasa y, en el
agua, lo que queda. La montaña está desde el primer segundo, pero solo en el agua y del revés. La orilla es una raya blanca en mitad de la pantalla
que no se mueve en más de setenta segundos, hasta que unas manos la cogen: era una khata, la seda que se ofrece al llegar y al partir.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco. Todo se pinta trazo a trazo, en el orden del pintor, y cada escena nace de los trazos de la
anterior. Las pinceladas del agua son siempre las mismas: no se mueven de su sitio, y lo que cambia es lo que cada una refleja.

La música sigue la misma regla. Una melodía lenta suena encima de una nota quieta, un re, y debajo suena su reflejo: la misma, al revés y con retraso.

Las personas son cuerpos con anatomía, ropa cosida y simulada y equipo de su época. Se pintan en unas cuantas posturas de cada gesto y cada pincelada
queda pegada a un punto de la tela o de la piel, así que anda, bebe o levanta la seda con ella.

| Archivo | Qué hace |
|---|---|
| `guion.py` | compases, escenas y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/shishapangma/` |
| `relieve.py`, `vista.py`, `puas.py` | el macizo y la meseta reales, lo que se ve desde un sitio de verdad y los catorce perfiles del peine |
| `lago.py`, `montes.py`, `noche.py`, `fondos.py` | los paisajes: la orilla y su reflejo, las tres vistas del monte y la noche |
| `agua.py` | el lago: qué refleja cada pincelada, el viento y las ondas |
| `personas/` | cuerpos, ropa, equipo, yaks, tienda y luz (Blender) |
| `piel.py`, `andar.py`, `elenco.py`, `raster.py`, `mirada.py` | de una persona a sus pinceladas, y cómo la siguen |
| `base.py`, `pintor.py`, `motor.py`, `capas.py`, `acabado.py` | las cuentas comunes, el pincel, el orden del pintor, los trazos que cambian de imagen y el grano |
| `esc_*.py`, `vuelco.py` | las escenas y sus transiciones |
| `letras.py` | lo que se lee |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `pelicula.py`, `miniatura.py` | grabación, montaje y miniatura |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 16 GB de disco y otros tantos de memoria.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
codigo/todo.sh          # de cero al video, en su orden; se puede parar y seguir
```

`todo.sh` es también la lista de pasos: textos, montañas, paisajes, ropa, personas, música, fotogramas y montaje. Lo más lento son las personas y los
fotogramas: varias horas con cuatro núcleos.

Para retocar una escena, `cd codigo && python3 pelicula.py mira 17.4 77.5` enseña esos instantes. Lo descargado va a `cache/` y lo intermedio a
`salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/shishapangma/`. El orden en que se tachan los trece nombres es el de sus primeras ascensiones, según
  la web de cada montaña. «La cresta sobre los pastos» es la lectura que Toni Hagen dio al nombre; no es la única.
- **«Lo que llega, se queda»** es una frase del video, no un dato. También son interpretación los reflejos que no coinciden, la noche de 2023, las cuatro
  luces y su camino: suben a la par porque aquí no se cuenta quién iba delante.
- **Montañas.** El macizo, la orilla y las púas del peine salen del relieve real; las catorce púas están a la misma escala. Las cimas se llevan a la altura
  de la web, porque a 30 metros salen rebajadas. El detalle más fino que eso, la nieve, las piedras y la luz son composición.
- **Personas.** La pastora es inventada: la web habla de los drokpa, pero no retrata a nadie. Los alpinistas son interpretaciones, no retratos, y su ropa no
  sale de fotografías. A quienes estaban allí en 1999 y a quienes llegaron en 2016 se les pinta de espaldas o casi, sin rasgos; de 2023 solo se pintan luces.
- **Los aludes.** No se pintan. El de 1999 es blanco que lo cubre todo, en silencio; los de 2023, dos trazos lentos.
- **Fuera.** La primera invernal de 2005, la cara suroeste de 1982 y las dos cimas de Viesturs no cabían sin prisa.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
  facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Color de la nieve y la roca:** contiene datos modificados de Copernicus Sentinel 2022.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La pose, la ropa, el equipo, los yaks y la pintura son propios.
- **Tipografías:** Gloock, Piazzolla y DM Mono, SIL Open Font License, las mismas de la web (`codigo/fuentes/`).
- **Instrumentos:** MuseScore_General, licencia MIT. El vidrio, el agua, los pasos, la seda y el hielo son síntesis propia.
- **Música:** composición original.
