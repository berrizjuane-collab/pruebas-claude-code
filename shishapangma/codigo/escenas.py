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
        titulo='El macizo desde el Paiku Tso', subtitulo='4 700 m · atardecer · mirando al sur-sureste',
        texto='El último sol enciende la cara noroeste del Shishapangma, a 66 km, por encima del Paiku Tso, el '
              'gran lago de la meseta, a 4 580 m. A la derecha del macizo, el Porong Ri y el Langtang Ri; a la '
              'izquierda, el Molamenqing. Los yaks bajan a beber a la orilla.',
        xy=PAIKU, ojo=2.0, rumbo=160.0, hfov=20.0, cy=0.46, dlod=90000.0,
        sol=(252.0, 5.0), paleta='ocaso', cielo='venus', acabado='ocaso', cielo_E=16.0, cirros=0.14,
        resplandor=(255, 200, 160), resplandor_k=0.10, bruma_D=120000.0, linea_firn=5600.0, nieve_sesgo=7.0,
        bump_roca=0.5, bruma_valle=0.04, reflejo=0.95,
        cumulos=[],
        objetos=[]),
    'campo_base': dict(
        titulo='Campo Base Avanzado', subtitulo='5 620 m · tarde · al sur, el glaciar Yebokangjal',
        texto='La caravana de yaks llega al Campo Base Avanzado, en la morrena del glaciar Yebokangjal. Al fondo, '
              'a 9 km, la vertiente norte del Shishapangma: la cima central a la derecha de la principal, y el '
              'Molamenqing a la izquierda. La ruta sube por el glaciar, entre los penitentes.',
        xy=CAMPOS['CBA'], ojo=1.7, rumbo=178.0, hfov=58.0, cy=0.64,
        sol=(242.0, 22.0), paleta='dorada', cielo='altura', acabado='dia', cielo_E=38.0, bruma_D=120000.0,
        resplandor=(255, 230, 196), resplandor_k=0.18, linea_firn=5800.0, nieve_sesgo=9.0, textura_d=260.0,
        cirros=0.20, objetos=[]),
    'campo_1': dict(
        titulo='Campo 1', subtitulo='6 360 m · media mañana · al sureste, la cara noroeste',
        texto='Desde la repisa del Campo 1, sobre el campo de seracs, la cara noroeste sube 1 650 m hasta las '
              'dos cimas. A la derecha, la arista norte; arriba, la cima central y, detrás, la principal.',
        xy=CAMPOS['C1'], ojo=1.7, rumbo=289.0, hfov=56.0, cy=0.74,
        sol=(128.0, 42.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=42.0, bruma_D=120000.0,
        linea_firn=5800.0, nieve_sesgo=13.0, bump=0.4, objetos=[]),
    'campo_2': dict(
        titulo='Campo 2', subtitulo='7 000 m · alba · al oeste, el Porong Ri y el Langtang',
        texto='Amanece en el rellano del Campo 2. El sol, a la espalda, enciende las cimas del oeste: el Porong Ri, '
              'el Langtang Ri y, más lejos, el Langtang Lirung; en el horizonte, a 120 km, el Manaslu. Sobre ellas '
              'cae la sombra de la Tierra.',
        xy=CAMPOS['C2'], ojo=1.7, rumbo=284.0, hfov=56.0, cy=0.54,
        sol=(100.0, 2.5), paleta='alba', cielo='venus', acabado='alba', cielo_E=26.0, bruma_D=140000.0,
        resplandor=(255, 206, 176), resplandor_k=0.10, linea_firn=5800.0, nieve_sesgo=7.5, cirros=0.10,
        bump_roca=0.45, intensidad_luz=1.15, bruma_valle=0.06, objetos=[]),
    'campo_3': dict(
        titulo='Campo 3', subtitulo='7 420 m · medianoche · al norte, la meseta bajo la luna',
        texto='Medianoche en el hombro de la arista norte, antes del ataque a la cima. La luna alumbra la cara '
              'noroeste y, 3 000 m más abajo, la meseta tibetana; a 65 km brilla el Paiku Tso. Un escalador '
              'enciende el frontal.',
        xy=C3_VISTA, ojo=1.7, rumbo=328.0, hfov=70.0, cy=0.40,
        sol=(205.0, 34.0), paleta='noche', cielo='noche', acabado='noche', cielo_E=40.0, bruma_D=140000.0,
        linea_firn=5800.0, nieve_sesgo=7.5, bump=0.3, bruma_valle=0.03, reflejo=0.9, objetos=[]),
    'cumbre': dict(
        titulo='Cumbre', subtitulo='8 027 m · media mañana · al noroeste, la arista hasta la cima central',
        texto='Desde la cima principal, la arista afilada que la une con la cima central, 19 m más baja, donde se '
              'detienen casi todas las expediciones. Detrás, el Porong Ri y el Langtang Ri, y la meseta tibetana '
              'con el Paiku Tso.',
        xy=CAMPOS['Cima'], ojo=1.7, rumbo=316.0, hfov=60.0, cy=0.40,
        sol=(128.0, 40.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=34.0, bruma_D=130000.0,
        linea_firn=5800.0, nieve_sesgo=7.0, bump=0.4, bruma_valle=0.05, objetos=[]),
}

ORDEN = ['paiku_tso', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre']
SEMILLAS = {'paiku_tso': 111, 'campo_base': 222, 'campo_1': 333, 'campo_2': 444, 'campo_3': 555, 'cumbre': 666}
# encuadres verticales (móvil): recorte 1:2 de la apaisada, centrado en esta fracción del ancho
RECORTE_V = {'paiku_tso': 0.50, 'campo_base': 0.50, 'campo_1': 0.50, 'campo_2': 0.50, 'campo_3': 0.50,
             'cumbre': 0.50}
