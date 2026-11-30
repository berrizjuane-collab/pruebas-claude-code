# Cho Oyu · identidad (etapa 2: propuestas)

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
