"""Las seis láminas del Shishapangma (8 027 m) y su macizo.

Coordenadas locales en metros (x = este, y = norte) con origen en la cima principal del Shishapangma
(terreno.LAT0/LON0).  La ruta normal sube por la vertiente tibetana: el glaciar Yebokangjal, la cara
noroeste y la arista norte hasta la cima central (8 008 m), y de allí la arista cimera hasta la principal.
Los campos no tienen coordenadas publicadas: están situados sobre el relieve GLO-30 a partir de las
descripciones de la ruta y de sus cotas habituales (herramientas/campos.py), con un margen de unos 200 a
300 m:
  CBA  ( -599,  9423)  ~5 620 m  Campo Base Avanzado, en la morrena al pie del glaciar Yebokangjal
  C1   (-2638,  3215)  ~6 360 m  repisa sobre la pala de nieve que corona el campo de seracs
  C2   (-1469,  1609)  ~7 000 m  rellano de la cara noroeste
  C3   (   26,  1176)  ~7 420 m  hombro de la arista norte, al pie del resalte final
  Central (-354, 373)   8 008 m  cima central (máximo del DEM, corregida a su altura)
  Cima (   50,   -88)   8 027 m  cima principal, a 560 m por la arista cimera (el máximo del relieve
                                 corregido queda a 100 m del máximo del GLO-30, en la misma arista)
"""
import math

CAMPOS = {
    'CBA': (-599.0, 9423.0),
    'C1': (-2638.0, 3215.0),
    'C2': (-1469.0, 1609.0),
    'C3': (26.0, 1176.0),
    'Central': (-354.0, 373.0),
    'Cima': (50.0, -88.0),
}
# del Campo Base Avanzado a la cima central (camino de coste mínimo sobre el GLO-30, herramientas/campos.py)
RUTA = [(-599, 9423), (-626, 9114), (-626, 8805), (-681, 8497), (-681, 8188), (-817, 7879), (-925, 7570),
        (-1007, 7261), (-1143, 6952), (-1224, 6643), (-1415, 6334), (-1578, 6026), (-1632, 5717), (-1659, 5408),
        (-1768, 5099), (-1985, 4790), (-2040, 4481), (-2312, 4172), (-2339, 3863), (-2366, 3555), (-2638, 3246),
        (-2393, 3060), (-2148, 2844), (-2148, 2535), (-1985, 2226), (-1741, 1917), (-1469, 1609), (-1197, 1609),
        (-925, 1609), (-653, 1609), (-382, 1609), (-110, 1640), (-28, 1362), (-1, 1053), (-164, 744), (-300, 435),
        (-354, 373)]
# la arista cimera, de la cima central a la principal (crestería sobre el GLO-30)
ARISTA_CIMERA = [(-354, 373), (-273, 280), (-191, 188), (-110, 126), (-28, 33), (0, 0), (50, -88)]
# el C3 se pinta desde 110 m al suroeste del hombro medido: desde allí la arista no tapa el norte
C3_VISTA = (-24.0, 1076.0)
# Paiku Tso: punta de la península que separa los dos lóbulos del lago, 180 m sobre el agua (28.880 N,
# 85.565 E); el lóbulo sur queda delante, en la línea hacia la cima (herramientas: búsqueda de miradores)
PAIKU = (-21176.0, 58689.0)


def rel(xy, rumbo, dist, az_rel):
    """Punto a `dist` m de xy en el rumbo de la cámara + az_rel (grados)."""
    a = math.radians(rumbo + az_rel)
    return (xy[0] + dist * math.sin(a), xy[1] + dist * math.cos(a))


TREKKERS = [(214, 104, 38), (64, 112, 168), (196, 58, 44), (92, 140, 70), (226, 196, 70), (120, 96, 150)]

