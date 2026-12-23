# Annapurna · la diosa de la abundancia

Video de 90 segundos, 1920×1080 a 30 fps, con música original. Es uno de los dos primeros de la serie de los catorce ochomiles.

- `annapurna.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras que se aprobaron.

La idea es una sola forma, un cuenco. La diosa lo llena de arroz, Shiva lo trae vacío y, visto desde el aire, el Santuario
resulta ser uno. Los mismos granos que hacen la montaña cuentan después 191 cumbres y 61 muertes.

## Cómo está hecho

Hay un único lienzo, que nunca se borra ni se funde. Cada cuadro se pinta encima del anterior, trazo a trazo, de la brocha
ancha a la punta, y los primeros trazos de cada imagen son trazos arrancados de la anterior. Entre 100 000 y 360 000 trazos
por cuadro, según `codigo/pintor.py` y la especificación «pincel seco». El grano y la tiza se añaden al final, donde ya hay pintura.

| Archivo | Qué hace |
|---|---|
| `guion.py` | tiempos, compases y todos los textos |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/annapurna/` |
| `relieve.py`, `superficie.py` | el macizo real: relieve y color de satélite |
| `montes.py`, `paisajes.py`, `mapa.py`, `figuras.py`, `personajes.py` | la imagen objetivo de cada cuadro |
| `personas/` | cuerpos, ropa cosida y simulada, equipo de 1950 y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py` | de la imagen objetivo a los trazos |
| `motor.py`, `escenas.py` | el lienzo, las catorce escenas y las trece transiciones |
| `letras.py` | la tipografía |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `video.py`, `render.sh` | grabación y montaje |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 15 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 comprueba.py                         # textos y cifras contra la web
python3 superficie.py                        # descarga el relieve y el color de satélite y prepara la malla (una vez)
personas/todas.sh                            # cose y revela las figuras: es lo más lento
python3 musica.py ../salida/musica.wav
python3 video.py fin                         # pinta los cuadros y guarda cómo queda el lienzo tras cada escena
./render.sh                                  # graba las catorce escenas, de cuatro en cuatro
python3 video.py junta ../annapurna.mp4
python3 miniatura.py ../miniatura.jpg
```

Para retocar una sola escena: `python3 video.py mira cumbre 1.0 3.5` enseña esos segundos y `./render.sh cumbre` la graba.
Si cambia un cuadro, borra su `.pkl` en `salida/montaje/`. Lo descargado va a `cache/` y lo intermedio a `salida/`; ninguna
de las dos carpetas se sube al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/annapurna/`. El mito se cuenta como mito. En 1978 el texto dice «dos de
  ellas» porque a la cima llegaron también los sherpas Mingma Tsering y Chewang Ringjing.
- **Montañas.** La forma sale del relieve real y las cimas tienen la altura de la web. El detalle por debajo de 30 m, la luz,
  las nubes y la niebla del Santuario son invención.
- **Personas.** Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías.
- **Mapa de 1950.** Es un mapa imaginado sobre curvas de nivel reales, no una reproducción del que llevaba la expedición.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space
  GmbH 2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2020.
- **Anatomía de partida:** malla base de MakeHuman, CC0. La pose, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Cormorant Garamond y Tiro Devanagari Hindi, SIL Open Font License, las mismas de la web.
- **Instrumentos:** MuseScore_General, licencia MIT. El cuenco, los granos, el viento y el alud son síntesis propia.
- **Música:** composición original.
