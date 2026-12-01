# Dhaulagiri I · la montaña blanca

Web *scrollytelling* sobre el Dhaulagiri I (8 167 m), la séptima montaña de la Tierra. Hace de séptimo
ochomil de la serie. El scroll es la subida:
- empieza al alba en Poon Hill y baja al valle del Kali Gandaki;
- cruza al Myagdi y recorre la ruta normal desde el aire;
- sube campo a campo hasta la cumbre;
- termina con la historia de la «montaña blanca».

Identidad **Thak Khola**: letreros de lodge pintados a mano (cal de Marpha, pizarra y rojo de chorten),
con Yatra One, Martel y Kalam. Las ocho láminas a pincel seco están pintadas por código sobre el relieve
real.

```bash
cd dhaulagiri && python3 -m http.server 8000     # http://localhost:8000 (las texturas WebGL no cargan desde file://)
```

Se sirve también en `ochomiles-web/dhaulagiri/`, enlazada desde la antesala de la serie.

## La web

| Capítulo | Lámina | Qué cuenta |
|---|---|---|
| Portada | I Poon Hill | cartel de entrada colgado de su alambre |
| La montaña blanca | I Poon Hill | el nombre en sánscrito; las cimas del macizo aparecen una a una y asoma la arista de la ruta |
| En cifras | I | tablillas con cifras medidas sobre el relieve, que cuentan al aparecer |
| Thak Khola | VII Larjung | los thakalis, el Thasang, la sal del Tíbet, Marpha, los shaligram, el desfiladero |
| El Myagdi | I | los magares, la vuelta al Dhaulagiri, los restos del «Yeti» en el Dhampus Pass |
| La ruta normal | VIII aérea | la ruta se dibuja con el scroll del campo base a la cima, con su perfil |
| Campo Base, C1, C2, C3, Cumbre | II a VI | un letrero por campo; el «Yeti» en el collado, el Annapurna al atardecer, la noche, la cordillera |
| Historia | VI | de 1808 a 1985 |
| Las láminas | todas | galería |
| Colofón | I | cómo está hecha, atribuciones, datos por verificar |

**Efectos**
- **Escenario:** WebGL fijo. El cambio de lámina es una pasada de brocha cargada de cal ligada al
  scroll, con encuadre lento y paralaje con el ratón.
- **Encuadre dirigido:** cada capítulo dice qué parte de su lámina tiene que verse entera (campo,
  figuras, cimas con su rótulo): `data-foco="u0 v0 u1 v1"`, en fracciones de la lámina. La cámara nunca
  acerca ni se desplaza tanto que esa caja salga de la pantalla, descontando la barra, el altímetro y el
  aire que necesitan los rótulos. Cada tablón puede decir adónde mira la cámara mientras se lee
  (`data-mira="z u0 v0 u1 v1"`, con una segunda caja opcional hacia la que panea durante la lectura).
  Si la caja no cabe (pantallas muy anchas), la cámara se queda con la parte baja, donde están las
  tiendas y la gente.
- **Fichas ancladas:** en los capítulos de lámina, cada letrero y cada tablón tiene su tramo de scroll
  y se queda quieto en la zona libre de su lámina mientras se lee (`data-ancla`: `arriba` o `abajo`, una
  distancia opcional en vh y `der` para el lado derecho). Entra y sale con un fundido y no tapa el campo,
  las figuras ni las cimas.
- **Letreros:** cuelgan de su alambre y son péndulos amortiguados. Se balancean con la aceleración del
  scroll y al tocarlos.
- **Altímetro:** una ristra de campanillas de mula, que suena al pasar cada campo. En móvil va en
  horizontal, bajo la barra.
- **Rótulos:** las cimas y los campos son tablillas colgadas de un hilo, en su posición real según la
  cámara de cada lámina. Las ocultas se marcan con trazo discontinuo, como el Dhaulagiri tras su arista
  este desde Larjung. Cada rótulo busca la altura de hilo libre más baja (o cuelga hacia abajo si arriba
  no cabe), se mete en la pantalla y se aparta mientras un letrero pasa por encima.
