# Cho Oyu · 8 188 m

Décima web de la serie de los 14 ochomiles (`ochomiles-web/`). Es la Diosa Turquesa de la frontera entre el
Khumbu y el Tíbet, y la montaña del Nangpa La, el paso de las caravanas de sal y lana entre Tingri y los
sherpas de Thame. La primera ascensión fue el 19 de octubre de 1954: Herbert Tichy, Sepp Jöchler y Pasang
Dawa Lama, sin oxígeno, por la arista noroeste.

La web se hace por etapas, y en cada una se eligen opciones antes de seguir:

| etapa | qué | estado |
|---|---|---|
| 1 | Láminas a pincel seco sobre el relieve real, con código de reconstrucción | **hecha, a elegir** |
| 2 | Tres identidades (la montaña, su gente, su historia): fuentes y paletas | pendiente |
| 3 | Familias de plantillas de la identidad elegida, con bocetos | pendiente |
| 4 | Paquete de identidad: manual PDF, tokens, plantillas WebP, fuentes, zip | pendiente |
| 5 | La web *scrollytelling*, copia en `ochomiles-web/cho-oyu/` | pendiente |

## Etapa 1 · láminas

Siete láminas en el orden de la subida, a 5120 × 2880, y una octava solo para la web:

| # | lámina | cámara | luz |
|---|---|---|---|
| I | El Cho Oyu desde Tingri | 4 390 m, el cerro del viejo dzong, mirando al sur | tarde |
| II | Nangpa La | 5 930 m, sobre el collado, mirando al este | alba, a contraluz |
| III | Campo Base Avanzado | 5 660 m, en la morrena | tarde |
| IV | Campo 1 | 6 400 m, hombro de la arista noroeste | última luz |
| V | Campo 2 | 7 120 m, mirando al oeste: la sombra del Cho Oyu y el Shishapangma | alba |
| VI | Campo 3 | 7 450 m, bajo la banda amarilla | medianoche, luna |
| VII | Cumbre | 8 188 m, mirando al Everest y al Lhotse | media mañana |
| VIII | La ruta normal desde el aire (web) | 9 800 m al oeste-noroeste | tarde |

La II y la IV tienen además una variante de luz (media tarde y tarde) para elegir.

- `Cho_Oyu_laminas.zip`: el PDF con las siete láminas a resolución completa y el código de reconstrucción.
- `vista_previa/`:
  - JPEG de 1600 px de las ocho láminas y de las dos variantes;
  - la hoja de contacto;
  - `laminas.html`, la página para elegir.
- `codigo/`: el motor (relieve Copernicus GLO-30/90, sombreado, pincel, utilería). `codigo/LEEME.md` explica
  cómo rehacerlo todo, a cualquier resolución, y la fidelidad topográfica: campos medidos sobre el relieve y
  ocultaciones reales.
- `datos/investigacion.md`: las notas de investigación con sus fuentes.
