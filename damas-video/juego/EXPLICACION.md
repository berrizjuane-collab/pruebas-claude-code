# Informe: Damas españolas

Texto listo para pasarlo al informe escrito. Las capturas de pantalla,
los nombres y las consultas a inteligencia artificial se completan
en el grupo: el esquema pide esos datos de cada quien.

## 1. Portada

Universidad Católica Andrés Bello
Programación Estructurada

Proyecto: Damas españolas en lenguaje C

Enunciado: juego de consola para dos jugadores humanos, en un solo
archivo, con menú, colores, matriz, funciones y las reglas de las
damas españolas.

Integrantes:
- Nombre y apellido: _______________  Cédula: _______________
- Nombre y apellido: _______________  Cédula: _______________
- Nombre y apellido: _______________  Cédula: _______________

## 2. Introducción y enunciado

El programa es una partida de damas españolas entre el Jugador 1
(blancas) y el Jugador 2 (negras). Los dos son personas. No hay
computadora jugando.

Al abrir el programa se ve un menú con dos opciones: `1. Jugar Damas`
y `2. Salir`. Si la opción no es válida, se avisa y se vuelve a
preguntar.

El tablero es de 8 por 8. Las filas se numeran del 1 al 8 y las
columnas van de la A a la H. Hay 12 fichas por jugador, en las
casillas oscuras de las tres primeras filas de cada extremo. En este
programa a1 es oscura. El Jugador 1 sube (de la fila 1 hacia la 8) y
el Jugador 2 baja.

Un peón camina una casilla en diagonal hacia adelante y solo captura
hacia adelante. Si existe una captura, hay que hacerla. Si la misma
ficha puede seguir comiendo, el turno no cambia. La ficha comida se
marca para no saltarla dos veces en el mismo turno y se retira cuando
la cadena termina. Un peón que acaba en la última fila se corona y
pasa a ser dama (`B` o `N`). Esa coronación cierra el turno.

La dama se mueve cualquier número de casillas en las cuatro diagonales.
Puede capturar a distancia: si en su diagonal hay una sola ficha
enemiga y detrás hay casillas vacías, aterriza en cualquiera de esas
casillas. No salta fichas propias ni dos enemigas.

Gana quien capture todas las fichas del otro, o quien lo deje sin
ninguna jugada legal. El programa anuncia el ganador y regresa al menú.

El código completo está en `damas.c`. Abajo se explica cada parte,
en el orden del esquema del proyecto: librerías, funciones estáticas
y dinámicas, ciclos, `ctype.h`, menú y colores.

## 3. Librerías y por qué

Se usa `#include <stdio.h>` porque es la librería de entrada y salida
del lenguaje C. De ahí salen `printf`, `scanf`, `getchar`, `sprintf`
y `fflush`. Con `printf` se dibuja el menú, el tablero y los mensajes.
Con `scanf("%d", &opcion)` se lee la opción del menú. El `&` de
`scanf` es el uso de dirección que el enunciado sí permite.

Se usa `#include <stdlib.h>` porque ahí está `system`. Con
`system("cls")` se limpia la pantalla en cada menú y en cada tablero.
Con `system("pause")` se espera una tecla después de un error o de
anunciar al ganador. Con `system("color XY")` se cambia el fondo y
el color de las letras, como en la práctica de cambio de color.

Se usa `#include <ctype.h>` porque el esquema pide funciones de
`ctype`. En `tomarCasilla` e `interpretarLinea` se usan `tolower`,
`isalpha` e `isdigit` para aceptar `C3-D4` igual que `c3 d4`, y para
rechazar una columna que no sea letra o una fila que no sea dígito.

Se usa `#include <windows.h>` solo cuando se compila en Windows
(`#ifdef _WIN32`). De ahí salen `SetConsoleTextAttribute`,
`GetStdHandle`, `SetConsoleTitleA` y `SetConsoleOutputCP`. Sirven
para pintar cada casilla de un color distinto y para que la consola
muestre las tildes. El enunciado general pedía no usar `windows.h`;
para este proyecto se pidió usarla, porque el color de cada casilla
no se puede hacer solo con `system("color")`. No se usa `conio.h`.

