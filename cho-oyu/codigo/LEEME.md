# Cho Oyu · 8 188 m — código de reconstrucción de las láminas

Este código **regenera las siete láminas a máxima calidad** y la octava de la web. El PDF lleva versiones
JPEG comprimidas para pesar poco. Con el mismo código, la misma semilla y las mismas versiones de las
librerías salen los mismos píxeles, a cualquier resolución.

Es el motor del Shishapangma, que a su vez viene del Gasherbrum II y del Dhaulagiri: pincel seco sobre
fondo oscuro, con imagen objetivo, campo de orientación, cinco pasadas de pinceladas, utilería, repintado y
acabado de papel, tiza y viñeta. Al portarlo al Cho Oyu, la Diosa Turquesa de la frontera entre el Khumbu y
el Tíbet, cambia esto:

- **Relieve de Tingri al Everest.** Copernicus DEM GLO-30 (~30 m).
  - **L0** (fino): 12,5 m de rejilla y 46 × 36 km. Cubre del Nangpa La al Everest y del Lhotse al pie de los
    glaciares de la vertiente tibetana, así que el Everest y el Lhotse de la lámina de la cumbre salen del
    nivel fino.
  - **L1** (medio): 30 m y 160 × 125 km. Cubre de la llanura de Tingri, a 54 km al norte, al Khumbu, y del
    Shishapangma (89 km al oeste-noroeste: se ve desde los campos altos) al Makalu.
  - **L2**: los horizontes lejanos salen del GLO-90.
- **La divisoria.** El mapa de aridez ya no es una recta. Sigue la divisoria real: el Nangpa La, el Cho Oyu y
  el Gyachung Kang, y desde ahí baja hacia el Everest al este y hacia el Gaurishankar al oeste. Al norte
  quedan la estepa de Tingri y los glaciares de la vertiente tibetana; al sur, la vertiente nepalí.
- **La banda amarilla.** El estrato de caliza y mármol amarillento (formación Qomolangma) asoma en resaltes
  ocres entre la nieve. En el Cho Oyu está entre 7 600 y 7 850 m, en la cara noroeste, justo encima del
  Campo 3; en el Everest, entre 8 150 y 8 550 m. Los bordes son irregulares, según el ruido del relieve.
- **La sombra de la montaña al alba.** Las sombras se trazan hasta 130 km (antes, 60), y la bruma de lo que
  queda a la sombra se oscurece y azulea. Con el sol a 2,5° por el este, la sombra del Cho Oyu se ve sobre el
  Tíbet como una cuña que se pierde hacia el oeste. Es lo que pasa en la lámina del Campo 2, mientras el alba
  enciende el Shishapangma a 89 km.
- **La gente del Cho Oyu.** Utilería nueva (`objetos.py`):
  - el chorten encalado, con zócalo de tres gradas, jarrón, harmika, aguja de trece anillos, luna y sol;
  - la ruina del dzong de Tingri, con tapial desmoronado, torreones y saeteras;
  - el comerciante tibetano, con chuba cruzada, faja, botas de fieltro, borlas rojas en el pelo y bastón;
  - el lhatse de los collados, un montón de piedras con banderas;
  - el altar de la puja del campo base, con humo de enebro y las cuerdas de banderas en abanico;
  - las luces de un campo lejano de noche.
- **Pulido.** El borde de la nieve del primer plano es una cornisa suave con ventisqueros que modelan la luz,
  sin el dentado fino que en las láminas anteriores parecía un seto de púas. Las carpas tienen sombra de
  contacto y vientos.
- **La ruta medida sobre el DEM** (`herramientas/campos.py`, ver §3).

## 1. Requisitos

```bash
python3 -m pip install -r requirements.txt     # numpy, scipy, pillow, numba, tifffile, imagecodecs, reportlab
python3 descargar_dem.py                       # ~530 MB de teselas Copernicus a data/ (AWS, sin cuenta)
```

Hace falta Python ≥ 3.10. La primera ejecución construye la caché del relieve en `cache/`: ocupa ~0,95 GB,
tarda unos 6 minutos y usa unos 7 GB de RAM.

## 2. Reconstruir las láminas (PNG sin pérdida)

