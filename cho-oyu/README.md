# Cho Oyu · la Diosa Turquesa

Web *scrollytelling* sobre el Cho Oyu (8 188 m), la décima de la serie de los 14 ochomiles (`ochomiles-web/`).
Es la Diosa Turquesa de la frontera entre el Khumbu y el Tíbet, y la montaña del Nangpa La, el paso de las
caravanas de sal y lana entre Tingri y los sherpas de Thame. La primera ascensión fue el 19 de octubre de 1954:
Herbert Tichy, Sepp Jöchler y Pasang Dawa Lama, sin oxígeno, por la arista noroeste.

El scroll es la subida: empieza en la llanura de Tingri, a 54 km, cruza el paso de la sal, sube campo a campo por la
vertiente tibetana y termina en el borde este de la meseta cimera, donde por fin aparece el Everest.

```bash
cd cho-oyu && python3 -m http.server 8000     # http://localhost:8000 (las texturas WebGL no cargan desde file://)
```

Se sirve también en `ochomiles-web/cho-oyu/`, enlazada desde la antesala de la serie, y hay una vista previa
publicada como Artifact (`artifact.html`).

| etapa | qué | estado |
|---|---|---|
| 1 | Láminas a pincel seco sobre el relieve real, con código de reconstrucción | hecha: I, II (tarde), III, IV (última luz), V, VI, VII + VIII web |
| 2 | Tres identidades (la montaña, su gente, su historia): fuentes y paletas | hecha: **Meseta** (Unbounded, Literata, Red Hat Mono) |
| 3 | Familias de plantillas de la identidad elegida, con bocetos | hecha: nieve venteada + turquesa + costra de sal |
| 4 | Paquete de identidad: manual PDF, tokens, plantillas WebP, fuentes, código | hecha: `Cho_Oyu_identidad.zip` |
| 5 | La web *scrollytelling*, copia en `ochomiles-web/cho-oyu/` | hecha |

## La web

| Capítulo | Lámina | Transición | Qué cuenta |
|---|---|---|---|
| Portada | I | el primer viento | el nombre, la cota y el lema; abajo, la firma: el horizonte desde la cima |
| I · Tingri | I | — | la llanura a 4 348 m y el viejo dzong; las caravanas; Padampa Sangye y los cien versos para la gente de Tingri; el nombre en tibetano y sus dos lecturas |
| II · Nangpa La | II | grieta | el paso de la sal y de los clanes sherpas; cronología del paso; memoria del 30 de septiembre de 2006 |
| III · Campo Base Avanzado | III | grieta | la cara noroeste entera; la ruta se dibuja con el scroll; cuánto se aleja el campo medido de la lectura GPS |
| IV · Campo 1 | IV | viento | 1952: Shipton, Hillary y Lowe se dan la vuelta ante la barrera de hielo |
| V · Campo 2 | V | viento | el alba y la sombra del Cho Oyu sobre el Tíbet; la tormenta de 1954 y las manos de Tichy; los suizos de Lambert y Kogan |
| VI · Campo 3 | VI | viento | medianoche bajo la banda amarilla; la carrera de Pasang Dawa Lama por el Nangpa La; la memoria de Claude Kogan (1959) |
| VII · Cumbre | VII | horizonte | 19 de octubre de 1954; *Gnade der Götter*; la invernal polaca de 1985; el Everest, el Lhotse y el Makalu |
| VIII · La ruta | VIII | grieta | la ruta normal desde 9 800 m, los campos medidos y el perfil |
| Las láminas, Colofón | VII | viento | galería con visor; cómo está hecho, fuentes y atribuciones |

**Efectos**
- **Escenario:** WebGL fijo, con las láminas como texturas (recorte vertical propio en móvil), un Ken Burns por
  capítulo ligado al scroll y paralaje con el puntero. Cada capítulo entra con su transición, también ligada al
  scroll (se puede rebobinar):
  - **viento** (capítulos de montaña): un frente de nieve venteada barre la lámina de oeste a este, con hilos de
    nieve que corren, arrastra la lámina que se va y asienta la nueva;
  - **grieta** (la gente, el paso, la ruta): la lámina se cuartea como la costra de sal, desde donde está el
    puntero, y las losas caen una a una;
  - **horizonte** (solo la cumbre): la lámina sube con la silueta real del horizonte visto desde la cima, y lo
    primero que asoma es el Everest.