- **Ambiente:** nieve en los campos altos y estrellas que titilan a medianoche.
- **Adaptación:** respeta `prefers-reduced-motion` y funciona sin WebGL (con el mismo encuadre, para
  que los rótulos caigan en su sitio). En móvil usa la misma lámina apaisada y la recorre con paneos
  ligados a cada tablón (`data-kb-v`, `data-mira-v`, `data-foco-v`, `data-ancla-v`); en la ruta, la cota
  del altímetro sigue a la cabeza del trazo.

## Qué hay

| Ruta | Contenido |
|---|---|
| `index.html`, `css/`, `js/` | la web (sin dependencias) |
| `laminas/` | las ocho láminas en WebP: `-h` 2560 × 1440 (escritorio y móvil) y `-g` 1280 × 720 (galería) |
| `letreros/`, `fuentes/` | las plantillas de la identidad y las fuentes OFL que usa la web |
| `datos/proyecciones.json` | por lámina: cimas, campos, rasgos y ruta (u, v, visible) y el perfil |
| `identidad/` | el paquete de identidad Thak Khola: tokens, plantillas con zona segura, fuentes, muestrario y código (ver su README); `Dhaulagiri_identidad.zip` lo empaqueta sin las propuestas |
| `artifact.html` | la misma web sin cabecera HTML y con Google Fonts, para publicarla como Artifact (`codigo/herramientas/artifact.py`) |
| `codigo/` | el motor de las láminas, con las escenas VII y VIII y las herramientas (proyecciones, campos, horizonte) |
| `Dhaulagiri_laminas.zip` | entrega de la etapa 1: PDF de las seis láminas a 5120 × 2880 y su código de reconstrucción |
| `vista_previa/` | las seis láminas del PDF en JPEG de 1600 px |

### Láminas

| # | Lámina | Desde | Mirando | Luz |
|---|--------|-------|---------|-----|
| I | El macizo desde Poon Hill | 3 210 m, sobre Ghorepani, a 38 km de la cima | NO | alba |
| II | Campo Base | 4 700 m, glaciar Chhonbardan | S, la cara norte | última hora de la tarde |
| III | Campo 1 | 5 850 m, collado noreste | OSO, la arista | media mañana |
| IV | Campo 2 | 6 500 m, arista noreste | E, el Annapurna sobre el Kali Gandaki | atardecer |
| V | Campo 3 | 7 300 m, arista noreste | NE, el Tukuche Peak y el Mustang | medianoche, luna |
| VI | Cumbre | arista cimera, a 220 m de la cima | ONO, los Dhaulagiri II–VI | media mañana |
| VII | Thak Khola (nueva) | 2 550 m, lecho del Kali Gandaki en Larjung | ONO, la cara este | mañana |
| VIII | La ruta normal (nueva) | 11 500 m al noreste | SO, la ruta entera | mañana |

## Regenerar

```bash
cd codigo
python3 -m pip install -r requirements.txt
python3 descargar_dem.py                                   # relieve Copernicus (~460 MB, AWS, sin cuenta)
python3 generar.py web 5120 2880                           # las ocho láminas (unos 6 min cada una con 4 núcleos)
python3 herramientas/exportar.py salida ../laminas         # WebP -h/-g
python3 herramientas/proyectar.py ../datos/proyecciones.json
```

`codigo/LEEME.md` explica cada paso. Las plantillas de los letreros se regeneran desde
`identidad/codigo/`.

## Procedencia de los datos

