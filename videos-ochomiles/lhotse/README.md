# Lhotse · Al fondo

Video de 88,4 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `lhotse.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

La pregunta es quién eres cuando todos te nombran por otro. El Lhotse se llama «pico sur» porque está al sur del Everest: no tiene un nombre
propio, tiene una posición. Así que el video hace una sola operación, una y otra vez: **lo que estaba al fondo pasa delante**. Empieza pareciendo
el video de otra montaña, con las linternas de quienes suben escribiendo EVEREST en la noche. Pero esas letras están escritas sobre una pared, y la
pared es el Lhotse.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco. Cada pincelada está clavada en el relieve real, o pegada a la piel y la tela de quien se mueve, y se
da en el orden de un pintor.

- **Ninguna imagen empieza de cero.** Las letras de luz se deshacen y son la fila de gente que sube; el hueco entre dos siluetas resulta ser un
  corredor de nieve; dos motas de roca son dos personas vistas desde muy arriba; quien se queda en la cumbre acaba siendo piedra.
- **De dos kilómetros a tres metros sin un corte.** La cámara cae desde las letras hasta el anclaje de la Banda Amarilla, donde la cuerda se divide.
- **Lo que no se enseña.** Cuando se rompe la cuerda de Kukuczka no se ve romperse nada: el pincel sigue pintando pared, y la pared se cierra. Se queda
  vacía un momento. Con la vuelta de la trompa nace un solo trazo rojo, y sigue ahí al final.
- **El sol llega a su hora.** En el cierre, cada trazo de la cara sur se vuelve a dar cuando le toca la luz, calculada sobre el relieve.
- **El Everest no se pinta nunca.** Se le nombra, y la última frase es la primera dada vuelta: «Al fondo, el Lhotse», «Al fondo, el Everest».
- **La música hace lo mismo.** Dos voces desde el primer compás: un violín que se lleva la atención y un violonchelo que lo acompaña. En la Banda
  Amarilla el violín se va por la izquierda y no vuelve. El violonchelo sigue con su línea, y poco a poco se entiende que era la canción.

| Archivo | Qué hace |
|---|---|
| `guion.py` | escenas, compases y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/lhotse/` |
| `relieve.py`, `superficie.py`, `cumbre.py` | el terreno real, su color y la pirámide de la cumbre de cerca |
| `mundo.py`, `cara_sur.py`, `horizonte.py`, `sitio.py`, `bajada.py` | pinceladas clavadas en la montaña, la hora a la que llega el sol y por dónde anda la cámara |
| `pintor.py`, `motor.py`, `acabado.py`, `base.py`, `raster.py` | el pincel, el orden del pintor, el lienzo y el grano |
| `piel.py`, `muro.py`, `roca.py`, `aguja3d.py` | pinceladas pegadas a un cuerpo, la roca a la que solo le cambia la luz, la losa de la Banda Amarilla y la aguja de la cumbre |
| `personas/` | cuerpos, posturas, ropa simulada, equipo y luz (Blender): `fila`, `suizos`, `cumbre4`, `esqui` y `trepa` |
| `escenas/` | las ocho escenas y sus transiciones |
| `letras.py` | la tipografía. EVEREST lo escriben las linternas (`escenas/nombre.py`) y LHOTSE, el sol (`escenas/cierre.py`) |
| `musica.py`, `muestras.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `pelicula.py`, `miniatura.py`, `todo.sh` | grabación, montaje, miniatura y todo seguido |

## Regenerarlo

Python 3.13 en Ubuntu o Debian, con FFmpeg (libx264) y curl. Hacen falta unos 17 GB de disco.

```bash
apt-get install ffmpeg curl
pip install -r requirements.txt
cd codigo
./todo.sh          # todo seguido; si se corta, sigue donde estaba
```

`todo.sh` lleva los pasos en orden: textos contra la web, descarga del relieve y del color de satélite, costura y luz de las personas (lo más lento,
varias horas), música, los 2 652 fotogramas y el montaje en dos pasadas. Para retocar una escena, `python3 pelicula.py mira 14.2 76.9` enseña esos
instantes. Lo descargado y lo ya calculado va a `cache/`, y lo intermedio, a `salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/lhotse/`, menos uno: «Sur es también donde da el sol» es una lectura de este video, no un dato.
  Quedan fuera a propósito las cotas de los campos 1, 2 y 3 y la edad de la caliza, porque las webs no coinciden, y la cara sur de Tomo Česen, que
  sigue en entredicho.
- **La montaña.** La forma y las alturas son reales: 4 m por punto en la cara oeste y el corredor, 30 m en la cara sur. El detalle más fino lo inventa
  el pincel sobre esa forma: los canales de la cara sur, los estratos, las repisas y la losa de la Banda Amarilla, la pared a 8 200 m, la nieve bajo
  los pies, la punta de roca de la cumbre y los estratos del Lhotse Medio, que asoma al fondo donde y como dice el relieve.
- **La ruta.** La fila de luces sigue el trazado de OpenStreetMap. El tramo del corredor es aproximado.
- **El sol del cierre.** El orden en que se ilumina la pared está calculado para mediados de octubre. Dentro de las letras se adelanta para que se lean.
- **Personas.** Son interpretaciones, no retratos. Ni las caras ni los colores de la ropa salen de fotografías; tampoco el tiempo que hacía cada día.
- **Kukuczka.** No se enseñan la caída, la cuerda rota ni su cuerpo. El trazo rojo es una licencia: el color de su chaqueta en este video.
- **Sonido.** El volumen, los picos, la afinación y la sincronía están medidos. Nadie lo ha juzgado de oído antes de entregarlo.

## Fuentes y licencias

- **Relieve de 4 m:** Berthier, E. (2022), modelo Pléiades del 23 de marzo de 2017, Khumbu, doi:10.5281/zenodo.6979691, CC BY 4.0.
- **Relieve de 30 m:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
  proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2023.
- **Ruta:** © colaboradores de OpenStreetMap, ODbL 1.0.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La postura, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Zilla Slab y Hanken Grotesk, SIL Open Font License, las mismas de la web.
- **Instrumentos:** violín y violonchelo solistas de tonejs-instruments, CC BY 3.0; orquesta de cámara de VSCO 2 Community Edition (Versilian
  Studios), CC0. El pincel, el viento, el hielo, los mosquetones y los esquís son síntesis propia.
- **Música:** composición original. No cita ni imita ninguna pieza sherpa ni tibetana.
