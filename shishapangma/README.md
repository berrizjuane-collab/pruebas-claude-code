# Shishapangma · la cresta sobre los pastos

Web *scrollytelling* sobre el Shishapangma (8 027 m), el único ochomil enteramente tibetano y el último
de los catorce en ser escalado. Es el octavo ochomil de la serie. El scroll es la subida:
- empieza en la orilla del Paiku Tso, a 62 km, con el macizo reflejado en el lago;
- cuenta el nombre, las cifras y la gente de la meseta;
- recorre la ruta normal desde el aire, con su perfil;
- sube campo a campo por la vertiente norte hasta las dos cimas;
- termina con la historia, de 1964 a 2023, y un memorial.

Identidad **Paiku**: la tienda negra de pelo de yak de los drokpa (relato), el hielo del Paiku Tso (datos)
y la seda de las khatas (citas y memoria), con Gloock, Piazzolla y DM Mono. Las siete láminas a pincel
seco están pintadas por código sobre el relieve real.

```bash
cd shishapangma && python3 -m http.server 8000     # http://localhost:8000 (las texturas WebGL no cargan desde file://)
```

Se sirve también en `ochomiles-web/shishapangma/`, enlazada desde la antesala de la serie, y hay una
vista previa publicada como Artifact (`artifact.html`).

## La web

| Capítulo | Lámina | Qué cuenta |
|---|---|---|
| Portada | I Paiku Tso | el nombre reflejado en el agua, que ondula |
| La cresta sobre los pastos | I | el nombre en tibetano (Hagen y Hazod), Gosainthan y Xixabangma, el único ochomil del todo tibetano; las cimas del macizo aparecen una a una |
| En cifras | VII aérea | seis banderas lungta en su cuerda, con cifras que cuentan al aparecer |
| I · El Paiku Tso | I | el lago cerrado, los drokpa y sus tiendas negras, los yaks de las expediciones, lungta y khata |
| II · La ruta normal | VII | la ruta se dibuja con el scroll del campo avanzado a la cima principal, con su perfil sobre el relieve |
| III · Campo Base Avanzado | II | la cara norte, 2 400 m sobre las carpas; ficha de hielo medida en el DEM; el campo base de 1964 |
| IV · Campo 1 | III | el Porong Ri cierra el circo; Kukuczka y Hajzer en 1987 |
| V · Campo 2 | IV | el alba y la sombra de la Tierra; la expedición de Xu Jing en 1964 |
| VI · Campo 3 | V | medianoche, la luna y el Paiku a 60 km; memorial de los aludes de 2023 |
| VII · Cumbre | VI | las dos cimas en una ventana de escarcha; Viesturs, Hawley y la cima verdadera; el Everest en el horizonte |
| Historia | VI | 1964, 1980, 1982, 1987, 1999, 2005, 2016 y 2023; la khata en memoria |
| Las siete láminas | todas | galería |
| Colofón | I | cómo está hecha, atribuciones, datos por verificar |

**Efectos**
- **Escenario:** WebGL fijo. El cambio de lámina es **el lago**: una línea de agua sube por la pantalla
  ligada al scroll. Por encima queda la lámina que se va; por debajo, esa misma lámina reflejada del
  revés (Fresnel: casi espejo junto a la orilla) y, a través del agua, la lámina nueva, ondulada por olas
  con perspectiva que se calman a medida que sube el nivel, con destellos en las crestas y una línea de
  espuma. Encuadre lento (Ken Burns) por capítulo y paralaje con el ratón.
- **Portada:** el nombre se refleja en el agua con un filtro SVG de turbulencia animada.
- **Piezas:** los faldones de tienda cuelgan de su vara y son péndulos amortiguados que se balancean con
  la aceleración del scroll; los paños, el hielo y las khatas llegan con un leve desenfoque.
- **Altímetro:** una mala, el rosario tibetano: cada campo es una cuenta de coral que late al pasarla.
  En móvil va en horizontal, bajo la barra.
