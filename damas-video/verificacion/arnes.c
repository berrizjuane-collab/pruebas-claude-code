/*
 * Arnes de verificacion del video.
 *
 * Incluye ../juego/damas.c TAL CUAL (no se modifica: solo se renombra su
 * main con el preprocesador) y ejecuta ordenes leidas por stdin. Cada
 * jugada pasa por las funciones reales del juego, en el mismo orden que
 * usa jugar(): interpretarLinea -> validarMovimiento -> cambio de turno
 * -> verificarGanador.
 *
 * Ordenes (una por linea):
 *   vaciar                 tablero vacio
 *   inicial                inicializarTablero()
 *   poner <casilla> <b|n|B|N>
 *   turno <1|2>
 *   linea <texto>          lo que el jugador teclea, p. ej. "linea c3 d4"
 *   destinos <casilla> [jugador]   casillas que validarMovimiento acepta
 *   ganador                verificarGanador(turno)
 *
 * Cada orden imprime una linea JSON con el estado resultante.
 */

#define main main_del_juego
#include "../juego/damas.c"
#undef main

#include <string.h>

static int turnoArnes = 1;

static void jsonTexto(const char *s) {
    putchar('"');
    while (*s) {
        if (*s == '"' || *s == '\\') {
            putchar('\\');
        }
        putchar(*s);
        s++;
    }
    putchar('"');
}

static void jsonCasilla(int f, int c) {
    if (f < 0 || c < 0) {
        printf("null");
    } else {
        printf("\"%c%d\"", 'a' + c, f + 1);
    }
}

static void jsonEstado(void) {
    int f;
    int c;

    contarFichas();
    printf("\"tablero\":[");
    for (f = 0; f < LADO; f++) {
        printf("%s[", f ? "," : "");
        for (c = 0; c < LADO; c++) {
            printf("%s%d", c ? "," : "", tablero[f][c]);
        }
        printf("]");
    }
    printf("],\"turno\":%d,\"enCadena\":%d,\"cadena\":", turnoArnes, enCadena);
    if (enCadena) {
        jsonCasilla(cadenaF, cadenaC);
    } else {
        printf("null");
    }
    printf(",\"fichas\":[%d,%d]", fichas1, fichas2);
}

static int leerCasilla(const char *s, int *f, int *c) {
    if (strlen(s) < 2) {
        return 0;
    }
    *c = tolower((unsigned char)s[0]) - 'a';
    *f = s[1] - '1';
    return dentro(*f, *c);
}

static void ordenVaciar(void) {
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
    turnoArnes = 1;
}

/* Copia exacta del cuerpo de una vuelta de jugar(), sin pantalla. */
static void ordenLinea(char *texto) {
    int tipo;
    int codigo;
    int ganador;
    int f1;
    int c1;
    int f2;
    int c2;
    char mensaje[160];

    f1 = c1 = f2 = c2 = -1;
    codigo = 0;
    aviso[0] = '\0';
    tipo = interpretarLinea(texto);
    if (tipo == 2 && !enCadena) {
        sprintf(aviso, "Escriba origen y destino. Ejemplo: c3 d4");
        tipo = 0;
    }
    if (tipo == 1 || tipo == 2) {
        if (tipo == 2) {
            f1 = cadenaF;
            c1 = cadenaC;
        } else {
            f1 = jugadaF1;
            c1 = jugadaC1;
        }
        f2 = jugadaF2;
        c2 = jugadaC2;
        codigo = validarMovimiento(f1, c1, f2, c2, turnoArnes);
    }
    strcpy(mensaje, aviso);
    if (codigo == 1 || codigo == 3) {
        turnoArnes = 3 - turnoArnes;
    }
    ganador = 0;
    if (!enCadena) {
        ganador = verificarGanador(turnoArnes);
    }

    printf("{\"orden\":\"linea\",\"texto\":");
    jsonTexto(texto);
    printf(",\"tipo\":%d,\"codigo\":%d,\"aviso\":", tipo, codigo);
    jsonTexto(mensaje);
    printf(",\"origen\":");
    jsonCasilla(f1, c1);
    printf(",\"destino\":");
    jsonCasilla(f2, c2);
    printf(",\"comida\":");
    if (codigo == 2 || codigo == 3) {
        jsonCasilla(comidaF, comidaC);
    } else {
        printf("null");
    }
    printf(",\"ganador\":%d,", ganador);
    jsonEstado();
    printf("}\n");
}

