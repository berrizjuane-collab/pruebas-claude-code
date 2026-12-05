/*
 * Damas espanolas
 * Programacion Estructurada - UCAB
 * Un solo archivo, para dos jugadores humanos.
 *
 * El tablero es una matriz de 8x8. Las fichas van en las casillas
 * oscuras. El jugador 1 (blancas) sube y el jugador 2 (negras) baja.
 *
 * Colores de menu y de fondo: system("color"), con los mismos
 * numeros de la practica (1E, 1F, 4F, 2F y 07).
 * Color de cada casilla: cambiarColor con SetConsoleTextAttribute,
 * como en el gusanito del curso. El numero es fondo * 16 + texto.
 */

#include <stdio.h>
#include <stdlib.h>
#include <ctype.h>

#ifdef _WIN32
#include <windows.h>
#endif

#define LADO 8
#define VACIO 0
#define PEON_BLANCO 1
#define PEON_NEGRO 2
#define DAMA_BLANCA 3
#define DAMA_NEGRA 4
#define MARCA 10

/* Numeros de color de la practica del gusanito. */
#define COLOR_CUERPO 2
#define COLOR_NORMAL 7
#define COLOR_BORDE 9
#define COLOR_CABEZA 10
#define COLOR_TITULO 11
#define COLOR_COMIDA 12
#define COLOR_TEXTO 14
#define COLOR_BLANCO 15

/* El mismo codigo de system("color XY"): el primer digito es el
   fondo y el segundo es el texto. 1E, 1F, etc. */
#define FONDO_AZUL_AMARILLO (1 * 16 + COLOR_TEXTO)
#define FONDO_AZUL_BLANCO (1 * 16 + COLOR_BLANCO)
#define FONDO_AZUL_CIAN (1 * 16 + COLOR_TITULO)
#define FONDO_AZUL_ROJO (1 * 16 + COLOR_COMIDA)
#define FONDO_AZUL_GRIS (1 * 16 + 8)
#define CASILLA_CLARA (COLOR_TEXTO * 16 + COLOR_TEXTO)

int tablero[LADO][LADO];
int dirFila[4];
int dirCol[4];
int turno;
int enCadena;
int cadenaF;
int cadenaC;
int fichas1;
int fichas2;
int comidaF;
int comidaC;
int jugadaF1;
int jugadaC1;
int jugadaF2;
int jugadaC2;
char aviso[160];

/* Prototipos. Las que llevan static solo se usan en este archivo. */
void cambiarColor(int color);
void colorError(void);
void colorExito(void);
void colorNormal(void);
void limpiarBuffer(void);
void pausa(void);
void leerLinea(char destino[], int maximo);
void inicializarTablero(void);
void imprimirTablero(void);
void mostrarMenu(void);
int existeCapturaObligatoria(int jugador);
int puedeSeguirCapturando(int fila, int columna);
int validarMovimiento(int f1, int c1, int f2, int c2, int jugador);
int verificarGanador(int jugador);
void jugar(void);

static void iniciarDirecciones(void);
static int dentro(int f, int c);
static int casillaOscura(int f, int c);
static int jugadorDe(int valor);
static int esDama(int valor);
static int rival(int valor, int jugador);
static int tieneCaptura(int f, int c, int jugador);
static int esCaptura(int f1, int c1, int f2, int c2, int jugador);
static int esPaso(int f1, int c1, int f2, int c2, int jugador);
static void coronar(int f, int c);
static void retirarMarcas(void);
static void contarFichas(void);
static int tomarCasilla(char letra, char numero, int cual);
static int interpretarLinea(char linea[]);

#ifdef MODO_PRUEBA
static int ejecutarPruebas(void);
#endif

/* Cambia el color del texto que se imprime despues.
   Igual que cambiarColor del gusanito: un solo numero. */
void cambiarColor(int color) {
#ifdef _WIN32
    SetConsoleTextAttribute(GetStdHandle(STD_OUTPUT_HANDLE), (WORD)color);
#else
    (void)color;
#endif
}

/* Fondo rojo y texto blanco. system("color 4F"). */
void colorError(void) {
#ifdef _WIN32
    (void)system("color 4F");
#endif
}

/* Fondo verde y texto blanco. system("color 2F"). */
void colorExito(void) {
#ifdef _WIN32
    (void)system("color 2F");
#endif
}

/* Fondo negro y texto blanco. system("color 07"). */
void colorNormal(void) {
#ifdef _WIN32
    (void)system("color 07");
#endif
}

/* Vacia lo que haya quedado en el teclado, para que una letra
   no deje el menu en un ciclo infinito. */
void limpiarBuffer(void) {
    int c;

    c = getchar();
    while (c != '\n' && c != EOF) {
        c = getchar();
    }
}

void pausa(void) {
#ifdef _WIN32
    (void)system("pause");
#else
    printf("Pulse Enter para continuar...");
    limpiarBuffer();
#endif
}