No se usa `string.h`. Comparar la palabra `salir` se hace mirando
las letras una por una. No se usa `math.h`: el juego no necesita
raíces ni potencias.

Defines del programa:

- `LADO 8`: tamaño del tablero.
- `VACIO 0`, `PEON_BLANCO 1`, `PEON_NEGRO 2`, `DAMA_BLANCA 3`,
  `DAMA_NEGRA 4`: lo que puede haber en una casilla.
- `MARCA 10`: se le suma a una ficha comida durante la cadena.
  Un peón negro marcado vale 12. Al terminar el turno, esa casilla
  pasa a vacía.

## 4. Funciones estáticas y dinámicas

El material de Alviarez y Saad (funciones dinámicas y estáticas)
define así los dos tipos:

- Función estática: lleva la palabra `static`. Su alcance es el
  archivo donde está escrita. No se puede llamar desde otro archivo.
  Ejemplo del material: `static void funcionEstatica() { ... }`.
- Función dinámica: en C no existe con ese nombre. El material la
  explica como un puntero a función, que se asigna en el momento de
  ejecutar. Ejemplo del material:
  `void (*ptrFuncion)(); ptrFuncion = &funcion; (*ptrFuncion)();`.

Este proyecto es un solo archivo y el enunciado prohíbe los punteros
explícitos. Por eso no hay funciones dinámicas: no hay punteros a
funciones, ni tablas de funciones, ni `(*ptrFuncion)()`. Usarlas
obligaría a escribir un puntero, y el enunciado no lo permite.

Sí hay funciones estáticas. Son las ayudas que solo necesita
`damas.c`. Cada una empieza con `static`:

| Función estática | Uso |
| --- | --- |
| `iniciarDirecciones` | Llena dos vectores con las cuatro diagonales |
| `dentro` | Dice si la fila y la columna están en el tablero |
| `casillaOscura` | Dice si la casilla se juega. a1 es oscura |
| `jugadorDe` | Dice si la ficha es del jugador 1 o del 2 |
| `esDama` | Distingue peón y dama |
| `rival` | Una ficha enemiga que todavía no fue comida |
| `tieneCaptura` | Revisa si esa ficha tiene algún salto |
| `esCaptura` | Revisa un salto concreto y guarda la ficha comida |
| `esPaso` | Revisa un paso sin comer |
| `coronar` | Cambia el peón por dama en la última fila |
| `retirarMarcas` | Borra las fichas marcadas al cerrar el turno |
| `contarFichas` | Cuenta las fichas vivas de cada jugador |
| `tomarCasilla` | Pasa una letra y un número a fila y columna |
| `interpretarLinea` | Lee `c3 d4`, `e5` o `salir` |

Las funciones del flujo principal van sin `static`, igual que
`mostrarMenu`, `sumar` o `jugarAdivinanza` en los ejercicios. Son
funciones de usuario normales. No son dinámicas: nadie las llama
por medio de un puntero. Están escritas así para que `main` las use
directo, como en la calculadora:

`cambiarColor`, `colorError`, `colorExito`, `colorNormal`,
`limpiarBuffer`, `pausa`, `leerLinea`, `inicializarTablero`,
`imprimirTablero`, `mostrarMenu`, `existeCapturaObligatoria`,
`puedeSeguirCapturando`, `validarMovimiento`, `verificarGanador`,
`jugar` y `main`.

`validarMovimiento` devuelve un entero: 0 si la jugada no sirve,
1 si fue un paso simple, 2 si hubo captura y la cadena sigue, 3 si
la captura cerró el turno.

## 5. Ciclos

