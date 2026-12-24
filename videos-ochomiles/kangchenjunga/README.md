# Kangchenjunga · «Guardar»

Video de la serie de los catorce ochomiles: 88 segundos, 1920 × 1080, 30 fotogramas por segundo, en español.

- **`kangchenjunga.mp4`**: el video.
- **`miniatura.jpg`**: la miniatura.
- `codigo/`: todo lo necesario para volver a hacerlo.
- `propuesta/`: el guion y las muestras con que se eligió el enfoque.

## Qué cuenta

Es la montaña de la promesa. Antes de partir, en 1955, Charles Evans prometió que nadie pisaría lo más alto; los que llegaron se pararon
a pocos pasos, y la mayoría lo sigue haciendo. El video lo cuenta **guardando**: la cima no se pinta nunca. Al final es lino desnudo,
con las huellas de muchos años alrededor.

| Segundo | Escena | Cómo nace de la anterior |
|---|---|---|
| 0 | Cinco luces | cinco toques de oro; la montaña aparece alrededor de ellos |
| 11,6 | Hechos de nieve | dos manos entran por los lados: aquel paisaje cabía en un puñado de nieve |
| 20 | El testigo | el color sube por la ropa de la pareja, y su danza pinta el patio, los valles y la montaña |
| 32 | La tienda | la noche se cierra de fuera adentro; solo queda encendida una tienda |
| 40 | Ella quiso seguir | la costura de luz de la puerta echa a volar y es el filo de una arista |
| 52 | La palabra | el mar de nubes se ordena en renglones |
| 60 | La fisura | la rendija entre dos hojas, girada un cuarto de vuelta, es de roca |
| 66,4 | La parada | los dos muros se abren como dos páginas; detrás hay lino limpio |
| 78,4 | Donde ya no sigue | el lienzo sube, y bajo sus botas el lino sigue sin pintar |

Todo ocurre sobre un mismo lienzo digital que solo sabe ganar trazos: no hay fundidos ni máscaras que descubran. Las personas se mueven como en la
animación pintada sobre cristal, diez posturas por segundo, cada una pintada encima de la anterior. La melodía se detiene siempre
una nota antes de resolver. En el segundo 72, cuando ellos se paran, callan la música y la cámara: hasta el 76,8 solo queda el aire y un
aliento. Es la promesa, cumplida.

## Volver a hacerlo

Python 3.13, FFmpeg con libx264, FluidSynth y la fuente de sonido MuseScore_General. La primera vez descarga el relieve. Con cuatro
núcleos y 16 GB de memoria lleva unas cuatro horas, la mitad de Blender.

```bash
apt-get install ffmpeg fluidsynth musescore-general-soundfont
pip install -r requirements.txt
cd codigo
python3 guion.py && python3 comprueba.py        # tiempos de lectura, y cada texto contra su frase en la web
python3 musica.py entera ../salida/musica.wav
./figuras.sh                                    # las personas: ropa cosida y simulada, y cada postura, en 3D
python3 video.py fin                            # el lienzo con que acaba cada escena
./render.sh                                     # las nueve escenas, de cuatro en cuatro
python3 video.py junta ../kangchenjunga.mp4     # las une, comprueba las costuras y pone la música
python3 video.py miniatura ../miniatura.jpg
```

Para mirar unos segundos sueltos: `python3 video.py mira danza 24 26.5 30`.

| Archivo | Qué hace |
|---|---|
| `guion.py`, `comprueba.py` | tiempos y textos; cada texto, contra su frase en `ochomiles-web/kangchenjunga/` |
| `escenas.py`, `motor.py`, `serie.py`, `video.py` | las nueve escenas; el lienzo y sus trazos; la animación pintada; la grabación |
| `letras.py` | la palabra escrita, con las letras de la web |
| `relieve.py`, `superficie.py`, `nubes.py` | el macizo real (relieve y color de satélite) y el mar de nubes |
| `montes.py`, `danza_fondo.py`, `tienda_cuadro.py`, `alud.py`, `arista.py`, `dentro.py`, `cuadros.py` | la imagen objetivo de cada cuadro |
| `figura/` | cuerpos, ropa, equipo, máscaras, posturas y luz (Blender) |
| `cuadro.py`, `pintor.py`, `acabado.py`, `reproduce.py` | de la imagen objetivo a los trazos |
| `musica.py`, `sonido.py` | partitura, instrumentos, mezcla y medidas |

El pintor, el acabado, el motor y la base de las figuras vienen de los otros videos de la serie, con cambios.

## Lo que es interpretación

- Los rostros son inventados: no son retratos de Joe Brown, George Band, Wanda Rutkiewicz ni Ginette Harrison. Tampoco lo son sus posturas.
- Las máscaras y los trajes de la danza son genéricos; no reproducen una danza concreta de Pang Lhabsol.
- Los signos del libro no dicen nada: son marcas inventadas, para no poner palabras falsas en una escritura real.
- La escena de Evans y el Chogyal junto a un libro es una imagen de la promesa, no la crónica de cómo se hizo.
- La cumbre vista desde arriba es una nieve imaginada; las huellas ilustran la costumbre que cuenta la web, no un recuento.
- Que cada cima lleve el color de un tesoro es una decisión de la web, no de la tradición.

## Créditos

- **Relieve:** Copernicus DEM GLO-30. Producido con Copernicus WorldDEM-30 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, facilitado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados. Las organizaciones a
  cargo del programa Copernicus no son responsables del uso que se hace aquí de sus datos.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel 2022.
- **Cuerpos:** malla base de MakeHuman (CC0). **Instrumentos muestreados:** MuseScore_General (MIT); el resto es síntesis propia.
- **Letras:** Eczar y Hind (licencia OFL), las de la web.
- **Datos y textos:** `ochomiles-web/kangchenjunga/`.