| Dato | Fuente |
|---|---|
| Relieve, cotas, distancias, siluetas y ocultaciones | Copernicus DEM GLO-30 y GLO-90 (AWS Open Data), trazado con la cámara de cada lámina |
| Alturas oficiales de las cimas | listas estándar (Dhaulagiri I 8 167 m; el GLO-30 da 8 136 m y se corrige) |
| Collado noreste (5 850 m), arista, cascada, campo base (4 654 m en el DEM) | medidos sobre el GLO-30 con `codigo/herramientas/campos.py` |
| Campos 2 y 3 | situados sobre la arista por su cota habitual (~6 500 y ~7 300 m); margen de 200 a 300 m |
| Etimología (*dhavala* + *giri*) | [Britannica](https://www.britannica.com/place/Dhaulagiri), [Wikipedia](https://en.wikipedia.org/wiki/Dhaulagiri), diccionario Monier-Williams |
| 1808–1838, la más alta del mundo; Webb en 1809 | [Wikipedia](https://en.wikipedia.org/wiki/Dhaulagiri), [Nepal Tourism Board](https://ntb.gov.np/dhaulagiri) |
| 1950, Herzog; 1953–1959, seis intentos; 1959, Moravec | [Explorersweb](https://explorersweb.com/dhaulagiri-past-successes-failures/), [Wikipedia](https://en.wikipedia.org/wiki/Dhaulagiri) |
| 1960: cordada de cumbre, Max Eiselin, sin oxígeno, Vaucher y Weber | [Himalayan Journal 22](https://himalayanclub.org/hj/22/6/dhaulagiri-the-white-mountain-a-chronicle-of-the-1960-expedition/), [Guinness](https://www.guinnessworldrecords.com/world-records/first-ascent-of-dhaulagiri-i), [Explorersweb](https://explorersweb.com/how-the-first-ascent-of-dhaulagiri-happened-thanks-to-a-small-doomed-aircraft-called-the-yeti/) |
| El «Yeti» (PC-6 HB-FAN): aterrizaje del 3 de abril y accidente del 5 de mayo de 1960 en el Dhampus Pass | [Himalayan Journal 22](https://himalayanclub.org/hj/22/6/dhaulagiri-the-white-mountain-a-chronicle-of-the-1960-expedition/), [Aviation Safety Network](https://aviation-safety.net/wikibase/28757), [Nepali Times](https://archive.nepalitimes.com/news.php?id=8840) |
| 1969, alud en la arista sureste (Boyd Everett) | [Himalayan Journal 29](https://himalayanclub.org/hj/29/20/the-american-dhaulagiri-expedition-1969/), [Wikipedia](https://en.wikipedia.org/wiki/Dhaulagiri) |
| 1985, invernal de Kukuczka y Czok por la arista noreste | [American Alpine Journal](https://publications.americanalpineclub.org/articles/12198529302/Asia-Nepal-Dhaulagiri-Winter-Ascent) y su [corrección](https://publications.americanalpineclub.org/articles/12198624605/Asia-Nepal-Dhaulagiri-Winter-Ascent-January-1985-Correction) |
| Thasang, la sal del Tíbet, Tukuche y las aduanas thakalis | [Encyclopedia.com: Thakali](https://www.encyclopedia.com/humanities/encyclopedias-almanacs-transcripts-and-maps/thakali), [Wikipedia: ruta de la sal](https://en.wikipedia.org/wiki/Tibet%E2%80%93Nepal_salt_trade_route) |
| Marpha: granja de frutales de 1966 y su brandy | [Wikipedia: Marpha brandy](https://en.wikipedia.org/wiki/Marpha_brandy), [Kathmandu Post](https://kathmandupost.com/money/2019/08/19/the-art-of-making-and-drinking-marpha-brandy) |
| Shaligram y el desfiladero del Kali Gandaki | [Wikipedia: Kali Gandaki Gorge](https://en.wikipedia.org/wiki/Kali_Gandaki_Gorge), [Wikipedia: Shaligram](https://en.wikipedia.org/wiki/Shaligram) |
| Magares en el Myagdi (censo de 2021) | [Wikipedia: Myagdi District](https://en.wikipedia.org/wiki/Myagdi_District) |
| Vuelta al Dhaulagiri: Darbang, campo base italiano, French Pass (5 360 m), Hidden Valley, Dhampus Pass, Marpha | guías de trekking ([Mountain IQ](https://www.mountainiq.com/guides/trekking-in-nepal/routes/dhaulagiri-circuit-trek/), [The Longest Way Home](https://www.thelongestwayhome.com/travel-resources/trekking/dhaulagiri-circuit-trek.html)) |

**Por verificar (marcado con † en la web):**
- que la cascada de hielo sea el tramo más expuesto a los aludes de la cara norte;
- que la cresta cimera tenga varias gibas y la cima verdadera sea la más alta.

**Cifras de ancho:** el porcentaje exacto de magares en el Myagdi varía entre fuentes (35 a 39 %); la
web dice «más de un tercio».

## Atribuciones

- Relieve: Copernicus DEM GLO-30 y GLO-90 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
- Fuentes: Yatra One, Martel y Kalam (SIL Open Font License 1.1), servidas desde `fuentes/`.
- Las grafías en devanagari (धौलागिरि, नमस्ते, थाक खोला) son decorativas. Conviene que las revise
  alguien que lea nepalí.
