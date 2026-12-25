# Gasherbrum I · Desde aquí no se ve

Video de 90 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `gasherbrum-i.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion con sus tiempos, dos ilustraciones y un fragmento de la música.

Lo primero que se pinta es la montaña, tallada en nogal. Encima se pinta todo lo demás, siempre con su mismo contorno y en los mismos
píxeles: la sombra sobre una celosía, una loma, una nube, un chal, una pila de cargas, una arista. Al final alguien enciende una luz de
lado, como hace un restaurador con un cuadro antiguo, y se descubre que no se ha movido de su sitio en ningún momento. La pregunta es la
de la montaña escondida: qué cambia en algo según quién lo mira.

## Cómo está hecho

No hay fundidos ni máscaras entre escenas. Cada cuadro tiene entre 200 000 y 1 100 000 trazos, y **son los propios trazos los que llevan
de un cuadro al siguiente**. Ninguna transición se repite, y el contorno del G I es siempre el mismo.

| De → a | Cómo pasa |
|---|---|
| La celosía → 1856 | la celosía se descuelga, cae como una red y se posa sobre una loma |
| 1856 → 1892 | la mirada se lanza y cruza en un segundo los 200 kilómetros |
| 1892 → Gasherbrum | la nube es lana: se carda, se hila y se teje |
| Gasherbrum → 1958 | la imagen se embala: con sus trazos se hacen los fardos que la tapan |
| 1958 → 1975 | con cada «sin», un tercio de la carga rueda ladera abajo |
| 1975 → 1982 | la luz cruza tres veces, una por día, y el tercer sol quema el cuadro |
| 1982 → 2012 | los surcos de los esquís echan sombra, y las sombras se alargan hasta ser la noche |
| 2012 → lo que había debajo | la nieve lo cubre todo y es la madera a oscuras del primer segundo |

| Archivo | Qué hace |
|---|---|
| `guion.py`, `comprueba.py` | tiempos y textos; cada frase, contra `ochomiles-web/gasherbrum-i/` |
| `relieve.py`, `superficie.py`, `monte.py` | el macizo real, su color de satélite y el contorno que no se mueve |
| `horizonte.py` | el Karakórum visto desde el Haramukh, y lo que se ve desde la cima hacia el suroeste |
| `talla.py`, `nubes.py`, `alba.py`, `escenas.py`, `cuadros.py` | la imagen objetivo de cada cuadro |
| `personas/` | cuerpos, caras, ropa cosida y simulada, objetos y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py` | de la imagen objetivo a los trazos, en su orden |
| `haces.py`, `motor.py`, `bultos.py`, `bajada.py` | los trazos sueltos: moverlos, cambiarlos de color y convertirlos en otro cuadro |
| `acto1.py`, `acto2.py`, `acto3.py` | las escenas y las ocho transiciones |
| `letras.py` | los rótulos: se leen primero por los huecos de una celosía |
| `musica.py`, `sonido.py`, `musica_prueba.py` | partitura, instrumentos, mezcla y comprobación |
| `pelicula.py`, `render.sh` | grabar, montar y sacar la miniatura |

El pintor, el acabado y la base de las figuras vienen de los videos del Annapurna, el Makalu y el Manaslu, con cambios.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Probado en cuatro núcleos y 15 GB de memoria;
ocupa unos 7 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python guion.py && python comprueba.py       # textos, tiempos de lectura y datos contra la web
python superficie.py                         # descarga el relieve y el color de satélite (una vez)
personas/todas.sh                            # cose y revela las figuras: es lo más lento
./render.sh                                  # pinta los cuadros, compone la música, graba en cuatro procesos y monta
```

Para retocar una escena: `python pelicula.py foto 42.0 f.png` pinta un instante y `python pelicula.py hoja h.jpg 3 41 42 43`, varios (con
`E=.5` delante, a media escala). Después se borran de `salida/tomas/` los trozos que hayan cambiado y se repite `render.sh`: solo rehace
los que faltan. Lo descargado va a `cache/` y lo intermedio a `salida/`; ninguna de las dos carpetas se sube al repositorio.

La tela se simula con varios hilos y nunca cae dos veces exactamente igual: al regenerarlo, algún pliegue cambia de sitio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/gasherbrum-i/`. Las frases que hablan al espectador, al principio y al final, no son
  datos: son el juego de la película.
- **La montaña.** Es la cara noreste, la que mira a China, con el relieve real y exactamente ese contorno. Las nubes de los lados están
  puestas para que no se vean los vecinos.
- **Los horizontes.** El de 1856 está calculado desde el Haramukh; las paredes de 1892, desde el Baltoro alto, y el G I está de verdad en
  el hueco que tapa la nube; el de 1975 es lo que se ve desde la cima hacia el suroeste. Cuando la nube de 1892 se abre un segundo, lo que
  asoma es un trozo del cuadro del final, no la cara que se ve desde allí.
- **Lo que tiene la forma del monte.** La sombra, la loma, la nube, el chal, la pila, la arista y la ladera de los esquís repiten su
  contorno a propósito. Ninguna de esas cosas tuvo esa forma.
- **Personas.** Son interpretaciones, no retratos. Las caras son inventadas, también las de Schoening, Kauffman, Messner, Habeler,
  Vallençant, Saudan y los cinco de 2012, y la ropa y los colores no salen de fotografías suyas. La mujer del chal no es nadie en concreto.
- **La celosía y la cenefa del chal** son dibujos nuevos, no copias de una talla ni de un tejido concretos.
- **Lo que no se enseña.** Ni cuerpos ni heridas. En 2012 solo hay cinco personas que siguen andando, y una luz que deja de verse.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2021.
- **Anatomía, piel y dientes de partida:** MakeHuman, CC0. La pose, el gesto, la ropa, los objetos y la pintura son propios.
- **Tipografías:** Young Serif y Figtree, SIL Open Font License.
- **Instrumentos:** MuseScore_General, licencia MIT. El laúd, la madera, los cajones, la nieve y el viento son síntesis propia.
- **Música:** composición original. No imita ninguna pieza tradicional balti.
