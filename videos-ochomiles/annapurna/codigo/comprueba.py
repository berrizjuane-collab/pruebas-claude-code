"""comprueba.py — cada dato en pantalla, contra el texto de la web (ochomiles-web/annapurna/index.html).

Cada escena declara las frases de la web en que se apoya. Si una deja de estar allí, o si aparece en pantalla una cifra
que ninguna de esas frases contiene, el programa lo dice y sale con error.
"""
import html
import os
import re
import sys

from guion import ESCENAS

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ochomiles-web', 'annapurna', 'index.html')
APOYO = {
    'cuenco': ['anna es el grano, el alimento; pūrṇa, lo que está lleno, colmado', '«la que está llena de alimento»', 'un cuenco de arroz en una mano y un cucharón de oro en la otra'],
    'montana': ['la diosa de la abundancia', '८०९१ m · NEPAL', 'अन्नपूर्ण'],
    'rios': ['Las nieves del macizo alimentan cuatro ríos, el Kali Gandaki, el Modi, el Seti y el Marsyangdi, que riegan los arrozales'],
    'shiva': ['Cuenta el mito que Shiva llamó ilusión al mundo material, comida incluida. Parvati desapareció, y con ella el alimento: la tierra quedó yerma', 'el propio Shiva tuvo que acercarse con su cuenco de mendigo'],
    'mapas': ['3 de junio de 1950', 'con mapas equivocados: la expedición francesa gastó casi un mes solo en encontrar un camino hasta la montaña'],
    'cumbre': ['3 de junio de 1950', 'Maurice Herzog y Louis Lachenal pisaron la cima por la cara norte. Ningún ser humano había subido antes a una montaña de más de 8000 metros', 'sin oxígeno embotellado', '8091 m'],
    'guantes': ['Herzog perdió los guantes cerca de la cima'],
    'bajada': ['un alud, una noche en una grieta y la ceguera de la nieve', 'fue amputándoles dedos de pies y manos durante la retirada'],
    'sur': ['1970', 'escala la pared sur: tres kilómetros de roca y hielo'],
    'mujeres': ['1978', 'La expedición femenina estadounidense de Arlene Blum se financia vendiendo camisetas', 'Vera Komarkova e Irene Miller hacen cumbre con los sherpas Mingma Tsering y Chewang Ringjing', 'mueren en la montaña Alison Chadwick-Onyszkiewicz y Vera Watson'],
    'invierno': ['1987', 'Es la primera ascensión invernal'],
    'cifra': ['61 muertes por 191 cumbres hasta 2012: casi una de cada tres', 'a comienzos de 2025: 75 muertes por 559 ascensiones', 'Fuente: Himalayan Database'],
    'lungta': ['Que se deshilachen forma parte del rito', 'desde entonces nadie tiene permiso para pisarla'],
    'cita': ['«Hay otros Annapurnas en la vida de los hombres.»', 'Maurice Herzog, Annapurna, primer ochomil, 1951', 'encierran una cuenca glaciar con una sola entrada: el Santuario'],
}
plano = lambda s: re.sub(r'\s+', ' ', re.sub(r'\s+([.,;:])', r'\1', html.unescape(re.sub(r'<[^>]+>', ' ', s)))).strip()

if __name__ == '__main__':
    w = plano(open(WEB, encoding='utf-8').read())
    mal = 0
    for k, _, _, textos in ESCENAS:
        for f in APOYO[k]:
            if f not in w:
                mal += 1
                print(f'✗ {k}: la web no dice «{f}»')
        cifras = set(re.findall(r'\d+', ' '.join(APOYO[k])))
        for _, _, t in textos:
            for c in re.findall(r'\d+', t):
                if c not in cifras:
                    mal += 1
                    print(f'✗ {k}: la cifra {c} de «{t}» no tiene apoyo')
    print(f'{sum(map(len, APOYO.values()))} frases de apoyo y {sum(len(e[3]) for e in ESCENAS)} textos en pantalla · {mal} problemas')
    print(f'61/191 = {61 / 191:.1%} · 75/559 = {75 / 559:.1%}')
    sys.exit(mal > 0)