void leerLinea(char destino[], int maximo) {
    int i;
    int ch;

    i = 0;
    ch = getchar();
    while (ch != EOF && ch != '\n') {
        if (i < maximo - 1) {
            destino[i] = (char)ch;
            i = i + 1;
        }
        ch = getchar();
    }
    destino[i] = '\0';
}

/* ----- Funciones estaticas -----
   La palabra static limita la funcion a este archivo.
   El material de funciones estaticas y dinamicas las define asi.
   No hay punteros a funciones: el enunciado no los permite. */

static void iniciarDirecciones(void) {
    /* 0 y 1 suben (jugador 1). 2 y 3 bajan (jugador 2). */
    dirFila[0] = 1;
    dirCol[0] = 1;
    dirFila[1] = 1;
    dirCol[1] = -1;
    dirFila[2] = -1;
    dirCol[2] = 1;
    dirFila[3] = -1;
    dirCol[3] = -1;
}

static int dentro(int f, int c) {
    if (f < 0 || f > 7) {
        return 0;
    }
    if (c < 0 || c > 7) {
        return 0;
    }
    return 1;
}

/* La casilla a1 es oscura. Se juega solo en las oscuras. */
static int casillaOscura(int f, int c) {
    if ((f + c) % 2 == 0) {
        return 1;
    }
    return 0;
}

static int jugadorDe(int valor) {
    int base;

    if (valor >= MARCA) {
        base = valor - MARCA;
    } else {
        base = valor;
    }
    if (base == PEON_BLANCO || base == DAMA_BLANCA) {
        return 1;
    }
    if (base == PEON_NEGRO || base == DAMA_NEGRA) {
        return 2;
    }
    return 0;
}

static int esDama(int valor) {
    int base;

    if (valor >= MARCA) {
        base = valor - MARCA;
    } else {
        base = valor;
    }
    if (base == DAMA_BLANCA || base == DAMA_NEGRA) {
        return 1;
    }
    return 0;
}

/* Una ficha marcada ya fue comida en este turno: no se salta otra vez. */
static int rival(int valor, int jugador) {
    if (valor <= VACIO || valor >= MARCA) {
        return 0;
    }
    if (jugadorDe(valor) == 0) {
        return 0;
    }
    if (jugadorDe(valor) == jugador) {
        return 0;
    }
    return 1;
}

static int tieneCaptura(int f, int c, int jugador) {
    int d;
    int paso;
    int nf;
    int nc;
    int df;
    int dc;
    int vistos;
    int adelante;
    int pieza;

    pieza = tablero[f][c];
    if (jugadorDe(pieza) != jugador || pieza >= MARCA) {
        return 0;
    }
    adelante = 1;
    if (jugador == 2) {
        adelante = -1;
    }

    for (d = 0; d < 4; d++) {
        df = dirFila[d];
        dc = dirCol[d];
        if (esDama(pieza)) {
            vistos = 0;
            for (paso = 1; paso < LADO; paso++) {
                nf = f + df * paso;
                nc = c + dc * paso;
                if (!dentro(nf, nc)) {
                    break;
                }
                if (vistos == 0) {
                    if (tablero[nf][nc] == VACIO) {
                        continue;
                    }
                    if (!rival(tablero[nf][nc], jugador)) {
                        break;
                    }
                    vistos = 1;
                } else {
                    if (tablero[nf][nc] == VACIO) {
                        return 1;
                    }
                    break;
                }
            }
        } else {
            if (df != adelante) {
                continue;
            }
            nf = f + df;
            nc = c + dc;
            if (!dentro(nf, nc) || !dentro(f + 2 * df, c + 2 * dc)) {
                continue;
            }
            if (rival(tablero[nf][nc], jugador) &&
                tablero[f + 2 * df][c + 2 * dc] == VACIO) {
                return 1;
            }
        }
    }
    return 0;
}

static int esCaptura(int f1, int c1, int f2, int c2, int jugador) {
    int df;
    int dc;
    int dist;
    int paso;
    int nf;
    int nc;
    int signoF;
    int signoC;
    int enemigos;
    int pieza;

    if (!dentro(f1, c1) || !dentro(f2, c2)) {
        return 0;
    }
    if (!casillaOscura(f1, c1) || !casillaOscura(f2, c2)) {
        return 0;
    }
    if (tablero[f2][c2] != VACIO) {
        return 0;
    }

    pieza = tablero[f1][c1];
    df = f2 - f1;
    dc = c2 - c1;
    if (df == 0 || dc == 0) {
        return 0;
    }
    if (df > 0) {
        dist = df;
    } else {
        dist = -df;
    }
    if (dc > 0) {
        if (dc != dist) {
            return 0;
        }
    } else if (-dc != dist) {
        return 0;
    }
    if (dist < 2) {
        return 0;
    }
    if (!esDama(pieza)) {
        if (jugador == 1 && df != 2) {
            return 0;
        }
        if (jugador == 2 && df != -2) {
            return 0;
        }
    }

    if (df > 0) {
        signoF = 1;
    } else {
        signoF = -1;
    }
    if (dc > 0) {
        signoC = 1;
    } else {
        signoC = -1;
    }

    enemigos = 0;
    comidaF = -1;
    comidaC = -1;
    for (paso = 1; paso < dist; paso++) {
        nf = f1 + signoF * paso;
        nc = c1 + signoC * paso;
        if (tablero[nf][nc] == VACIO) {
            continue;
        }
        if (rival(tablero[nf][nc], jugador) && enemigos == 0) {
            enemigos = 1;
            comidaF = nf;
            comidaC = nc;
        } else {
            return 0;
        }
    }
    if (enemigos != 1) {
        return 0;
    }
    return 1;
}

