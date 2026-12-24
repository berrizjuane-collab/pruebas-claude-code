# Makalu, el gran negro

Vídeo de 88 s en pincel seco sobre el Makalu. **Estado: propuesta.** Falta elegir enfoque; el vídeo completo aún no está hecho.

Empieza por [`propuesta/guion.md`](propuesta/guion.md).

## Cómo se rehace

Python 3.13, `ffmpeg`, `fluidsynth` y la fuente de sonido MuseScore_General. Desde `codigo/`:

```
pip install -r ../requirements.txt
python guion.py                                               # comprueba tiempos y datos contra la web
python ilustra.py paisaje
cd personas && for q in franco gyalzen magnone; do python los_tres.py cose $q anorak; done
python los_tres.py monta ../../salida/tres.exr 1920 1080 36 && cd ..
python ilustra.py personas
python reproduce.py paisaje ../salida/paisaje.npz ../salida/paisaje.mp4 6
python musica.py fragmento ../salida/musica.wav
```

`cache/` y `salida/` no se suben: se regeneran solos (la primera vez descarga el relieve y los modelos).

## De dónde sale cada cosa

- **Datos:** solo `ochomiles-web/makalu/`.
- **Relieve:** Copernicus DEM GLO-30, © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, facilitado por la Unión Europea y la ESA. Al modelo le falta la punta de la cima (unos 240 m); está reconstruida con un cono hasta los 8 485 m.
- **Nieve y roca:** contiene datos modificados de Copernicus Sentinel-2 (2022).
- **Cuerpos y piel:** MakeHuman. El proyecto publica hoy sus recursos como CC0; las pieles se descargan del paquete `makehuman-data` 1.1.1 de Ubuntu, que iba etiquetado como AGPL-3. En este repositorio no se incluye ninguno de esos archivos.
- **Música:** original. Cuerdas, metales, piano y armónica suenan con MuseScore_General (MIT); el golpe, las voces, el silbido, las palmas y el viento están sintetizados en `codigo/musica.py`.
- El pintor de trazos y el taller de figuras vienen de `../nanga-parbat/codigo` y están ampliados aquí.

Las caras son interpretaciones, no retratos.
