# Identidad «Meseta» · Cho Oyu

La cima del Cho Oyu es una meseta tan ancha que hay que cruzarla hasta el borde del este; solo allí aparece el
Everest. La identidad cuenta esa travesía con tres materiales de la montaña y de su gente:

- **la nieve venteada** (sastrugi) que el viento talla en la meseta cimera, para el texto largo;
- **la turquesa** de la Diosa, con su matriz en tela de araña, para lo esencial y la memoria;
- **la costra de sal**, la mercancía de las caravanas del Nangpa La, para los datos, las cifras y las fechas.

La firma es **el horizonte real visto desde la cima** (`horizonte_cima.json`, calculado sobre el relieve
Copernicus): en la web es la barra de avance, por la que un punto cruza la meseta hasta el Everest, y la silueta
con la que entra el capítulo de la cumbre.

Abre `muestrario.html` desde un servidor local para ver cada pieza con texto real (y sus zonas seguras):

```bash
cd cho-oyu/identidad && python3 -m http.server 8000      # http://localhost:8000/muestrario.html
```

## Qué hay

| Ruta | Contenido |
|---|---|
| `Cho_Oyu_manual_Meseta.pdf` | el manual (A4 apaisado, 39 páginas): concepto, la firma, paleta, contrastes, tipografía, escala y movimiento, el sistema de piezas con su reparto por capítulos, una página por pieza con su zona segura, las tres transiciones, maquetas de la web en escritorio y móvil, las ocho láminas y créditos. Va dentro del zip; en el repositorio se regenera (ver abajo) |
| `tokens.json`, `tokens.css` | colores con su uso, fuentes, escala tipográfica fluida, interlineados, espacios, radios, sombras, curvas y tiempos de movimiento, contrastes WCAG y la distancia de cada color a la serie (los dos salen de `codigo/tokens.py`) |
| `plantillas/*.webp` | 19 piezas a 2x con transparencia, canto trabajado y sombra proyectada |
| `plantillas/plantillas.json` | por pieza: tamaño, uso, **zona segura** (px y %) y, en las de 9 cortes, el corte |
| `plantillas/plantillas.css` | el componente listo para usar (`codigo/web.py`) |
| `plantillas/sastrugi_meseta_altura.png` | el relieve de la placa de nieve, que la web reilumina en vivo con el sol del alba |
| `piezas.css` | la tipografía dentro de cada pieza, en `cqi`, para que el texto quepa a cualquier tamaño |
| `fuentes/` | Unbounded (400-800), Literata (400, 600 y cursiva) y Red Hat Mono (400, 500) en woff2 por subconjuntos, y un subconjunto de Noto Serif Tibetan con los ocho signos del nombre; `fuentes.css` y las licencias OFL |
| `horizonte_cima.json` | la firma: el perfil del horizonte desde la cima (acimut, elevación) y las cimas que asoman |
| `muestrario.html` | todas las piezas con texto real; un botón muestra las zonas seguras |
| `manual/` | el HTML y las hojas de estilo del manual (las imágenes se regeneran en `manual/img/`) |
| `codigo/` | todo lo que regenera tokens, fuentes, piezas, muestrario, imágenes y maquetas del manual y el manual |
| `propuestas/` | las tres identidades propuestas (etapa 2) y las cinco familias de plantillas (etapa 3), con sus recursos |

`../Cho_Oyu_identidad.zip` lo empaqueta todo menos `propuestas/`.

## Paleta

| Token | Color | Uso |
|---|---|---|
| `--color-sombra-del-hielo` | `#0B2621` | fondo: la noche verde azulada del hielo; texto sobre nieve, sal y turquesa |
| `--color-grieta` | `#12382F` | bloques y superficies sobre el fondo |
| `--color-abismo` | `#071A16` | barra, pies de lámina, el fondo más hondo |
| `--color-nieve` | `#DCEFE5` | texto sobre el fondo; la nieve de la meseta |
| `--color-nieve-tenue` | `#9CB9AE` | texto secundario |
| `--color-diosa-turquesa` | `#6FDCC6` | el único acento vivo: la cota del momento, enlaces, el punto del horizonte, la ruta |
| `--color-caliza` | `#D7DEA6` | cotas, filetes y la franja de la banda amarilla |
| `--color-cobalto` | `#0A4F6E` | el cielo de ocho mil: franjas y degradados |

Contrastes (WCAG 2): nieve sobre sombra del hielo 13,34 : 1; turquesa 9,69; caliza 11,34; nieve tenue 7,59 (todos
AAA). Cada color está a ΔE₀₀ ≥ 9 del más cercano de los 191 colores de la serie (`codigo/distancias.py`).

## Tipografía

| Uso | Fuente |
|---|---|
| Títulos, nombres de capítulo y cifras grandes | Unbounded 800 (600 para la cota) |
| Texto de lectura; la cursiva, para citas, libros y memoria | Literata 400, 600 y cursiva 400 |
| Cotas, coordenadas, fichas, rótulos | Red Hat Mono 400 y 500 |
| El nombre tibetano ཇོ་བོ་དབུ་ཡག | Noto Serif Tibetan (subconjunto de 4 KB) |

## Las piezas