static int esPaso(int f1, int c1, int f2, int c2, int jugador) {
    int df;
    int dc;
    int dist;
    int paso;
    int nf;
    int nc;
    int signoF;
    int signoC;
    int pieza;

    if (!dentro(f1, c1) || !dentro(f2, c2)) {
        return 0;
    }
    if (!casillaOscura(f1, c1) || !casillaOscura(f2, c2)) {
        return 0;
    }
    if (tablero[f2][c2] != VACIO) {
        return 0;
    }

    pieza = tablero[f1][c1];
    df = f2 - f1;
    dc = c2 - c1;
    if (df == 0 || dc == 0) {
        return 0;
    }
    if (df > 0) {
        dist = df;
    } else {
        dist = -df;
    }
    if (dc > 0) {
        if (dc != dist) {
            return 0;
        }
    } else if (-dc != dist) {
        return 0;
    }

    if (esDama(pieza)) {
        if (df > 0) {
            signoF = 1;
        } else {
            signoF = -1;
        }
        if (dc > 0) {
            signoC = 1;
        } else {
            signoC = -1;
        }
        for (paso = 1; paso < dist; paso++) {
            nf = f1 + signoF * paso;
            nc = c1 + signoC * paso;
            if (tablero[nf][nc] != VACIO) {
                return 0;
            }
        }
        return 1;
    }

    if (jugador == 1 && df != 1) {
        return 0;
    }
    if (jugador == 2 && df != -1) {
        return 0;
    }
    if (dist != 1) {
        return 0;
    }
    return 1;
}

static void coronar(int f, int c) {
    if (tablero[f][c] == PEON_BLANCO && f == 7) {
        tablero[f][c] = DAMA_BLANCA;
    }
    if (tablero[f][c] == PEON_NEGRO && f == 0) {
        tablero[f][c] = DAMA_NEGRA;
    }
}

static void retirarMarcas(void) {
    int f;
    int c;

    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            if (tablero[f][c] >= MARCA) {
                tablero[f][c] = VACIO;
            }
        }
    }
}

static void contarFichas(void) {
    int f;
    int c;
    int v;

    fichas1 = 0;
    fichas2 = 0;
    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            v = tablero[f][c];
            if (v >= MARCA) {
                continue;
            }
            if (v == PEON_BLANCO || v == DAMA_BLANCA) {
                fichas1 = fichas1 + 1;
            }
            if (v == PEON_NEGRO || v == DAMA_NEGRA) {
                fichas2 = fichas2 + 1;
            }
        }
    }
}

static int tomarCasilla(char letra, char numero, int cual) {
    int f;
    int c;

    letra = (char)tolower((unsigned char)letra);
    if (!isalpha((unsigned char)letra)) {
        return 0;
    }
    if (!isdigit((unsigned char)numero)) {
        return 0;
    }
    c = letra - 'a';
    f = numero - '1';
    if (!dentro(f, c)) {
        return 0;
    }
    if (cual == 1) {
        jugadaF1 = f;
        jugadaC1 = c;
    } else {
        jugadaF2 = f;
        jugadaC2 = c;
    }
    return 1;
}

/* Acepta "c3 d4", "C3-D4" o, en una cadena, solo "e5".
   "salir" vuelve al menu. */
static int interpretarLinea(char linea[]) {
    char compacta[16];
    int i;
    int n;

    n = 0;
    for (i = 0; linea[i] != '\0'; i++) {
        if (linea[i] == ' ' || linea[i] == '-' || linea[i] == '\t') {
            continue;
        }
        if (n < 15) {
            compacta[n] = (char)tolower((unsigned char)linea[i]);
            n = n + 1;
        }
    }
    compacta[n] = '\0';

    if (n == 0) {
        sprintf(aviso, "Escriba una jugada. Ejemplo: c3 d4.");
        return 0;
    }
    if (n == 5 && compacta[0] == 's' && compacta[1] == 'a' &&
        compacta[2] == 'l' && compacta[3] == 'i' && compacta[4] == 'r') {
        return 3;
    }
    if (n == 2) {
        if (!tomarCasilla(compacta[0], compacta[1], 2)) {
            sprintf(aviso, "Jugada no válida. Use columnas a-h y filas 1-8.");
            return 0;
        }
        return 2;
    }
    if (n == 4) {
        if (!tomarCasilla(compacta[0], compacta[1], 1) ||
            !tomarCasilla(compacta[2], compacta[3], 2)) {
            sprintf(aviso, "Jugada no válida. Ejemplo: c3 d4.");
            return 0;
        }
        return 1;
    }
    sprintf(aviso, "Jugada no válida. Ejemplo: c3 d4.");
    return 0;
}