`for`: recorre la matriz. Se usa para vaciar el tablero, colocar las
12 fichas, contar, buscar si alguien puede comer, borrar las marcas
y dibujar cada casilla. También recorre las cuatro diagonales y, en
la dama, las casillas de una diagonal. Es el mismo recorrido de filas
y columnas de los ejercicios de matrices.

`while`: en `limpiarBuffer` lee hasta el Enter, para que una letra no
deje el menú repitiéndose. En `leerLinea` arma el texto de la jugada.
En `jugar` mantiene la partida hasta que hay un ganador o alguien
escribe `salir`. Dentro, si la jugada no sirve, `continue` vuelve a
pedir otra sin cambiar el turno.

`do-while`: en `main` muestra el menú, lee la opción y repite hasta
que eligen 2. Se usa `do-while` y no `while` porque el menú se muestra
al menos una vez, como en el juego de adivinar el número.

No hay recursividad. Buscar una captura es un `for` sobre las
diagonales. El enunciado pide no usar recursividad compleja.

## 6. Funciones de ctype.h

En `tomarCasilla`:

- `tolower` pasa la columna a minúscula. Así `C3` y `c3` son la misma
  casilla.
- `isalpha` comprueba que la columna sea una letra.
- `isdigit` comprueba que la fila sea un dígito.

Si la letra no está entre `a` y `h`, o el número no está entre `1` y
`8`, la jugada se rechaza y se explica el formato. `interpretarLinea`
arma antes una copia sin espacios ni guiones, también con `tolower`.

## 7. Menú y colores

El menú tiene exactamente las dos opciones del enunciado. El `switch`
elige jugar o salir, y el `default` avisa si el número no sirve.
Los comentarios `/* Abre main */`, `/* Abre switch */` y
`/* Cierra switch */` siguen el ejemplo de uso de menú.

Hay dos maneras de pintar, y las dos están en el material del curso.

La primera es `system("color XY")`, de la práctica de cambio de color
con funciones. El primer dígito es el fondo y el segundo es el texto:

| Llamada | Dónde | Qué se ve |
| --- | --- | --- |
| `system("color 1E")` | Menú | Fondo azul, letras amarillas |
| `system("color 1F")` | Tablero | Fondo azul, letras blancas |
| `system("color 4F")` | `colorError` | Fondo rojo, letras blancas |
| `system("color 2F")` | `colorExito` | Fondo verde, letras blancas |
| `system("color 07")` | `colorNormal` | Fondo negro, letras blancas |

`colorError` se usa cuando la opción o la jugada no sirven.
`colorExito` se usa al anunciar al ganador. `colorNormal` se usa al
salir. Son las mismas funciones del ejercicio de la clave.

La segunda es `cambiarColor`, copiada del gusanito del curso:

```c
void cambiarColor(int color) {
    SetConsoleTextAttribute(GetStdHandle(STD_OUTPUT_HANDLE), (WORD)color);
}
```

El número es el mismo código de `system("color")`: fondo por 16, más
el texto. Los textos usan la tabla del gusanito: 7 normal, 9 borde,
10 cabeza, 11 título (cian), 12 comida (rojo), 14 texto (amarillo),
15 blanco.

| Casilla o texto | Número | Qué se ve |
| --- | --- | --- |
| Título del menú | `1 * 16 + 11` | Cian sobre azul |
| Opciones del menú | `1 * 16 + 14` | Amarillo sobre azul (el 1E) |
| Casilla clara | `14 * 16 + 14` | Bloque amarillo, no se juega |
| Casilla oscura vacía | `1 * 16 + 8` | Punto gris sobre azul |
| Peón blanco `b` | `1 * 16 + 15` | Blanco sobre azul (el 1F) |
| Peón negro `n` | `1 * 16 + 14` | Amarillo sobre azul |
| Dama blanca `B` | `1 * 16 + 11` | Cian sobre azul |
| Dama negra `N` y la marca `x` | `1 * 16 + 12` | Rojo sobre azul |

