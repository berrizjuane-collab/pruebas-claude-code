"""guion.py — el guion de «La ofrenda» como datos. La música, la pintura y los textos leen de aquí.

    python3 guion.py              comprueba tiempos, lectura y datos contra la web del Everest
    python3 guion.py --md RUTA    además escribe el guion legible

Cada escena dura una suma exacta de respiraciones: el corte cae siempre donde empieza una inspiración.
Cada dato lleva la frase literal de la web de la que sale; si la web cambia y la frase ya no está, la comprobación falla.
"""
import html
import os
import re
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, '..', '..', '..', 'ochomiles-web', 'everest', 'index.html')
FPS = 30

# texto: (entra, sale, clase, texto), en segundos desde el comienzo de la escena;      clase: voz (la frase grande) · dato (rótulo pequeño) · nombre (los tres nombres) · tib
ESCENAS = [
    dict(id='piedra', nom='La piedra', resp=[6.0], alt='8 849 m',
         ve='Negro lapislázuli. Con seis o siete brochazos, en menos de un segundo, está la pirámide entera, de noche, con su penacho. '
            'La mirada cae hacia la punta y los trazos se hacen grandes: ya no son montaña, son caliza.',
         pasa='El grano de la roca se ordena solo: los trazos que eran grietas resultan ser las costillas de un trilobites y los anillos de un crinoideo.',
         txt=[(1.7, 5.7, 'voz', 'La piedra de la cima fue fondo de mar.')],
         web=['La roca de la cima es caliza del Ordovícico', 'con fósiles de trilobites, crinoideos y braquiópodos']),
    dict(id='mar', nom='El mar que subió', resp=[8.0], alt='0 → 8 848,86 m',
         ve='Los fósiles se sueltan y nadan: el mismo dibujo, vivo, en agua verde y negra. Un fondo de mar quieto, sin prisa.',
         pasa='Los trazos horizontales del agua se inclinan todos a la vez, se pliegan y se endurecen: el mar se levanta y es la cima. La cifra sube con ellos.',
         txt=[(0.4, 3.4, 'voz', 'Hace unos 470 millones de años.'), (3.9, 7.8, 'dato', '8 848,86 m')],
         web=['de unos 470 millones de años', '8 848,86 metros sobre el nivel del mar']),
    dict(id='nombres', nom='Tres nombres', resp=[6.0, 6.0], alt='',
         ve='La misma montaña desde el oeste, pintada tres veces sin borrar la anterior. Primero, un levantamiento: líneas finas, triángulos, un vértice de latón. '
            'Luego el cielo se come las líneas y la montaña es una frente apoyada en él. Al final vuelve la materia, granate y oro, y es un cuerpo.',
         pasa='La cima recién nacida se aplana y es un papel de topógrafo. En la música, tres nombres contra dos respiraciones: un tres por dos que solo descansa en el tercero.',
         txt=[(0.2, 3.7, 'voz', 'Occidente le dejó un apellido: Everest.'), (2.2, 3.8, 'dato', 'Él se opuso.'),
              (4.2, 7.6, 'nombre', 'Sagarmatha · La frente del cielo'), (8.2, 11.6, 'nombre', 'Chomolungma · Diosa madre del mundo')],
         web=['Por sir George Everest, topógrafo general de la India', 'Sir George Everest se opuso a que la montaña llevara su apellido', '«La frente del cielo». Nombre nepalí', '«Diosa madre del mundo». Nombre tibetano y sherpa']),
    dict(id='humo', nom='El humo', resp=[5.0, 5.0], alt='5 364 m',
         ve='La puja. Una mujer sherpa, de frente y muy cerca, echa enebro al fuego; el humo sube a su lado y la luz de la brasa le toca los pómulos. '
            'Las banderas de oración se tensan una a una, siempre en el mismo orden: azul, blanco, rojo, verde, amarillo.',
         pasa='El penacho de nieve de la cumbre se curva, baja y es el humo del enebro.',
         txt=[(0.3, 4.9, 'voz', 'Los sherpas le dejan enebro y caballos de viento.'), (5.4, 9.6, 'voz', 'No se conquista. Se le pide permiso.')],
         web=['se quema enebro y se tienden las banderas', 'una montaña así no se conquista; se le pide permiso para subirla', 'un caballo que lleva en el lomo la joya llameante']),
    dict(id='hielo', nom='El hielo', resp=[4.25, 4.25], alt='5 364 → 6 065 m',
         ve='La cascada del Khumbu antes del amanecer, desde dentro de una grieta. Un doctor de la cascada, a contraluz de su frontal, tiende una escalera sobre el vacío. '
            'El hielo cruje y se mueve un trazo.',
         pasa='Las banderas pierden el color y ganan peso: cada rectángulo de tela se vuelve un bloque de hielo sin moverse de su sitio.',
         txt=[(0.4, 3.2, 'dato', 'Cascada del Khumbu'), (2.5, 8.1, 'voz', 'Un equipo sherpa tiende las escaleras: los doctores de la cascada.')],
         web=['Las instala y las cuida un equipo sherpa: los «doctores de la cascada»', 'por escaleras de aluminio atadas sobre las grietas']),
    dict(id='nieve', nom='La nieve', resp=[3.0, 3.0, 3.0], alt='6 400 m',
         ve='Todo se vuelve blanco y la música se queda sin aire: tres segundos enterrados. Después el pincel quita nieve en vez de poner pintura, '
            'y debajo aparece la cara de Junko Tabei, con las gafas subidas, mirando hacia arriba.',
         pasa='Los trazos claros del hielo se sueltan y caen por su peso, de arriba abajo, hasta tapar el cuadro.',
         txt=[(1.0, 4.2, 'voz', 'Una avalancha sepultó a Junko Tabei.'), (4.5, 8.8, 'voz', 'Doce días después fue la primera mujer en la cumbre.')],
         web=['Junko Tabei es la primera mujer en la cumbre, doce días después de quedar sepultada por una avalancha en el Campo 2']),
    dict(id='foto', nom='La foto', resp=[2.5, 2.5, 2.5, 2.5], alt='8 155 m',
         ve='1924. George Mallory, de medio cuerpo, con lana y gabardina de la época, mira la fotografía que lleva en la mano. Detrás, Irvine espera en la arista noreste '
            'y la niebla empieza a llevárselos. Los trazos se retiran, de lo lejano a lo cercano. Al final solo queda, donde estaba la foto, su rectángulo en blanco.',
         pasa='Toda la nieve se encoge hasta caber en un rectángulo blanco. Es del tamaño de una fotografía, y alrededor se pinta 1924.',
         txt=[(0.3, 5.2, 'voz', 'Mallory llevaba una foto de su mujer para dejarla en la cima.'), (5.7, 9.7, 'voz', 'En 1999 lo encontraron. La foto no estaba.')],
         web=['Mallory llevaba una fotografía de su mujer para dejarla en la cima', 'No estaba entre sus cosas cuando apareció su cuerpo en 1999']),
    dict(id='aire', nom='El aire', resp=[2.0, 1.8, 1.6, 1.4, 1.2], alt='8 000 m',
         ve='La noche del ataque: una fila de luces en una ladera negra. A partir de aquí el pincel pierde cerdas, trazo a trazo, hasta quedarse con la tercera parte. '
            'El cuadro ya no llega a cubrirse.',
         pasa='El rectángulo blanco se encoge hasta ser un punto: la primera frontal. Se encienden las demás.',
         txt=[(0.1, 4.3, 'voz', 'Sobre los 8 000 m, el aire trae un tercio del oxígeno.'), (4.5, 7.9, 'voz', 'A la hora pactada se baja, haya cima o no.')],
         web=['Cada inspiración trae un tercio del oxígeno que a nivel del mar', 'si a la hora pactada no se ha llegado a la cima, se baja']),
    dict(id='lapiz', nom='El lápiz', resp=[9.5], alt='8 849 m',
         ve='Silencio. Queda un solo pelo en el pincel, y dibuja a Tenzing arrodillado, con los guantes abriendo un hueco en la nieve. '
            'Lo único con color en toda la pantalla es el lápiz: una mitad roja y otra azul.',
         pasa='El último pelo del pincel es ya la mina del lápiz.',
         txt=[(0.6, 3.8, 'dato', '29 de mayo de 1953 · 11:30'), (2.8, 7.6, 'voz', 'Tenzing le dejó unos dulces y el lápiz de su hija Nima.')],
         web=['29 de mayo de 1953', 'A las 11:30, Edmund Hillary y Tenzing Norgay llegaron a la cumbre',
              'Tenzing enterró en la nieve unos dulces y un lápiz rojo y azul que le había dado su hija Nima']),
    dict(id='volver', nom='Volver', resp=[5.0, 3.5], alt='8 848,86 m',
         ve='El lápiz pinta el amanecer: una raya roja, una azul, y de su mezcla salen todos los colores que faltaban. La sombra de la montaña cae sobre un mar de nubes, '
            'hacia el oeste. Dos personas, de espaldas a la cima, empiezan a bajar.',
         pasa='El rojo y el azul del lápiz se abren a brochazos hasta los bordes. El pincel ha recuperado todas sus cerdas.',
         txt=[(0.8, 4.4, 'voz', 'Llegar es la mitad del camino.'), (5.0, 8.2, 'tib', 'ཇོ་མོ་གླང་མ · Chomolungma')],
         web=['La cumbre es solo la mitad', 'ཇོ་མོ་གླང་མ']),
]


