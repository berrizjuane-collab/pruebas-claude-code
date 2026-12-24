# Manaslu · la vuelta

Video de 88 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `manaslu.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion corregido y las muestras.

La idea es una vuelta a un muro mani: siete escenas, siete giros con las piedras a la derecha. Al cerrarse el círculo la música
termina, sale el título y todo dice «fin». Entonces la mirada, por primera vez, no gira: sube. Lo que parecía un círculo era una
hélice, y la cumbre estaba un piso más arriba. La pregunta es la de la montaña: si creíste de buena fe que habías llegado, ¿llegaste?

## Cómo está hecho

No hay fundidos ni máscaras entre escenas. Cada cuadro tiene entre 230 000 y 700 000 trazos, y en cada giro **son
los propios trazos los que llevan de un cuadro al siguiente**. Ninguno de los siete se mueve igual, y siempre queda una cosa que los une.

| Giro | Cómo pasa | Lo que no se deshace |
|---|---|---|
| El nombre → Las piedras | un cuarto de vuelta alrededor del muro | quien camina |
| Las piedras → El no | cada figura se da la vuelta sobre sí misma | los tres vecinos |
| El no → La cuerda | una palma lo rechaza y retrocede; luego se parte en paneles corredizos | el rosario, que acaba siendo la cuerda de la foto |
| La cuerda → La noche | una ráfaga se lleva la casa | la lámpara, que acaba en farol |
| La noche → Las tres | la ventisca se para en el aire y amanece desde el farol | la llama, que acaba en sol |
| Las tres → La lámpara | la mirada sube de golpe y cae la nieve | el sol, que acaba en un frontal |
| La lámpara → La cumbre | todo gira alrededor de la luz y se ordena | el frontal, que vuelve a ser sol |
| La cumbre → Lo que quedaba | no hay giro: la niebla se abre y la mirada sube | — |

| Archivo | Qué hace |
|---|---|
| `guion.py`, `comprueba.py` | tiempos y textos; cada frase, contra `ochomiles-web/manaslu/` |
| `relieve.py`, `superficie.py`, `cumbre.py` | el macizo real: relieve, color de satélite y las dos puntas, que el radar no ve |
| `mani.py`, `samagaon.py`, `vecinos.py`, `cuadros.py` | la imagen objetivo de cada cuadro |
| `personas/` | cuerpos, caras, ropa cosida y simulada, objetos y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py`, `reproduce.py` | de la imagen objetivo a los trazos, y volver a pintarlos en su orden |
| `giros.py` | las siete maneras de pasar de un cuadro a otro |
| `pelicula.py` | las escenas, lo que se mueve en ellas, los rótulos y el final |
| `letras.py` | cada letra, a su distancia: solo se lee desde un sitio |
| `musica.py`, `sonido.py`, `musica_prueba.py` | partitura, instrumentos, mezcla y comprobación |
| `montaje.py`, `render.sh` | montaje final y miniatura |
| `giro.py`, `muestra.py` | solo para la muestra de la propuesta |

El pintor, el acabado y la base de las figuras vienen de los videos del Annapurna y del Nanga Parbat, con cambios.

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Probado en cuatro núcleos y 15 GB de memoria; ocupa unos 8 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo && mkdir -p ../salida
python guion.py && python comprueba.py       # textos, tiempos de lectura y datos contra la web
python superficie.py                         # descarga el relieve y el color de satélite (una vez)
python mani.py 1920 1080 ../salida/mani.exr 16
personas/todas.sh                            # cose y revela las figuras: es lo más lento
./render.sh                                  # pinta los cuadros, graba en cuatro procesos, pone la música y monta
```

Para retocar una escena: `python pelicula.py foto 42.0 f.png` pinta un instante y `python pelicula.py hoja h.jpg 3 41 42 43`, varios.
Después se borran de `salida/tomas/` los trozos que hayan cambiado y se repite `render.sh`: solo rehace los que faltan. Lo descargado va
a `cache/` y lo intermedio a `salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/manaslu/`. Lo que cuentan los nubri de Pungyen se dice como suyo. La única frase que
  no viene de la web es la pregunta final.
- **La montaña.** Desde Samagaon, la forma sale del relieve real. Las dos puntas están reconstruidas, porque el radar deja ahí un hueco:
  la cumbre está situada con unos ±50 m de margen.
- **La cumbre verdadera.** Que la arista sigue, que es afilada y con cornisa, lo dice la web. El dibujo exacto de esa arista es invención.
- **Personas.** Son interpretaciones, no retratos. Las caras son inventadas, también las de Schlick, Nakaseko, Uchida y Mori, y la ropa y
  los colores no salen de fotografías suyas. Quien está sentado en la cumbre no es nadie en concreto.
- **Licencias.** El farol de 1972, la casa japonesa y la foto de su periódico son inventados. En el papel no hay nada escrito: son manchas.
  En 2012, las hojas que vuelan recuerdan lo que Plake estaba leyendo.
- **Lo que no se enseña.** Ni cuerpos ni heridas. En 1972 y en 2012 solo hay alguien que busca y una luz que no se apaga.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados. Las puntas, con ayuda de
  ASTER GDEM v3 (NASA/METI).
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2022.
- **Anatomía, piel y dientes de partida:** MakeHuman, CC0. La pose, el gesto, la ropa, los objetos y la pintura son propios.
- **Tipografías:** Marcellus, Alegreya Sans y Noto Serif Tibetan, SIL Open Font License.
- **Instrumentos:** MuseScore_General, licencia MIT. Las piedras, el metal frotado, el viento, el alud y la losa son síntesis propia.
- **Música:** composición original. No hay cantos ni mantras, ni imitados.