- **La firma:** la barra de avance es el horizonte real desde la cima. Un punto turquesa lo recorre y llega al
  Everest en el capítulo de la cumbre; se puede arrastrar para recorrer el relato.
- **La cota:** un cabujón de turquesa con la altura de la cámara de cada lámina, que corre al cambiar.
- **Marcas:** las cimas y los campos están en su posición real según la cámara de cada lámina, con su visibilidad:
  el Everest aparece «detrás, oculto» en cada lámina hasta la cumbre. Las etiquetas se apilan para no pisarse.
- **La ruta:** en el Campo Base y en la vista aérea se dibuja con el scroll; lo que tapa la montaña va en
  discontinua. El perfil acompaña al punto.
- **Luz rasante (V):** una placa de nieve venteada reiluminada en vivo: al bajar, el sol del alba sube y las
  sombras de las crestas giran.
- **Piezas:** la nieve entra barrida por el viento; la sal se cuartea (grietas dibujadas una a una) y se asienta; la
  turquesa se enciende con un destello, su brillo sigue al puntero y se inclina como una gema.
- **Títulos:** se los lleva el viento cuando llegan los bloques.
- **Adaptación:** respeta `prefers-reduced-motion` (fundidos, nada que se mueva solo), funciona sin WebGL (dos
  imágenes que se funden, con las mismas marcas y la ruta) y en móvil.

## Qué hay

| Ruta | Contenido |
|---|---|
| `index.html`, `css/`, `js/` | la web (sin dependencias) |
| `laminas/` | las ocho láminas en WebP: `-h` 2560 × 1440, `-v` 1440 × 2880 para móvil y `-g` 1280 × 720 |
| `plantillas/`, `fuentes/`, `css/tokens.css` | las piezas de la identidad, las fuentes OFL y los tokens que usa la web |
| `datos/proyecciones.json` | por lámina y orientación: cimas, campos, rasgos y ruta (u, v, visible) y el perfil |
| `datos/horizonte.json` | el horizonte desde la cima en el sistema de la barra (1200 × 210) |
| `datos/investigacion.md` | las notas de investigación con sus fuentes |
| `identidad/` | el paquete de identidad Meseta (ver su README); `Cho_Oyu_identidad.zip` lo empaqueta sin las propuestas |
| `artifact.html` | la web sin cabecera HTML y con Google Fonts, para publicarla como Artifact (`codigo/herramientas/artifact.py`) |
| `codigo/` | el motor de las láminas y las herramientas (proyecciones, campos, exportación, copia a la serie) |
| `Cho_Oyu_laminas.zip` | entrega de la etapa 1: PDF de las siete láminas a 5120 × 2880 y su código de reconstrucción |
| `vista_previa/` | JPEG de 1600 px de las láminas y de las dos variantes descartadas, la hoja de contacto y `laminas.html` |
| `favicon.svg`, `og.jpg` | icono (la meseta, la banda amarilla y el sol turquesa) e imagen para compartir |

### Láminas

| # | lámina | cámara | luz |
|---|---|---|---|
| I | El Cho Oyu desde Tingri | 4 390 m, el cerro del viejo dzong, mirando al sur | tarde |
| II | Nangpa La | 5 930 m, sobre el collado, mirando al este | media tarde |
| III | Campo Base Avanzado | 5 660 m, en la morrena | tarde |
| IV | Campo 1 | 6 400 m, hombro de la arista noroeste | última luz |
| V | Campo 2 | 7 120 m, mirando al oeste: la sombra del Cho Oyu y el Shishapangma | alba |
| VI | Campo 3 | 7 450 m, bajo la banda amarilla | medianoche, luna |
| VII | Cumbre | 8 188 m, mirando al Everest y al Lhotse | media mañana |
| VIII | La ruta normal desde el aire (web) | 9 800 m al oeste-noroeste | tarde |

La II y la IV se pintaron también con otra luz (alba a contraluz y tarde); quedaron descartadas en la elección y
siguen en `vista_previa/` para comparar (`escenas.VARIANTES`).

## Regenerar

```bash
cd codigo
python3 generar.py web 5120 2880                           # las ocho láminas (ver codigo/LEEME.md)
python3 herramientas/exportar.py salida ../laminas         # WebP -h/-v/-g
python3 herramientas/proyectar.py ../datos/proyecciones.json
cd .. && bash codigo/herramientas/copiar_ochomiles.sh      # copia la web a ochomiles-web/cho-oyu/
python3 codigo/herramientas/artifact.py                    # artifact.html
```

