# Chomolungma · «La ofrenda»

Video de 89,5 segundos sobre el Everest, uno de los dos primeros de la serie de 14 ochomiles. Cuenta las mismas historias que `ochomiles-web/everest/`,
pero su hilo no es la subida: es lo que cada uno le dejó a la montaña.

**Fase actual: a falta del visto bueno.** El guion y la música están elegidos y el video está preparado entero; el render final espera a que se aprueben las dos ilustraciones.

| Archivo | Qué es |
|---|---|
| `docs/guion.md` | el guion con sus tiempos y las decisiones sobre los datos |
| `docs/enfoques.md` | los tres enfoques que se propusieron; se eligió el A |
| `muestras/` | las dos ilustraciones y el fragmento de música que se enseñaron antes de empezar |
| `codigo/` | todo lo que hace falta para volver a hacerlo |

```bash
pip install -r codigo/requirements.txt && sudo apt-get install ffmpeg fluidsynth musescore-general-soundfont
export MAKEHUMAN_DATA=.../makehuman/makehuman/data        # de github.com/makehumancommunity/makehuman
bash codigo/todo.sh salida/chomolungma.mp4                # todo, desde cero; si se corta, sigue por donde iba
```

Para tocar solo una parte, desde `codigo/`:

```bash
python3 guion.py                                          # comprueba tiempos, lectura y datos contra la web
python3 coreografia.py ver nado,sube hoja.jpg 6           # hoja de contactos de uno o varios tramos
python3 video.py boceto boceto.mp4 3                      # versión pequeña, uno de cada 3 fotogramas
rm cache/tramos/nado.mkv && python3 video.py tramos && python3 video.py monta ../salida/chomolungma.mp4
```

## Cómo se pinta

Cada imagen pasa por un **objetivo** (`paisajes.py` y `figuras.py` dicen qué hay en cada punto y qué luz le da) y por el **pincel** (`lienzo.py`), que lo pinta trazo a trazo sobre fondo oscuro:
cinco pasadas de brocha gorda a fina, más dos muy finas solo en ojos, boca y manos. El pincel y el acabado (`pintor.py`, `acabado.py`, `base.py`) vienen de `nanga-parbat-lienzo/`.

- **Paisaje.** La sombra no está dibujada: con el sol 2° por encima de la horizontal, el relieve real, con la curvatura de la Tierra incluida, la proyecta sobre las nubes.
- **Figura.** `cuerpo.py` modela y posa un cuerpo con esqueleto; `estudio.py` le deja caer la ropa encima con simulación de tela; de ahí salen los pliegues. Detrás, el hueco de cielo
  entre el hombro oeste y el Nuptse es el que se ve desde el campo base. La mujer no es retrato de nadie.

## Cómo se mueve

No hay fundidos ni máscaras: en cada fotograma solo hay trazos (`animador.py`). Un cuadro se pinta en el orden real del pintor, y para pasar al siguiente cada trazo viaja
hasta el sitio, la forma y el color de otro (`coreografia.py`). Qué trazo va a cuál se decide emparejando los dos cuadros franja a franja, para que nadie tenga que cruzar toda la pantalla.
Lo que se mueve dentro de un cuadro quieto (humo, nubes, la sombra que se recoge) es color que pasa por trazos que no se mueven (`vivos.py`). `textos.py` escribe los textos con el grano del mismo pincel.

## Atribuciones

- Relieve: **Copernicus DEM GLO-30 y GLO-90**. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado en el marco de COPERNICUS
  por la Unión Europea y la ESA; todos los derechos reservados. `codigo/motor/` parte del motor de `cho-oyu/codigo/`, recentrado en el Everest.
- Cuerpo humano: malla, objetivos de forma, esqueleto y ojos de **MakeHuman** (CC0, MakeHuman Community). El programa MakeHuman no se usa ni se incluye.
- Render y simulación de tela: **Blender** como módulo de Python (`bpy`, GPL), sin incluirlo aquí.
- Letras: **Gotu**, **Mukta** y **Noto Serif Tibetan** (SIL Open Font License; las licencias están en `codigo/fuentes/`).
- Música original. Cuerdas, trompas y celesta: *MuseScore_General* (licencia MIT) con FluidSynth (LGPL-2.1); lo demás es síntesis propia.
