# Shishapangma · 8 027 m

Nuevo ochomil de la serie de webs. **Etapa 1: las láminas.** Son seis ilustraciones a pincel seco
sobre fondo oscuro, con el motor de las del Gasherbrum II y el Dhaulagiri. Las pinta sobre el relieve
real del macizo: Copernicus DEM GLO-30, del Paiku Tso al Everest.

El Shishapangma es el único ochomil enteramente tibetano, y la ruta normal sube por su vertiente
norte: el glaciar Yebokangjal, la cara noroeste y la arista norte. Llega primero a la cima central
(8 008 m), donde se han detenido muchas expediciones, y por la arista cimera a la principal (8 027 m).

| # | Lámina | Desde | Mirando | Luz |
|---|--------|-------|---------|-----|
| I | El macizo desde el Paiku Tso | 4 760 m, península del lago, a 62 km de la cima | SSE | tarde dorada, el macizo reflejado en el lago |
| II | Campo Base Avanzado | 5 620 m, morrena del glaciar Yebokangjal | S, la vertiente norte | tarde, llega la caravana de yaks |
| III | Campo 1 | 6 360 m, repisa sobre el campo de seracs | ONO, el Porong Ri | media mañana |
| IV | Campo 2 | 7 000 m, rellano de la cara noroeste | ONO, el Porong Ri y el Langtang Ri | alba |
| V | Campo 3 | 7 450 m, arista norte | NNO, la meseta y el Paiku Tso | medianoche, luna |
| VI | Cumbre | cima central, 8 008 m | SE, la arista hasta la cima principal; el Everest en el horizonte | primera hora |

## Qué hay

- `Shishapangma_laminas.zip`: la entrega.
  - `Shishapangma_laminas.pdf`: portada y las seis láminas a su resolución completa (5 120 × 2 880), en JPEG.
  - `LEEME.md`: cómo reconstruirlas.
  - `codigo/`: el código para rehacerlas a 5K, 8K o cualquier tamaño, idénticas a las del PDF.
- `codigo/`: el mismo código, sin comprimir, para trabajar en la web.
- `vista_previa/`: las seis láminas en JPEG de 1600 px y una hoja de contacto, para verlas en GitHub.

## Regenerar

```bash
cd codigo
python3 -m pip install -r requirements.txt
python3 descargar_dem.py                          # relieve Copernicus (~720 MB, AWS, sin cuenta)
bash herramientas/renderizar.sh salida            # seis masters PNG de 5120 x 2880
python3 pdf_laminas.py salida Shishapangma_laminas.pdf
python3 herramientas/exportar.py salida laminas   # WebP -h/-v/-g para la web (convención del G II)
```

Los detalles están en `codigo/LEEME.md`: tiempos, memoria, cómo reencuadrar y de dónde sale cada rasgo.

## Fidelidad

La forma grande de cada vista es la del relieve real, trazado en perspectiva con curvatura y refracción:
siluetas, ocultaciones, ángulos y distancias. Las cimas están llevadas a su altura oficial: la principal a
8 027 m y la central a 8 008 m. El GLO-30 da la central más alta y rebaja la principal unos 140 m.

El Campo Base Avanzado, la ruta del glaciar a la cima central, el campo de seracs y la arista cimera
están medidos sobre el DEM (`codigo/herramientas/campos.py`). Los campos 1, 2 y 3 van en su cota
habitual sobre la ruta, corridos al rellano más cercano, con un margen de 200 a 300 m, porque no hay
coordenadas publicadas. El mirador del Paiku Tso es la punta de la península desde la que el macizo
sobresale más con el lago delante.

Es procedural el detalle de menos de ~150 m, el reparto de nieve, roca, estepa y grava, las nubes, las
ondas del lago y la utilería (carpas, banderas, escaladores y yaks).

Relieve: Copernicus DEM GLO-30 y GLO-90 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
