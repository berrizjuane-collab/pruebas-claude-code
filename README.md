# Pruebas con Claude Code

Colección de proyectos independientes hechos con Claude Code. Ninguno depende de
otro: cada uno tiene su propia carpeta (y, si lo necesita, su propio
`package.json`), y además su propia rama con solo sus archivos y su historia.

## Proyectos en `main`

Cada carpeta es un proyecto completo; entra en ella para instalarlo y ejecutarlo.

| Carpeta | Proyecto | Tecnología | Rama propia |
|---|---|---|---|
| [`neon-wraiths/`](neon-wraiths/) | **NEON WRAITHS**, juego de acción y aventura 2D cenital en la megaciudad cyberpunk Nexus-9 | TypeScript + Vite, Canvas 2D, WebAudio | `juego/neon-wraiths` |
| [`fable-5-1/`](fable-5-1/) | **Fable 5.1**, autorretrato en siete capítulos con constelación en canvas | HTML autocontenido | `web/fable-5-1` |
| [`traza/`](traza/) | **VÉRTICE** (antes TRAZA), calculadora visual de préstamos por el sistema francés para Ingeniería Económica | HTML autocontenido | `web/vertice-calculadora-prestamos` |
| [`calculadora-economica/`](calculadora-economica/) | **Calculadora de Ingeniería Económica** (Unidad II), móvil y sin conexión: factores, VA, VF, PAGO, NPER, TASA (Newton con respaldo de bisección), VNA + año 0, TIR (avisa TIR múltiples), TIRM, TIR incremental, VA (CAUE), costo capitalizado, bonos y conversión de tasas; cada resultado con su fórmula y su equivalente en Excel | HTML autocontenido, un solo archivo | solo en `main` |
| [`traza-promo/`](traza-promo/) | **Spot de TRAZA**, animación promocional de 15 s (MP4 y HTML) | HTML, Playwright, Python y ffmpeg | `web/traza-spot-promocional` |
| [`campos-vectoriales/`](campos-vectoriales/) | **Campos**, laboratorio de campos vectoriales 3D (y dependientes del tiempo desde la 1.1) | TypeScript + Vite + Three.js | `viz/campos-vectoriales-3d-v1.0`, `viz/campos-vectoriales-3d-v1.1` |
| [`nightfall/`](nightfall/) | **NIGHTFALL**, la revista de la noche caraqueña hecha web: mapa neón, locales abiertos en vivo, mezclador y carta para armar la cuenta; con vídeo promocional de 30 s en vertical y horizontal | HTML autocontenido; vídeo con Playwright, ffmpeg y música sintetizada | `claude/webpage-from-pdf-hbv1pk` |
| [`ochomiles/`](ochomiles/) | **14 cumbres. Un horizonte extraordinario.**, película promocional de 180 s sobre los 14 ochomiles generada por código a partir de datos reales (relieve Copernicus, color Sentinel-2), con música original. Entregas en el repositorio: película en 4K y 1080p, máster de archivo, teaser de 30 s (16:9 y 9:16) y tres fijos 4K | Python: render 3D por software (ModernGL), Skia, NumPy y Numba; música con FluidSynth; ffmpeg; vídeos de más de 100 MB en Git LFS | `claude/tender-hopper-1yq8ag` |
| [`sagittarius-a/`](sagittarius-a/) | **SAGITTARIUS A\* — Relativistic Observatory**, simulador del agujero negro del centro galáctico: trazado de rayos en la métrica de Kerr en la GPU, flujo de acreción RIAF, diez objetos arrojables con mareas y cruce del horizonte, perspectivas exterior, del objeto y diagrama, y Research Mode. Física validada con errores medidos | TypeScript + Vite + React, Three.js y GLSL, Web Worker; Vitest y Playwright | `claude/practical-cray-atc5o6` |
| [`video-integral/`](video-integral/) | **Un área, dos mundos**, vídeo didáctico de 1:46 (1080p60) sobre el cambio de variable que lleva $\int_{-\infty}^{0} e^x\sqrt{1+e^x}\,dx$ del mundo exponencial al circular ($e^{x/2}=\tan\theta$): la curva y su cola infinita, el triángulo como puente, y el área rebanada cruzando de un gráfico al otro tira a tira, conservando su área. MP4 y la misma animación en HTML con barra de avance | HTML + Canvas 2D y KaTeX, sin dependencias de red; render con Playwright y ffmpeg | `claude/integral-domain-animation-1nn8dk` |
| [`kangchenjunga/`](kangchenjunga/) | **Kangchenjunga · Cinco tesoros**, web *scrollytelling* donde el scroll es la subida: ocho láminas en pincel seco (dos nuevas, hechas con el mismo motor) con transiciones de pincel en WebGL, nieve procedural, cimas y ruta proyectadas con la cámara de cada lámina, altímetro y textos dentro de pechas tibetanas que nunca se deforman | HTML autocontenido + WebGL; láminas y pechas generadas en Python (NumPy, SciPy, Pillow) | solo en `main` |
| [`cho-oyu/`](cho-oyu/) | **Cho Oyu · la Diosa Turquesa**, décima web *scrollytelling* de los 14 ochomiles: de Tingri a la meseta cimera por el Nangpa La, el paso de la sal, la expedición de 1954 (Tichy, Jöchler y Pasang Dawa Lama) y el horizonte donde aparece el Everest. Ocho láminas a pincel seco sobre el relieve real; capítulos que entran con viento, grieta o con la silueta real del horizonte en WebGL; cimas, campos y ruta proyectados con su visibilidad real; identidad «Meseta» con paquete propio (manual PDF, tokens, plantillas de nieve, turquesa y sal) | HTML + WebGL sin dependencias; láminas y plantillas generadas en Python (NumPy, SciPy, Numba, Pillow) | `web/cho-oyu` |
| [`broad-peak/`](broad-peak/) | **Broad Peak · Cresta Ancha**, web *scrollytelling* donde el scroll es la subida de Concordia (4 600 m) a la cima (8 051 m): ocho láminas en pincel seco (dos nuevas, pintadas con el mismo motor sobre el relieve real) con paralaje de profundidad en WebGL a partir del mapa de distancias del propio render, transiciones de pincel seco, panorama fijado de las tres cumbres, la ruta normal dibujándose sobre la vista aérea con su perfil, altímetro y textos en las placas de hielo de la identidad | HTML autocontenido + WebGL; láminas, profundidad y anclas generadas en Python (NumPy, SciPy, Numba, Pillow) | `claude/awesome-cori-0zu6a9` |
| [`gasherbrum-ii/`](gasherbrum-ii/) | **Gasherbrum II · la caravana**, web *scrollytelling* con la identidad «Caravana», donde el texto viaja en la carga de los porteadores baltis: lona con ojales para el relato, fichas de carga para los datos, fardos de rafia para las hazañas, la tapa de un bidón como altímetro y la morrena del Baltoro como hilo. Ocho láminas en pincel seco reconstruidas a 5 120 px con su propio motor (dos nuevas: la ruta normal entera desde el aire y la caravana bajando por la morrena del Abruzzi), versión vertical para móvil, transiciones de pincel en WebGL, cimas, campos y ruta proyectados con la cámara real de cada lámina, perfil y plano con curvas de nivel del relieve, y la historia de 1856 a la primera invernal de 2011 | HTML autocontenido + WebGL; láminas, plantillas y proyecciones generadas en Python (NumPy, SciPy, Numba, Pillow, scikit-image) | `claude/wizardly-mayer-ug3sbg` |
| [`gasherbrum-i/`](gasherbrum-i/) | **Gasherbrum I · la montaña escondida**, web *scrollytelling* con la identidad «Balti»: ocho láminas en pincel seco (dos nuevas: la ruta completa desde el aire y Concordia, donde el G I queda oculto tras el G V) con transiciones de pincel en WebGL, celosía de Khaplu que se abre al entrar, cimas y ruta proyectadas con la cámara real de cada lámina, perfil y plano con curvas de nivel del relieve, altímetro, historia de 1856 a 2013 y textos dentro de las tallas de nogal | HTML autocontenido + WebGL; láminas, plantillas y proyecciones generadas en Python (NumPy, SciPy, Numba, Pillow, scikit-image) | `claude/nifty-hypatia-qdhuow` |
| [`everest/`](everest/) | **Everest · Chomolungma**, web *scrollytelling* donde la página es el ascenso de 5 150 a 8 848,86 m: ocho láminas pintadas (la VIII, la ruta desde el aire, nueva) con su mapa de profundidad real y transiciones WebGL que revelan de lejos a cerca, paralaje 2.5D, altímetro, rótulos proyectados con la cámara de cada lámina, la ruta del Collado Sur con su perfil y textos en thangkas, khatas y lung ta | HTML autocontenido + WebGL; láminas, profundidades y proyecciones en Python (NumPy, SciPy, Pillow, pyproj) | `claude/dreamy-archimedes-nvmtb7` |
| [`dhaulagiri/`](dhaulagiri/) | **Dhaulagiri I · la montaña blanca**, web *scrollytelling* del alba en Poon Hill al valle del Kali Gandaki, el Myagdi, la ruta normal desde el aire y la cumbre, con la identidad «Thak Khola» (letreros de lodge pintados a mano); ocho láminas a pincel seco sobre el relieve real, paquete de identidad propio | HTML + WebGL sin dependencias; láminas y plantillas en Python | `web/dhaulagiri` |
| [`shishapangma/`](shishapangma/) | **Shishapangma · la cresta sobre los pastos**, web *scrollytelling* desde el Paiku Tso, con el macizo reflejado, hasta las dos cimas: el cambio de lámina es el agua del lago que sube; identidad «Paiku» (tienda negra de los drokpa, hielo del lago, khatas) con paquete propio | HTML + WebGL sin dependencias; láminas y plantillas en Python | `web/shishapangma` |
| [`ochomiles-web/`](ochomiles-web/) | **Los 14 ochomiles**, la antesala de la serie: un mapa del Himalaya y el Karakórum pintado a pincel seco y de noche sobre el relieve real, con las catorce cumbres; al pulsar una explorada se abre su web (Everest, K2, Kangchenjunga, Lhotse, Makalu, Cho Oyu, Dhaulagiri I, Manaslu, Nanga Parbat, Annapurna I, Gasherbrum I, Broad Peak, Gasherbrum II y Shishapangma, todas reunidas aquí: 14 de 14): ya no queda ningún hueco «sin levantar». Lista para desplegar en Vercel | HTML autocontenido; mapa pintado en Python (NumPy, OpenCV, Pillow, pyproj) | solo en `main` |
| [`nanga-parbat-lienzo/`](nanga-parbat-lienzo/) | **El Nanga Parbat en un lienzo** (en curso: bocetos), película corta donde un lienzo, dentro de una cabaña de Fairy Meadows, se pinta trazo a trazo con la cara Raikot. Ya están la ilustración a pincel seco sobre el relieve real, con sus 855 000 trazos grabados en orden, y tres encuadres de la cabaña para elegir | Python: pintor propio (NumPy, Numba), Blender con Cycles, OpenCV; relieve Copernicus y color Sentinel-2 | `claude/beautiful-noether-vu6rkj` |