```bash
bash herramientas/renderizar.sh salida               # las siete a 5120 x 2880 (las del PDF)
bash herramientas/renderizar.sh salida 7680 4320     # 8K: el mismo cuadro con más definición
python3 generar.py cumbre 3840 2160                  # una sola, a 4K
python3 generar.py variantes 2560 1440               # las variantes de luz (escenas.VARIANTES)
python3 pdf_laminas.py salida Cho_Oyu_laminas.pdf
python3 herramientas/empaquetar.py Cho_Oyu_laminas.pdf Cho_Oyu_laminas.zip
python3 herramientas/vista_previa.py salida ../vista_previa
```

Para la web hace falta también la lámina VIII, la ruta normal vista desde el aire:

```bash
python3 generar.py web 5120 2880                     # las ocho (ORDEN_WEB = las siete + ruta)
python3 herramientas/exportar.py salida ../laminas   # WebP para la web: -h 2560, -v 1440x2880, -g 1280
```

Todo se mide en unidades U = √(ancho·alto)/1946, así que cualquier tamaño da la misma pintura. Un máster
de 5120 × 2880 tarda de 4 a 5 minutos con 4 núcleos y cabe en 15 GB de RAM.

| # | archivo | lámina | cámara | mira hacia | luz |
|---|---|---|---|---|---|
| I | co_01_tingri | El Cho Oyu desde Tingri | 28.578 N, 86.615 E · 4 390 m, cerro del dzong | S (171°) | tarde |
| II | co_02_nangpa_la | Nangpa La | 28.114 N, 86.579 E · 5 930 m, 220 m sobre el collado | E (90°) | media tarde |
| III | co_03_campo_base | Campo Base Avanzado | 28.120 N, 86.599 E · 5 660 m, morrena | ESE (112°) | tarde |
| IV | co_04_campo_1 | Campo 1 | 28.107 N, 86.626 E · 6 400 m, hombro de la arista | ESE (108°) | última luz |
| V | co_05_campo_2 | Campo 2 | 28.104 N, 86.644 E · 7 120 m, rellano de la cara | O (285°) | alba |
| VI | co_06_campo_3 | Campo 3 | 28.104 N, 86.652 E · 7 450 m, bajo la banda amarilla | ONO (290°) | medianoche, luna |
| VII | co_07_cumbre | Cumbre | 28.098 N, 86.661 E · 8 188 m | ESE (111°) | media mañana |
| VIII | co_08_ruta | La ruta normal (solo web) | 28.152 N, 86.533 E · 9 800 m, en el aire al ONO | ESE (112°) | tarde |

La VIII se repintó en diciembre de 2026 con más lienzo: campo de 67° (antes 52°) y horizonte en el 8,6 % del alto
(antes 14 %), para que el Campo Base Avanzado, que caía por debajo del borde, quede entero al 85 % del alto. Tras
repintarla hay que regenerar `datos/proyecciones.json` (`herramientas/proyectar.py`) y los `data-foco` del capítulo.

**Reencuadrar.** Cada escena es un diccionario en `escenas.py`:

- `rumbo`, `hfov` y `cy` (fila del horizonte) fijan el encuadre;
- `sol` (acimut, elevación) fija la luz;
- la paleta, las nubes, la sombra a largo alcance (`sombra_tmax`, `bruma_sombra`) y la utilería.

`VARIANTES` guarda las variantes de luz que se pintaron aparte para elegir y quedaron descartadas: el Nangpa La
al alba, a contraluz, y el Campo 1 por la tarde.

Herramientas para encuadrar:

- `herramientas/explorar.py <escena> 960 540 prueba.png` da en segundos la imagen objetivo sin pintar.
  Rotula las cimas (blanco = se ve; rojo = queda oculta tras el relieve) y dibuja encima la ruta y los
  campos.
- `herramientas/horizonte.py x y` da el perfil del horizonte desde cualquier punto.
- Para el móvil, `exportar.py` recorta 1:2 de la apaisada, centrado donde dice `RECORTE_V`.

## 3. Fidelidad topográfica

- **Relieve real.** Copernicus GLO-30 de Tingri al Khumbu y del Shishapangma al Makalu, y GLO-90 hasta
  350 km. Siluetas, ángulos, ocultaciones y distancias son los de la montaña. El trazado es en perspectiva
  columna a columna, con curvatura terrestre y refracción.
- **Correcciones.** Las cimas se llevan a su altura oficial. El GLO-30 da el Cho Oyu a 8 153 m (se lleva a
  8 188) y rebaja el Everest y el Lhotse unas decenas de metros.