- **Rótulos:** las cimas y los campos son etiquetas de khata colgadas de un hilo, en su posición real
  según la cámara de cada lámina. Si no caben por arriba cuelgan por debajo del punto, y nunca se salen
  de la pantalla.
- **Ambiente:** destellos del sol en el lago, nieve en los campos altos y estrellas a medianoche.
- **Barra:** el friso pangden (el delantal a rayas de las mujeres tibetanas) se llena al leer.
- **Adaptación:** respeta `prefers-reduced-motion` (fundido en vez de oleaje), funciona sin WebGL y en
  móvil usa recortes verticales propios de cada lámina.

## Qué hay

| Ruta | Contenido |
|---|---|
| `index.html`, `css/`, `js/` | la web (sin dependencias) |
| `laminas/` | las siete láminas en WebP: `-h` 2560 × 1440, `-v` 1440 × 2880 para móvil y `-g` 1280 × 720 |
| `plantillas/`, `fuentes/`, `css/tokens.css` | las piezas de la identidad, las fuentes OFL y los tokens que usa la web |
| `datos/proyecciones.json` | por lámina y orientación: cimas, campos, rasgos y ruta (u, v, visible) y el perfil |
| `identidad/` | el paquete de identidad Paiku: manual, tokens, plantillas con zona segura, fuentes, muestrario y código (ver su README); `Shishapangma_identidad.zip` lo empaqueta sin las propuestas |
| `artifact.html` | la misma web sin cabecera HTML y con Google Fonts, para publicarla como Artifact (`codigo/herramientas/artifact.py`) |
| `codigo/` | el motor de las láminas, con la escena VII y las herramientas (proyecciones, campos, horizonte, copia) |
| `Shishapangma_laminas.zip` | entrega de la etapa 1: PDF de las seis láminas a 5120 × 2880 y su código de reconstrucción |
| `vista_previa/` | las seis láminas del PDF en JPEG de 1600 px y una hoja de contacto |

### Láminas

| # | Lámina | Desde | Mirando | Luz |
|---|--------|-------|---------|-----|
| I | El macizo desde el Paiku Tso | 4 760 m, península del lago, a 62 km de la cima | SSE | tarde dorada, el macizo reflejado en el lago |
| II | Campo Base Avanzado | 5 620 m, morrena del glaciar Yebokangjal | S, la vertiente norte | tarde, llega la caravana de yaks |
| III | Campo 1 | 6 360 m, repisa sobre el campo de seracs | ONO, el Porong Ri | media mañana |
| IV | Campo 2 | 7 000 m, rellano de la cara noroeste | ONO, el Porong Ri y el Langtang Ri | alba |
| V | Campo 3 | 7 450 m, arista norte | NNO, la meseta y el Paiku Tso | medianoche, luna |
| VI | Cumbre | cima central, 8 008 m | SE, la arista hasta la cima principal; el Everest en el horizonte | primera hora |
| VII | La ruta normal (nueva, solo web) | 11 000 m al NNO | SSE, la ruta entera | tarde |

## Regenerar

```bash
cd codigo
python3 -m pip install -r requirements.txt
python3 descargar_dem.py                                   # relieve Copernicus (~720 MB, AWS, sin cuenta)
python3 generar.py web 5120 2880                           # las siete láminas (4 a 5 min cada una con 4 núcleos)
python3 herramientas/exportar.py salida ../laminas         # WebP -h/-v/-g
python3 herramientas/proyectar.py ../datos/proyecciones.json
cd .. && bash codigo/herramientas/copiar_ochomiles.sh      # copia la web a ochomiles-web/shishapangma/
python3 codigo/herramientas/artifact.py                    # artifact.html
```

`codigo/LEEME.md` explica cada paso y la fidelidad de cada vista. Las plantillas, los tokens y las fuentes
se regeneran desde `identidad/codigo/` (ver `identidad/README.md`).

## Procedencia de los datos