/* ----- Funciones del juego -----
   Van sin static, como mostrarMenu o sumar en la calculadora:
   son las que el programa usa desde main. */

void inicializarTablero(void) {
    int f;
    int c;

    iniciarDirecciones();
    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            tablero[f][c] = VACIO;
            if (casillaOscura(f, c)) {
                if (f <= 2) {
                    tablero[f][c] = PEON_BLANCO;
                }
                if (f >= 5) {
                    tablero[f][c] = PEON_NEGRO;
                }
            }
        }
    }
    enCadena = 0;
    cadenaF = -1;
    cadenaC = -1;
    aviso[0] = '\0';
    contarFichas();
}

int existeCapturaObligatoria(int jugador) {
    int f;
    int c;

    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            if (tablero[f][c] < MARCA && jugadorDe(tablero[f][c]) == jugador) {
                if (tieneCaptura(f, c, jugador)) {
                    return 1;
                }
            }
        }
    }
    return 0;
}

int puedeSeguirCapturando(int fila, int columna) {
    int jugador;

    if (!dentro(fila, columna)) {
        return 0;
    }
    if (tablero[fila][columna] >= MARCA) {
        return 0;
    }
    jugador = jugadorDe(tablero[fila][columna]);
    if (jugador == 0) {
        return 0;
    }
    return tieneCaptura(fila, columna, jugador);
}

/* 0 no es legal. 1 paso simple. 2 captura y la cadena sigue.
   3 captura y el turno termina. */
int validarMovimiento(int f1, int c1, int f2, int c2, int jugador) {
    int pieza;
    int hayCaptura;

    if (!dentro(f1, c1) || !dentro(f2, c2)) {
            sprintf(aviso, "La casilla está fuera del tablero.");
        return 0;
    }
    if (enCadena && (f1 != cadenaF || c1 != cadenaC)) {
        sprintf(aviso, "Debe seguir capturando con la misma ficha.");
        return 0;
    }

    pieza = tablero[f1][c1];
    if (jugadorDe(pieza) != jugador || pieza >= MARCA) {
        sprintf(aviso, "Esa casilla no tiene una ficha suya.");
        return 0;
    }

    if (enCadena) {
        hayCaptura = 1;
    } else {
        hayCaptura = existeCapturaObligatoria(jugador);
    }

    if (hayCaptura) {
        if (!esCaptura(f1, c1, f2, c2, jugador)) {
            if (enCadena || tieneCaptura(f1, c1, jugador)) {
                sprintf(aviso, "Esa captura no es válida.");
            } else {
                sprintf(aviso, "Hay una captura obligatoria. Debe capturar.");
            }
            return 0;
        }
        tablero[f2][c2] = pieza;
        tablero[f1][c1] = VACIO;
        tablero[comidaF][comidaC] = tablero[comidaF][comidaC] + MARCA;
        if (puedeSeguirCapturando(f2, c2)) {
            enCadena = 1;
            cadenaF = f2;
            cadenaC = c2;
            sprintf(aviso, "Captura. Debe seguir con la misma ficha.");
            return 2;
        }
        coronar(f2, c2);
        retirarMarcas();
        enCadena = 0;
        sprintf(aviso, "Captura realizada.");
        return 3;
    }

    if (!esPaso(f1, c1, f2, c2, jugador)) {
        sprintf(aviso, "Ese movimiento no es válido.");
        return 0;
    }
    tablero[f2][c2] = pieza;
    tablero[f1][c1] = VACIO;
    coronar(f2, c2);
    sprintf(aviso, "Movimiento realizado.");
    return 1;
}

/* Devuelve 0 si la partida sigue. Si no, devuelve 1 o 2, el ganador.
   Se llama con el jugador al que le toca mover. */
int verificarGanador(int jugador) {
    int f;
    int c;
    int d;
    int propias;
    int tieneJugada;
    int df;
    int dc;
    int nf;
    int nc;
    int adelante;
    int pieza;

    propias = 0;
    tieneJugada = 0;
    adelante = 1;
    if (jugador == 2) {
        adelante = -1;
    }

    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            pieza = tablero[f][c];
            if (pieza >= MARCA || jugadorDe(pieza) != jugador) {
                continue;
            }
            propias = propias + 1;
            if (tieneCaptura(f, c, jugador)) {
                tieneJugada = 1;
            }
            for (d = 0; d < 4; d++) {
                df = dirFila[d];
                dc = dirCol[d];
                if (!esDama(pieza) && df != adelante) {
                    continue;
                }
                nf = f + df;
                nc = c + dc;
                if (dentro(nf, nc) && tablero[nf][nc] == VACIO) {
                    tieneJugada = 1;
                }
            }
        }
    }

    if (propias == 0 || tieneJugada == 0) {
        if (jugador == 1) {
            return 2;
        }
        return 1;
    }
    return 0;
}

