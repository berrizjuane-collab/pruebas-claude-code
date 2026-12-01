# Identidad «Paiku» · Shishapangma

La identidad visual de la web del Shishapangma parte del **Paiku Tso**, el lago de la meseta desde el que,
a 62 km, el macizo se ve reflejado. La web cuenta una subida; la identidad cuenta la orilla con tres
materiales y dos acentos:

- **la tienda negra** de pelo de yak de los drokpa, para el relato;
- **el hielo del lago**, biselado y con burbujas, para los datos;
- **la khata**, la seda de las ofrendas, para las citas y la memoria;
- y como acentos, el magenta del **pangden** y los cinco colores de las **lungta**.

La firma es el reflejo: entre capítulo y capítulo de la web sube el agua del lago, y la lámina que se va
se refleja del revés mientras la nueva aparece a través del agua.

Abre `muestrario.html` desde un servidor local para ver cada pieza con texto real (y sus zonas seguras):

```bash
cd shishapangma/identidad && python3 -m http.server 8000      # http://localhost:8000/muestrario.html
```

## Qué hay

| Ruta | Contenido |
|---|---|
| `Shishapangma_manual_Paiku.pdf` | el manual (A4 apaisado, 37 páginas): concepto, la firma del reflejo, paleta, contrastes, tipografía, escala, el sistema de piezas, una página por plantilla con su zona segura, maquetas de la web en escritorio y móvil, las seis láminas y créditos. Va dentro del zip; en el repositorio se regenera (ver abajo) |
| `tokens.json`, `tokens.css` | colores con su uso, fuentes, escala tipográfica fluida, interlineados, espacios, radios, sombras, curvas y tiempos de movimiento y los contrastes WCAG de las parejas de color (los dos salen de `codigo/tokens.py`) |
| `plantillas/*.webp` | 18 piezas a 2x con transparencia y sombra proyectada |
| `plantillas/plantillas.json` | por pieza: tamaño, tamaño de uso, **zona segura** (px y %) y, en las de 9 cortes, el corte y su regla `border-image` |
| `plantillas/plantillas.css` | el componente listo para usar (generado desde `plantillas.json`) |
| `piezas.css` | la tipografía dentro de cada pieza, en `cqw`, para que el texto quepa a cualquier tamaño |
| `fuentes/` | Gloock, Piazzolla (400, 600 y cursiva) y DM Mono (400 y 500) en woff2, por subconjuntos (latín y latín extendido), con `fuentes.css` y sus licencias OFL |
| `muestrario.html` | todas las piezas con texto real; un botón muestra las zonas seguras |
| `manual/` | el HTML y las hojas de estilo del manual (las imágenes se regeneran) |
| `codigo/` | todo lo que regenera tokens, fuentes, piezas, muestras del manual y el manual |
| `propuestas/` | las tres identidades propuestas (Cresta, 1964 y Paiku), sus recursos y los bocetos de plantillas |

`../Shishapangma_identidad.zip` lo empaqueta todo menos `propuestas/` (14,5 MB, con el manual dentro).

## Paleta

| Token | Color | Uso |
|---|---|---|
| `--color-lago` | `#0E2A5C` | fondo: el Paiku Tso hondo |
| `--color-lago-2` | `#12336D` | superficies y bandas sobre el lago |
| `--color-noche` | `#091833` | noche sobre el lago: barra, pies de lámina, bloques |
| `--color-hielo` | `#071A40` | fondo de las losas de hielo |
| `--color-khata` | `#F2F0EA` | la seda: texto sobre oscuro y fondo de las citas |
| `--color-khata-sombra` | `#C9CCD6` | texto secundario sobre oscuro |
| `--color-tinta` | `#13254D` | texto sobre khata |
| `--color-pangden` | `#C23B7C` | magenta del pangden: capitulares, el campo actual, la ruta (solo tamaños grandes) |
| `--color-pangden-texto` | `#F08DBB` | magenta legible sobre el lago: enlaces y rótulos pequeños |
| `--color-lungta` | `#5C8FE0` | azul de las banderas: cotas, reflejos, líneas |
| `--color-lungta-texto` | `#A4C2F4` | azul legible sobre el lago: datos en DM Mono |
| `--color-yak` | `#2B2321` | pelo de yak: el fondo de la tienda |
| `--color-lana` | `#D8CAB4` | lana cruda: puntadas, cuerdas |
| `--color-estepa` | `#B4AA80` | la meseta seca: acento secundario |

