"""Las láminas del Cho Oyu (8 188 m) y su macizo.

Coordenadas locales en metros (x = este, y = norte) con origen en la cima del Cho Oyu según el GLO-30
(terreno.LAT0/LON0).  La ruta normal es la de Tichy, Jöchler y Pasang Dawa Lama en 1954: sube por la
vertiente tibetana desde el campo base avanzado, junto al glaciar que baja del Nangpa La, cruza la
morrena, trepa la pedrera hasta la arista noroeste (C1), supera la barrera de hielo, sube las palas de la
cara noroeste (C2, C3), la banda amarilla y la meseta cimera.  Los campos no tienen coordenadas publicadas
(salvo una lectura GPS del campo base avanzado): están situados sobre el relieve GLO-30 a partir de las
descripciones de la ruta y de sus cotas habituales (herramientas/campos.py), con un margen de unos 200 a
300 m:
  CBA     (-6024, 2599)  ~5 660 m  Campo Base Avanzado, en la morrena, a 177 m de la lectura GPS publicada
  C1      (-3326, 1086)  ~6 400 m  hombro de la arista noroeste, sobre la pedrera
  C2      (-1610,  746)  ~7 120 m  rellano de la cara noroeste, sobre la barrera de hielo
  C3      ( -847,  746)  ~7 450 m  al pie de la banda amarilla
  Cima    (   -2,    5)   8 188 m  cima (máximo del DEM, corregido a su altura)
  Nangpa La (-7114, 1210) ~5 710 m  el collado del glaciar en la frontera (silla del relieve)
  Tingri  (-4934, 53841)  4 348 m  Gangga, el viejo Tingri, en la llanura a 54 km al norte
"""
import math

CAMPOS = {
    'CBA': (-6024.0, 2599.0),
    'C1': (-3326.0, 1086.0),
    'C2': (-1610.0, 746.0),
    'C3': (-847.0, 746.0),
    'Cima': (-2.0, 5.0),
}
NANGPA = (-7114.0, 1210.0)
TINGRI = (-4934.0, 53841.0)
# el cerro del viejo dzong de Tingri, 60 m sobre la llanura y 600 m al sureste de Gangga (máximo del GLO-30,
# 28.5781 N, 86.6153 E, 4 389 m): la lámina se pinta desde lo alto, entre las ruinas
FUERTE = (-4414.0, 53507.0)
# ladera occidental del collado, 1,1 km al noroeste del paso y 220 m sobre él: desde el punto más bajo del
# Nangpa La el hombro occidental del Cho Oyu tapa la cima; desde aquí se ven a la vez el glaciar y la cima
NANGPA_VISTA = (-8000.0, 1900.0)
# del Campo Base Avanzado a la cima (camino de coste mínimo sobre el GLO-30, herramientas/campos.py)
RUTA = [(-6024, 2599), (-5806, 2507), (-5588, 2445), (-5370, 2383), (-5152, 2352), (-4934, 2322), (-4716, 2291),
        (-4498, 2291), (-4280, 2383), (-4062, 2383), (-3844, 2383), (-3626, 2383), (-3463, 2167), (-3517, 1920),
        (-3435, 1673), (-3326, 1426), (-3326, 1179), (-3326, 1086), (-3190, 1117), (-2972, 1179), (-2754, 1148),
        (-2536, 1055), (-2318, 993), (-2155, 777), (-1991, 561), (-1773, 561), (-1610, 746), (-1337, 839),
        (-1119, 839), (-901, 777), (-847, 746), (-683, 746), (-520, 592), (-438, 345), (-438, 98), (-220, -26),
        (-2, 5)]
# sin arista cimera aparte: la meseta cimera es la última rampa de la ruta
ARISTA_CIMERA = [(-2, 5)]


def rel(xy, rumbo, dist, az_rel):
    """Punto a `dist` m de xy en el rumbo de la cámara + az_rel (grados)."""
    a = math.radians(rumbo + az_rel)
    return (xy[0] + dist * math.sin(a), xy[1] + dist * math.cos(a))


TREKKERS = [(214, 104, 38), (64, 112, 168), (196, 58, 44), (92, 140, 70), (226, 196, 70), (120, 96, 150)]
# chubas de los comerciantes: granate, pardo, índigo, piel de oveja
CHUBAS = [(120, 46, 40), (96, 70, 52), (58, 56, 92), (150, 120, 90)]


