# El Nanga Parbat en un lienzo

Una cabaña de madera en Fairy Meadows (Pakistán, ~3 300 m), un lienzo frente a la ventana y la cara Raikot
del Nanga Parbat pintándose trazo a trazo. Todo sale de código y de dos fuentes de datos abiertos, el relieve y el
color de la montaña vistos por satélite: no hay modelos descargados, texturas ajenas ni pinceladas hechas a mano.

**Fase actual: bocetos.** En `bocetos/` están la ilustración terminada, los seis momentos en que se va pintando y tres
encuadres posibles de la cabaña, y un borrador del ritmo con su música. El vídeo y la miniatura llegan cuando se elija
el encuadre.

| Archivo | Qué es |
|---|---|
| `bocetos/ilustracion.jpg` | la ilustración terminada (3240 × 2160) |
| `bocetos/seis_momentos.jpg` | del lienzo oscuro al acabado, con el orden real de los trazos |
| `bocetos/A_junto_a_la_ventana.jpg` | encuadre A |
| `bocetos/B_la_condicion_humana.jpg` | encuadre B |
| `bocetos/C_desde_la_mesa.jpg` | encuadre C |
| `bocetos/apertura_lienzo_oscuro.jpg` | cómo empezaría el vídeo |
| `bocetos/borrador_de_ritmo.mp4` | la pintura completa con su música, a 720p y a plano fijo: sirve para juzgar el ritmo, no la imagen |
| `bocetos/musica_borrador.m4a` | primer borrador de la música (89,5 s) |

## Cómo regenerarlo

Python 3.13 y unos 2 GB de disco para la caché. Sin GPU: en 4 núcleos, la ilustración tarda un minuto y medio y
cada boceto de la cabaña, entre 10 y 15.

```bash
pip install -r requirements.txt
sudo apt-get install ffmpeg fluidsynth musescore-general-soundfont      # para la música
cd codigo
python3 datos.py                                              # relieve y color reales, una sola vez
python3 ilustracion.py 3240 2160 ../salida/ilustracion.png 2 --relieve --registro ../salida/registro.npz
python3 reproduce.py ../salida/registro.npz ../salida/momentos 1920      # el cuadro, trazo a trazo
python3 composiciones.py A 1920 1080 48 ../salida/A           # la cabaña en Cycles (A, B o C)
python3 componer.py ../salida/A ../salida/A.png 1.95          # rayo de sol, polvo, vapor y revelado
python3 composiciones.py C 1600 900 40 ../salida/apertura --lienzo ../salida/momentos/momento_1.png     # el lienzo oscuro
python3 componer.py ../salida/apertura ../salida/apertura.png 1.95
python3 musica.py ../salida/musica.wav                        # partitura y mezcla
python3 ritmo.py graba ../salida/registro.npz ../salida/cuadro.mkv                          # el lienzo, fotograma a fotograma
python3 ritmo.py monta ../salida/cuadro.mkv ../salida/musica.wav ../salida/animatica.mp4 --abre ../salida/apertura.png --cierra ../salida/A.png
```

## Cómo está hecho

**La ilustración** sigue la especificación «pincel seco sobre fondo oscuro»: unidad U, supermuestreo ×2, imagen
objetivo y mapa de regiones, campo de orientación, cinco pasadas de gruesa a fina, primer plano por profundidad,
repaso y acabado. Cada trazo se guarda en un registro con su recorrido, ancho, color y cerdas (unos 855 000), en el
orden en que se pintó. El vídeo no será otra cosa que ese registro reproducido despacio.

| Módulo | Hace |
|---|---|
| `datos.py`, `terreno.py` | descarga el relieve y el color, y los mira desde Fairy Meadows |
| `objetivo.py` | la imagen objetivo, las regiones y la luz |
| `pintor.py`, `primer_plano.py`, `acabado.py` | trazos con cerdas, pinos, hierba, flores y cabaña, y el «toque humano» final |
| `ilustracion.py`, `reproduce.py` | pinta y graba · vuelve a pintar desde el registro |
| `exterior.py` | la misma vista en versión fotográfica, para la ventana |
| `madera.py`, `texturas.py`, `apuntes.py` | madera sólida con anillos y nudos, pintura desconchada, mapa y apuntes de la pared |
| `taller.py`, `cabana3d.py`, `enseres.py` | la cabaña, el caballete y los objetos, como geometría de Blender |
| `haz.py`, `vapor.py`, `componer.py`, `revelado.py` | rayo de sol entre pinos, polvo, vapor del chai y revelado |
| `guion.py`, `ritmo.py`, `musica.py` | los tiempos que comparten pintura y partitura · cuándo cae cada trazo · la música, compuesta y mezclada por código |

**La música** es original. Cada pasada del pintor entra con un acorde nuevo y el registro sube a medida que el pincel se
afina. Los compases cambian de longitud (12, 14, 10, 16 semicorcheas), el principio suma notas y el final las resta. La
obra empieza en re sin decir si es mayor o menor: el fa llega con el primer color y el fa sostenido espera hasta el
acabado, que es el clímax.

### Licencias que se toma

- Desde el prado, la cima principal (8 126 m) queda **detrás** del Pico Norte. El cuadro la deja donde el relieve
  dice que está: escondida.
- El punto de vista del cuadro sube 62 m sobre el prado para que el glaciar Raikot se vea bajar.
- La ventana muestra la montaña más pequeña de lo que se vería en realidad, para que quepa en el marco.
- El orden de los trazos es aleatorio *alrededor de un foco que se mueve*, como la atención de quien pinta.

## Atribuciones

- Relieve: **Copernicus DEM GLO-30**, tesela N35 E074. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, proporcionado en el marco de COPERNICUS por la Unión Europea y la ESA; todos los derechos reservados.
- Color: **Sentinel-2 L2A**, tesela 43SDV, 9 de julio de 2021. Contiene datos modificados de Copernicus Sentinel 2021.
- Instrumentos muestreados: *MuseScore_General* (licencia MIT), interpretados con FluidSynth (LGPL-2.1).