NEON WRAITHS se publica en GitHub Pages junto con la página de Fable 5.1
(`.github/workflows/deploy.yml`); Pages debe estar activado en
*Settings → Pages → Source: GitHub Actions*.

## Proyectos que viven solo en su rama

Las ramas siguen el esquema `categoría/proyecto`: `juego/`, `viz/` (visualizaciones
y simulaciones) y `web/`.

| Rama | Proyecto |
|---|---|
| `juego/operacion-yggdrasil` | **Operación Yggdrasil**, juego táctico en C++20 + raylib donde el tablero es un Árbol B-4 real |
| `viz/transformaciones-lineales-2d` | **Linear Transformation Lab**, matrices 2×2 deformando el plano, al estilo de 3Blue1Brown |
| `viz/agujero-negro-gargantua-v1` | **Gargantua**, agujero negro interactivo (primera versión) |
| `viz/agujero-negro-gargantua-v2` | **Gargantua**, reconstrucción con geodésicas de Schwarzschild y sistema planetario |
| `viz/jardin-senderos-borges` | **El jardín de senderos que se bifurcan**, el cuento de Borges como DAG hiperbólico |
| `viz/beneath-tierra-reconstruccion` | **BENEATH**, disección cinematográfica de la Tierra (variante: renderer reconstruido) |
| `viz/beneath-tierra-calidad-imagen` | **BENEATH**, la misma pieza (variante: calidad de imagen) |
| `viz/estrella-neutrones-observatorio` | **Neutron Star Observatory**, púlsar 3D con física y panel de instrumentos |
| `viz/estrella-neutrones-cinematica` | **Neutron Star**, versión cinemática construida sobre la anterior |
| `viz/metro-tokio-grafos-3d` | **Tokyo Metro — Graph Control**, la red completa en 3D con Dijkstra, Prim y Kruskal paso a paso |
| `viz/biblioteca-teseracto-4d` | **Biblioteca Tesseráctica**, el teseracto de *Interstellar* con proyección 4D real |
| `web/invar-ciberseguridad` | **INVAR**, sitio one-page de ciberseguridad con scroll narrativo |
| `web/moises-carrero-landing` | **Moisés Carrero**, landing de powerlifting y coaching online |
| `web/moises-carrero-standalone` | **Moisés Carrero**, rediseño en un único archivo |