def caravana(u0, v0, du, dv, n_yaks, mira=1, cada=3, carga='fardo', escala=1.0):
    """Una caravana en fila (en coordenadas de pantalla sobre el terreno): yaks con fardos y, cada `cada`
    yaks, un comerciante a pie.  Los objetos se colocan en el relieve visible en (u, v) y miden lo que
    toque por la distancia."""
    obs = []
    colores = [(46, 38, 36), (62, 48, 42), (38, 32, 30), (74, 58, 48)]
    for k in range(n_yaks):
        u, v = u0 + du * k, v0 + dv * k
        obs.append(dict(tipo='yak', uv=(u, v), mira=mira, carga=carga, color=colores[k % 4],
                        cabeza_blanca=(k % 3 == 1)))
        if k % cada == cada - 1:
            obs.append(dict(tipo='comerciante', uv=(u + du * 0.45, v + dv * 0.45 + 0.004), mira=mira,
                            chuba=CHUBAS[(k // cada) % 4], escala=escala))
    return obs


ESCENAS = {
    'tingri': dict(
        titulo='El Cho Oyu desde Tingri', subtitulo='4 390 m, el cerro del viejo dzong · tarde · mirando al sur',
        texto='Desde las ruinas del dzong de Tingri, en el cerro que se alza 60 m sobre la llanura, el Cho Oyu llena '
              'el horizonte del sur, a 54 km; a la izquierda, el Gyachung Kang. Junto al chorten pasa una caravana de '
              'yaks camino del Nangpa La, el paso de 5 716 m por el que los comerciantes de Tingri bajaban sal y lana '
              'a los sherpas del Khumbu.',
        xy=FUERTE, ojo=2.0, rumbo=171.5, hfov=15.0, cy=0.70, dlod=90000.0, intensidad_luz=1.5, penumbra=0.08,
        sol=(232.0, 28.0), paleta='dorada', cielo='dorada', acabado='dia', cielo_E=7.0, cirros=0.14,
        resplandor=(255, 226, 184), resplandor_k=0.18, bruma_D=130000.0, linea_firn=5600.0, nieve_sesgo=9.0,
        bump_roca=0.5, bruma_valle=0.08,
        objetos=[
            dict(tipo='cresta', textura='morrena', luz=(206, 168, 122), sombra=(98, 78, 82),
                 puntos=[(0.0, 0.80), (0.2, 0.812), (0.45, 0.826), (0.7, 0.832), (0.9, 0.838), (1.0, 0.843)],
                 encima=[dict(tipo='piedras', n=220, caja=(0.0, 1.0, 0.86, 1.0), r=(0.003, 0.011),
                              base=(86, 68, 64), clara=(200, 164, 122)),
                         dict(tipo='ruina', uv=(0.115, 0.84), alto=0.10, alto_m=7.0, largo_m=40.0),
                         dict(tipo='chorten', uv=(0.335, 0.875), alto=0.20, alto_m=6.0),
                         dict(tipo='mastil_banderas', de=(0.235, 0.835, 0.10), a=(0.335, 0.875 - 0.19, 0.0),
                              ancho=0.011),
                         dict(tipo='comerciante', uv=(0.445, 0.925), alto=0.11, mira=1, chuba=(58, 56, 92)),
                         dict(tipo='yak', uv=(0.52, 0.935), alto=0.08, mira=1, carga='fardo', color=(46, 38, 36)),
                         dict(tipo='yak', uv=(0.615, 0.948), alto=0.085, mira=1, carga='fardo', color=(62, 48, 42),
                              cabeza_blanca=True),
                         dict(tipo='yak', uv=(0.71, 0.962), alto=0.09, mira=1, carga='fardo', color=(38, 32, 30)),
                         dict(tipo='comerciante', uv=(0.785, 0.972), alto=0.12, mira=1, chuba=(120, 46, 40))])]),
    'nangpa_la': dict(
        titulo='Nangpa La', subtitulo='5 930 m, sobre el collado · media tarde · al este, el Cho Oyu',
        texto='El Nangpa La, a 5 716 m, es un collado de hielo entre el Tíbet y el valle de Thame: la ruta de las '
              'caravanas de sal, lana y cebada, y la de los sherpas que llegaron del Tíbet hace siglos. Una caravana '
              'baja del paso junto al lhatse; la tarde dora la vertiente noroeste del Cho Oyu.',
        xy=NANGPA_VISTA, ojo=3.0, rumbo=90.0, hfov=62.0, cy=0.74,
        sol=(232.0, 26.0), paleta='dorada', cielo='altura', acabado='dia', cielo_E=34.0, bruma_D=120000.0,
        resplandor=(255, 230, 196), resplandor_k=0.16, linea_firn=5600.0, nieve_sesgo=10.0, cirros=0.18,
        objetos=[
            dict(tipo='cresta', textura='morrena', luz=(200, 176, 150), sombra=(84, 84, 108),
                 puntos=[(0.0, 0.90), (0.12, 0.905), (0.25, 0.915), (0.40, 0.93), (0.52, 0.955), (0.60, 0.99),
                         (0.63, 1.03)],
                 encima=[dict(tipo='piedras', n=220, caja=(0.0, 0.62, 0.92, 1.0), r=(0.003, 0.013),
                              base=(62, 58, 66), clara=(190, 170, 146)),
                         dict(tipo='lhatse', uv=(0.08, 0.935), alto=0.16, alto_m=1.6, mastil_m=4.2,
                              abanico=[(0.0, 0.89), (0.22, 0.925)], ancho_banderas=0.012),
                         dict(tipo='yak', uv=(0.26, 0.952), alto=0.07, mira=1, carga='fardo', color=(46, 38, 36)),
                         dict(tipo='yak', uv=(0.335, 0.962), alto=0.075, mira=1, carga='fardo', color=(62, 48, 42),
                              cabeza_blanca=True),
                         dict(tipo='comerciante', uv=(0.395, 0.975), alto=0.10, mira=1, chuba=(96, 70, 52)),
                         dict(tipo='yak', uv=(0.45, 0.982), alto=0.08, mira=1, carga='fardo', color=(38, 32, 30)),
                         dict(tipo='comerciante', uv=(0.525, 0.995), alto=0.11, mira=1, chuba=(150, 120, 90))])]),
    'campo_base': dict(
        titulo='Campo Base Avanzado', subtitulo='5 660 m · tarde · al sureste, la cara noroeste',
        texto='El Campo Base Avanzado, en la morrena junto al glaciar que baja del Nangpa La. Al sureste, a 6,5 km '
              'y 2 500 m más arriba, la cara noroeste del Cho Oyu: la arista del Campo 1, la barrera de hielo, las '
              'palas del Campo 2 y el Campo 3, la banda amarilla y la meseta cimera. En el altar de la puja arde '
              'el enebro; los yaks acaban de subir las cargas.',
        xy=CAMPOS['CBA'], ojo=1.7, rumbo=112.0, hfov=56.0, cy=0.85,
        sol=(236.0, 24.0), paleta='dorada', cielo='altura', acabado='dia', cielo_E=36.0, bruma_D=120000.0,
        resplandor=(255, 230, 196), resplandor_k=0.18, linea_firn=5700.0, nieve_sesgo=9.0, textura_d=260.0,
        cirros=0.20, objetos=[dict(tipo='cresta', textura='morrena', luz=(176, 150, 128), sombra=(70, 70, 92),
                      puntos=[(0.0, 0.86), (0.15, 0.866), (0.35, 0.874), (0.55, 0.878), (0.75, 0.871), (1.0, 0.864)],
                      encima=[dict(tipo='piedras', n=460, caja=(0.0, 1.0, 0.88, 1.0), r=(0.003, 0.015),
                                   base=(58, 54, 62), clara=(178, 154, 132)),
                              dict(tipo='carpa', uv=(0.06, 0.955), ancho=0.075, color=(222, 168, 44)),
                              dict(tipo='carpa', uv=(0.165, 0.925), ancho=0.05, color=(214, 104, 38)),
                              dict(tipo='comedor', uv=(0.27, 0.93), ancho=0.10, color=(70, 110, 160)),
                              dict(tipo='lhapso', uv=(0.50, 0.94), alto=0.13, mastil_m=6.0,
                                   abanico=[(0.36, 0.905), (0.43, 0.888), (0.57, 0.888), (0.66, 0.905)],
                                   ancho_banderas=0.010),
                              dict(tipo='carpa', uv=(0.74, 0.918), ancho=0.048, color=(196, 58, 44)),
                              dict(tipo='carpa', uv=(0.83, 0.945), ancho=0.066, color=(92, 140, 70)),
                              dict(tipo='yak', uv=(0.60, 0.975), alto=0.072, mira=-1, carga='bidon'),
                              dict(tipo='yak', uv=(0.675, 0.988), alto=0.08, mira=-1, carga='fardo', color=(64, 50, 44)),
                              dict(tipo='comerciante', uv=(0.715, 0.99), alto=0.10, mira=-1, chuba=(58, 56, 92)),
                              dict(tipo='escalador', uv=(0.955, 0.998), alto=0.13, color=(150, 44, 46),
                                   inclinacion=-0.05, piolet=False, mira=-1)])]),
    'campo_1': dict(
        titulo='Campo 1', subtitulo='6 400 m · última luz · al este, la barrera de hielo y la cima',
        texto='El Campo 1, en el hombro de la arista noroeste, después de la pedrera. La última luz enciende la '
              'arista que sigue hacia la barrera de hielo, el resalte de seracs de 6 600-6 800 m, y más arriba las '
              'palas del Campo 2 y del Campo 3, la banda amarilla y la cima, a 4 km y 1 800 m por encima.',
        xy=CAMPOS['C1'], ojo=1.7, rumbo=108.0, hfov=62.0, cy=0.95, bump_roca=1.0,
        sol=(256.0, 8.0), paleta='ocaso', cielo='ocaso', acabado='dia', cielo_E=42.0, bruma_D=120000.0,
        resplandor=(255, 196, 150), resplandor_k=0.30, intensidad_luz=1.25,
        linea_firn=5800.0, nieve_sesgo=17.0, bump=0.4,
        objetos=[dict(tipo='cresta', luz=(250, 248, 242), sombra=(140, 160, 206),
                      puntos=[(0.0, 0.86), (0.18, 0.868), (0.40, 0.88), (0.60, 0.892), (0.80, 0.90), (1.0, 0.905)],
                      encima=[dict(tipo='carpa', uv=(0.07, 0.925), ancho=0.085, color=(226, 196, 70)),
                              dict(tipo='carpa', uv=(0.19, 0.945), ancho=0.10, color=(214, 104, 38)),
                              dict(tipo='carpa', uv=(0.34, 0.93), ancho=0.07, color=(64, 112, 168)),
                              dict(tipo='escalador', uv=(0.64, 0.965), alto=0.13, color=(196, 58, 44),
                                   inclinacion=0.22, mira=1)]),
                 # cordadas en la arista, a 0,7 y 1,4 km (tramos de la ruta visibles desde el campo)
                 dict(tipo='escalador', xy=(-2645.0, 1102.0), color=(214, 104, 38), inclinacion=0.3, mira=1, escala=1.6),
                 dict(tipo='escalador', xy=(-2690.0, 1121.0), color=(64, 112, 168), inclinacion=0.3, mira=1, escala=1.6),
                 dict(tipo='escalador', xy=(-2040.0, 625.0), color=(226, 196, 70), inclinacion=0.3, mira=1, escala=2.0),
                 dict(tipo='escalador', xy=(-2010.0, 585.0), color=(196, 58, 44), inclinacion=0.3, mira=1, escala=2.0)]),
    'campo_2': dict(
        titulo='Campo 2', subtitulo='7 120 m · alba · al oeste, la sombra del Cho Oyu y el Shishapangma',
        texto='Amanece en el Campo 2. El sol, a la espalda, proyecta la sombra del Cho Oyu sobre el Tíbet: una '
              'cuña azul que se pierde hacia el oeste. Más allá, a 89 km, el alba enciende el Shishapangma, el '
              'único ochomil enteramente tibetano.',
        xy=CAMPOS['C2'], ojo=1.7, rumbo=285.0, hfov=30.0, cy=0.52, sombra_tmax=130000.0,
        bruma_sombra=0.85, color_sombra=(64, 70, 124),
        sol=(100.0, 2.5), paleta='alba', cielo='venus', acabado='alba', cielo_E=26.0, bruma_D=160000.0,
        resplandor=(255, 206, 176), resplandor_k=0.10, linea_firn=5800.0, nieve_sesgo=7.5, cirros=0.10,
        bump_roca=0.45, intensidad_luz=1.15, bruma_valle=0.06,
        objetos=[dict(tipo='cresta', luz=(236, 214, 216), sombra=(104, 108, 160),
                      puntos=[(0.0, 0.885), (0.20, 0.892), (0.42, 0.902), (0.62, 0.905), (0.80, 0.898), (1.0, 0.89)],
                      encima=[dict(tipo='carpa', uv=(0.08, 0.93), ancho=0.085, color=(226, 196, 70)),
                              dict(tipo='carpa', uv=(0.20, 0.955), ancho=0.10, color=(214, 104, 38)),
                              dict(tipo='escalador', uv=(0.80, 0.975), alto=0.13, color=(64, 112, 168),
                                   inclinacion=0.02, mira=-1, piolet=True)])]),
    'campo_3': dict(
        titulo='Campo 3', subtitulo='7 450 m · medianoche · al oeste-noroeste, el Tíbet bajo la luna',
        texto='Medianoche en el Campo 3, al pie de la banda amarilla. La cordada enciende los frontales para el '
              'ataque a la cima; la luna en cuarto creciente se pone sobre el Tíbet y alumbra, a 90 km, el '
              'Shishapangma y, más cerca, el Labuche Kang. El Campo Base Avanzado queda 1 800 m más abajo, oculto '
              'tras el lomo de la cara.',
        xy=CAMPOS['C3'], ojo=1.7, rumbo=290.0, hfov=70.0, cy=0.36,
        sol=(258.0, 12.0), paleta='noche', cielo='noche', acabado='noche', cielo_E=40.0, bruma_D=140000.0,
        linea_firn=5800.0, nieve_sesgo=7.5, bump=0.3, bruma_valle=0.03, intensidad_luz=1.35,
        objetos=[dict(tipo='estrellas', n=2800),
                 dict(tipo='luna', az=257.0, elev=9.0, r=8),
                 dict(tipo='cresta', puntos=[(0.0, 0.875), (0.18, 0.878), (0.36, 0.886), (0.52, 0.892), (0.66, 0.889),
                                             (0.80, 0.884), (1.0, 0.878)],
                      luz=(150, 166, 206), sombra=(44, 56, 96),
                      encima=[dict(tipo='carpa', uv=(0.74, 0.935), ancho=0.10, color=(226, 160, 70)),
                              dict(tipo='carpa', uv=(0.88, 0.922), ancho=0.08, color=(214, 120, 50)),
                              dict(tipo='resplandor', uv=(0.74, 0.91), r=0.065),
                              dict(tipo='resplandor', uv=(0.88, 0.90), r=0.05),
                              dict(tipo='escalador', uv=(0.60, 0.975), alto=0.115, color=(196, 58, 44),
                                   inclinacion=0.12, mira=-1),
                              dict(tipo='frontal', uv=(0.590, 0.874), r=0.0034, haz=(0.45, 0.95)),
                              dict(tipo='escalador', uv=(0.475, 0.962), alto=0.10, color=(64, 112, 168),
                                   inclinacion=0.12, mira=-1),
                              dict(tipo='frontal', uv=(0.466, 0.874), r=0.0030, haz=(0.34, 0.94)),
                              dict(tipo='escalador', uv=(0.37, 0.952), alto=0.088, color=(226, 196, 70),
                                   inclinacion=0.12, mira=-1),
                              dict(tipo='frontal', uv=(0.362, 0.875), r=0.0027, haz=(0.25, 0.93))])]),
    'cumbre': dict(
        titulo='Cumbre', subtitulo='8 188 m · media mañana · al este-sureste, el Everest y el Lhotse',
        texto='En la meseta cimera, tan ancha que la cima se reconoce porque desde ella aparece el Everest. Al '
              'este-sureste, a 29 km, el Everest y el Lhotse, con el Makalu asomando detrás; abajo, el glaciar '
              'Ngozumpa baja hacia Gokyo. El 19 de octubre de 1954, a las tres de la tarde, Tichy, Jöchler y '
              'Pasang Dawa Lama llegaron aquí sin oxígeno.',
        en_cumbre='Cho Oyu', ojo=1.7, rumbo=111.0, hfov=40.0, cy=0.42,
        sol=(138.0, 34.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=14.0, bruma_D=220000.0,
        resplandor=(255, 236, 206), resplandor_k=0.08, intensidad_luz=1.2,
        linea_firn=5800.0, nieve_sesgo=16.0, bump=0.4, bruma_valle=0.05,
        objetos=[dict(tipo='cresta', puntos=[(0.0, 0.80), (0.10, 0.81), (0.22, 0.835), (0.32, 0.87), (0.40, 0.92),
                                             (0.45, 1.02)],
                      encima=[dict(tipo='mastil_banderas', de=(0.03, 0.80, 0.07), a=(0.25, 0.85, 0.018),
                                   ancho=0.013),
                              dict(tipo='escalador', uv=(0.13, 0.835), alto=0.13, color=(196, 58, 44),
                                   inclinacion=0.0, mira=1),
                              dict(tipo='escalador', uv=(0.30, 0.875), alto=0.12, color=(226, 196, 70),
                                   inclinacion=0.08, mira=1)])]),
}

ESCENAS['ruta'] = dict(
    titulo='La ruta normal', subtitulo='desde 9 800 m al oeste-noroeste · tarde',
    texto='La vertiente tibetana desde el aire: la arista noroeste del Campo 1, la barrera de hielo, las palas del '
          'Campo 2 y del Campo 3, la banda amarilla y la meseta cimera; detrás, en fila, el Everest, el Lhotse y el '
          'Makalu.',
    # más lienzo (como en el Dhaulagiri): el campo abierto de 52° a 67° y el horizonte más alto (0,14 → 0,086) para que
    # el Campo Base Avanzado, que caía un 18 % por debajo del borde, quede entero al 85 % del alto, y el Everest, el
    # Lhotse y el Makalu sigan en la fila del fondo, al 12 %
    xy=(-12500.0, 6000.0), z_abs=9800.0, rumbo=112.0, hfov=67.0, cy=0.086, dlod=60000.0,
    sol=(240.0, 30.0), paleta='dorada', cielo='dorada', acabado='dia', cielo_E=12.0, bruma_D=140000.0,
    resplandor=(255, 230, 196), resplandor_k=0.14, linea_firn=5800.0, nieve_sesgo=11.0, cirros=0.12,
    bump=0.4, bruma_valle=0.06, intensidad_luz=1.2, objetos=[])

# variantes de luz que se pintaron para elegir y quedaron descartadas en la elección (etapa 1): el Nangpa La al
# alba, a contraluz, y el Campo 1 por la tarde.  Se pintan aparte (generar.py variantes)
VARIANTES = {
    'nangpa_la_alba': ('nangpa_la', dict(subtitulo='5 930 m, sobre el collado · alba · al este, el Cho Oyu a contraluz',
                                         sol=(102.0, 9.0), paleta='alba', cielo='alba', acabado='alba',
                                         resplandor=(255, 214, 170), resplandor_k=0.45, intensidad_luz=1.2)),
    'campo_1_tarde': ('campo_1', dict(subtitulo='6 400 m · tarde · al este, la barrera de hielo y la cima',
                                      sol=(252.0, 18.0), paleta='dorada', cielo='altura', acabado='dia',
                                      resplandor=(255, 226, 190), resplandor_k=0.2, intensidad_luz=1.0)),
}

ORDEN = ['tingri', 'nangpa_la', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre']
# la web añade la lámina de la ruta desde el aire a las del PDF
ORDEN_WEB = ORDEN + ['ruta']
SEMILLAS = {'tingri': 101, 'nangpa_la': 202, 'campo_base': 303, 'campo_1': 404, 'campo_2': 505, 'campo_3': 606,
            'cumbre': 707, 'ruta': 808}
# encuadres verticales (móvil): recorte 1:2 de la apaisada, centrado en esta fracción del ancho
RECORTE_V = {'tingri': 0.70, 'nangpa_la': 0.62, 'campo_base': 0.52, 'campo_1': 0.50, 'campo_2': 0.60,
             'campo_3': 0.60, 'cumbre': 0.58, 'ruta': 0.62}
