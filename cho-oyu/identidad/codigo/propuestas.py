#!/usr/bin/env python3
"""Genera identidad/propuestas/propuestas.html: las tres identidades del Cho Oyu (etapa 2), cada una montada con
sus fuentes, su paleta y su firma sobre una de las láminas.  Incrusta el horizonte real visto desde la cima
(horizonte_cima.py) y la verificación de colores (distancias.py: ΔE CIEDE2000 frente a la serie y contraste WCAG).

    python3 horizonte_cima.py ../horizonte_cima.json 20 200 0.25
    python3 propuestas.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import distancias as D     # noqa: E402

OUT = os.path.join(HERE, '..', 'propuestas')
REC = os.path.join(OUT, 'recursos')

# fuentes de la serie (las nueve webs, la antesala y las propuestas no elegidas del Dhaulagiri y el Shishapangma)
FUENTES_SERIE = ['Cormorant Garamond', 'Tiro Devanagari Hindi', 'Cinzel', 'Spectral', 'Jomolhari', 'Fraunces',
                 'Work Sans', 'Gulzar', 'Marcellus', 'Alegreya Sans', 'Noto Serif Tibetan', 'Rozha One', 'Karla',
                 'Eczar', 'Hind', 'Zilla Slab', 'Hanken Grotesk', 'Archivo', 'Bodoni Moda', 'IBM Plex Mono',
                 'Yatra One', 'Martel', 'Kalam', 'Schibsted Grotesk', 'Martian Mono', 'Courier Prime', 'Crimson Pro',
                 'Geologica', 'Noto Serif Devanagari', 'Public Sans', 'Gloock', 'Piazzolla', 'DM Mono', 'Syne',
                 'ZCOOL QingKe HuangYou', 'Antonio', 'Old Standard TT', 'Source Serif 4']
FUENTES_CHO = {'meseta': ['Unbounded', 'Literata', 'Red Hat Mono'],
               'sal_y_lana': ['Inknut Antiqua', 'Gentium Book Plus', 'Azeret Mono'],
               'gracia_de_los_dioses': ['Jost', 'Libre Baskerville', 'Special Elite']}
NOMBRES = {'sombra_del_hielo': 'Sombra del hielo', 'grieta': 'Grieta', 'nieve_de_la_meseta': 'Nieve de la meseta',
           'diosa_turquesa': 'Diosa Turquesa', 'caliza': 'Caliza de la banda', 'cobalto_de_altura': 'Cobalto de altura',
           'sal_de_roca': 'Tierra rosada', 'sal_rosa': 'Polvo del camino', 'rubia': 'Rubia', 'fieltro_de_yak': 'Fieltro de yak',
           'coral': 'Coral', 'turquesa_de_collar': 'Turquesa de collar', 'ambar': 'Ámbar',
           'mesa_de_luz': 'Mesa de luz', 'marco_de_carton': 'Marco de cartón', 'tinta_de_cinta': 'Tinta de cinta',
           'cielo_agfa': 'Cielo de diapositiva', 'lacre': 'Lacre', 'magenta_agfa': 'Magenta virado',
           'borde_de_pelicula': 'Borde de película'}


def paleta_html(ident, pal, ver):
    filas = []
    for f in ver[ident]['colores']:
        h = f['hex']
        claro = D.lum(h) > 0.35
        filas.append(
            f'<li class="mu"><span class="chip" style="background:{h};color:{"#1a1a1a" if claro else "#f4f4f4"}">'
            f'{h}</span><span class="mu-t"><b>{NOMBRES[f["nombre"]]}</b><span>{f["rol"]}</span>'
            f'<span class="mu-d">ΔE {str(f["de"]).replace(".", ",")} con la serie</span></span></li>')
    return '<ul class="muestras">' + ''.join(filas) + '</ul>'


def pares_html(ident, ver):
    return ' · '.join(f'{NOMBRES[p["a"]]} sobre {NOMBRES[p["b"]].lower()} {str(p["c"]).replace(".", ",")}:1'
                      for p in ver[ident]['pares'])


def main():
    pal = json.load(open(os.path.join(HERE, 'paletas.json')))
    ver = json.load(open(os.path.join(REC, 'verificacion.json')))
    hz = json.load(open(os.path.join(REC, 'horizonte.json')))
    ev = next(c for c in hz['cimas'] if c['n'] == 'Everest')
    lh = next(c for c in hz['cimas'] if c['n'] == 'Lhotse')
    mk = next(c for c in hz['cimas'] if c['n'] == 'Makalu')
    gk = next(c for c in hz['cimas'] if c['n'] == 'Gyachung Kang')
    t = open(os.path.join(HERE, 'propuestas.plantilla.html'), encoding='utf-8').read()
    usadas = set(FUENTES_SERIE)
    repetidas = [f for fs in FUENTES_CHO.values() for f in fs if f in usadas]
    assert not repetidas, repetidas
    minimos = {k: min(c['de'] for c in v['colores']) for k, v in ver.items()}
    neu = {k: min(c['de'] for c in v['colores'] if c['nombre'] in pal[k]['neutros']) for k, v in ver.items()}
    ace = {k: min(c['de'] for c in v['colores'] if c['nombre'] not in pal[k]['neutros']) for k, v in ver.items()}
    coma = lambda x: str(x).replace('.', ',')
    rep = {
        '{{HORIZONTE_D}}': hz['d'],
        '{{EV_X}}': str(ev['x']), '{{EV_Y}}': str(ev['y']), '{{LH_X}}': str(lh['x']), '{{LH_Y}}': str(lh['y']),
        '{{MK_X}}': str(mk['x']), '{{MK_Y}}': str(mk['y']), '{{GK_X}}': str(gk['x']), '{{GK_Y}}': str(gk['y']),
        '{{PALETA_MESETA}}': paleta_html('meseta', pal, ver),
        '{{PALETA_SAL}}': paleta_html('sal_y_lana', pal, ver),
        '{{PALETA_GRACIA}}': paleta_html('gracia_de_los_dioses', pal, ver),
        '{{PARES_MESETA}}': pares_html('meseta', ver),
        '{{PARES_SAL}}': pares_html('sal_y_lana', ver),
        '{{PARES_GRACIA}}': pares_html('gracia_de_los_dioses', ver),
        '{{FUENTES_SERIE}}': ', '.join(FUENTES_SERIE),
        '{{N_FUENTES_SERIE}}': str(len(FUENTES_SERIE)),
        '{{N_COLORES_SERIE}}': str(len(D.serie())),
        '{{MIN_MESETA}}': str(minimos['meseta']).replace('.', ','),
        '{{MIN_SAL}}': str(minimos['sal_y_lana']).replace('.', ','),
        '{{MIN_GRACIA}}': str(minimos['gracia_de_los_dioses']).replace('.', ','),
        '{{ACE_MESETA}}': coma(ace['meseta']), '{{NEU_MESETA}}': coma(neu['meseta']),
        '{{ACE_SAL}}': coma(ace['sal_y_lana']), '{{NEU_SAL}}': coma(neu['sal_y_lana']),
        '{{ACE_GRACIA}}': coma(ace['gracia_de_los_dioses']), '{{NEU_GRACIA}}': coma(neu['gracia_de_los_dioses']),
    }
    for k, v in rep.items():
        assert k in t, k
        t = t.replace(k, v)
    assert '{{' not in t
    open(os.path.join(OUT, 'propuestas.html'), 'w', encoding='utf-8').write(t)
    print('propuestas.html', len(t) // 1024, 'KB')


if __name__ == '__main__':
    main()