void imprimirTablero(void) {
    int f;
    int c;
    int v;
    int base;

#ifdef _WIN32
    (void)system("cls");
    (void)system("color 1F");
#else
    printf("\n");
#endif

    contarFichas();
    cambiarColor(FONDO_AZUL_BLANCO);
    printf("\n   ");
    for (c = 0; c < LADO; c++) {
        printf(" %c ", 'A' + c);
    }
    printf("\n");

    for (f = LADO - 1; f >= 0; f--) {
        cambiarColor(FONDO_AZUL_BLANCO);
        printf(" %d ", f + 1);
        for (c = 0; c < LADO; c++) {
            if (!casillaOscura(f, c)) {
                cambiarColor(CASILLA_CLARA);
                printf("   ");
            } else {
                v = tablero[f][c];
                if (v >= MARCA) {
                    base = v - MARCA;
                } else {
                    base = v;
                }
                if (v >= MARCA) {
                    cambiarColor(FONDO_AZUL_ROJO);
                    printf(" x ");
                } else if (base == VACIO) {
                    cambiarColor(FONDO_AZUL_GRIS);
                    printf(" . ");
                } else if (base == PEON_BLANCO) {
                    cambiarColor(FONDO_AZUL_BLANCO);
                    printf(" b ");
                } else if (base == PEON_NEGRO) {
                    cambiarColor(FONDO_AZUL_AMARILLO);
                    printf(" n ");
                } else if (base == DAMA_BLANCA) {
                    cambiarColor(FONDO_AZUL_CIAN);
                    printf(" B ");
                } else {
                    cambiarColor(FONDO_AZUL_ROJO);
                    printf(" N ");
                }
            }
        }
        cambiarColor(FONDO_AZUL_BLANCO);
        printf(" %d\n", f + 1);
    }

    cambiarColor(FONDO_AZUL_BLANCO);
    printf("   ");
    for (c = 0; c < LADO; c++) {
        printf(" %c ", 'a' + c);
    }
    printf("\n\n");
    printf("Jugador 1 (blancas b/B): %d fichas\n", fichas1);
    printf("Jugador 2 (negras  n/N): %d fichas\n", fichas2);
    if (turno == 1) {
        printf("Turno: Jugador 1\n\n");
    } else {
        printf("Turno: Jugador 2\n\n");
    }
    printf("Jugada: origen y destino, por ejemplo c3 d4\n");
    printf("En una cadena basta el destino, por ejemplo e5\n");
    printf("salir vuelve al menú\n\n");
}

void mostrarMenu(void) {
#ifdef _WIN32
    (void)system("cls");
    (void)system("color 1E");
#else
    printf("\n");
#endif
    /* Cian sobre azul para el titulo. Amarillo sobre azul para las
       opciones: es el color 1E de la practica. */
    cambiarColor(FONDO_AZUL_CIAN);
    printf("\n==================================\n");
    printf("       DAMAS ESPAÑOLAS\n");
    printf("==================================\n");
    cambiarColor(FONDO_AZUL_AMARILLO);
    printf("1. Jugar Damas\n");
    printf("2. Salir\n\n");
}

void jugar(void) {
    int tipo;
    int codigo;
    int ganador;
    int f1;
    int c1;
    int f2;
    int c2;
    char linea[80];

    inicializarTablero();
    turno = 1;
    enCadena = 0;

    while (1) {
        if (!enCadena) {
            ganador = verificarGanador(turno);
            if (ganador != 0) {
#ifdef _WIN32
                (void)system("cls");
#endif
                colorExito();
                if (ganador == 1) {
                    printf("\nGana el Jugador 1 (blancas).\n\n");
                } else {
                    printf("\nGana el Jugador 2 (negras).\n\n");
                }
                pausa();
                return;
            }
        }

        imprimirTablero();
        if (aviso[0] != '\0') {
            cambiarColor(COLOR_CABEZA);
            printf("%s\n\n", aviso);
            cambiarColor(FONDO_AZUL_BLANCO);
            aviso[0] = '\0';
        }
        if (enCadena) {
            printf("Siga capturando con la ficha %c%d.\n",
                   'a' + cadenaC, cadenaF + 1);
            printf("Destino: ");
        } else if (turno == 1) {
            printf("Jugador 1, jugada: ");
        } else {
            printf("Jugador 2, jugada: ");
        }
        fflush(stdout);
        leerLinea(linea, 80);

        tipo = interpretarLinea(linea);
        if (tipo == 3) {
            return;
        }
        if (tipo == 0) {
            colorError();
            printf("\n%s\n\n", aviso);
            pausa();
            aviso[0] = '\0';
            continue;
        }
        if (tipo == 2) {
            if (!enCadena) {
                colorError();
                printf("\nEscriba origen y destino. Ejemplo: c3 d4\n\n");
                pausa();
                continue;
            }
            f1 = cadenaF;
            c1 = cadenaC;
            f2 = jugadaF2;
            c2 = jugadaC2;
        } else {
            f1 = jugadaF1;
            c1 = jugadaC1;
            f2 = jugadaF2;
            c2 = jugadaC2;
        }

        codigo = validarMovimiento(f1, c1, f2, c2, turno);
        if (codigo == 0) {
            colorError();
            printf("\n%s\n\n", aviso);
            pausa();
            aviso[0] = '\0';
            continue;
        }
        if (codigo == 1 || codigo == 3) {
            turno = 3 - turno;
        }
    }
}

