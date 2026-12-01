# Shishapangma · 8 027 m — código de reconstrucción de las láminas

Este código **regenera las seis láminas a máxima calidad**. El PDF lleva versiones JPEG comprimidas
para pesar poco. Con el mismo código, la misma semilla y las mismas versiones de las librerías salen
los mismos píxeles, a cualquier resolución.

Es el motor de las láminas del Gasherbrum II y del Dhaulagiri: pincel seco sobre fondo oscuro, con
imagen objetivo, campo de orientación, cinco pasadas de pinceladas, utilería, repintado y acabado de
papel, tiza y viñeta. Al portarlo al Shishapangma, el único ochomil enteramente tibetano, cambia esto:

- **Relieve hasta el Everest.** Copernicus DEM GLO-30 (~30 m). El nivel fino L0 tiene 12,5 m de
  rejilla y cubre 44 × 34 km, de la cara sur al pie del glaciar Yebokangjal. El medio L1, a 30 m,
  cubre 226 × 152 km, del Paiku Tso (norte) al Makalu (este), para que el Cho Oyu, el Everest, el
  Lhotse y el Makalu de la lámina de la cumbre salgan del GLO-30 y no de una rejilla de 400 m. Los
  horizontes lejanos (L2, 400 m, 700 × 700 km) salen del GLO-90.
- **Las dos cimas.** El GLO-30 da la cima central más alta que la principal (7 920 frente a 7 886 m).
  Las dos se llevan a su cota oficial, 8 008 y 8 027 m. La principal está sobre una arista larga y casi
  horizontal, así que su máximo se busca con una ventana que se amplía si cae en el borde. Las
  correcciones grandes (Molamenqing, Makalu: ~200 m) llevan una base más ancha para que no salga una
  aguja.
- **La meseta tibetana.** Un mapa de aridez (0 en la vertiente nepalí, 1 al norte del macizo) gobierna:
  - la línea de nieve: ~5 150 m al sur, ~5 800 m en el Tíbet;
  - la cota mínima de los glaciares: ~4 400 y ~5 400 m;
  - la del glaciar cubierto de piedra y las pedreras;
  - la estepa ocre, que sube hasta ~5 300 m;
  - los llanos de grava y arena.

  Sin él, los llanos de 4 600 m de la meseta salían como glaciar.
- **Lagos con reflejo.** El GLO-30 da los lagos planos a cota constante. `terreno.mascara_agua` los
  detecta: zonas planas al centímetro en 5 × 5 celdas y de más de 4 ha (el Paiku Tso, 293 km², a
  4 579 m). `escena.reflejar` pinta en ellos el reflejo especular del cuadro:
  - **Paralaje.** Un punto de agua a distancia d_w refleja lo que la cámara ve con pendiente
    −s·(1 − 2·d_w/D).
  - **Ondas.** Ruido alargado en horizontal hace temblar la imagen reflejada.
  - **Fresnel (Schlick).** El agua es casi un espejo en incidencia rasante y deja ver su fondo
    azul cuando se mira hacia abajo.

  El pintor los trata como una región propia, de trazo horizontal largo.
- **Yaks.** `objetos.yak` dibuja los yaks de las caravanas que suben las cargas del campo base chino al
  avanzado: giba, falda de pelo largo, cuernos en lira, borla roja y, si llevan carga, manta roja con
  bidones o fardos.
- **La ruta medida sobre el DEM** (`herramientas/campos.py`, ver §3).

## 1. Requisitos

```bash
python3 -m pip install -r requirements.txt     # numpy, scipy, pillow, numba, tifffile, imagecodecs, reportlab
python3 descargar_dem.py                       # ~720 MB de teselas Copernicus a data/ (AWS, sin cuenta)
```

Hace falta Python ≥ 3.10. La primera ejecución construye la caché del relieve en `cache/`. Ocupa
~1,3 GB, tarda unos 10 minutos y usa unos 7 GB de RAM.

## 2. Reconstruir las láminas (PNG sin pérdida)

```bash
bash herramientas/renderizar.sh salida               # las seis a 5120 x 2880 (las del PDF)
bash herramientas/renderizar.sh salida 7680 4320     # 8K: el mismo cuadro con más definición
python3 generar.py cumbre 3840 2160                  # una sola, a 4K
python3 pdf_laminas.py salida Shishapangma_laminas.pdf
python3 herramientas/empaquetar.py Shishapangma_laminas.pdf Shishapangma_laminas.zip
python3 herramientas/vista_previa.py salida vista_previa
python3 herramientas/exportar.py salida laminas      # WebP para la web: -h 2560, -v 1440x2880, -g 1280
```

Para la web hacen falta también la lámina VII (la ruta normal vista desde el aire) y las proyecciones
de cimas, campos, rasgos y ruta con la cámara de cada lámina:

```bash
python3 generar.py web 5120 2880                                 # las siete (ORDEN_WEB = las seis + ruta)
python3 herramientas/exportar.py salida ../laminas               # WebP -h/-v/-g de las siete
python3 herramientas/proyectar.py ../datos/proyecciones.json     # rótulos, ruta y perfil para la web
bash herramientas/copiar_ochomiles.sh                            # (desde shishapangma/) copia a ochomiles-web/
python3 herramientas/artifact.py                                 # (desde shishapangma/) artifact.html
```

Todo se mide en unidades U = √(ancho·alto)/1946, así que cualquier tamaño da la misma pintura. Un
master de 5120 × 2880 tarda de 4 a 5 minutos con 4 núcleos y cabe en 15 GB de RAM; para 8K conviene
tener más.

