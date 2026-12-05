# Damas españolas

Juego de consola para dos jugadores (Jugador 1 contra Jugador 2).
Está en un solo archivo, `damas.c`, para compilar con GCC o MinGW en
Dev-C++, Code::Blocks o Visual Studio Code.

## Cómo compilarlo

En una terminal, dentro de la carpeta del proyecto:

```text
gcc -Wall -std=c99 damas.c -o damas.exe
```

En Dev-C++ o Code::Blocks: crear un proyecto de consola en C, agregar
`damas.c` y compilar. El compilador debe ser MinGW (GCC).

En Visual Studio Code con MinGW, la misma orden de arriba sirve en la
terminal integrada.

Para correr las pruebas de las reglas (no abre el juego):

```text
gcc -Wall -std=c99 -DMODO_PRUEBA damas.c -o pruebas
```

## Cómo jugar

Al abrir el programa aparece el menú:

1. Jugar Damas
2. Salir

Si se escribe una letra o un número que no es 1 ni 2, el programa avisa
y vuelve a preguntar. No se queda en un ciclo.

En el tablero, las filas van del 1 al 8 y las columnas de la A a la H.
La fila 1 es la de abajo. El Jugador 1 (blancas) sube. El Jugador 2
(negras) baja.

| Ficha | Significado |
| --- | --- |
| `b` | peón blanco |
| `B` | dama blanca |
| `n` | peón negro |
| `N` | dama negra |
| `.` | casilla oscura vacía (ahí se juega) |
| espacio en claro | casilla clara (no se juega) |
| `x` | ficha comida en este turno, todavía marcada |

Una jugada se escribe con origen y destino, por ejemplo `c3 d4`.
También sirve `C3-D4`. En una cadena de capturas basta el destino,
por ejemplo `e5`. La palabra `salir` vuelve al menú.

## Reglas que aplica el programa

- 12 fichas por jugador, en las casillas oscuras de las tres primeras
  filas de cada extremo. a1 es oscura.
- El peón camina una casilla en diagonal hacia adelante. Solo captura
  hacia adelante.
- Si hay una captura, es obligatorio capturar. Si después la misma
  ficha puede seguir comiendo, el turno no cambia.
- La ficha comida se marca con `x` hasta que termina la cadena, para
  no saltarla dos veces. Después se quita del tablero.
- Un peón que termina el movimiento en la última fila se convierte en
  dama (`B` o `N`). Esa coronación cierra el turno.
- La dama camina cualquier cantidad de casillas en las cuatro
  diagonales. Captura a distancia y puede caer en cualquiera de las
  casillas vacías que hay detrás de la ficha enemiga. No salta fichas
  propias ni dos enemigas.
- Gana quien capture todas las fichas del otro, o quien deje al otro
  sin ninguna jugada legal. El programa anuncia el ganador y regresa
  al menú.

## Funciones

Las de la partida, escritas como en la calculadora y en el menú de
los ejercicios (sin la palabra `static`):

| Función | Para qué |
| --- | --- |
| `cambiarColor` | Cambia el color de lo que se imprime después |
| `colorError` | Fondo rojo y texto blanco |
| `colorExito` | Fondo verde y texto blanco |
| `colorNormal` | Fondo negro y texto blanco |
| `limpiarBuffer` | Vacía el teclado |
| `inicializarTablero` | Arma la posición inicial |
| `imprimirTablero` | Dibuja el tablero y el marcador |
| `mostrarMenu` | Muestra las dos opciones |
| `existeCapturaObligatoria` | Revisa si alguien puede comer |
| `puedeSeguirCapturando` | Revisa si esa ficha puede seguir comiendo |
| `validarMovimiento` | Acepta o rechaza la jugada |
| `verificarGanador` | Dice si la partida ya terminó |
| `jugar` | Una partida completa |
| `main` | El menú, hasta que eligen salir |

Las ayudas internas llevan `static`. Solo se pueden usar dentro de
`damas.c`. El detalle está en `EXPLICACION.md`.