| Dato | Fuente |
|---|---|
| Relieve, cotas, distancias, siluetas y ocultaciones | Copernicus DEM GLO-30 y GLO-90 (AWS Open Data), trazado con la cámara de cada lámina |
| Alturas oficiales: principal 8 027 m, central 8 008 m; Molamenqing 7 703 m, Porong Ri 7 292 m | [Wikipedia: Shishapangma](https://en.wikipedia.org/wiki/Shishapangma), [PeakVisor](https://peakvisor.com/peak/shishapangma.html), [PeakVisor: Porong Ri](https://peakvisor.com/peak/porong-ri.html), [PeakVisor: Molamenqing](https://peakvisor.com/peak/molamenqing.html) (el GLO-30 da la central más alta y se corrige) |
| Campo Base Avanzado (5 618 m en el DEM), glaciar Yebokangjal, campo de seracs, arista cimera, 9,5 km y +2 409 m | medidos sobre el GLO-30 con `codigo/herramientas/campos.py` |
| Campos 1, 2 y 3 | situados sobre la ruta por su cota habitual; margen de 200 a 300 m ([Alan Arnette](https://www.alanarnette.com/climbs/shishapangma.php), [Explorersweb: guía](https://explorersweb.com/shishapangma-a-climbers-guide/)) |
| El nombre: *shisha* + *pangma* según Toni Hagen; la otra lectura de Guntram Hazod; Gosainthan y Xixabangma | [Wikipedia: Shishapangma](https://en.wikipedia.org/wiki/Shishapangma), [Britannica: Xixabangma](https://www.britannica.com/place/Xixabangma) |
| Único ochomil del todo en el Tíbet, a unos 5 km de la frontera | [Britannica: Xixabangma](https://www.britannica.com/place/Xixabangma), [Wikipedia](https://en.wikipedia.org/wiki/Shishapangma) |
| Paiku Tso: lago cerrado a unos 4 590 m entre Nyalam y Gyirong; unos 270 km² (2015), más de 300 en otras medidas | [Wikipedia: Lake Paiku](https://en.wikipedia.org/wiki/Lake_Paiku), [Global Change Research Data Publishing (geodoi)](https://geodoi.ac.cn/WebEn/doi.aspx?Id=1490) |
| Los drokpa y las tiendas negras de pelo de yak; lungta y khata | [Wikipedia: Drokpa](https://en.wikipedia.org/wiki/Drokpa), [Wikipedia: Black tent](https://en.wikipedia.org/wiki/Black_tent), [Wikipedia: Prayer flag](https://en.wikipedia.org/wiki/Prayer_flag), [Wikipedia: Khata](https://en.wikipedia.org/wiki/Khata) |
| Los yaks de las expediciones, del campo base chino (~5 000 m) al avanzado (~5 600 m) | [Alan Arnette](https://www.alanarnette.com/climbs/shishapangma.php), [Explorersweb: guía](https://explorersweb.com/shishapangma-a-climbers-guide/) |
| 1964: expedición china de Xu Jing, cumbre el 2 de mayo, diez alpinistas (seis chinos y cuatro tibetanos); campo base a mediados de marzo | [Explorersweb: historia y rutas](https://explorersweb.com/a-short-history-of-shisha-pangma-and-its-climbing-routes/), [Wikipedia: Xu Jing](https://en.wikipedia.org/wiki/Xu_Jing_(mountaineer)), [Himalayan Journal 63](https://himalayanclub.org/hj/63/14/shishapangma/), [himalaya-info: 1964](https://www.himalaya-info.org/PDF-Dateien/Shisha%20Pangma%201964.pdf) |
| 1980: segunda ascensión, alemana, el 7 de mayo (Dacher, Schaffert, G. Sturm, Zintl) y el 12 (Hupfauer, M. Sturm) | [American Alpine Journal 1981](https://publications.americanalpineclub.org/articles/12198130703) |
| 1982: cara suroeste en estilo alpino (Scott, MacIntyre, Baxter-Jones) | [American Alpine Journal 1983](https://publications.americanalpineclub.org/articles/12198303500/Shishapangmas-Southwest-Face), [Himalayan Journal 40](https://himalayanclub.org/hj/40/5/the-british-xixabangma-shishapangma-expedition-1982/), [Explorersweb](https://explorersweb.com/top-expeditions-1970-2020-3-shishapangma-south-face/) |
| 1987: Kukuczka y Hajzer por la arista oeste, el 18 de septiembre; su decimocuarto ochomil, segundo tras Messner | [American Alpine Journal 1989](https://publications.americanalpineclub.org/articles/12198903100), [Wikipedia: Kukuczka](https://en.wikipedia.org/wiki/Jerzy_Kukuczka) |
| 1993 y 2001: Viesturs, la cima central, Hawley y la vuelta a la principal con Veikka Gustafsson | [Explorersweb: Elizabeth Hawley](https://explorersweb.com/remembering-elizabeth-hawley-the-sherlock-holmes-of-himalayan-summits/), [Wikipedia: Ed Viesturs](https://en.wikipedia.org/wiki/Ed_Viesturs) |
| La cima central no cuenta en la Himalayan Database | [Explorersweb: la polémica de las cimas](https://explorersweb.com/shishapangma-summits-controversy/), [Guinness: true summit](https://www.guinnessworldrecords.com/world-records/746531-first-true-summit-ascent-of-the-8,000ers) |
| 1999: el alud del 5 de octubre (Lowe, Bridges; Anker sobrevive) | [National Geographic](https://www.nationalgeographic.com/adventure/article/alex-lowe-and-david-bridges-bodies-discovered-on-shisha-pangma-16-years-later), [Wikipedia: Alex Lowe](https://en.wikipedia.org/wiki/Alex_Lowe_(mountaineer)) |
| 2005: primera invernal, 14 de enero, Moro y Morawski por la cara sur, sin oxígeno | [Planetmountain](https://www.planetmountain.com/en/news/alpinism/moro-and-morawski-first-winter-ascent-of-shisha-pangma.html), [Guinness](https://www.guinnessworldrecords.com/world-records/385529-first-ascent-of-shisha-pangma-in-winter) |
| 2016: Steck y Göttler encuentran a Lowe y Bridges el 27 de abril, aclimatando para la cara sur | [National Geographic](https://www.nationalgeographic.com/adventure/article/alex-lowe-and-david-bridges-bodies-discovered-on-shisha-pangma-16-years-later), [Time](https://time.com/4313822/climbers-alex-lowe-david-bridges-bodies-himalayas) |
| 2023: los aludes del 7 de octubre (Anna Gutu, Mingmar Sherpa, Gina Marie Rzucidlo, Tenjen Lama Sherpa) | [Explorersweb](https://explorersweb.com/shishpangma-avalanche-two-us-women-dead-missing/), [NBC News](https://www.nbcnews.com/news/world/2-american-women-die-climbing-tibet-peak-rcna119630), [CBS News](https://www.cbsnews.com/amp/news/us-climber-anna-gutu-mingmar-sherpa-dead-2-missing-avalanches-mount-shishapangma-tibet) |

**Por verificar (marcado con † en la web):**
- que la marcha de los yaks del campo base chino al avanzado sea de unos 18 km en un día.

**Cifras de ancho:**
- la fecha de cumbre de 1982 es el 27 de mayo en el informe de Doug Scott en el *American Alpine
  Journal* y el 28 en otras recopilaciones; la web da la del AAJ;
- la superficie del Paiku Tso cambia con los años y con la fuente (de unos 270 a más de 300 km²); la
  web da las dos;
- la cota del Campo 2 varía entre crónicas (6 900 a 7 100 m); la web lo dice.

## Atribuciones

- Relieve: Copernicus DEM GLO-30 y GLO-90 © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH
  2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.
- Fuentes: Gloock, Piazzolla y DM Mono (SIL Open Font License 1.1), servidas desde `fuentes/`.
- Las piezas de la identidad (tienda, hielo, khata, lungta y pangden) están generadas por código en
  `identidad/codigo/`; no copian ningún motivo textil concreto.