Contrastes (WCAG 2): khata sobre lago 12,25 : 1 (AAA); lungta-texto sobre lago 7,71 (AAA); pangden-texto
sobre lago 6,14 (AA); el magenta puro sobre el lago, 2,80, es solo decorativo. La tabla completa está en
`tokens.json` y en el manual.

## Tipografía

| Uso | Fuente |
|---|---|
| Títulos, nombres de campo y cifras grandes | Gloock 400 |
| Texto de lectura; la cursiva, para citas y memoria | Piazzolla 400, 600 y cursiva 400 |
| Cotas, coordenadas, fichas y rótulos | DM Mono 400 y 500 |

## Las piezas

| Familia | Archivos | Para qué |
|---|---|---|
| Tienda negra | `tienda_faldon`, `tienda_pano`, `tienda_remiendo`, `tienda_9` | apertura de capítulo (el faldón colgado de su vara), relato, anécdotas y bloques de cualquier tamaño |
| Hielo del Paiku Tso | `hielo_burbujas`, `hielo_grietas`, `hielo_escarcha`, `hielo_9` | fichas y tablas, avisos de fidelidad, una cifra en la ventana de escarcha, fichas de cualquier tamaño |
| Khata | `khata_seda`, `khata_azul`, `khata_cuerda`, `khata_9` | citas y memoria, bienvenidas, memoriales sobre la cuerda, citas de cualquier tamaño |
| Lungta | `lungta_{azul,blanca,roja,verde,amarilla}` | una cifra con su rótulo, colgada de su cuerda |
| Pangden | `friso_pangden` | separadores y barra de lectura (se repite en x) |

## Uso

```html
<link rel="stylesheet" href="fuentes/fuentes.css">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="plantillas/plantillas.css">
<link rel="stylesheet" href="piezas.css">

<!-- pieza de proporción fija: el texto va en .pz-zona (la zona segura) y escala con cqw -->
<div class="pz faldon" data-p="tienda_faldon">
  <div class="pz-zona"><span class="sobre">capítulo III</span><span class="nom">Campo Base Avanzado</span><span class="cota">5 620 m</span></div>
</div>

<!-- bloque de cualquier tamaño (9 cortes) -->
<div class="bloque" data-p="hielo_9"><h3>Campo 2 · <span class="dm">7 000 m</span></h3><p>…</p></div>
```

## Regenerar

```bash
cd shishapangma/identidad/codigo
python3 tokens.py ..                                    # tokens.json y tokens.css
python3 fuentes.py ../fuentes                           # woff2 + OFL + fuentes.css (Google Fonts)
python3 plantillas.py /tmp/png                          # las 18 piezas en PNG a 2x (unos minutos)
python3 web.py /tmp/png ../plantillas                   # WebP, plantillas.json y plantillas.css
python3 manual_imagenes.py .. ../../laminas             # piezas en JPEG y láminas para el manual
(cd ../.. && python3 -m http.server 8765 &)             # la web servida, para las maquetas
node maquetas.js http://localhost:8765/ ../manual/img   # capturas de escritorio, móvil y del lago
python3 manual.py ..                                    # manual/manual.html
node manual_pdf.js ../manual/manual.html ../Shishapangma_manual_Paiku.pdf
python3 empaquetar_identidad.py .. ../../Shishapangma_identidad.zip
```

`plantillas.py` es determinista: cada pieza tiene su semilla. Las maquetas y el PDF necesitan Playwright
con Chromium (`require('playwright')`). Después de regenerar las piezas, cópialas a la web
(`cp ../plantillas/*.webp ../plantillas/plantillas.css ../../plantillas/`) y los tokens
(`cp ../tokens.css ../../css/tokens.css`).

## Atribuciones

- Fuentes: Gloock (Duarte Pinto), Piazzolla (Huerta Tipográfica) y DM Mono (Colophon Foundry), con la
  SIL Open Font License 1.1.
- Láminas y maquetas: relieve Copernicus DEM GLO-30 y GLO-90 © DLR e.V. 2010-2014 y © Airbus Defence and
  Space GmbH 2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
- Las piezas están generadas por código; no copian ningún motivo textil concreto.
