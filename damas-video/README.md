# Damas españolas en C — video de jugabilidad

Video de motion design de **44,6 s** (1920×1080, 60 fps, H.264) que explica cómo se juega
el proyecto *Damas españolas en C* (Programación Estructurada, UCAB). Está pensado para
proyectarse en clase como introducción.

**MP4 final:** [`salida/damas-espanolas.mp4`](salida/damas-espanolas.mp4)

Está hecho con [Remotion](https://www.remotion.dev/) (React → video). Todo el movimiento
es código y no hay ninguna imagen, música ni muestra de sonido con derechos: el tablero,
las fichas y las partículas se dibujan con CSS 3D, y los efectos de sonido se sintetizan
en `scripts/sfx.ts`. La tipografía es JetBrains Mono (licencia libre SIL OFL), incluida en
`public/fuentes/`.

## Volver a renderizar

Requisitos: Node 22 o superior y `gcc` (solo para `npm run verificar`).

```bash
npm install
npm run todo        # verifica contra damas.c, sintetiza el sonido y renderiza
```

Por pasos:

| Comando | Qué hace |
| --- | --- |
| `npm run verificar` | Compila `damas.c` con `-DMODO_PRUEBA`, corre sus pruebas y comprueba cada jugada del video con el propio juego. Regenera `src/datos/partida.json`. |
| `npm run render` | Sintetiza `public/sfx.wav` y renderiza `salida/damas-espanolas.mp4`. |
| `npm run render:mudo` | La misma versión, sin pista de audio. |
| `npm run estudio` | Abre Remotion Studio para ver y ajustar el video en el navegador. |
| `npm run fotogramas -- <carpeta> 5.6 12.6 f1434` | Renderiza fotogramas sueltos a PNG (en segundos, o `fN` para un fotograma exacto). |

El render busca solo el Chrome headless de Playwright en `/opt/pw-browsers`; en otra
máquina, Remotion descarga el suyo o se le indica uno con `REMOTION_CHROME=/ruta/a/chrome`.

## Nombres del equipo

Edita `src/creditos.ts` y vuelve a renderizar:

```ts
export const EQUIPO = ['Integrante 1', 'Integrante 2', 'Integrante 3'];
```

## Escenas

| Tiempo | Escena | Qué se ve |
| --- | --- | --- |
| 0:00 – 0:04,4 | Gancho | Consola negra, se teclea `damas.exe` y el título; el título estalla y se arma el tablero con 12 y 12 fichas. |
| 0:04,4 – 0:09,0 | 01 · El peón | Destinos de c3 (b4 y d4) y la jugada `c3 d4`. |
| 0:09,0 – 0:15,2 | 02 · Captura obligatoria | `a3 b4` rechazado, pantalla roja `system("color 4F")` con el aviso del juego; luego `c3 e5` come d4. |
| 0:15,2 – 0:21,4 | 03 · Cadena | `c1 e3` → `c5` → `e7`: las fichas comidas quedan marcadas con `x` y se retiran al cerrar la cadena; el turno no cambia. |
| 0:21,4 – 0:27,3 | 04 · Coronación | `b6 d8` come c7 y corona; coronar cierra el turno (la nueva dama no sigue comiendo). |
| 0:27,3 – 0:35,6 | 05 · La dama | Las 13 casillas de la dama en d4, `d4 h8`, captura a distancia `h8 b2` y los bloqueos: no salta fichas propias ni dos enemigas seguidas. |
| 0:35,6 – 0:41,1 | 06 · Victoria | `c1 h6` come la última dama negra: pantalla verde `system("color 2F")`, «Gana el Jugador 1 (blancas).» |
| 0:41,1 – 0:44,6 | Cierre | El menú del juego, «Programación Estructurada · UCAB» y el equipo. |

## Cómo se garantiza que las reglas coinciden con el código

- `juego/` contiene `damas.c`, `README.md` y `EXPLICACION.md` **sin modificar**.
- `verificacion/arnes.c` hace `#include "../juego/damas.c"` y expone sus funciones
  (`interpretarLinea`, `validarMovimiento`, `verificarGanador`…) por línea de comandos.
- `src/guion.json` describe cada escena: posición inicial, jugadas tecleadas y lo que el
  video afirma (código de resultado, aviso, ficha comida, casillas válidas, ganador).
- `npm run verificar` ejecuta todo eso con el juego real y falla si algo no coincide.
  Los tableros que dibuja el video salen de esa ejecución (`src/datos/partida.json`), y la
  animación vuelve a comparar su tablero con el de `damas.c` después de cada jugada.

## Estructura

```
juego/                 fuente de verdad (no se toca)
verificacion/          arnés en C y verificador
src/guion.json         jugadas de cada escena
src/linea.ts           línea de tiempo: cámara, fichas, efectos, consola, sonido
src/componentes/       tablero 3D, fichas, efectos, interfaz, pantallas
src/creditos.ts        nombres del equipo
scripts/sfx.ts         sintetizador de efectos de sonido
scripts/fotogramas.ts  fotogramas sueltos para control de calidad
salida/                el MP4
```
