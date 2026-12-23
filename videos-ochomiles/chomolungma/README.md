# Chomolungma · «La ofrenda»

Video de 89,5 segundos sobre el Everest, uno de los dos primeros de la serie de 14 ochomiles. Cuenta las mismas historias que `ochomiles-web/everest/`,
pero su hilo no es la subida: es lo que cada uno le dejó a la montaña.

**Fase actual: elegir.** Faltan las dos ilustraciones de muestra (un paisaje y una con personas). El video se hace después de la elección.

| Archivo | Qué es |
|---|---|
| `docs/enfoques.md` | tres enfoques posibles, con recomendación |
| `docs/guion.md` | el guion con sus tiempos y las decisiones sobre los datos |
| `muestras/musica_fragmento.m4a` | 36 s de la música: de la foto que falta al amanecer (0:53,5 – 1:29,5) |

```bash
pip install -r codigo/requirements.txt && sudo apt-get install fluidsynth musescore-general-soundfont
cd codigo
python3 guion.py --md ../salida/escenas.md         # comprueba tiempos, lectura y datos contra la web
python3 musica.py ../salida/musica.wav             # partitura, síntesis y mezcla (menos de 1 minuto)
(cd motor && python3 descargar_dem.py && python3 terreno.py)      # relieve real: 0,5 GB de descarga y unos 6 minutos
python3 vistas.py ../salida/vistas.png             # encuadres candidatos en relieve gris
```

## Atribuciones

- Relieve: **Copernicus DEM GLO-30 y GLO-90**. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado en el marco de COPERNICUS
  por la Unión Europea y la ESA; todos los derechos reservados. `codigo/motor/` parte del motor de `cho-oyu/codigo/`, recentrado en el Everest.
- Música original. Cuerdas, trompas y celesta: *MuseScore_General* (licencia MIT) con FluidSynth (LGPL-2.1); lo demás es síntesis propia.
