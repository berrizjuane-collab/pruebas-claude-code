# Chogori · la línea

Video de 90 segundos, 1920×1080 a 30 fps, con música original. De la serie de los catorce ochomiles.

- `chogori.mp4`: el video.
- `miniatura.jpg`: la miniatura.
- `codigo/`: todo lo necesario para volver a generarlo.
- `docs/propuesta.md` y `muestras/`: los tres enfoques y las muestras con las que se eligió este.

Todo es frío menos una cosa: una recta naranja. En 1856 es la visual de un teodolito. Después es el subrayado de una libreta,
la cuerda de un porteador, la que sostiene a cinco hombres en 1953, el borde de una repisa en 1954 y la cuerda fija que se rompe
en 2008. En 2021 no hay cuerda: la línea son diez personas. Al final vuelve a ser un subrayado, y se gasta.

La música sale de la altura. 8 611 se lee como grados de la escala (octava, sexta, tónica, tónica) y ese motivo vuelve cada vez un
segundo antes: 10, 9, 8, 7, 6, 5, 4, 3. Donde tocaba la siguiente vuelta, la cuerda se rompe y no suena nada.

## Cómo está hecho

Hay un único lienzo, que nunca se borra ni se funde. Cada cuadro se pinta encima del anterior, trazo a trazo, según la
especificación «pincel seco».

| Archivo | Qué hace |
|---|---|
| `guion.py` | tiempos y textos; contrasta cada dato con `ochomiles-web/k2/` |
| `relieve.py`, `superficie.py`, `horizonte.py` | el K2 real y lo que se ve desde el Haramukh |
| `figura/` | cuerpos, telas simuladas, equipo de cada época y luz (Blender) |
| `paisajes.py`, `cuadros.py`, `escenarios.py` | la imagen objetivo de cada cuadro |
| `cuadro.py`, `pintor.py`, `acabado.py` | de la imagen objetivo a los trazos |
| `linea.py` | la línea naranja y los cuerpos que cuelgan de ella |
| `motor.py`, `escenas.py` | el lienzo, los doce cuadros y sus transiciones |
| `letras.py` | la tipografía |
| `musica.py`, `sonido.py` | partitura, síntesis y mezcla |
| `video.py`, `render.sh`, `miniatura.py` | grabación, montaje y miniatura |

## Regenerarlo

Python 3.13, FFmpeg con libx264, FluidSynth y el banco MuseScore_General. Hacen falta unos 10 GB de disco.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py                             # textos y datos contra la web
python3 superficie.py                        # descarga el relieve y prepara la malla (una vez)
figura/todas.sh                              # cose y revela las figuras: es lo más lento
mkdir -p ../salida
python3 musica.py entera ../salida/musica.wav
./render.sh                                  # pinta, graba los doce cuadros y los une en ../chogori.mp4
python3 miniatura.py ../miniatura.jpg
```

Para retocar un solo cuadro: `python3 video.py mira serac 52 54.5` enseña esos segundos y `./render.sh serac` lo graba y vuelve a
unir. Si cambia una imagen objetivo, borra su `.pkl` en `salida/montaje/`. `cache/` y `salida/` no se suben al repositorio.

## Qué es dato y qué es invención

- **Datos y textos.** Todos salen de `ochomiles-web/k2/`.
- **Montañas.** La cara norte y el horizonte de 1856 salen del relieve real. El detalle por debajo de 30 m y la luz son invención;
  también lo son la repisa, la ladera de 1953 y el muro del serac, que no copian un lugar exacto.
- **Personas.** Son interpretaciones, no retratos: ninguna cara sale de una fotografía.
- **La libreta.** El croquis es inventado. Las dos siluetas son las del relieve real, no las de un facsímil.

## Créditos

- Relieve: producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, facilitado en el
  marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- Nieve y roca: contiene datos modificados de Copernicus Sentinel-2 (2023).
- Cuerpo base: MakeHuman (CC0). Sonidos muestreados: MuseScore_General (MIT). Letras: Cinzel y Spectral (OFL).
