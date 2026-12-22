"""guion.py — los tiempos de la película. La música y la pintura leen de aquí, y por eso no pueden desincronizarse.

La unidad es la semicorchea (0,125 s). Cada tramo es una lista de compases y cada compás, un número de semicorcheas:
12, 14, 10, 16… compases que se desplazan. Los del principio crecen y los del final menguan (proceso aditivo y su espejo).
"""
PULSO = 0.125

TRAMOS = [
    # nombre           qué se ve                                              compases (semicorcheas)
    ('lienzo',         'lienzo oscuro, el sol entra, polvo y vapor',          (4, 6, 8, 10, 12, 14, 18)),
    ('pasada 1',       'pinceladas gordas: cielo y montaña',                  (12, 12, 14, 14, 14, 14)),
    ('pasada 2',       'los planos de luz y de sombra',                       (12, 10, 12, 10, 12, 10, 12, 10)),
    ('pasada 3',       'aristas y canales de nieve',                          (16, 14, 16, 14, 14, 14)),
    ('pasada 4',       'más fino, más lento',                                 (10, 12, 10, 12, 10, 12, 10, 12)),
    ('pasada 5',       'el último detalle, casi en silencio',                 (10, 10, 10, 10, 10, 10, 10, 10)),
    ('primer plano',   'bosque, cabaña, hierba, flores y pinos',              (12, 12, 16, 12, 12, 12, 12)),
    ('acabado',        'la tiza, el temblor, la viñeta',                      (14, 14, 14, 14)),
    ('cierre',         'la cámara se aleja; el cuadro junto a la ventana',    (16, 14, 12, 10, 8, 4)),
]
COLA = 1.5                                                # segundos de resonancia después del último compás


def tiempos():
    """→ [(nombre, inicio, fin, [inicios de compás])] en segundos"""
    t, out = 0.0, []
    for nom, _, comp in TRAMOS:
        a, c = t, []
        for n in comp:
            c.append(t)
            t += n * PULSO
        out.append((nom, a, t, c))
    return out


DURACION = tiempos()[-1][2] + COLA

if __name__ == '__main__':
    for nom, a, b, c in tiempos():
        print(f'{a:6.2f} – {b:6.2f} s  {nom}')
    print('total', DURACION, 's ·', round(DURACION * 30), 'fotogramas a 30 fps')