- **Rasgos de la ruta medidos sobre el DEM** (`herramientas/campos.py`):
  - **Campo Base Avanzado.** El rellano (< 9°) a 5 650-5 750 m más cercano a la lectura GPS publicada de un
    campo base (28°07'18" N, 86°35'59" E, ~5 700 m). Sale a 5 657 m, en 28.1203 N, 86.5989 E, a 177 m de
    la lectura, en la morrena junto al glaciar que baja del Nangpa La.
  - **Nangpa La.** El punto de paso más bajo de la divisoria (silla del relieve) junto a la coordenada
    publicada (28°06'28" N, 86°35'17" E, 5 716 m). Sale a 5 707 m en el GLO-30, en 28.1078 N, 86.5878 E.
  - **Ruta.** Camino de coste mínimo sobre el GLO-30 que prefiere las pendientes suaves y castiga las
    paredes de más de ~35°. Sale lo que cuentan las crónicas:
    - un tramo llano por el glaciar (5 700-5 850 m, 2-7°);
    - la pedrera empinada (19-27°) hasta el hombro de la arista;
    - la arista;
    - las palas de la cara noroeste;
    - un resalte de 39° a ~7 800 m, que es la banda amarilla;
    - la meseta cimera.
  - **Campos.** Están a sus cotas habituales en las crónicas (C1 ~6 400 m, C2 ~7 100 m, C3 ~7 450 m),
    corridos al rellano más llano cercano: C1 a 6 396 m (6°), C2 a 7 120 m (11°) y C3 a 7 445 m (19°). No
    tienen coordenadas publicadas, así que el margen es de unos 200 a 300 m.
  - **Barrera de hielo.** El tramo de la ruta entre 6 550 y 6 800 m, sobre el Campo 1, que se pinta con
    grietas transversales.
- **Lo que el relieve no deja ver.**
  - Desde el punto más bajo del Nangpa La, el hombro occidental del Cho Oyu tapa la cima. Por eso la lámina
    II se pinta desde la ladera oeste del collado, 1,1 km al noroeste y 220 m más arriba.
  - Desde el Campo 3, el lomo convexo de la cara tapa el Campo 2 y el Campo Base Avanzado.
  - La lámina I se pinta desde el cerro de 60 m que domina la llanura de Tingri, 600 m al sureste de
    Gangga. Es el máximo del GLO-30, donde están las ruinas del dzong.
- **Lo que es procedural.**
  - el detalle por debajo de ~150 m (acanaladuras, bandas de roca, seracs, morrenas);
  - el reparto de nieve, roca, estepa y grava;
  - los bordes de la banda amarilla;
  - las nubes;
  - la utilería (carpas, banderas, escaladores, yaks, comerciantes, chorten, dzong, lhatse y altar).

## 4. Estructura

```
descargar_dem.py   teselas Copernicus GLO-30 / GLO-90 desde AWS
dem.py             lectura de las GeoTIFF y mosaico
terreno.py         niveles L0/L1/L2, cimas oficiales, aridez según la divisoria, lagos, afilado, microrrelieve, materiales (caché)
render3d.py        cámara, trazado del relieve, normales y sombras de alcance configurable (numba)
sombreado.py       imagen objetivo: nieve, roca, banda amarilla, hielo, derrubio, estepa, grava, agua, oclusión, bruma (y bruma en sombra)
cielo.py           cielo, cúmulos y mar de nubes
escena.py          tubería de una lámina y reflejo en el agua
pintor.py          campo de orientación, cinco pasadas de pinceladas, repintado y acabado
objetos.py         utilería vectorial: carpas, comedor, banderas, escaladores, yaks, comerciantes, chorten, dzong, lhatse, altar, luces
escenas.py         las siete escenas, la ruta aérea de la web, las variantes de luz, los campos y la ruta
generar.py         línea de órdenes
pdf_laminas.py     el PDF a partir de los PNG
herramientas/      campos.py, explorar.py, horizonte.py, renderizar.sh, exportar.py, vista_previa.py, empaquetar.py,
                   proyectar.py (proyecciones para la web), copiar_ochomiles.sh, artifact.py
```

## Atribuciones

Relieve: Copernicus DEM GLO-30 y GLO-90. © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
