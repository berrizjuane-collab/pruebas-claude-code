# Dhaulagiri · siete maneras de medirla

Video de 80 segundos, 1920×1080 a 30 fps, con música original. Forma parte de la serie de los catorce ochomiles.

- `dhaulagiri.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `propuesta/`: los tres enfoques, el guion y las muestras.

La pregunta es desde dónde se mide lo grande. La séptima montaña se mide siete veces, y ninguna con un instrumento serio: con el pulgar, con un
vaso, con prismáticos, con una mosca, a pie, con la sombra y desde el mar. Quien la mide es el dueño de un lodge que la mira todos los días por la
ventana, pinta letreros y tacha los que ya no son verdad. Siete escenas de siete compases de siete tiempos.

## Cómo está hecho

La pantalla entera es un lienzo de pincel seco y cada escena se pinta en el orden del pintor. Ninguna transición es un fundido: la imagen que llega nace
de las pinceladas de la que se va, y cada vez con otra ley (caen dentro de un vaso, pasan de la pupila de una mula a una lente, la veta de la mesa se
hiela, un cordel de banderas se tensa y es la cuerda de seis, la noche se enrolla en un caracol, un puño empuja el fondo del mar).

| Archivo | Qué hace |
|---|---|
| `guion.py` | compases, escenas y todos los textos, con su tiempo de lectura |
| `comprueba.py` | contrasta cada texto y cada cifra con `ochomiles-web/dhaulagiri/` |
| `relieve.py`, `superficie.py`, `vistas.py` | la montaña real: relieve, nieve, roca, luz de cada hora y paisajes pintados |
| `personas/` | cuerpos, caras, ropa, equipo, pasos y luz (Blender): el anfitrión, el francés de 1950, la cordada de 1960, la mula, la mosca y el avión |
| `piel.py`, `claves.py` | de un cuerpo a sus pinceladas, y cómo lo siguen cuando se mueve |
| `pintor.py`, `fondos.py`, `acabado.py`, `motor.py` | el pincel, el orden del pintor y el grano |
| `pinta_*.py` | los cuadros de cada escena: el lodge, las copas, el glaciar, el filo de la cumbre, la escarcha |
| `esc_*.py` | las siete escenas y sus transiciones |
| `migra.py`, `mueve.py`, `capas.py` | cómo viaja una pincelada, la cámara y las figuras |
| `letras.py`, `letreros.py` | la tipografía y las tablas pintadas |
| `musica.py`, `sonido.py` | «Siete»: partitura, instrumentos y mezcla |
| `pelicula.py`, `miniatura.py` | grabación, montaje y miniatura |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. Hacen falta unos 12 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
./todo.sh              # todo, en orden: la montaña, la gente, los cuadros, la música, los fotogramas y el montaje
./todo.sh pelicula     # solo la grabación y el montaje, si los cuadros ya están
```

Para retocar una escena, `python3 pelicula.py mira 14.2 76.9` enseña esos instantes. Lo descargado y lo pintado va a `cache/`, y lo intermedio, a
`salida/`; ninguna de las dos carpetas se sube al repositorio.

## Qué es dato y qué es interpretación

- **Datos y textos.** Todos salen de `ochomiles-web/dhaulagiri/`. Quedaron fuera los que allí llevan † y los que no cuadran entre sí: no se dice
  a qué altura está el collado al lado de los 5 750 m del aterrizaje, ni en qué año perdió el título el Kangchenjunga, ni que el desfiladero sea el más
  hondo de la Tierra.
- **La montaña.** Forma, alturas y perfil salen del relieve real, y la sombra que cruza el valle está calculada con él: a cada punto se le pone
  el sol a su hora. El detalle fino de canales y nieve, el glaciar, el Dhampus Pass y el filo de la cumbre vistos de cerca son composición.
- **Los 5 600 metros.** La luz del fondo del valle, en la primera y en la última escena, está en Larjung, que es desde donde valen los 5 600 m y los 13 km.
- **Las personas.** Son interpretaciones, no retratos: ni las caras ni los colores de la ropa salen de fotografías, y el orden de la cuerda es nuestro.
  El anfitrión es inventado; la web no nombra a ninguno.
- **El «Yeti».** La historia y las fechas son de la web; los colores del avión y la hélice que rueda, nuestros.
- **Las imágenes.** Las seis copas boca abajo son las seis expediciones que se retiraron, y las siete copas de la ventana, los siete muertos de 1969. Es una
  imagen de esta pieza, no una costumbre thakali. También lo son las dos luces cerca de la cumbre en 1985.
- **Lo que no se enseña.** El alud de 1969 se cuenta sin alud ni cuerpos: la sombra del monte apaga siete copas, una a una.

## Fuentes y licencias

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018,
  facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2020.
- **Anatomía y fotos de piel de partida:** MakeHuman, CC0. La pose, la ropa, el equipo y la pintura son propios.
- **Tipografías:** Yatra One, Martel y Kalam, SIL Open Font License, las mismas de la web.
- **Instrumentos:** MuseScore_General, licencia MIT. El vidrio, el motor, el viento y los pasos son síntesis propia.
- **Música:** composición original. No cita ninguna melodía tradicional.