def tiempos():
    t, out = 0.0, []
    for e in ESCENAS:
        a, r = t, []
        for d in e['resp']:
            r.append((round(t, 3), d))
            t += d
        out.append((e['id'], round(a, 3), round(t, 3), r))
    return out


T = {i: (a, b, r) for i, a, b, r in tiempos()}
DURACION = tiempos()[-1][2]


def _llano(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    s = unicodedata.normalize('NFC', s).replace('\u00a0', ' ').replace('\u202f', ' ').replace('\u2009', ' ')
    return re.sub(r'\s+', ' ', s).lower()


def comprueba():
    mal = []
    s = open(WEB, encoding='utf8').read()
    web = re.sub(r' ([,.;:»])', r'\1', _llano(re.sub(r'<(style|script|svg)\b.*?</\1>', ' ', s, flags=re.S)))
    for e in ESCENAS:
        a, b, _ = T[e['id']]
        a, b = 0, b - a
        for q in e['web']:
            if _llano(q) not in web:
                mal.append(f"{e['id']}: no está en la web «{q}»")
        for x, y, clase, txt in e['txt']:
            hace_falta = 0.6 + len(txt) / 15.0             # medio segundo para verlo y 15 letras por segundo
            if x < a or y > b:
                mal.append(f"{e['id']}: «{txt}» se sale de la escena")
            if y - x < hace_falta - 0.05:
                mal.append(f"{e['id']}: «{txt}» está {y - x:.1f} s y necesita {hace_falta:.1f}")
    if not 80 <= DURACION <= 90:
        mal.append(f'duración {DURACION} s')
    return mal


def _m(t):
    return f'{int(t // 60)}:{t % 60:04.1f}'.replace('.', ',')


def markdown():
    o = []
    for e in ESCENAS:
        a, b, r = T[e['id']]
        resp = ' + '.join(f'{d:g}'.replace('.', ',') for _, d in r)
        o += [f"### {_m(a)} – {_m(b)} · {e['nom']}" + (f" · {e['alt']}" if e['alt'] else ''), '',
              f"**Entra así.** {e['pasa']}" if e['id'] not in ('piedra', 'mar') else f"**Sale así.** {e['pasa']}", '', f"**Se ve.** {e['ve']}", '']
        o += [f"- `{_m(a + x)} – {_m(a + y)}` {'**' + t + '**' if c != 'dato' else t}" for x, y, c, t in e['txt']]
        o += ['', f'Respiraciones: {resp} s', '']
    return '\n'.join(o)


if __name__ == '__main__':
    for i, a, b, r in tiempos():
        print(f'{_m(a):>7} – {_m(b):>7}  {i:8s} {len(r)} resp.')
    mal = comprueba()
    print('duración', DURACION, 's ·', round(DURACION * FPS), 'fotogramas ·', 'todo cuadra' if not mal else 'FALLOS:')
    print('\n'.join(mal))
    if '--md' in sys.argv:
        open(sys.argv[sys.argv.index('--md') + 1], 'w', encoding='utf8').write(markdown())
    sys.exit(bool(mal))