| # | archivo | lámina | cámara | mira hacia | luz |
|---|---|---|---|---|---|
| I | sp_01_paiku_tso | El macizo desde el Paiku Tso | 28.880 N, 85.565 E · 4 760 m, punta de la península | SSE (163°) | tarde dorada |
| II | sp_02_campo_base | Campo Base Avanzado | 28.437 N, 85.775 E · 5 620 m, morrena del Yebokangjal | S (178°) | tarde |
| III | sp_03_campo_1 | Campo 1 | 28.381 N, 85.754 E · 6 360 m, repisa sobre los seracs | ONO (289°) | media mañana |
| IV | sp_04_campo_2 | Campo 2 | 28.367 N, 85.766 E · 7 000 m, rellano de la cara NO | ONO (284°) | alba |
| V | sp_05_campo_3 | Campo 3 | 28.362 N, 85.781 E · 7 450 m, arista norte | NNO (328°) | medianoche, luna |
| VI | sp_06_cumbre | Cumbre | 28.355 N, 85.778 E · cima central, 8 008 m | SE (131°) | primera hora |
| VII | sp_07_ruta | La ruta normal (solo web) | 28.532 N, 85.724 E · 11 000 m, en el aire al NNO | SSE (165°) | tarde |

**Reencuadrar.** Cada escena es un diccionario en `escenas.py`:

- `rumbo`, `hfov` y `cy` (fila del horizonte) fijan el encuadre;
- `sol` (acimut, elevación) fija la luz;
- la paleta, las nubes, el agua (`reflejo`, `ondas`, `brillo_agua`) y la utilería.

Herramientas para encuadrar:

- `herramientas/explorar.py <escena> 960 540 prueba.png` da en segundos la imagen objetivo sin
  pintar. Rotula las cimas (blanco = se ve; rojo = queda oculta tras el relieve) y dibuja encima la
  ruta y los campos.
- `herramientas/horizonte.py x y` da el perfil del horizonte desde cualquier punto.
- Para el móvil, `exportar.py` recorta 1:2 de la apaisada, centrado donde dice `RECORTE_V`.

## 3. Fidelidad topográfica

- **Relieve real.** Copernicus GLO-30 del Paiku Tso al Makalu y GLO-90 hasta 350 km. Siluetas, ángulos,
  ocultaciones y distancias son los de la montaña. El trazado es en perspectiva columna a columna,
  con curvatura terrestre y refracción. Desde la cima central, el Everest, a 119 km, asoma en el
  horizonte, y el Molamenqing ya no tapa nada.
- **Correcciones.** Las cimas se llevan a su altura oficial. El GLO-30 rebaja la principal unos 140 m y
  el Molamenqing 199 m.
- **Rasgos de la ruta medidos sobre el DEM** (`herramientas/campos.py`):
  - **Campo Base Avanzado.** El rellano (< 9°) a 5 560-5 660 m más cercano a la lengua del glaciar
    Yebokangjal: 5 618 m en 28.4369 N, 85.7753 E.
  - **Ruta.** Camino de coste mínimo sobre el GLO-30 que prefiere las pendientes suaves (el glaciar,
    la pala de nieve, las rampas de la cara noroeste) y castiga las paredes de más de ~35°. Del C3
    sigue la crestería de la arista norte hasta la cima central.
  - **Campos.** Están a sus cotas habituales en las crónicas (C1 ~6 400 m, C2 ~7 000 m,
    C3 ~7 400 m), corridos al rellano más llano cercano: C1 a 6 364 m, en una repisa de 5°; C2 a
    6 995 m, en un rellano de 4°; C3 a 7 423 m, en el hombro de la arista norte. No tienen
    coordenadas publicadas, así que el margen es de unos 200 a 300 m. La lámina del C3 se pinta
    desde 110 m al suroeste del hombro, donde la arista no tapa el norte.
  - **Arista cimera.** La crestería de la cima central a la principal.
  - **Campo de seracs.** El tramo de la ruta entre 5 800 y 6 300 m, que se pinta con grietas
    transversales.
- **Paiku Tso.** El mirador es la punta de la península que separa los dos lóbulos del lago. Se eligió
  buscando, en la orilla, el punto en que el macizo sobresale más del horizonte con el lago delante en
  la línea de mira.
- **Lo que es procedural.** El detalle por debajo de ~150 m (acanaladuras, bandas de roca, seracs,
  morrenas), el reparto de nieve, roca, estepa y grava, las nubes, las ondas del agua y la utilería
  (carpas, banderas, escaladores, yaks).

## 4. Estructura

```
descargar_dem.py   teselas Copernicus GLO-30 / GLO-90 desde AWS
dem.py             lectura de las GeoTIFF y mosaico
terreno.py         niveles L0/L1/L2, cimas oficiales, aridez, lagos, afilado, microrrelieve, materiales (caché)
render3d.py        cámara, trazado del relieve, normales y sombras (numba)
sombreado.py       imagen objetivo: nieve, roca, hielo, derrubio, estepa, grava, agua, oclusión, bruma
cielo.py           cielo, cúmulos y mar de nubes
escena.py          tubería de una lámina y reflejo en el agua
pintor.py          campo de orientación, cinco pasadas de pinceladas, repintado y acabado
objetos.py         utilería vectorial: carpas, comedor, banderas, escaladores, yaks, piedras, crestas
escenas.py         las siete escenas (seis del PDF y la ruta aérea de la web), los campos, la ruta y la arista cimera
generar.py         línea de órdenes
pdf_laminas.py     el PDF a partir de los PNG
herramientas/      campos.py, explorar.py, horizonte.py, renderizar.sh, exportar.py, vista_previa.py, empaquetar.py,
                   proyectar.py (proyecciones para la web), copiar_ochomiles.sh, artifact.py
```

## Atribuciones

Relieve: Copernicus DEM GLO-30 y GLO-90. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
