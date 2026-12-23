# Chogori · video

Pieza de motion design sobre el K2, de la serie de los ochomiles. **Estado: propuesta.** Falta que Juan elija enfoque; después se hace el video completo.

| Qué | Dónde |
|---|---|
| Guion con tiempos y tres enfoques | `docs/propuesta.md` |
| Paisaje: la cara norte, relieve real | `muestras/paisaje_norte.jpg` |
| Personas: Schoening, agosto de 1953 | `muestras/personas_cuerda.jpg` |
| Los dos cuadros pintándose | `muestras/pintandose_*.mp4` |
| Música, 43 segundos | `muestras/musica_fragmento.mp3` |

## Regenerar

```
bash codigo/muestras.sh
```

Pide Python 3.13 con `numpy scipy opencv-python-headless pillow numba rasterio bpy OpenEXR mido soundfile`, además de `ffmpeg`, `fluidsynth` y el banco MuseScore_General. La primera vez baja el relieve y el cuerpo base a `cache/`, que no va al repositorio. La tela de la parka es lo más lento: unos ocho minutos, y luego queda guardada.

`python3 codigo/guion.py` comprueba los tiempos de lectura y contrasta cada dato con la web del K2.

## Cómo está hecho

- `guion.py` manda: pintura, música y textos leen de ahí los tiempos.
- `superficie.py`, `relieve.py`, `paisajes.py`: del modelo de elevación a la imagen objetivo.
- `figura/`: cuerpo, postura, telas simuladas y luz de cada persona.
- `cuadro.py`, `pintor.py`, `acabado.py`: el pincel seco. Cada trazo queda registrado en su orden; `reproduce.py` lo vuelve a pintar.
- `musica.py`, `sonido.py`: partitura, síntesis y mezcla.

## Créditos

- Relieve: Copernicus DEM GLO-30, © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, proporcionado bajo COPERNICUS por la Unión Europea y la ESA.
- Nieve y roca: contiene datos modificados de Copernicus Sentinel-2 (2023).
- Cuerpo base: MakeHuman (CC0). Render de la figura: Blender Cycles. Sonidos: MuseScore_General (MIT).