`system("color")` pinta el fondo de toda la ventana. `cambiarColor`
pinta cada casilla. Las dos se necesitan: la primera deja el fondo
azul del menú y del juego, la segunda distingue claras, oscuras y
fichas.

En el material también hay colores ANSI (`\033[31m` y un arreglo de
colores para una pirámide). No se usaron. Ese arreglo es un puntero
a texto, y el enunciado no permite punteros explícitos. Además el
juego es de consola de Windows, que es donde funcionan `system("color")`
y `SetConsoleTextAttribute`.

## 8. La matriz y los vectores

El tablero es `int tablero[8][8]`. La fila 0 del arreglo es la fila 1
del tablero (la de abajo) y la columna 0 es la A. Una casilla es
oscura cuando `(fila + columna) % 2` da 0. Por eso a1, c1, e1 y g1
empiezan con peones blancos, y b8, d8, f8 y h8 empiezan con peones
negros.

Las cuatro diagonales están en dos vectores, `dirFila` y `dirCol`.
Las dos primeras suben (jugador 1). Las dos últimas bajan (jugador 2).
Recorrer un vector con `for` es lo mismo que en los ejercicios de
vectores: un índice de 0 a 3.

El marcador imprime las fichas que quedan y de quién es el turno.
Durante una cadena, la comida se ve como `x` y no cuenta como ficha
viva.

## 9. Código explicado, función por función

`main` prepara la consola, entra en el `do-while` del menú y llama a
`jugar` o termina. Si `scanf` no logra leer un número, `limpiarBuffer`
tira el resto de la línea y la opción se trata como inválida.

`mostrarMenu` limpia la pantalla, pone el color 1E y escribe las dos
opciones. El título va en cian sobre azul.

`jugar` arma el tablero y repite: si no hay una cadena abierta, mira
si el jugador de turno ya perdió. Dibuja el tablero, lee una línea y
la interpreta. `salir` regresa al menú. Una jugada mala llama a
`colorError` y a `pausa`, y no cambia el turno. Si el código que
devuelve `validarMovimiento` es 1 o 3, el turno pasa al otro. Si es 2,
sigue el mismo jugador con la misma ficha.

`inicializarTablero` llena de ceros la matriz y pone peones blancos
en las filas 1 a 3 y peones negros en las filas 6 a 8, solo en
casillas oscuras.

`imprimirTablero` recorre la matriz de la fila 8 hacia la fila 1, para
que las blancas queden abajo, y elige el carácter y el color de cada
casilla.

`existeCapturaObligatoria` recorre las 64 casillas. Si alguna ficha
del jugador tiene un salto, devuelve 1. `validarMovimiento` no acepta
un paso simple mientras esto sea 1.

`puedeSeguirCapturando` hace esa misma revisión para una sola ficha.
Sirve al terminar un salto: si puede seguir, el turno no cambia.

`tieneCaptura` (estática) mira las diagonales. El peón solo mira
hacia adelante y una casilla más allá del vecino. La dama camina la
diagonal: cero o más vacías, una enemiga, y al menos una vacía detrás.

`esCaptura` comprueba el origen y el destino que escribió el jugador.
Tiene que haber exactamente una enemiga en el medio, el destino vacío,
y el peón solo puede hacerlo hacia adelante y a distancia 2. La dama
puede aterrizar en cualquier vacía posterior. La casilla de la comida
queda en `comidaF` y `comidaC`.

`esPaso` es el movimiento sin comer. El peón, una casilla hacia
adelante. La dama, cualquier distancia, con el camino vacío.

`validarMovimiento` junta esas revisiones. Si la jugada es legal,
mueve la ficha. Si comió, suma `MARCA` a la comida. Si la cadena
sigue, lo recuerda en `enCadena`, `cadenaF` y `cadenaC`. Si no sigue,
corona si hace falta y borra las marcas.

`verificarGanador` cuenta las fichas del jugador al que le toca. Si
no le queda ninguna, o si no tiene ni un paso ni una captura, gana
el otro. Se llama al empezar el turno, nunca a la mitad de una cadena.

