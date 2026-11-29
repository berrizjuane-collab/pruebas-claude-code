# Identidad «Thak Khola» · Dhaulagiri I

La identidad visual de la web del Dhaulagiri sale de los **letreros de lodge pintados a mano** del valle
del Kali Gandaki. Son tablones de pino curtido con la cal de Marpha, la pizarra de los tejados y el rojo
de los chortens. Los cuelga un alambre, tienen clavos que dejan chorretones de óxido y la pintura saltada
por el sol.

Abre `muestrario.html` desde un servidor local para ver cada pieza con texto real:

```bash
cd dhaulagiri/identidad && python3 -m http.server 8000      # http://localhost:8000/muestrario.html
```

## Qué hay

| Ruta | Contenido |
|---|---|
| `tokens.json`, `tokens.css` | colores con su uso, fuentes, escala tipográfica fluida, espacios, radios, sombras y curvas de movimiento (los dos salen de `codigo/tokens.py`) |
| `plantillas/*.webp` | 21 piezas a 2x con transparencia y sombra proyectada |
| `plantillas/plantillas.json` | por pieza: tamaño, tamaño de uso, **zona segura** (px y %) y, en los tablones, los cortes de `border-image` |
| `plantillas/letreros.css` | el componente listo para usar (generado desde `plantillas.json`) |
| `fuentes/` | Yatra One, Martel (400 y 700) y Kalam (400 y 700) en woff2, por subconjuntos (latín, latín extendido y devanagari), con `fuentes.css` y sus licencias OFL |
| `muestrario.html` | todas las piezas con texto en su zona segura |
| `codigo/` | `letreros.py` (las piezas), `web.py` (WebP, `plantillas.json` y `letreros.css`), `tokens.py` y `fuentes.py` |
| `propuestas/` | las tres identidades propuestas (Tetis, Thak Khola, Yeti) y los bocetos de plantillas |

## Paleta

| Token | Color | Uso |
|---|---|---|
| `--color-humo` | `#1E1917` | fondo: humo de enebro de las cocinas thakalis |
| `--color-cal` | `#EEE8DD` | cal de Marpha: letreros claros, texto sobre oscuro |
| `--color-hollin` | `#2B2320` | texto sobre cal |
| `--color-rojo` | `#A8322C` | rojo de chorten: acento, títulos, la ruta (solo tamaños grandes sobre oscuro) |
| `--color-rojo-texto` | `#E08A80` | rojo legible sobre humo: enlaces y rótulos pequeños |
| `--color-pizarra` | `#45505C` | pizarra de tejado: marcos, tercera franja del chorten |
| `--color-manzano` | `#86963F` | acento secundario |
| `--color-yak` | `#8A7B6E` | lana de yak: líneas, cuerdas, texto terciario |

## Tipografía

| Uso | Fuente |
|---|---|
| Títulos, nombres de campo, cifras grandes (latín y devanagari) | Yatra One |
| Texto de lectura | Martel 400 y 700 |
| Notas a mano, menús, tiza | Kalam |

## Las piezas

| Familia | Archivos | Para qué |
|---|---|---|
| Cartel | `cartel_portada` | la entrada: tejadillo de lajas de pizarra, franjas de chorten a los dos lados |
| Letrero | `letrero_{cal,pizarra}_{nuevo,gastado}`, `letrero_{rojo,madera}_gastado`, `letrero_{cal,pizarra}_chorten` | apertura de capítulo: campo, cota y lugar |
| Tablón | `tablon_{cal,pizarra,madera}_9` | bloques de texto de cualquier tamaño (9 cortes, centro repetible tablón a tablón) |
| Tablilla | `tablilla_{cal,pizarra,rojo}` | una cifra con su rótulo, colgada de un clavo |
| Flecha | `flecha_{rojo,cal}_{der,izq}` | señal de sendero clavada a su poste: navegación |
| Pizarra | `pizarra_menu` | la pizarra del menú del lodge: anécdotas a tiza en Kalam |
| Friso | `friso_chorten` | viga repetible en x: separadores y barra |

## Uso

```html
<link rel="stylesheet" href="fuentes/fuentes.css">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="plantillas/letreros.css">

<!-- letrero de proporción fija: el texto va en .lt-zona (la zona segura) y escala con cqw -->
<div class="lt" data-p="letrero_cal_gastado">
  <div class="lt-zona"><span class="nom">Campo Base</span><span class="cota">4 700 m</span></div>
</div>

<!-- bloque de texto de cualquier tamaño -->
<div class="tablon" data-p="tablon_cal_9"><p>…</p></div>
```

Dentro de `.lt-zona` los tamaños se dan en `cqw`, relativos al ancho del letrero, para que el texto
quepa a cualquier tamaño. `muestrario.html` tiene la escala que funciona en cada familia.

## Regenerar

Hace falta Python 3.10 o posterior, con numpy, scipy y pillow.

```bash
cd codigo
python3 letreros.py /tmp/letreros                 # las 21 piezas en PNG (unos 3 min); o una familia: letreros.py /tmp/l tablon
python3 web.py /tmp/letreros ../plantillas        # WebP, plantillas.json y letreros.css
python3 tokens.py ..                              # tokens.json y tokens.css
python3 fuentes.py ../fuentes                     # vuelve a bajar las fuentes y sus licencias
```

Todo es determinista: cada pieza tiene su semilla fija.

## Licencias

Las fuentes son de la SIL Open Font License 1.1: los textos están en `fuentes/OFL-*.txt`. Las grafías
en devanagari son decorativas. Conviene que las revise alguien que lea nepalí antes de usarlas como texto.