#ifdef MODO_PRUEBA

static int pruebas;
static int fallos;

#define COMPROBAR(condicion)                         \
    do {                                             \
        pruebas = pruebas + 1;                       \
        if (!(condicion)) {                          \
            printf("FALLO %d: %s\n", pruebas, #condicion); \
            fallos = fallos + 1;                     \
        }                                            \
    } while (0)

static void vaciar(void) {
    int f;
    int c;

    iniciarDirecciones();
    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            tablero[f][c] = VACIO;
        }
    }
    enCadena = 0;
    cadenaF = -1;
    cadenaC = -1;
    aviso[0] = '\0';
}

static void poner(char col, char fila, int pieza) {
    tablero[fila - '1'][col - 'a'] = pieza;
}

static int ejecutarPruebas(void) {
    int f;
    int c;
    int oscurasBlancas;
    int oscurasNegras;
    int clarasConFicha;

    pruebas = 0;
    fallos = 0;
    iniciarDirecciones();

    inicializarTablero();
    COMPROBAR(fichas1 == 12);
    COMPROBAR(fichas2 == 12);
    COMPROBAR(tablero[0][0] == PEON_BLANCO);
    COMPROBAR(tablero[0][1] == VACIO);
    COMPROBAR(tablero[0][7] == VACIO);
    COMPROBAR(tablero[2][2] == PEON_BLANCO);
    COMPROBAR(tablero[5][1] == PEON_NEGRO);
    COMPROBAR(tablero[3][3] == VACIO);
    COMPROBAR(casillaOscura(0, 0) == 1);
    COMPROBAR(casillaOscura(0, 1) == 0);
    COMPROBAR(existeCapturaObligatoria(1) == 0);
    COMPROBAR(existeCapturaObligatoria(2) == 0);

    oscurasBlancas = 0;
    oscurasNegras = 0;
    clarasConFicha = 0;
    for (f = 0; f < LADO; f++) {
        for (c = 0; c < LADO; c++) {
            if (tablero[f][c] == VACIO) {
                continue;
            }
            if (!casillaOscura(f, c)) {
                clarasConFicha = clarasConFicha + 1;
            } else if (jugadorDe(tablero[f][c]) == 1) {
                oscurasBlancas = oscurasBlancas + 1;
            } else if (jugadorDe(tablero[f][c]) == 2) {
                oscurasNegras = oscurasNegras + 1;
            }
        }
    }
    COMPROBAR(oscurasBlancas == 12);
    COMPROBAR(oscurasNegras == 12);
    COMPROBAR(clarasConFicha == 0);

    COMPROBAR(validarMovimiento(2, 2, 3, 3, 1) == 1);
    COMPROBAR(tablero[3][3] == PEON_BLANCO);
    COMPROBAR(tablero[2][2] == VACIO);
    COMPROBAR(validarMovimiento(3, 3, 2, 2, 1) == 0);
    COMPROBAR(tablero[3][3] == PEON_BLANCO);

    inicializarTablero();
    COMPROBAR(validarMovimiento(5, 1, 4, 2, 1) == 0);
    COMPROBAR(tablero[5][1] == PEON_NEGRO);
    COMPROBAR(validarMovimiento(2, 2, 4, 4, 1) == 0);
    COMPROBAR(tablero[2][2] == PEON_BLANCO);

    /* Captura obligatoria: el paso simple se rechaza. */
    vaciar();
    poner('c', '3', PEON_BLANCO);
    poner('a', '3', PEON_BLANCO);
    poner('d', '4', PEON_NEGRO);
    COMPROBAR(existeCapturaObligatoria(1) == 1);
    COMPROBAR(puedeSeguirCapturando(2, 2) == 1);
    COMPROBAR(puedeSeguirCapturando(2, 0) == 0);
    COMPROBAR(validarMovimiento(2, 0, 3, 1, 1) == 0);
    COMPROBAR(tablero[2][0] == PEON_BLANCO);
    COMPROBAR(validarMovimiento(2, 2, 4, 4, 1) == 3);
    COMPROBAR(tablero[4][4] == PEON_BLANCO);
    COMPROBAR(tablero[3][3] == VACIO);
    COMPROBAR(enCadena == 0);

    /* El peon no captura hacia atras: d4 no come c3 hacia b2. */
    vaciar();
    poner('d', '4', PEON_BLANCO);
    poner('c', '3', PEON_NEGRO);
    COMPROBAR(validarMovimiento(3, 3, 1, 1, 1) == 0);
    COMPROBAR(tablero[2][2] == PEON_NEGRO);

    /* Cadena de dos capturas con la misma ficha. */
    vaciar();
    poner('a', '3', PEON_BLANCO);
    poner('b', '4', PEON_NEGRO);
    poner('d', '6', PEON_NEGRO);
    COMPROBAR(validarMovimiento(2, 0, 4, 2, 1) == 2);
    COMPROBAR(enCadena == 1);
    COMPROBAR(tablero[3][1] == PEON_NEGRO + MARCA);
    COMPROBAR(tablero[4][2] == PEON_BLANCO);
    COMPROBAR(validarMovimiento(2, 6, 3, 7, 1) == 0);
    COMPROBAR(validarMovimiento(4, 2, 2, 0, 1) == 0);
    COMPROBAR(tablero[3][1] == PEON_NEGRO + MARCA);
    COMPROBAR(validarMovimiento(4, 2, 6, 4, 1) == 3);
    COMPROBAR(tablero[6][4] == PEON_BLANCO);
    COMPROBAR(tablero[3][1] == VACIO);
    COMPROBAR(tablero[5][3] == VACIO);
    COMPROBAR(enCadena == 0);

    /* Cualquier captura vale: no hace falta la mas larga.
       g3 come f4 y termina. e3 puede comer dos veces. */
    vaciar();
    poner('e', '3', PEON_BLANCO);
    poner('d', '4', PEON_NEGRO);
    poner('b', '6', PEON_NEGRO);
    poner('g', '3', PEON_BLANCO);
    poner('f', '4', PEON_NEGRO);
    COMPROBAR(validarMovimiento(2, 6, 4, 4, 1) == 3);
    COMPROBAR(tablero[2][4] == PEON_BLANCO);
    COMPROBAR(tablero[3][3] == PEON_NEGRO);

    vaciar();
    poner('e', '3', PEON_BLANCO);
    poner('d', '4', PEON_NEGRO);
    poner('b', '6', PEON_NEGRO);
    poner('g', '3', PEON_BLANCO);
    poner('f', '4', PEON_NEGRO);
    COMPROBAR(validarMovimiento(2, 4, 4, 2, 1) == 2);

    /* Coronacion en un paso simple. */
    vaciar();
    poner('a', '7', PEON_BLANCO);
    COMPROBAR(validarMovimiento(6, 0, 7, 1, 1) == 1);
    COMPROBAR(tablero[7][1] == DAMA_BLANCA);
    COMPROBAR(tablero[6][0] == VACIO);

    /* La coronacion cierra el turno: la dama nueva no sigue comiendo.
       b6 come c7 y corona en d8. e7 se queda: un peon ya no come atras. */
    vaciar();
    poner('b', '6', PEON_BLANCO);
    poner('c', '7', PEON_NEGRO);
    poner('e', '7', PEON_NEGRO);
    COMPROBAR(validarMovimiento(5, 1, 7, 3, 1) == 3);
    COMPROBAR(tablero[7][3] == DAMA_BLANCA);
    COMPROBAR(tablero[6][4] == PEON_NEGRO);
    COMPROBAR(enCadena == 0);

    /* Dama voladora: aterriza en cualquier casilla detras del enemigo. */
    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('d', '4', PEON_NEGRO);
    COMPROBAR(esCaptura(0, 0, 4, 4, 1) == 1);
    COMPROBAR(esCaptura(0, 0, 5, 5, 1) == 1);
    COMPROBAR(esCaptura(0, 0, 6, 6, 1) == 1);
    COMPROBAR(esCaptura(0, 0, 7, 7, 1) == 1);
    COMPROBAR(esCaptura(0, 0, 2, 2, 1) == 0);
    COMPROBAR(esCaptura(0, 0, 3, 3, 1) == 0);
    COMPROBAR(esCaptura(0, 0, 1, 1, 1) == 0);
    COMPROBAR(validarMovimiento(0, 0, 7, 7, 1) == 3);
    COMPROBAR(tablero[7][7] == DAMA_BLANCA);
    COMPROBAR(tablero[3][3] == VACIO);

    vaciar();
    poner('a', '1', DAMA_BLANCA);
    COMPROBAR(validarMovimiento(0, 0, 3, 3, 1) == 1);
    COMPROBAR(tablero[3][3] == DAMA_BLANCA);

    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('c', '3', PEON_BLANCO);
    COMPROBAR(validarMovimiento(0, 0, 3, 3, 1) == 0);
    COMPROBAR(tablero[0][0] == DAMA_BLANCA);

    /* Dos enemigas seguidas no se saltan en un solo movimiento. */
    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('c', '3', PEON_NEGRO);
    poner('d', '4', PEON_NEGRO);
    COMPROBAR(tieneCaptura(0, 0, 1) == 0);
    COMPROBAR(esCaptura(0, 0, 4, 4, 1) == 0);

    /* Con un hueco, se come la primera y se aterriza antes de la segunda. */
    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('c', '3', PEON_NEGRO);
    poner('e', '5', PEON_NEGRO);
    COMPROBAR(esCaptura(0, 0, 6, 6, 1) == 0);
    COMPROBAR(esCaptura(0, 0, 3, 3, 1) == 1);

    /* Desde e5 la cadena termina. Desde f6 sigue, hasta d8. */
    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('c', '3', PEON_NEGRO);
    poner('e', '7', PEON_NEGRO);
    COMPROBAR(validarMovimiento(0, 0, 4, 4, 1) == 3);
    COMPROBAR(enCadena == 0);
    COMPROBAR(tablero[6][4] == PEON_NEGRO);

    vaciar();
    poner('a', '1', DAMA_BLANCA);
    poner('c', '3', PEON_NEGRO);
    poner('e', '7', PEON_NEGRO);
    COMPROBAR(validarMovimiento(0, 0, 5, 5, 1) == 2);
    COMPROBAR(validarMovimiento(5, 5, 7, 3, 1) == 3);
    COMPROBAR(tablero[7][3] == DAMA_BLANCA);
    COMPROBAR(tablero[6][4] == VACIO);
    COMPROBAR(tablero[2][2] == VACIO);

    /* Jugador 2 baja y solo captura hacia adelante. */
    inicializarTablero();
    COMPROBAR(validarMovimiento(5, 1, 4, 2, 2) == 1);
    COMPROBAR(tablero[4][2] == PEON_NEGRO);

    vaciar();
    poner('d', '6', PEON_NEGRO);
    poner('c', '5', PEON_BLANCO);
    COMPROBAR(validarMovimiento(5, 3, 3, 1, 2) == 3);
    COMPROBAR(tablero[3][1] == PEON_NEGRO);
    COMPROBAR(tablero[4][2] == VACIO);

    vaciar();
    poner('d', '4', PEON_NEGRO);
    poner('c', '5', PEON_BLANCO);
    COMPROBAR(validarMovimiento(3, 3, 5, 1, 2) == 0);
    COMPROBAR(tablero[4][2] == PEON_BLANCO);

    /* Sin fichas, o sin jugada legal, gana el otro. */
    vaciar();
    poner('a', '8', PEON_NEGRO);
    poner('b', '7', PEON_BLANCO);
    poner('c', '6', PEON_BLANCO);
    COMPROBAR(verificarGanador(2) == 1);
    COMPROBAR(verificarGanador(1) == 0);
    COMPROBAR(tablero[7][0] == PEON_NEGRO);

    vaciar();
    poner('c', '3', PEON_BLANCO);
    poner('d', '4', PEON_NEGRO);
    COMPROBAR(validarMovimiento(2, 2, 4, 4, 1) == 3);
    contarFichas();
    COMPROBAR(fichas2 == 0);
    COMPROBAR(verificarGanador(2) == 1);

    /* Entrada: mayusculas, guion, una casilla y la palabra salir. */
    COMPROBAR(interpretarLinea("C3-D4") == 1);
    COMPROBAR(jugadaF1 == 2 && jugadaC1 == 2);
    COMPROBAR(jugadaF2 == 3 && jugadaC2 == 3);
    COMPROBAR(interpretarLinea("c3 d4") == 1);
    COMPROBAR(interpretarLinea("e5") == 2);
    COMPROBAR(jugadaF2 == 4 && jugadaC2 == 4);
    COMPROBAR(interpretarLinea("salir") == 3);
    COMPROBAR(interpretarLinea("SALIR") == 3);
    COMPROBAR(interpretarLinea("") == 0);
    COMPROBAR(interpretarLinea("b9") == 0);
    COMPROBAR(interpretarLinea("i3") == 0);
    COMPROBAR(interpretarLinea("c3 x4") == 0);
    COMPROBAR(interpretarLinea("zz") == 0);

    /* ctype: la columna se pasa a minuscula y se revisa letra y digito. */
    COMPROBAR(interpretarLinea("H8 a1") == 1);
    COMPROBAR(jugadaF1 == 7 && jugadaC1 == 7);
    COMPROBAR(jugadaF2 == 0 && jugadaC2 == 0);

    if (fallos == 0) {
        printf("Pruebas: %d. Fallos: 0.\n", pruebas);
    } else {
        printf("Pruebas: %d. Fallos: %d.\n", pruebas, fallos);
    }
    return fallos;
}

#endif

int main(void)
{ /* Abre main */
#ifdef MODO_PRUEBA
    return ejecutarPruebas();
#else
    int opcion;
    int leyo;

#ifdef _WIN32
    SetConsoleTitleA("Damas Espanolas");
    SetConsoleOutputCP(65001);
#endif
    iniciarDirecciones();
    opcion = 0;

    do {
        mostrarMenu();
        cambiarColor(FONDO_AZUL_AMARILLO);
        printf("Elige una opción: ");
        fflush(stdout);
        leyo = scanf("%d", &opcion);
        limpiarBuffer();
        if (leyo != 1) {
            opcion = 0;
        }

        switch (opcion)
        { /* Abre switch */
        case 1:
            jugar();
            break;
        case 2:
            colorNormal();
            printf("\nGracias por jugar.\n");
            break;
        default:
            colorError();
            printf("\nOpción no válida. Intente de nuevo.\n\n");
            pausa();
            break;
        } /* Cierra switch */
    } while (opcion != 2);

    return 0;
#endif
} /* Cierra main */
