# Cho Oyu · identidad

**Elegida: «Meseta»** (etapa 2): Unbounded, Literata y Red Hat Mono, con el horizonte real desde la cima como firma.
Tokens en `tokens.css` y `tokens.json`.

## Etapa 2 · propuestas

Tres identidades, cada una montada sobre una de las láminas elegidas:

| | identidad | mira a | títulos | texto | datos | fondo |
|---|---|---|---|---|---|---|
| I | **Meseta** | la montaña: la meseta cimera, el hielo, el horizonte donde aparece el Everest | Unbounded | Literata | Red Hat Mono | `#0B2621` sombra del hielo |
| II | **Sal y lana** | su gente: Tingri, las caravanas del Nangpa La, los sherpas de Thame | Inknut Antiqua | Gentium Book Plus | Azeret Mono | `#EFD0C6` tierra rosada |
| III | **Gracia de los dioses** | su historia: la expedición de 1954 y el libro de Tichy | Jost | Libre Baskerville | Special Elite | `#EEF0D3` mesa de luz |

- `propuestas/propuestas.html`: la página para elegir (se publica como artifact).
- `codigo/propuestas.py`: genera la página a partir de `propuestas.plantilla.html`, las paletas y los datos.
- `codigo/distancias.py`: comprueba que ninguna paleta repite la serie. Mide la distancia CIEDE2000 de cada
  color al más cercano de los 191 de `serie_colores.json` (los tokens de las nueve webs, de la antesala y de las
  propuestas no elegidas del Dhaulagiri y del Shishapangma) y el contraste WCAG de los pares de texto. Los
  acentos quedan a ΔE ≥ 10 y los neutros a ΔE ≥ 6.
- `codigo/horizonte_cima.py`: calcula sobre el relieve Copernicus el horizonte real visto desde la cima, que es
  la firma de «Meseta» (`horizonte_cima.json`).

Ninguna de las nueve fuentes está entre las 38 de la serie, que están listadas en `codigo/propuestas.py`.

## Etapa 3 · plantillas (propuestas)

Cinco familias de fondos para los bloques de texto, pintadas por código (`codigo/plantillas.py` y
`codigo/materiales.py`: relieve, normales, luz rasante con sombras arrojadas, especular y reflejo de entorno):

| familia | material | para qué | variantes |
|---|---|---|---|
| Sastrugi | la nieve que el viento talla en la meseta cimera | texto largo, capítulos de montaña | meseta, cornisa, costra de viento, penacho |
| Turquesa | la piedra de la Diosa, con matriz en tela de araña | lo esencial: nombre, citas, la cota del momento | tabla, cabujón, teselas, esquirla |
| Costra de sal | la sal de los lagos de la meseta, mercancía del Nangpa La | datos, cifras, cronologías | salar, ladrillo, veta, terrón |
| Tapial de Tingri | tierra apisonada, cal y la banda roja de tamarisco | los capítulos de la gente | muro, cal, penbé, ventana |
| Plata repujada | el gau de los viajeros y el melong | una pieza preciosa: la cumbre | gau, melong, lámina, chapa |

Sistema recomendado: sastrugi + turquesa + costra de sal; el tapial como alternativa para Tingri y el Nangpa La; la
plata, solo para el gau de la cumbre. `propuestas/plantillas_bocetos.html` (artifact) trae los bocetos, las demos
de movimiento (luz rasante en vivo, la costra que se cuartea, el apisonado, el melong) y el reparto por capítulos.

    cd codigo && python3 plantillas.py && python3 grietas.py > ../propuestas/recursos/grietas.json && python3 bocetos.py
