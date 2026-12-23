"""guion.py — los tiempos de la pieza. Música, pintura y textos leen de aquí: por eso no pueden desincronizarse.

Compás de 6/8 (una canción de cuna) a 2,4 s: 72 fotogramas a 30 fps, 12 por corchea. 37 compases + cola = 90,0 s.
Cada texto lleva su segundo de entrada y de salida, contados desde el principio de la escena.
"""
FPS = 30
CORCHEA = 0.4
COMPAS = 6 * CORCHEA
COLA = 1.2

# (clave, compases, qué se pinta, [(entra, sale, texto)])
ESCENAS = [
    ('cuenco', 3, 'Un cucharón de oro llena de arroz un cuenco, grano a grano',
     [(1.2, 3.9, 'anna · alimento'), (2.6, 3.9, 'pūrṇa · llena'), (4.2, 7.0, '«la que está llena de alimento»')]),
    ('montana', 3, 'El montón de arroz crece hasta ser la montaña',
     [(2.4, 7.0, 'अन्नपूर्ण / ANNAPURNA / la diosa de la abundancia / ८०९१ m · NEPAL')]),
    ('rios', 3, 'La nieve baja en cuatro ríos y se vuelve bancales; una mujer trasplanta arroz',
     [(0.8, 3.4, 'Sus nieves alimentan cuatro ríos'), (3.6, 7.0, 'Kali Gandaki · Modi · Seti · Marsyangdi')]),
    ('shiva', 3, 'El verde se retira trazo a trazo; Shiva llega con su cuenco vacío',
     [(0.4, 3.3, 'Cuenta el mito que Parvati desapareció'), (3.5, 6.9, 'Y Shiva tuvo que venir con su cuenco de mendigo')]),
    ('mapas', 2, 'Un mapa que se corrige a sí mismo; las líneas no encajan con la montaña',
     [(0.4, 4.5, '1950 · Mapas equivocados: casi un mes solo en encontrar el camino')]),
    ('cumbre', 3, 'Herzog y Lachenal, los últimos pasos de la cara norte',
     [(0.4, 3.2, '3 de junio · Maurice Herzog y Louis Lachenal'), (3.4, 7.0, '8091 m · El primer ochomil, sin oxígeno embotellado')]),
    ('guantes', 2, 'Dos guantes resbalan ladera abajo; la mano se queda abierta',
     [(0.8, 4.4, 'Cerca de la cima, Herzog perdió los guantes')]),
    ('bajada', 4, 'La ladera se desprende; una grieta azul, dos hombres muy juntos; todo se vuelve blanco',
     [(0.5, 2.3, 'Un alud'), (2.9, 4.75, 'Una noche en una grieta'), (5.3, 7.0, 'La ceguera de la nieve'), (7.2, 9.4, 'El precio: dedos de pies y manos')]),
    ('sur', 2, 'La pared sur, de abajo arriba, en un solo gesto vertical',
     [(0.4, 4.5, '1970 · La cara sur: tres kilómetros de roca y hielo')]),
    ('mujeres', 3, 'Las camisetas tendidas; las mujeres de la expedición, de frente',
     [(0.3, 3.5, '1978 · Una expedición femenina, pagada con camisetas'), (3.7, 7.0, 'Dos de ellas hacen cumbre. Otras dos no vuelven.')]),
    ('invierno', 1, 'La misma arista, en invierno',
     [(0.1, 2.3, '1987 · La primera invernal')]),
    ('cifra', 3, '191 granos de arroz sobre el lienzo; 61 se apagan',
     [(0.4, 3.9, '61 muertes por 191 cumbres hasta 2012'), (4.1, 7.0, '75 por 559 a comienzos de 2025'), (0.4, 7.0, 'Fuente: Himalayan Database')]),
    ('lungta', 2, 'Banderas que se deshilachan ante el Machapuchare, que nadie puede pisar',
     [(0.4, 4.5, 'Que se deshilachen forma parte del rito')]),
    ('cita', 3, 'El Santuario desde el aire es un cuenco: se llena de luz',
     [(0.6, 7.0, '«Hay otros Annapurnas en la vida de los hombres.» / Maurice Herzog')]),
]


def tiempos():
    """→ {clave: (inicio, fin, primer compás)} en segundos"""
    c, out = 0, {}
    for k, n, *_ in ESCENAS:
        out[k] = (round(c * COMPAS, 3), round((c + n) * COMPAS, 3), c)
        c += n
    return out


T = tiempos()
DURACION = round(sum(n for _, n, *_ in ESCENAS) * COMPAS + COLA, 3)


def granos_cifra(semilla=191):
    """la cuenta, grano a grano: 191 caen y 61 se apagan; luego llegan hasta 559 y se apagan 14 más (75).
    → (caen, apagan) en segundos desde el inicio de la escena; apagan es inf en los que siguen encendidos"""
    import numpy as np
    r = np.random.default_rng(semilla)
    curva = lambda n, a, b, p: a + (b - a) * np.sort(r.random(n)) ** p
    caen = np.r_[curva(191, 0.15, 2.30, 0.8), curva(559 - 191, 3.95, 5.60, 0.8)]
    apagan = np.full(559, np.inf)
    apagan[r.permutation(191)[:61]] = r.permutation(curva(61, 2.45, 3.80, 1.0))
    apagan[191 + r.permutation(559 - 191)[:14]] = curva(14, 5.75, 6.55, 1.0)
    return caen, apagan


def lectura():
    """caracteres por segundo de cada texto (por encima de 17 se lee con prisa)"""
    return [(k, t, b - a, len(t.replace(' / ', ' ')) / (b - a)) for k, _, _, ts in ESCENAS for a, b, t in ts]


if __name__ == '__main__':
    for k, (a, b, c) in T.items():
        print(f'{a:5.1f} – {b:5.1f} s  {k}')
    print('total', DURACION, 's ·', round(DURACION * FPS), 'fotogramas')
    for k, t, d, v in lectura():
        print(f'{v:5.1f} car/s  {d:3.1f} s  {k:9s} {t}' + ('   ← rápido' if v > 17 else ''))
