"""sitios.py — dónde y cuándo va cada texto. Los tiempos y las palabras salen de guion.py; aquí solo se parte en renglones y se coloca."""
from guion import ESCENAS, T as TIEMPO

KHATA, TINTA, ORO = (242, 237, 226), (34, 26, 30), (247, 216, 138)
G, M = 'Gotu', 'Mukta-Regular'


def voz(x, y, *r, ancla='i', c=KHATA, cu=58, salto=78, **k):
    return dict(renglones=[(t, G, cu, 0, salto) for t in r], x=x, y=y, ancla=ancla, color=c, **k)


def dato(x, y, t, ancla='i', c=KHATA, cu=40, esp=1.5, **k):
    return dict(renglones=[(t, M, cu, esp, 0)], x=x, y=y, ancla=ancla, color=c, **k)


def nombre(x, y, a, b, c=KHATA, fa=G, ca=132, cb=50, salto=88, ancla='i', **k):
    return dict(renglones=[(a, fa, ca, 0, 0), (b, M, cb, 1, salto)], x=x, y=y, ancla=ancla, color=c, **k)


# en el mismo orden que los textos del guion
DISENO = {
    'piedra': [voz(120, 150, 'La piedra de la cima fue fondo de mar.', calma=.30)],
    'mar': [voz(120, 996, 'Hace unos 470 millones de años.', calma=.25), dict(renglones=[('8\u2009848,86 m', G, 104, 0, 0)], x=1000, y=190, ancla='c', color=KHATA, cifra=(9.9, 12.6, 8848.86), de=.4, calma=.2)],
    'nombres': [voz(120, 150, 'Occidente le dejó', 'un apellido: Everest.', c=TINTA), dato(122, 290, 'Él se opuso.', c=TINTA, cu=46, esp=.5),
                nombre(114, 190, 'Sagarmatha', 'La frente del cielo', calma=.30), nombre(114, 190, 'Chomolungma', 'Diosa madre del mundo', calma=.15)],
    'humo': [voz(1290, 630, 'Los sherpas le dejan', 'enebro y caballos', 'de viento.', cu=58, salto=78, calma=.42), voz(1290, 670, 'No se conquista.', 'Se le pide permiso.', cu=58, salto=78, calma=.42)],
    'hielo': [dato(122, 830, 'Cascada del Khumbu', calma=.3), voz(120, 910, 'Un equipo sherpa tiende las escaleras:', 'los doctores de la cascada.', calma=.35)],
    'nieve': [voz(1180, 420, 'Una avalancha sepultó', 'a Junko Tabei.', c=TINTA), voz(1340, 420, 'Doce días después', 'fue la primera mujer', 'en la cumbre.', c=TINTA, cu=50, salto=70)],
    'foto': [voz(1262, 770, 'Mallory llevaba', 'una foto de su mujer', 'para dejarla en la cima.', cu=50, salto=70, calma=.35), voz(1262, 790, 'En 1999 lo encontraron.', 'La foto no estaba.', cu=50, salto=70, calma=.35)],
    'aire': [voz(120, 150, 'Sobre los 8\u2009000 m, el aire', 'trae un tercio del oxígeno.', cu=54, salto=74), voz(120, 150, 'A la hora pactada', 'se baja,', 'haya cima o no.', cu=54, salto=74)],
    'lapiz': [dato(120, 130, '29 de mayo de 1953 · 11:30'), voz(1316, 180, 'Tenzing le dejó', 'unos dulces y el lápiz', 'de su hija Nima.', cu=50, salto=70)],
    'volver': [voz(120, 150, 'Llegar es la mitad del camino.', calma=.25), nombre(960, 220, 'ཇོ་མོ་གླང་མ', 'Chomolungma', fa='NotoSerifTibetan', ca=120, cb=54, salto=122, ancla='c', calma=.25, ds=.001)],
}

SITIOS = []
for e in ESCENAS:
    for (a, b, cl, t), d in zip(e['txt'], DISENO[e['id']], strict=True):
        dicho = ' '.join(r[0] for r in d['renglones']).replace('\u2009', ' ')
        assert dicho.replace(' ', '') == t.replace(' · ', ' ').replace(' ', '') or cl == 'dato' and dicho == t, (dicho, t)
        s = TIEMPO[e['id']][0]
        SITIOS.append(dict(d, en=s + a, sale=s + b, renglones=tuple(tuple(r) for r in d['renglones']), clase=cl))