/* Prueba validarMovimiento contra las 64 casillas y restaura todo. */
static void ordenDestinos(char *resto) {
    int f;
    int c;
    int f2;
    int c2;
    int jugador;
    int primero;
    int copia[LADO][LADO];
    int gEnCadena;
    int gCadenaF;
    int gCadenaC;
    int gComidaF;
    int gComidaC;
    char gAviso[160];
    char casilla[8];

    jugador = turnoArnes;
    casilla[0] = '\0';
    sscanf(resto, "%7s %d", casilla, &jugador);
    if (!leerCasilla(casilla, &f, &c)) {
        printf("{\"orden\":\"destinos\",\"error\":\"casilla\"}\n");
        return;
    }
    memcpy(copia, tablero, sizeof(copia));
    gEnCadena = enCadena;
    gCadenaF = cadenaF;
    gCadenaC = cadenaC;
    gComidaF = comidaF;
    gComidaC = comidaC;
    strcpy(gAviso, aviso);

    printf("{\"orden\":\"destinos\",\"desde\":");
    jsonCasilla(f, c);
    printf(",\"jugador\":%d,\"lista\":[", jugador);
    primero = 1;
    for (f2 = 0; f2 < LADO; f2++) {
        for (c2 = 0; c2 < LADO; c2++) {
            int codigo = validarMovimiento(f, c, f2, c2, jugador);
            if (codigo != 0) {
                printf("%s{\"a\":", primero ? "" : ",");
                jsonCasilla(f2, c2);
                printf(",\"codigo\":%d,\"comida\":", codigo);
                if (codigo == 2 || codigo == 3) {
                    jsonCasilla(comidaF, comidaC);
                } else {
                    printf("null");
                }
                printf("}");
                primero = 0;
            }
            memcpy(tablero, copia, sizeof(copia));
            enCadena = gEnCadena;
            cadenaF = gCadenaF;
            cadenaC = gCadenaC;
            comidaF = gComidaF;
            comidaC = gComidaC;
            strcpy(aviso, gAviso);
        }
    }
    printf("]}\n");
}

int main(void) {
    char linea[200];
    char *texto;
    int f;
    int c;
    size_t n;

    iniciarDirecciones();
    ordenVaciar();
    while (fgets(linea, sizeof(linea), stdin) != NULL) {
        n = strlen(linea);
        while (n > 0 && (linea[n - 1] == '\n' || linea[n - 1] == '\r')) {
            linea[--n] = '\0';
        }
        if (n == 0) {
            continue;
        }
        if (strcmp(linea, "vaciar") == 0) {
            ordenVaciar();
            printf("{\"orden\":\"vaciar\",");
            jsonEstado();
            printf("}\n");
        } else if (strcmp(linea, "inicial") == 0) {
            ordenVaciar();
            inicializarTablero();
            printf("{\"orden\":\"inicial\",");
            jsonEstado();
            printf("}\n");
        } else if (strncmp(linea, "poner ", 6) == 0) {
            char cas[8];
            char ficha;
            int valor;
            sscanf(linea + 6, "%7s %c", cas, &ficha);
            valor = -1;
            if (ficha == 'b') valor = PEON_BLANCO;
            if (ficha == 'n') valor = PEON_NEGRO;
            if (ficha == 'B') valor = DAMA_BLANCA;
            if (ficha == 'N') valor = DAMA_NEGRA;
            if (!leerCasilla(cas, &f, &c) || valor < 0 || !casillaOscura(f, c)) {
                printf("{\"orden\":\"poner\",\"error\":\"%s\"}\n", linea + 6);
            } else {
                tablero[f][c] = valor;
                printf("{\"orden\":\"poner\",\"ok\":1}\n");
            }
        } else if (strncmp(linea, "turno ", 6) == 0) {
            turnoArnes = atoi(linea + 6);
            printf("{\"orden\":\"turno\",\"turno\":%d}\n", turnoArnes);
        } else if (strncmp(linea, "linea ", 6) == 0) {
            texto = linea + 6;
            ordenLinea(texto);
        } else if (strncmp(linea, "destinos ", 9) == 0) {
            ordenDestinos(linea + 9);
        } else if (strcmp(linea, "ganador") == 0) {
            printf("{\"orden\":\"ganador\",\"ganador\":%d,", verificarGanador(turnoArnes));
            jsonEstado();
            printf("}\n");
        } else {
            printf("{\"orden\":\"desconocida\",\"texto\":");
            jsonTexto(linea);
            printf("}\n");
        }
        fflush(stdout);
    }
    return 0;
}
