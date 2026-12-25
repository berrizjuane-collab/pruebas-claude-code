# Gasherbrum II · la montaña de la caravana

Video de 88 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `gasherbrum-ii.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

La pregunta es quién sube de verdad una montaña. La pirámide del Gasherbrum II se pinta sola en su cielo y, a los tres segundos, da un paso:
va atada a la espalda de un porteador balti. Las tres cimas que se cuentan, 1956, 1975 y 2011, nacen de esa espalda, y una misma cuerda lo
cose todo: ata la carga, une a dos mujeres en la cumbre, sale de la nieve en la mano de Moro y acaba en la que suelta el nudo.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco y cada escena nace de los trazos de la anterior. Todo se mueve al paso: noventa por minuto,
un paso cada veinte fotogramas. Cuando llega el alud, basta con que se pare.

Las personas son cuerpos con anatomía, ropa cosida y simulada y equipo de su época. Se pintan en unas cuantas posturas de cada gesto y cada
pincelada queda pegada a un punto de la tela o de la piel, así que camina, canta y tira de la cuerda con ella.

| Archivo | Qué hace |
|---|---|
| `guion.py` | compases, escenas y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/gasherbrum-ii/` |
| `relieve.py`, `superficie.py`, `valle.py` | la montaña y el Baltoro reales: relieve, nieve y roca, y lo que se ve cada día de marcha |
| `fondos.py`, `finales.py`, `nieve.py`, `nube.py` | los paisajes, la lona, la nieve de cerca y el alud |
| `personas/` | cuerpos, caras, ropa, cargas, pasos y luz (Blender) |
| `camaras.py`, `tomas.py` | por dónde anda quien pinta, y cada instante clave de la gente |
| `piel.py`, `andar.py`, `muneco.py`, `arreglo.py`, `raster.py` | de una persona a sus pinceladas, y cómo la siguen |
| `mirada.py` | las caras de cerca: el sol que las roza y los ojos que miran |
| `base.py`, `pintor.py`, `motor.py`, `capas.py`, `acabado.py` | las cuentas comunes, el pincel, el orden del pintor, los planos que se mueven y el grano |
| `esc_*.py` | las escenas y sus transiciones |
| `letras.py`, `ficha.py` | lo que se lee: a pincel, a esténcil y en las fichas de carga |
| `musica.py`, `sonido.py` | partitura, instrumentos y mezcla |
| `pelicula.py`, `miniatura.py` | grabación, montaje y miniatura |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 16 GB de disco y otros tantos de memoria.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
codigo/todo.sh          # de cero al video, en su orden; se puede parar y seguir
```

`todo.sh` es también la lista de pasos: textos, montañas, paisajes, ropa, personas, música, fotogramas y montaje. Lo más lento son las personas
y los fotogramas: varias horas con cuatro núcleos.

Para retocar una escena, `cd codigo && python3 pelicula.py mira 31.4 57.4` enseña esos instantes. Lo descargado va a `cache/` y lo intermedio a
`salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/gasherbrum-ii/`. La altitud del campo base no aparece, porque las webs del G I y del G II
  dan cifras distintas para el mismo sitio.
- **Montañas.** La pirámide y las ocho vistas de la marcha salen del relieve real. En el bulto que lleva el porteador, la montaña está a escala
  de frente y aplastada de fondo, para que quepa en una espalda. La nieve menuda, las piedras, las nubes y la luz son composición.
- **Personas.** Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías.
- **La noche.** Cantar y golpear los bidones vacíos es una costumbre que cuentan los relatos de las expediciones; por eso dice «suelen». El coro
  tararea: no hay letras inventadas, y la melodía no imita ninguna pieza tradicional.
- **El alud.** Se cuenta sin cuerpos ni heridas: se rompe la pintura y, después, se ve lo que vería quien está debajo.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space
  GmbH 2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2023.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La pose, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Big Shoulders Stencil y Literata, SIL Open Font License, las mismas de la web.
- **Instrumentos:** MuseScore_General, licencia MIT. Los bidones, las palmas, los pasos, las voces que cantan, la cuerda pulsada, el fuego y el alud
  son síntesis propia.
- **Música:** composición original.