`coronar` solo cambia un peón que ya está en la última fila. Se llama
cuando el turno va a cerrar. Por eso un peón que corona no sigue
comiendo como dama en el mismo turno.

## 10. Capturas de pantalla que hay que pegar

Compilar en Dev-C++, Code::Blocks o VS Code y fotografiar:

1. El menú, con fondo azul y letras amarillas (color 1E).
2. Una opción inválida, con fondo rojo (color 4F).
3. El tablero inicial: blancas abajo, negras arriba, marcador 12 y 12.
4. Un paso simple, por ejemplo `c3 d4`.
5. Una captura obligatoria rechazada, y después la captura bien hecha.
6. Una cadena: la `x` en la ficha comida y el mensaje de seguir.
7. Una dama (`B` o `N`) y una captura a distancia.
8. El anuncio del ganador, con fondo verde (color 2F), y la vuelta
   al menú.

Cada foto lleva debajo una línea que diga qué se está viendo, como
en el ejercicio de proyecto del curso.

## 11. Qué se aprendió y conclusiones

El programa parte un juego largo en funciones pequeñas. La matriz
guarda el tablero. Los vectores guardan las diagonales. El `do-while`
y el `switch` sostienen el menú. El `for` recorre filas, columnas y
diagonales. El `while` cuida el teclado y la partida.

Las reglas que más cuidan el código son la captura obligatoria, la
cadena con la misma ficha y la dama que come a distancia. Marcar la
comida con `x` permite cumplir la regla de no saltar dos veces la
misma ficha sin borrarla antes de tiempo.

Se aprendió a separar una función estática de una función de usuario,
con la definición del material: `static` limita el alcance al archivo.
Los punteros a funciones, que ese material llama funciones dinámicas,
no entran en este proyecto porque el enunciado prohíbe los punteros
explícitos.

También se aprendió a combinar `system("color")` para el fondo con
`cambiarColor` para cada casilla, usando los mismos números de las
prácticas.

Completar en el grupo, con palabras propias: qué fue lo más difícil
de las reglas y qué cambiarían si volvieran a hacerlo.

## 12. Bibliografía

Libros y páginas, los tres que cita el material de funciones
estáticas y dinámicas:

1. Kernighan, Brian W. y Ritchie, Dennis M. *The C Programming Language*.
2. Prata, Stephen. *C Primer Plus*.
3. Documentación de GCC: https://gcc.gnu.org/onlinedocs/

Material del curso usado para este programa:

- Práctica de cambio de color con funciones: `system("color 1E")`,
  `colorError` con `4F`, `colorExito` con `2F`, `colorNormal` con `07`.
- Juegos del curso (gusanito): `cambiarColor` y los números 7, 9, 10,
  11, 12 y 14.
- Uso de menú: `switch` con los comentarios de abre y cierra.
- Calculadora y adivina el número: menú con `do-while`, `scanf` y
  funciones aparte.
- Vectores y matrices: `for` anidado sobre filas y columnas.
- Alviarez y Saad: definición de función estática y de puntero a
  función.

Consultas a inteligencia artificial. El esquema pide mínimo tres
(por ejemplo Gemini, Perplexity, DeepSeek, Copilot). Cada una se
anota así, con lo que realmente se haya consultado. No se inventan
aquí:

1. Herramienta: _______________
   Página: _______________
   Qué se usó (página y línea, si aplica): _______________
   Prompt, pegado aquí: _______________
2. Herramienta: _______________
   Página: _______________
   Qué se usó: _______________
   Prompt: _______________
3. Herramienta: _______________
   Página: _______________
   Qué se usó: _______________
   Prompt: _______________

El esquema recuerda que el proyecto se evalúa por el aporte del
grupo. La inteligencia artificial es una ayuda y se puede equivocar.
El código que se entrega y se explica es el de `damas.c`.