ESCENAS = {
    'paiku_tso': dict(
        titulo='El macizo desde el Paiku Tso', subtitulo='4 760 m · tarde dorada · mirando al sur-sureste',
        texto='El sol bajo de la tarde dora la meseta y el macizo del Shishapangma, a 62 km, y el Paiku Tso, el '
              'gran lago azul de la meseta, a 4 580 m, lo devuelve del revés. A la izquierda de la cima, el Molamenqing; a la derecha, '
              'el Porong Ri y el Langtang Ri. Dos yaks pastan junto a las banderas de oración de la península.',
        xy=PAIKU, ojo=2.0, rumbo=163.0, hfov=16.0, cy=0.46, dlod=90000.0, intensidad_luz=1.6,
        sol=(250.0, 12.0), paleta='dorada', cielo='dorada', acabado='dia', cielo_E=7.0, cirros=0.16,
        resplandor=(255, 226, 184), resplandor_k=0.18, bruma_D=120000.0, linea_firn=5600.0, nieve_sesgo=9.0,
        bump_roca=0.5, bruma_valle=0.10, reflejo=0.90,
        cumulos=[],
        objetos=[dict(tipo='cresta', textura='morrena', luz=(176, 138, 116), sombra=(52, 46, 66),
                      puntos=[(0.0, 0.79), (0.07, 0.815), (0.15, 0.85), (0.23, 0.90), (0.29, 0.95), (0.33, 1.02)],
                      encima=[dict(tipo='piedras', n=160, caja=(0.0, 0.26, 0.86, 1.0), r=(0.003, 0.012),
                                   base=(52, 46, 58), clara=(176, 138, 116)),
                              dict(tipo='mastil_banderas', de=(0.025, 0.81, 0.10), a=(0.21, 0.885, 0.045), ancho=0.012),
                              dict(tipo='yak', uv=(0.10, 0.915), alto=0.055, mira=1, color=(48, 38, 36)),
                              dict(tipo='yak', uv=(0.19, 0.965), alto=0.07, mira=1, color=(62, 48, 42),
                                   cabeza_blanca=True)])]),
    'campo_base': dict(
        titulo='Campo Base Avanzado', subtitulo='5 620 m · tarde · al sur, el glaciar Yebokangjal',
        texto='La caravana de yaks llega al Campo Base Avanzado, en la morrena del glaciar Yebokangjal. Al fondo, '
              'a 9,5 km y 2 400 m más arriba, la vertiente norte del Shishapangma: la cima central a la derecha de '
              'la principal y el Molamenqing a la izquierda. La ruta sube por el glaciar hacia la cara noroeste.',
        xy=CAMPOS['CBA'], ojo=1.7, rumbo=178.0, hfov=52.0, cy=0.68,
        sol=(236.0, 30.0), paleta='dorada', cielo='altura', acabado='dia', cielo_E=38.0, bruma_D=120000.0,
        resplandor=(255, 230, 196), resplandor_k=0.18, linea_firn=5800.0, nieve_sesgo=9.0, textura_d=260.0,
        cirros=0.20, objetos=[dict(tipo='cresta', textura='morrena', luz=(168, 146, 124), sombra=(70, 70, 88),
                      puntos=[(0.0, 0.862), (0.15, 0.868), (0.35, 0.877), (0.55, 0.882), (0.75, 0.874), (1.0, 0.866)],
                      encima=[dict(tipo='piedras', n=480, caja=(0.0, 1.0, 0.885, 1.0), r=(0.003, 0.015),
                                   base=(58, 54, 60), clara=(170, 150, 128)),
                              dict(tipo='mastil_banderas', de=(0.27, 0.895, 0.09), a=(0.60, 0.90, 0.075), ancho=0.012),
                              dict(tipo='carpa', uv=(0.05, 0.955), ancho=0.075, color=(222, 168, 44)),
                              dict(tipo='carpa', uv=(0.155, 0.925), ancho=0.05, color=(214, 104, 38)),
                              dict(tipo='comedor', uv=(0.42, 0.93), ancho=0.10, color=(70, 110, 160)),
                              dict(tipo='carpa', uv=(0.69, 0.915), ancho=0.048, color=(196, 58, 44)),
                              dict(tipo='carpa', uv=(0.79, 0.945), ancho=0.066, color=(92, 140, 70)),
                              dict(tipo='yak', uv=(0.555, 0.972), alto=0.072, mira=-1, carga='bidon'),
                              dict(tipo='yak', uv=(0.635, 0.982), alto=0.08, mira=-1, carga='fardo', color=(64, 50, 44)),
                              dict(tipo='yak', uv=(0.89, 0.992), alto=0.10, mira=-1, carga='bidon', cabeza_blanca=True),
                              dict(tipo='escalador', uv=(0.965, 0.998), alto=0.13, color=(150, 44, 46),
                                   inclinacion=-0.05, piolet=False, mira=-1)])]),
    'campo_1': dict(
        titulo='Campo 1', subtitulo='6 360 m · media mañana · al oeste, el Porong Ri',
        texto='Media mañana en la repisa del Campo 1, sobre el campo de seracs del glaciar. Al oeste, a 3,4 km y '
              '900 m más alto, el Porong Ri cierra el circo; el sol del sureste dibuja sus costillas de roca. La '
              'ruta sigue a la espalda de la cámara, hacia la cara noroeste y el Campo 2.',
        xy=CAMPOS['C1'], ojo=1.7, rumbo=289.0, hfov=52.0, cy=0.74, bump_roca=1.2,
        sol=(142.0, 30.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=42.0, bruma_D=120000.0,
        linea_firn=5800.0, nieve_sesgo=13.0, bump=0.4, objetos=[dict(tipo='cresta', luz=(250, 248, 242), sombra=(140, 160, 206),
                      puntos=[(0.0, 0.875), (0.18, 0.88), (0.40, 0.893), (0.60, 0.905), (0.80, 0.90), (1.0, 0.89)],
                      encima=[dict(tipo='carpa', uv=(0.07, 0.935), ancho=0.085, color=(226, 196, 70)),
                              dict(tipo='carpa', uv=(0.19, 0.955), ancho=0.10, color=(214, 104, 38)),
                              dict(tipo='carpa', uv=(0.83, 0.935), ancho=0.075, color=(196, 58, 44)),
                              dict(tipo='escalador', uv=(0.62, 0.965), alto=0.13, color=(64, 112, 168),
                                   inclinacion=0.0, mira=-1)])]),
    'campo_2': dict(
        titulo='Campo 2', subtitulo='7 000 m · alba · al oeste, el Porong Ri y el Langtang Ri',
        texto='Amanece en el rellano del Campo 2. El sol, a la espalda, enciende las cimas del oeste: a la '
              'derecha, el Porong Ri, a 5 km; en el centro, el Langtang Ri, sobre la frontera con Nepal. Encima, '
              'la sombra de la Tierra y el cinturón rosa del alba.',
        xy=CAMPOS['C2'], ojo=1.7, rumbo=284.0, hfov=50.0, cy=0.60,
        sol=(100.0, 2.5), paleta='alba', cielo='venus', acabado='alba', cielo_E=26.0, bruma_D=140000.0,
        resplandor=(255, 206, 176), resplandor_k=0.10, linea_firn=5800.0, nieve_sesgo=7.5, cirros=0.10,
        bump_roca=0.45, intensidad_luz=1.15, bruma_valle=0.06, objetos=[dict(tipo='cresta', luz=(236, 214, 216), sombra=(104, 108, 160),
                      puntos=[(0.0, 0.86), (0.20, 0.872), (0.42, 0.885), (0.62, 0.89), (0.80, 0.88), (1.0, 0.87)],
                      encima=[dict(tipo='carpa', uv=(0.07, 0.915), ancho=0.085, color=(226, 196, 70)),
                              dict(tipo='carpa', uv=(0.18, 0.94), ancho=0.10, color=(214, 104, 38)),
                              dict(tipo='escalador', uv=(0.86, 0.965), alto=0.13, color=(64, 112, 168),
                                   inclinacion=0.05, mira=-1)])]),
    'campo_3': dict(
        titulo='Campo 3', subtitulo='7 450 m · medianoche · al noroeste, la meseta bajo la luna',
        texto='Medianoche en el hombro de la arista norte, antes del ataque a la cima. La luna alumbra la cara '
              'noroeste y, 2 500 m más abajo, la meseta tibetana; a 60 km, el Paiku Tso. A la izquierda, el '
              'Porong Ri. En las carpas aún hay luz; un escalador enciende el frontal.',
        xy=C3_VISTA, ojo=1.7, rumbo=328.0, hfov=70.0, cy=0.40,
        sol=(205.0, 34.0), paleta='noche', cielo='noche', acabado='noche', cielo_E=40.0, bruma_D=140000.0,
        linea_firn=5800.0, nieve_sesgo=7.5, bump=0.3, bruma_valle=0.03, reflejo=0.9, intensidad_luz=1.25,
        brillo_agua=0.30, color_brillo=(150, 166, 214), tinte_reflejo=(1.15, 1.2, 1.35), objetos=[dict(tipo='estrellas', n=2600),
                 dict(tipo='cresta', puntos=[(0.0, 0.90), (0.16, 0.898), (0.32, 0.905), (0.50, 0.918), (0.66, 0.926),
                                             (0.82, 0.922), (1.0, 0.912)],
                      luz=(150, 166, 206), sombra=(44, 56, 96),
                      encima=[dict(tipo='carpa', uv=(0.09, 0.955), ancho=0.10, color=(226, 160, 70)),
                              dict(tipo='carpa', uv=(0.23, 0.945), ancho=0.08, color=(214, 120, 50)),
                              dict(tipo='escalador', uv=(0.76, 0.968), alto=0.115, color=(196, 58, 44),
                                   inclinacion=0.12, mira=-1),
                              dict(tipo='resplandor', uv=(0.09, 0.93), r=0.065),
                              dict(tipo='resplandor', uv=(0.23, 0.928), r=0.05),
                              dict(tipo='frontal', uv=(0.742, 0.866), r=0.0034, haz=(0.62, 0.95))])]),
    'cumbre': dict(
        titulo='Cumbre', subtitulo='8 008 m, cima central · primera hora · al sureste, la cima principal',
        texto='Desde la cima central, donde se han detenido muchas expediciones, la arista cimera sigue afilada '
              'hasta la cima principal, 19 m más alta. Una cordada la recorre. En el horizonte del este, a '
              '90-140 km, el Cho Oyu, el Everest, el Lhotse y el Makalu.',
        en_cumbre='Shishapangma Central', ojo=1.7, rumbo=131.0, hfov=48.0, cy=0.40,
        sol=(102.0, 26.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=14.0, bruma_D=220000.0,
        resplandor=(255, 236, 206), resplandor_k=0.08, intensidad_luz=1.2,
        linea_firn=5800.0, nieve_sesgo=16.0, bump=0.4, bruma_valle=0.05,
        objetos=[dict(tipo='escalador', uv=(0.488, 0.735), color=(214, 104, 38), inclinacion=0.30, mira=1),
                 dict(tipo='escalador', uv=(0.505, 0.655), color=(64, 112, 168), inclinacion=0.32, mira=1),
                 dict(tipo='cuerda', uvs=[(0.488, 0.735), (0.505, 0.655)], altura=0.9, color=(150, 60, 50), ancho=0.5),
                 dict(tipo='cresta', puntos=[(0.0, 0.905), (0.10, 0.915), (0.22, 0.94), (0.30, 0.975), (0.34, 1.02)],
                      encima=[dict(tipo='mastil_banderas', de=(0.03, 0.905, 0.05), a=(0.23, 0.948, 0.012),
                                   ancho=0.013),
                              dict(tipo='escalador', uv=(0.14, 0.93), alto=0.12, color=(196, 58, 44),
                                   inclinacion=0.0, mira=1)])]),
}

ESCENAS['ruta'] = dict(
    titulo='La ruta normal', subtitulo='desde 11 000 m al noroeste · tarde',
    texto='La vertiente tibetana entera, del Campo Base Avanzado a las dos cimas: el glaciar Yebokangjal, el campo de '
          'seracs, la pala del Campo 1, el rellano del Campo 2, la arista norte y la arista cimera.',
    xy=(-5600.0, 20000.0), z_abs=11000.0, rumbo=165.0, hfov=50.0, cy=0.07, dlod=60000.0,
    sol=(255.0, 30.0), paleta='dorada', cielo='dorada', acabado='dia', cielo_E=12.0, bruma_D=140000.0,
    resplandor=(255, 230, 196), resplandor_k=0.14, linea_firn=5800.0, nieve_sesgo=11.0, cirros=0.12,
    bump=0.4, bruma_valle=0.06, intensidad_luz=1.2, objetos=[])

ORDEN = ['paiku_tso', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre']
# la web añade la lámina VII (la ruta desde el aire) a las seis del PDF
ORDEN_WEB = ORDEN + ['ruta']
SEMILLAS = {'paiku_tso': 111, 'campo_base': 222, 'campo_1': 333, 'campo_2': 444, 'campo_3': 555, 'cumbre': 666, 'ruta': 777}
# encuadres verticales (móvil): recorte 1:2 de la apaisada, centrado en esta fracción del ancho
RECORTE_V = {'paiku_tso': 0.32, 'campo_base': 0.52, 'campo_1': 0.46, 'campo_2': 0.72, 'campo_3': 0.40,
             'cumbre': 0.58, 'ruta': 0.50}