`codigo/LEEME.md` explica cada paso y la fidelidad de cada vista. Tokens, fuentes, piezas, muestrario y manual se
regeneran desde `identidad/codigo/` (ver `identidad/README.md`).

## Procedencia de los datos

| Dato | Fuente |
|---|---|
| Relieve, cotas, distancias, siluetas, ocultaciones y el horizonte desde la cima | Copernicus DEM GLO-30 y GLO-90, trazado con la cámara de cada lámina |
| Cima 8 188 m, 28°05′39″ N 86°39′39″ E; Nangpa La 5 716 m; Tingri 4 348 m | [Wikipedia: Cho Oyu](https://en.wikipedia.org/wiki/Cho_Oyu), [Nangpa La](https://en.wikipedia.org/wiki/Nangpa_La), [Tingri (town)](https://en.wikipedia.org/wiki/Tingri_(town)) |
| Campos: CBA 5 650-5 700 m, C1 ~6 400, C2 ~7 100-7 200, C3 ~7 500 bajo la banda amarilla | guías de Alpenglow, Seven Summit Treks, SummitClimb y Expeditions Unlimited; situados sobre el relieve con `codigo/herramientas/campos.py` (margen de 200 a 300 m) |
| El nombre ཇོ་བོ་དབུ་ཡག y sus dos lecturas | [Wikipedia: Cho Oyu](https://en.wikipedia.org/wiki/Cho_Oyu), NASA Earth Observatory |
| El Nangpa La como ruta de comercio (sal, lana, grano) y de peregrinación a Rongbuk; el corte hacia 2009 | [Wikipedia: Nangpa La](https://en.wikipedia.org/wiki/Nangpa_La); Daily Signal (2015) |
| Los clanes sherpas desde el Kham por el Nangpa La (tradición oral, fechas discutidas) | [Wikipedia: Sherpa people](https://en.wikipedia.org/wiki/Sherpa_people); M. Oppitz (1968) |
| Padampa Sangye y los cien versos para la gente de Tingri | Shambhala Publications y Tricycle (comentario de Dilgo Khyentse Rinpoche, 1987) |
| 30 de septiembre de 2006: Kelsang Namtso | [Wikipedia: Nangpa La shooting incident](https://en.wikipedia.org/wiki/Nangpa_La_shooting_incident); Al Jazeera (10-X-2006); Amnistía Internacional ASA 17/054/2006; International Campaign for Tibet |
| 1952: Shipton, Hillary y Lowe ante la barrera de hielo; la cita de Hillary; Hunt sustituye a Shipton | [Wikipedia: 1952 British Cho Oyu expedition](https://en.wikipedia.org/wiki/1952_British_Cho_Oyu_expedition); Alpine Journal 1953 (R. C. Evans) |
| 1954: la cumbre del 19 de octubre a las 15 h, la tormenta y las manos de Tichy, la carrera de Pasang Dawa Lama, los suizos de Lambert y Kogan | Explorersweb, «The First Ascent of Cho Oyu, 71 Years Ago»; Expeditions Unlimited, «Cho Oyu: the clandestine conquest»; [Wikipedia: Herbert Tichy](https://en.wikipedia.org/wiki/Herbert_Tichy), [Pasang Dawa Lama](https://en.wikipedia.org/wiki/Pasang_Dawa_Lama); Alpine Journal 1955 |
| *Cho Oyu – Gnade der Götter* (Viena, Ullstein, 1955) | catálogo de la Österreichische Akademie der Wissenschaften |
| 1958: Pasang Dawa Lama vuelve a la cima | [Wikipedia: Pasang Dawa Lama](https://en.wikipedia.org/wiki/Pasang_Dawa_Lama) |
| 1959: la expedición femenina de Claude Kogan y el alud | [Wikipedia: Claude Kogan](https://en.wikipedia.org/wiki/Claude_Kogan); American Alpine Journal; Himalayan Database (CHOY59301) |
| 1985: la primera invernal (Berbeka y Pawlikowski, 12 de febrero; Heinrich y Kukuczka, tres días después) | American Alpine Journal; jerzykukuczka.com |

Lo que solo daba una fuente no se usa en la web (está marcado en `datos/investigacion.md`).