| Familia | Piezas | Para qué |
|---|---|---|
| Nieve venteada | `sastrugi_meseta`, `sastrugi_meseta_9`, `sastrugi_cornisa`, `sastrugi_costra`, `sastrugi_penacho`, `sastrugi_bloque`, `sastrugi_ventisquero` | texto largo (fijo o de 9 cortes), apertura de capítulo, datos duros y avisos, columna y móvil, una cifra, pie de lámina |
| Turquesa | `turquesa_tabla`, `turquesa_tabla_9`, `turquesa_cabujon`, `turquesa_esquirla`, `turquesa_cuentas`, `turquesa_teselas` | el nombre y la cumbre, citas y memoria de cualquier tamaño, la cota del momento, notas al margen, adorno de cierre, separador |
| Costra de sal | `sal_salar`, `sal_salar_9`, `sal_ladrillo`, `sal_veta`, `sal_terron`, `sal_cristal` | cronologías, relato de la gente y datos de cualquier tamaño, una cifra grande (el ladrillo atado para el yak), tablas, cifras al margen |

Reglas: el texto largo va siempre sobre nieve; lo esencial y la memoria, sobre turquesa; las cifras, fechas y
tablas, sobre sal. Nunca dos turquesas seguidas, y una sola turquesa grande por capítulo.

## Uso

```html
<link rel="stylesheet" href="fuentes/fuentes.css">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="plantillas/plantillas.css">
<link rel="stylesheet" href="piezas.css">

<!-- pieza fija: el .pz lleva el padding de la zona segura -->
<div class="pieza turquesa-tabla"><div class="pz">
  <p class="pz-k">19 · X · 1954 · 15 h</p><h3 class="pz-t">Gracia de los dioses</h3>
</div></div>

<!-- pieza de 9 cortes: crece con el texto -->
<article class="pieza sastrugi-meseta-9 texto"><p>El Nangpa La es un collado de hielo…</p></article>
```

Las piezas fijas llevan el padding en su hijo `.pz` y no en sí mismas: los porcentajes de padding se miden sobre
el ancho del bloque contenedor, y en el hijo ese bloque es la pieza. En las de 9 cortes, el borde y el padding se
encogen juntos en pantallas estrechas (`clamp` con `vw`), y el tramo que se repite está empalmado consigo mismo y
con las esquinas (`materiales.periodizar`), así que no se ven costuras.

## Regenerar

```bash
cd codigo
python3 tokens.py                         # tokens.css y tokens.json
python3 fuentes.py ../fuentes             # woff2, OFL y fuentes.css (Google Fonts)
python3 plantillas.py                     # las 19 piezas a 2x y plantillas.json (unos minutos)
python3 web.py ../../plantillas           # plantillas.css, y copia a la web
python3 muestrario.py ..                  # muestrario.html
python3 manual_imagenes.py .. ../../laminas [másteres de 5120 px]
node maquetas.js ../.. ../manual/img      # capturas de la web (Playwright)
python3 manual.py ..                      # manual/manual.html
node manual_pdf.js                        # Cho_Oyu_manual_Meseta.pdf
python3 empaquetar_identidad.py .. ../../Cho_Oyu_identidad.zip
```

## Etapa 2 · propuestas

Tres identidades, cada una montada sobre una de las láminas elegidas:

| | identidad | mira a | títulos | texto | datos | fondo |
|---|---|---|---|---|---|---|
| I | **Meseta** (elegida) | la montaña: la meseta cimera, el hielo, el horizonte donde aparece el Everest | Unbounded | Literata | Red Hat Mono | `#0B2621` sombra del hielo |
| II | **Sal y lana** | su gente: Tingri, las caravanas del Nangpa La, los sherpas de Thame | Inknut Antiqua | Gentium Book Plus | Azeret Mono | `#EFD0C6` tierra rosada |
| III | **Gracia de los dioses** | su historia: la expedición de 1954 y el libro de Tichy | Jost | Libre Baskerville | Special Elite | `#EEF0D3` mesa de luz |

- `propuestas/propuestas.html`: la página para elegir.
- `codigo/propuestas.py`: genera la página a partir de `propuestas.plantilla.html`, las paletas y los datos.
- `codigo/distancias.py`: comprueba que ninguna paleta repite la serie (CIEDE2000 contra los 191 colores de
  `serie_colores.json`: los tokens de las nueve webs, de la antesala y de las propuestas no elegidas del
  Dhaulagiri y del Shishapangma) y el contraste WCAG de los pares de texto.
- `codigo/horizonte_cima.py`: calcula el horizonte real desde la cima (`horizonte_cima.json`).

Ninguna de las nueve fuentes está entre las 38 de la serie (listadas en `codigo/propuestas.py`).

## Etapa 3 · plantillas (propuestas)

Cinco familias, pintadas por código (`codigo/propuestas_plantillas.py` y `codigo/materiales.py`): sastrugi,
turquesa, costra de sal, tapial de Tingri y plata repujada. Elegidas: **sastrugi + turquesa + costra de sal**, con el
reparto por capítulos que propuse. `propuestas/plantillas_bocetos.html` trae los bocetos y las demos de movimiento.

    cd codigo && python3 propuestas_plantillas.py && python3 grietas.py > ../propuestas/recursos/grietas.json && python3 bocetos.py
