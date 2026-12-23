# Chomolungma · «La ofrenda»

Video de 89,5 segundos sobre el Everest, uno de los dos primeros de la serie de 14 ochomiles. Cuenta las mismas historias que `ochomiles-web/everest/`,
pero su hilo no es la subida: es lo que cada uno le dejó a la montaña.

**Fase actual: elegir.** Están el guion, los enfoques, dos ilustraciones y un fragmento de la música. El video se hace después de la elección.

| Archivo | Qué es |
|---|---|
| `docs/enfoques.md` | tres enfoques posibles, con recomendación |
| `docs/guion.md` | el guion con sus tiempos y las decisiones sobre los datos |
| `muestras/paisaje_sombra.jpg` | ilustración de paisaje: la sombra del Chomolungma sobre el mar de nubes, desde la cima (escena final) |
| `muestras/figura_puja.jpg` | ilustración con persona: la ofrenda de enebro en el campo base (escena «El humo») |
| `muestras/musica_fragmento.m4a` | 36 s de la música: de la foto que falta al amanecer (0:53,5 – 1:29,5) |

```bash
pip install -r codigo/requirements.txt && sudo apt-get install fluidsynth musescore-general-soundfont
cd codigo
python3 guion.py --md ../salida/escenas.md         # comprueba tiempos, lectura y datos contra la web
python3 musica.py ../salida/musica.wav             # partitura, síntesis y mezcla (menos de 1 minuto)
(cd motor && python3 descargar_dem.py && python3 terreno.py)      # relieve real: 0,5 GB de descarga y unos 6 minutos
python3 vistas.py ../salida/vistas.png             # encuadres candidatos en relieve gris
python3 paisajes.py sombra 1920 ../salida/sombra.png              # la ilustración de paisaje (1 minuto)

export MAKEHUMAN_DATA=.../makehuman/makehuman/data                # de github.com/makehumancommunity/makehuman
python3 figuras.py puja telas                      # la ropa: tela simulada sobre el cuerpo (unos 7 minutos, con 4 núcleos)
python3 figuras.py puja render 1920 ../salida/puja.png 72         # la figura, con luz y piel (1 o 2 minutos)
python3 figuras.py puja pinta ../salida/puja.png 1920 ../salida/puja_pintada.png      # y el cuadro (20 segundos)
```

## Cómo se pinta

Cada imagen pasa por un **objetivo** (`paisajes.py` y `figuras.py` dicen qué hay en cada punto y qué luz le da) y por el **pincel** (`lienzo.py`), que lo pinta trazo a trazo sobre fondo oscuro:
cinco pasadas de brocha gorda a fina, más dos muy finas solo en ojos, boca y manos. El pincel y el acabado (`pintor.py`, `acabado.py`, `base.py`) vienen de `nanga-parbat-lienzo/`.

- **Paisaje.** La sombra no está dibujada: con el sol 2° por encima de la horizontal, el relieve real, con la curvatura de la Tierra incluida, la proyecta sobre las nubes.
- **Figura.** `cuerpo.py` modela y posa un cuerpo con esqueleto; `estudio.py` le deja caer la ropa encima con simulación de tela; de ahí salen los pliegues. Detrás, el hueco de cielo
  entre el hombro oeste y el Nuptse es el que se ve desde el campo base. La mujer no es retrato de nadie.

## Atribuciones

- Relieve: **Copernicus DEM GLO-30 y GLO-90**. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado en el marco de COPERNICUS
  por la Unión Europea y la ESA; todos los derechos reservados. `codigo/motor/` parte del motor de `cho-oyu/codigo/`, recentrado en el Everest.
- Cuerpo humano: malla, objetivos de forma, esqueleto y ojos de **MakeHuman** (CC0, MakeHuman Community). El programa MakeHuman no se usa ni se incluye.
- Render y simulación de tela: **Blender** como módulo de Python (`bpy`, GPL), sin incluirlo aquí.
- Música original. Cuerdas, trompas y celesta: *MuseScore_General* (licencia MIT) con FluidSynth (LGPL-2.1); lo demás es síntesis propia.
