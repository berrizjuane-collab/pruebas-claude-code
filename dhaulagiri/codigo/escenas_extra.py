"""Láminas nuevas para la web (VII y VIII), con el mismo motor.  Las seis del PDF siguen en escenas.py.

  VII   Thak Khola   el valle del Kali Gandaki en Larjung (2 550 m), por la mañana: la cara este del
                     Dhaulagiri I y el Tukuche Peak sobre el lecho de grava, casas thakalis y una caravana de mulas
  VIII  La ruta      vista aérea desde el noreste, a 10 800 m: del campo base en el Chhonbardan, por la cascada
                     de hielo y el collado noreste, a la cima por la arista
"""
import escenas as S

LARJUNG = (12761.0, -896.0)      # lecho del Kali Gandaki a 28.690 N, 83.620 E (2 548 m en el GLO-30)
MULAS = [(118, 96, 86), (92, 80, 76), (140, 120, 104), (84, 72, 70), (126, 104, 92), (100, 88, 84)]

S.ESCENAS['thak_khola'] = dict(
    titulo='Thak Khola', subtitulo='2 550 m · mañana · Larjung, en el Kali Gandaki · lámina nueva',
    texto='Una caravana de mulas cruza el lecho de grava del Kali Gandaki en Larjung, entre casas thakalis encaladas. '
          'Arriba, 5 600 m por encima del río, la cara este del Dhaulagiri I y, a la derecha, el Tukuche Peak.',
    xy=LARJUNG, ojo=1.7, rumbo=279.0, hfov=58.0, cy=0.82,
    sol=(110.0, 26.0), paleta='dorada', cielo='dia', acabado='dia', cielo_E=36.0, bruma_D=45000.0,
    resplandor=(255, 230, 196), resplandor_k=0.10, linea_firn=5000.0, nieve_sesgo=12.0, textura_d=300.0, bump=0.5,
    bruma_valle=0.08, cirros=0.25,
    cumulos=[dict(u=0.88, v=0.16, w=0.09, h=0.05, n=60, dist=30000)],
    objetos=([dict(tipo='casa', uv=uv, ancho=a, alto=h, ventanas=n, banderin=b) for uv, a, h, n, b in [
                 ((0.045, 0.792), 10.0, 5.6, 3, True), ((0.155, 0.778), 8.0, 5.0, 2, False),
                 ((0.245, 0.770), 9.0, 5.4, 3, True), ((0.94, 0.80), 9.0, 5.2, 3, False)]] +
             [dict(tipo='mula', uv=(u, v), color=MULAS[k % len(MULAS)], mira=-1,
                   carga=[((168, 50, 44), (69, 80, 92)), ((69, 80, 92), (168, 50, 44)), ((134, 150, 63), (43, 35, 32))][k % 3])
              for k, (u, v) in enumerate([(0.47, 0.872), (0.53, 0.868), (0.59, 0.865), (0.65, 0.862), (0.71, 0.86),
                                          (0.77, 0.858)])] +
             [dict(tipo='escalador', uv=(0.43, 0.878), color=(160, 60, 50), inclinacion=-0.1, piolet=False, mira=-1),
              dict(tipo='escalador', uv=(0.82, 0.86), color=(70, 84, 100), inclinacion=-0.1, piolet=False, mira=-1),
              dict(tipo='piedras', n=500, dmin=12.0, dmax=140.0, sector=32, r=0.22, base=(92, 90, 96), clara=(196, 188, 176))]))

S.ESCENAS['ruta'] = dict(
    titulo='La ruta normal', subtitulo='desde 11 500 m al noreste · mañana · lámina nueva',
    texto='La ruta entera: el campo base sobre el glaciar Chhonbardan, la cascada de hielo, el collado noreste y '
          'los cuatro kilómetros de arista hasta la cima.',
    # cy = -0.13: el horizonte queda por encima del cuadro, de modo que la ruta entera (del campo base, al 85 % del
    # alto, a la cima, al 20 %) cae en el centro de la lámina y no pegada al borde inferior
    xy=(9000.0, 13500.0), z_abs=11500.0, rumbo=216.0, hfov=58.0, cy=-0.13, dlod=40000.0,
    sol=(105.0, 30.0), paleta='dia', cielo='altura', acabado='dia', cielo_E=36.0, bruma_D=150000.0,
    linea_firn=5000.0, nieve_sesgo=7.0, bump=0.35,
    cumulos=[], objetos=[])

S.ORDEN_WEB = ['poon_hill', 'thak_khola', 'ruta', 'campo_base', 'campo_1', 'campo_2', 'campo_3', 'cumbre']
S.SEMILLAS.update({'thak_khola': 707, 'ruta': 808})
S.NUMERO = {'thak_khola': 7, 'ruta': 8}
