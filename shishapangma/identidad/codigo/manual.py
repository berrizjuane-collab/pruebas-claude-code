#!/usr/bin/env python3
"""Manual de identidad «Paiku» (Shishapangma): genera manual/manual.html, que manual_pdf.js imprime en PDF A4 apaisado.

    python3 manual.py <carpeta_identidad>          (desde identidad/codigo: python3 manual.py ..)

Lee tokens.json y plantillas/plantillas.json, así que el manual sigue a los tokens y a las piezas si cambian.
Antes hay que tener manual/img (manual_imagenes.py y maquetas.js).
"""
import os
import sys
import json
import html

ID = sys.argv[1] if len(sys.argv) > 1 else '..'
T = json.load(open(os.path.join(ID, 'tokens.json')))
P = json.load(open(os.path.join(ID, 'plantillas', 'plantillas.json')))
C = {k: v['valor'] for k, v in T['color'].items()}
e = html.escape


def rgb(h):
    h = h.lstrip('#')
    return ', '.join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ piezas
FAMILIAS = {
    'tienda': ('Tienda negra', 'el relato', ['tienda_faldon', 'tienda_pano', 'tienda_remiendo', 'tienda_9']),
    'hielo': ('Hielo del Paiku Tso', 'los datos', ['hielo_burbujas', 'hielo_grietas', 'hielo_escarcha', 'hielo_9']),
    'khata': ('Khata', 'las citas y la memoria', ['khata_seda', 'khata_azul', 'khata_cuerda', 'khata_9']),
    'lungta': ('Lungta', 'las cifras', ['lungta_azul', 'lungta_blanca', 'lungta_roja', 'lungta_verde', 'lungta_amarilla']),
    'friso': ('Pangden', 'el friso', ['friso_pangden']),
}
# contenido real para el ejemplo de cada pieza: (clase extra, html de la zona segura)
EJ = {
    'tienda_faldon': ('faldon', '<span class="sobre">capítulo III</span><span class="nom">Campo Base Avanzado</span><span class="cota">5 620 m</span><span class="bajo">glaciar Yebokangjal</span>'),
    'tienda_pano': ('pano', '<h3>La cresta sobre los pastos</h3><p class="capitular">En tibetano, el geólogo suizo Toni Hagen leyó Shishapangma como <i>pangma</i>, «pradera», y <i>shisha</i>, «cresta» o «peine».</p><p>Desde el Paiku Tso, a 62 km, se ve así: una muralla de hielo encima de la estepa.</p>'),
    'tienda_remiendo': ('remiendo', '<span class="sobre">se cuenta en el campo base que…</span><p>…el 18 de septiembre de 1987, Jerzy Kukuczka y Artur Hajzer abrieron una ruta nueva por la arista oeste. Era el decimocuarto ochomil de Kukuczka.</p>'),
    'hielo_burbujas': ('losa', '<h3>Campo Base Avanzado</h3><table><tr><th>Cota</th><td>5 618 m</td></tr><tr><th>Posición</th><td>28.437 N · 85.775 E</td></tr><tr><th>A la cima</th><td>9,5 km · +2 409 m</td></tr></table><p class="pie">Medido sobre el Copernicus GLO-30.</p>'),
    'hielo_grietas': ('aviso', '<span class="sobre">fidelidad</span><p>Los campos 1, 2 y 3 no tienen coordenadas publicadas: van en su cota habitual, con un margen de 200 a 300 m.</p>'),
    'hielo_escarcha': ('escarcha', '<div class="dos-cimas"><div><b>8 008</b><span>cima central</span></div><div><b>8 027</b><span>cima principal</span></div></div>'),
    'khata_seda': ('seda', '<span class="sobre">en memoria</span><p>de Alex Lowe y David Bridges, de Anna Gutu, Mingmar Sherpa, Gina Marie Rzucidlo y Tenjen Lama Sherpa, y de todos los que no volvieron del Shishapangma.</p>'),
    'khata_azul': ('seda', '<span class="sobre">la khata</span><p>Se ofrece al llegar y al partir.</p>'),
    'khata_cuerda': ('cuerda', '<span class="sobre">en memoria · 7 de octubre de 2023</span><p>Dos aludes barrieron la ruta entre los 7 600 y los 8 000 m. Murieron <b>Anna Gutu</b> y <b>Mingmar Sherpa</b>, y <b>Gina Marie Rzucidlo</b> y <b>Tenjen Lama Sherpa</b>.</p>'),
    'lungta_azul': ('bandera', '<b class="cifra">8 027</b><span>m · cima principal</span>'),
    'lungta_blanca': ('bandera clara', '<b class="cifra">8 008</b><span>m · cima central</span>'),
    'lungta_roja': ('bandera', '<b class="cifra">1964</b><span>primera ascensión</span>'),
    'lungta_verde': ('bandera', '<b class="cifra">2005</b><span>primera invernal</span>'),
    'lungta_amarilla': ('bandera clara', '<b class="cifra">62</b><span>km del Paiku Tso</span>'),
}
BLOQUES = {
    'tienda_9': ('', '<p>Los yaks suben las cargas de las expediciones: del campo base chino, a unos 5 000 m, al Campo Base Avanzado, a 5 600 m.</p>', '<p>Se sale de madrugada, con frontal.</p>'),
    'hielo_9': ('', '<h3>Campo 2 · <span class="dm">7 000 m</span></h3><p>Un rellano de la cara noroeste.</p>', '<h3>Campo 3 · <span class="dm">7 420 m</span></h3>'),
    'khata_9': ('cita', '<p>Las banderas de oración se tienden donde sopla el viento: cada sacudida, dicen, lleva la oración impresa.</p>', '<p>Al llegar y al partir.</p>'),
}
QUE = {
    'tienda_faldon': 'El faldón de la puerta de la tienda, colgado de su vara con dos argollas de cuerda: abre cada capítulo. En la web es un péndulo que se mece con el scroll.',
    'tienda_pano': 'Un paño de tienda tejido en franjas de pelo de yak y cosido a mano, con dobladillo hilvanado y esquinas de fieltro: el relato.',
    'tienda_remiendo': 'El mismo paño con un remiendo de fieltro claro y un zurcido: las anécdotas («se cuenta en el campo base que…»).',
    'tienda_9': 'El paño en nueve cortes para bloques de relato de cualquier tamaño; las franjas y las costuras se repiten sin costura visible.',
    'hielo_burbujas': 'Una losa del lago helado, biselada, con burbujas atrapadas y el reflejo del cielo en diagonal: fichas y tablas de datos.',
    'hielo_grietas': 'La losa con grietas de presión: notas de fidelidad y avisos («medido», «por verificar»).',
    'hielo_escarcha': 'La losa con escarcha en los bordes y una ventana limpia en el centro: una cifra o una cita breve.',
    'hielo_9': 'El hielo en nueve cortes para fichas de cualquier tamaño: las de la ruta normal, campo a campo.',
    'khata_seda': 'La khata blanca de seda, con damasco, bandas tejidas y flecos: citas, testimonios y memoria.',
    'khata_azul': 'La khata azul, la de las bienvenidas y las despedidas.',
    'khata_cuerda': 'La khata echada sobre una cuerda, con la solapa doblada: los memoriales.',
    'khata_9': 'La khata en nueve cortes, con flecos a izquierda y derecha: citas de cualquier tamaño.',
    'lungta_azul': 'Bandera lungta azul (el cielo): una cifra con su rótulo, colgada de su cuerda.',
    'lungta_blanca': 'Bandera lungta blanca (el aire): tinta oscura.',
    'lungta_roja': 'Bandera lungta roja (el fuego).',
    'lungta_verde': 'Bandera lungta verde (el agua).',
    'lungta_amarilla': 'Bandera lungta amarilla (la tierra): tinta oscura.',
    'friso_pangden': 'Las rayas del pangden, el delantal de las mujeres casadas del Tíbet: separadores y la barra de lectura, que se llena al leer.',
}
ORDEN = [n for f in FAMILIAS.values() for n in f[2]]
FAM_DE = {n: k for k, f in FAMILIAS.items() for n in f[2]}

# ------------------------------------------------------------------------------------------------ páginas
paginas = []          # (titulo_corrido, html)


def pag(seccion, cuerpo, clase=''):
    paginas.append((seccion, cuerpo, clase))


def cab(sobre, titulo, entrada=''):
    s = f'<header class="cab"><span class="sobre">{sobre}</span><h2>{titulo}</h2>'
    if entrada:
        s += f'<p class="entrada">{entrada}</p>'
    return s + '</header>'


# 1 · portada
pag('', '''<div class="portada-img"></div>
<div class="portada-txt">
  <span class="sobre">Manual de identidad visual · Shishapangma · 8 027 m</span>
  <h1>Paiku</h1><div class="espejo" aria-hidden="true">Paiku</div>
  <p>La tienda negra de los drokpa, el hielo del lago y la seda de las khatas: la identidad de la web del único ochomil
  enteramente tibetano, octava de la serie «Los 14 ochomiles».</p>
  <span class="pie-portada">versión 1 · noviembre de 2026</span>
</div>''', 'sin-marco portada')

# 2 · índice (se rellena al final)
pag('Índice', '@@INDICE@@')

# 3 · concepto
fams = ''
for k in ('tienda', 'hielo', 'khata'):
    nom, rol, piezas = FAMILIAS[k]
    texto = {
        'tienda': 'El paño de pelo de yak de las tiendas de los pastores nómadas que viven a orillas del Paiku Tso. Oscuro, '
                  'tejido en franjas, cosido a mano: la textura de lo que se cuenta.',
        'hielo': 'El lago helado del invierno, biselado y con burbujas atrapadas. Frío, exacto, transparente: la textura '
                 'de lo que se mide.',
        'khata': 'La bufanda de seda blanca que se ofrece al llegar y al partir y se ata a las banderas de los pasos: la '
                 'textura de lo que se recuerda.',
    }[k]
    muestra = {'tienda': 'tienda_pano', 'hielo': 'hielo_burbujas', 'khata': 'khata_seda'}[k]
    fams += (f'<div class="familia"><div class="pz mini" data-p="{muestra}"></div><span class="sobre">{rol}</span>'
             f'<h3>{nom}</h3><p>{texto}</p></div>')
pag('Concepto', cab('concepto', 'Un lago que refleja una montaña',
    'La identidad parte del Paiku Tso, el lago de la meseta desde el que, a 62 km, el macizo del Shishapangma se ve '
    'reflejado. La web cuenta una subida; la identidad cuenta la orilla: lo que se teje, lo que se hiela y lo que se '
    'ofrece. Tres materiales, cada uno con un oficio, y dos acentos de color sacados de la vida del lago.') +
    f'<div class="tres">{fams}</div>' +
    '<p class="nota">Ningún material repite los de otras webs de la serie (la piedra del Makalu, la caliza del Lhotse, la '
    'pecha del Kangchenjunga, el serac del Broad Peak, la madera del G I, los letreros del Dhaulagiri).</p>')

# 4 · la firma: el reflejo
frames = ''.join(f'<figure><img src="img/maq_lago_{i}.jpg" alt=""><figcaption>{t}</figcaption></figure>' for i, t in
                 enumerate(['el agua asoma', 'la lámina se refleja', 'la nueva, a través del agua', 'el lago se calma'], 1))
pag('Concepto', cab('la firma', 'El reflejo del lago',
    'Entre capítulo y capítulo, una línea de agua sube por la pantalla al ritmo del scroll. Arriba queda la lámina que '
    'se va; abajo, esa misma lámina reflejada del revés, casi un espejo junto a la orilla, y a través del agua la '
    'lámina nueva, ondulada por olas que se calman a medida que sube el nivel. Es la firma de la identidad y se usa en '
    'todo: el título de la portada flota sobre su reflejo, y el rótulo del manual también.') +
    f'<div class="cuatro">{frames}</div>' +
    '<div class="reglas"><div><b>El agua sube, no baja.</b> El nivel avanza con el scroll y nunca de golpe; con '
    '<span class="dm">prefers-reduced-motion</span> la transición es un fundido.</div><div><b>Olas con perspectiva.</b> '
    'Se aprietan junto a la orilla y se abren hacia el espectador; los destellos son rayas horizontales.</div>'
    f'<div><b>Movimiento.</b> Curva <span class="dm">suave {T["movimiento"]["suave"]}</span> para las piezas y '
    f'<span class="dm">ola {T["movimiento"]["ola"]}</span> para el agua; {T["movimiento"]["corto"]}, '
    f'{T["movimiento"]["medio"]} y {T["movimiento"]["largo"]}.</div></div>')

# 5 · paleta
sw = ''
for k, v in T['color'].items():
    claro = k in ('khata', 'khata-sombra', 'pangden-texto', 'lungta-texto', 'lana', 'estepa', 'lungta')
    sw += (f'<div class="muestra"><div class="chip" style="background:{v["valor"]}">'
           f'<span style="color:{C["tinta"] if claro else C["khata"]}">Aa</span></div>'
           f'<b>{k}</b><span class="dm">{v["valor"]} · {rgb(v["valor"])}</span><p>{e(v["uso"])}</p></div>')
pag('Color', cab('color', 'La paleta Paiku',
    'El azul hondo del lago de fondo, la seda de la khata para el texto, el magenta del pangden como acento y los cinco '
    'colores de las lungta. Cada acento tiene su versión «-texto», aclarada para leerse sobre el lago.') +
    f'<div class="paleta">{sw}</div>')

# 6 · contrastes
filas = ''
for c in T['contraste']:
    nivel = c['nivel']
    cls = 'aaa' if nivel == 'AAA' else 'aa' if nivel == 'AA' else 'grande' if 'grande' in nivel else 'deco'
    filas += (f'<tr><td><div class="par" style="background:{C[c["fondo"]]};color:{C[c["texto"]]}">'
              f'<span class="g">Aa</span> <span class="t">Paiku Tso · 4 590 m</span></div></td>'
              f'<td><span class="dm">{c["texto"]}</span> sobre <span class="dm">{c["fondo"]}</span></td>'
              f'<td class="num">{c["ratio"]:.2f} : 1</td><td><span class="nivel {cls}">{nivel}</span></td></tr>')
pag('Color', cab('color', 'Contrastes',
    'Las parejas de color que usa la web, con su contraste WCAG 2. AAA y AA valen para texto de lectura; «AA grande», solo '
    'para títulos y cifras de 24 px o más (o 19 px en negrita); el magenta puro sobre el lago es solo decorativo: '
    'capitulares, la ruta y el campo actual.') +
    f'<table class="contrastes">{filas}</table>', 'denso')

# 7 · tipografía
pag('Tipografía', cab('tipografía', 'Gloock, Piazzolla y DM Mono') + f'''
<div class="tipos">
  <div class="tipo"><span class="sobre">títulos y cifras grandes · Gloock 400</span>
    <div class="esp-gloock">Shishapangma</div><div class="esp-gloock peq">8 027 · 8 008 · 1964</div>
    <p>Un romano de alto contraste y remates afilados, como las letras cortadas en las piedras mani. Solo en tamaños
    grandes: títulos, nombres de campo y cifras.</p><span class="abc g">ABCDEFGHIJKLMNÑOPQRSTUVWXYZ<br>abcdefghijklmnñopqrstuvwxyz 0123456789</span></div>
  <div class="tipo"><span class="sobre">texto de lectura · Piazzolla 400, 600 y cursiva</span>
    <p class="esp-piazzolla">El Paiku Tso es un lago cerrado, sin salida al mar, a unos 4 590 m. En sus orillas pastan los
    yaks y las ovejas de los <b>drokpa</b>, los pastores nómadas de la meseta.</p>
    <p class="esp-piazzolla cur">de todos los que no volvieron del Shishapangma.</p>
    <p>Pensada para leer en pantalla a tamaños pequeños, con una cursiva propia para citas y memoria.</p>
    <span class="abc p">ABCDEFGHIJKLMNÑOPQRSTUVWXYZ<br>abcdefghijklmnñopqrstuvwxyz 0123456789</span></div>
  <div class="tipo"><span class="sobre">cotas, coordenadas y rótulos · DM Mono 400 y 500</span>
    <div class="esp-mono">5 618 m<br>28.437 N · 85.775 E<br>9,5 km · +2 409 m</div>
    <p>La monoespaciada que venía de la propuesta Cresta: cifras tabulares que no bailan al contar. Rótulos en mayúsculas con
    espaciado amplio.</p><span class="abc m">ABCDEFGHIJKLMNÑOPQRSTUVWXYZ<br>abcdefghijklmnñopqrstuvwxyz 0123456789</span></div>
</div>''')

# 8 · jerarquía
esc = ''
for k, v in T['tamano'].items():
    maxi = v.split(',')[-1].strip(' )')
    fuente = 'var(--fuente-titulo)' if k in ('l', 'xl', 'xxl', 'cifra') else 'var(--fuente-texto)'
    muestra = '8 027' if k == 'cifra' else 'Shishapangma' if k in ('xl', 'xxl') else 'La cresta sobre los pastos'
    esc += (f'<tr><td class="dm">--tamano-{k}</td><td class="dm peq">{v}</td>'
            f'<td><span style="font:400 min({maxi}, 60px)/1.1 {fuente}">{muestra}</span></td></tr>')
pag('Tipografía', cab('tipografía', 'Escala y jerarquía',
    'Tamaños fluidos con <span class="dm">clamp()</span>: crecen con el ancho de la pantalla entre un mínimo y un máximo. '
    f'Interlineado {T["interlineado"]["texto"]} para el texto, {T["interlineado"]["titulo"]} para los títulos y '
    f'{T["interlineado"]["datos"]} para los datos. Cada muestra va a su tamaño máximo (xxl y cifra, a 60 px).') +
    f'''<div class="dos-col"><table class="escala">{esc}</table>
<div class="jerarquia"><span class="sobre" style="color:var(--color-pangden-texto)">capítulo V · campo 2</span>
<div class="j-tit">Alba en la cara noroeste</div><div class="j-cota">7 000 m · 28.367 N · 85.766 E</div>
<p class="j-txt">Amanece en el rellano de la cara noroeste. El sol, a la espalda, enciende el Porong Ri y el Langtang Ri;
encima se ven la sombra de la Tierra y el cinturón rosa del alba.</p>
<ul class="j-reglas"><li>Rótulo en DM Mono 500, mayúsculas, espaciado .12–.16 em.</li><li>Título en Gloock; nunca en negrita
ni en cursiva.</li><li>Cotas y coordenadas siempre en DM Mono, con espacio fino de miles (8 027).</li><li>Texto en Piazzolla;
la cursiva, para citas y memoria.</li></ul></div></div>''')

# 9 · sistema de piezas
mini = ''
for k, (nom, rol, piezas) in FAMILIAS.items():
    cel = ''
    for n in piezas:
        m = P[n]
        if 'corte' in m:
            cel += f'<div class="celda"><div class="corte mini9" data-p="{n}"></div><span class="dm">{n}</span></div>'
        elif n == 'friso_pangden':
            cel += f'<div class="celda ancha"><div class="friso-pangden"></div><span class="dm">{n}</span></div>'
        else:
            cel += f'<div class="celda"><div class="pz" data-p="{n}" style="width:{min(140, 66 * m["px"][0] / m["px"][1]):.0f}px"></div><span class="dm">{n}</span></div>'
    mini += f'<div class="fila-fam"><div class="fam-nom"><h3>{nom}</h3><span class="sobre">{rol}</span></div><div class="celdas">{cel}</div></div>'
pag('Plantillas', cab('plantillas', 'El sistema de piezas',
    'Dieciocho piezas pintadas por código a partir de mapas de altura iluminados, a 2x y con su sombra. Las de proporción '
    'fija llevan una zona segura para el texto; las de nueve cortes se estiran a cualquier tamaño con '
    '<span class="dm">border-image</span>. En las páginas siguientes, una por pieza.') + f'<div class="sistema">{mini}</div>', 'denso')

# 10-27 · una página por pieza
for n in ORDEN:
    m = P[n]
    fam = FAMILIAS[FAM_DE[n]]
    w2, h2 = m['px']
    wc, hc = m['css_px']
    filas = [('archivo', f'plantillas/{m["archivo"]} · {m["kb"]} KB'), ('tamaño a 2x', f'{w2} × {h2} px'),
             ('tamaño de uso', f'{wc} × {hc} px CSS')]
    if 'zona_segura' in m and 'px' in m['zona_segura']:
        z = m['zona_segura']
        filas += [('zona segura', f'x {z["px"][0]}, y {z["px"][1]}, {z["px"][2]} × {z["px"][3]} px'),
                  ('en %', ' · '.join(f'{v:g}' for v in z['pct'])), ('dónde', z['nota'])]
    if 'corte' in m:
        filas += [('corte', f'{m["corte"]} px a 2x ({m["corte"] // 2} px CSS) por lado'), ('contenido', m['zona_segura']['nota'] if 'zona_segura' in m else m.get('nota', ''))]
    if n == 'friso_pangden':
        filas += [('repetición', f'en x, periodo {m.get("periodo", 576)} px a 2x')]
    if 'tinta' in m:
        filas += [('tinta', 'oscura (tinta)' if m['tinta'] == 'clara' else 'clara (khata)')]
    tabla = ''.join(f'<tr><th>{a}</th><td>{e(str(b))}</td></tr>' for a, b in filas)
    # la pieza grande con su zona segura
    if 'corte' in m:
        c = m['corte'] / w2 * 100
        grande = (f'<div class="lienzo"><div class="fuente9"><img src="img/pz_{n}.jpg" alt="">'
                  f'<i class="v" style="left:{c:.2f}%"></i><i class="v" style="left:{100 - c:.2f}%"></i>'
                  f'<i class="h" style="top:{c:.2f}%"></i><i class="h" style="top:{100 - c:.2f}%"></i>'
                  f'<span class="et">corte {m["corte"]} px</span></div></div>')
        clase, a, b = BLOQUES[n]
        uso = (f'<div class="uso9"><div class="bloque {clase}" data-p="{n}">{a}</div>'
               f'<div class="bloque {clase} estrecho" data-p="{n}">{b}</div></div>')
        css = m.get('css', '')
    elif n == 'friso_pangden':
        grande = '<div class="lienzo"><div class="friso-grande"></div><div class="friso-pangden" style="width:100%;margin-top:28px"></div></div>'
        uso = '<div class="uso-friso"><span class="sobre">la barra de lectura</span><div class="barra-ej"><b>Shishapangma</b><span class="dm">CAMPO 2</span><div class="friso-pangden" style="--l:.42"></div></div></div>'
        css = '.friso-pangden { height: 20px; background: url(friso_pangden.webp) repeat-x left center / auto 100%; }'
    else:
        z = m['zona_segura']['pct']
        ancho = min(560, 470 * w2 / h2) if h2 > w2 * .8 else 560
        grande = (f'<div class="lienzo"><div class="pz grande" data-p="{n}" style="width:{ancho:.0f}px">'
                  f'<div class="zona-dib" style="left:{z[0]}%;top:{z[1]}%;width:{z[2]}%;height:{z[3]}%"><span>zona segura</span></div></div></div>')
        clase, cont = EJ[n]
        anch_uso = 150 if n.startswith('lungta') else 300
        uso = f'<div class="uso"><div class="pz {clase}" data-p="{n}" style="width:{anch_uso}px"><div class="pz-zona">{cont}</div></div></div>'
        css = f'.pz[data-p="{n}"] {{ aspect-ratio: {w2} / {h2}; --zx: {z[0]}%; --zy: {z[1]}%; --zw: {z[2]}%; --zh: {z[3]}%; }}'
    cuerpo = (f'<div class="ficha-pieza">{grande}<div class="datos-pieza"><span class="sobre">{fam[0]} · {fam[1]}</span>'
              f'<h2>{n}</h2><p class="que">{QUE[n]}</p><table class="dat">{tabla}</table>'
              f'<pre class="codigo">{e(css)}</pre><span class="sobre en-uso">en uso</span>{uso}</div></div>')
    pag('Plantillas', cuerpo)

# 28-30 · maquetas
def maq(lista, cls=''):
    return ''.join(f'<figure class="{cls}"><img src="img/maq_{a}.jpg" alt=""><figcaption>{b}</figcaption></figure>' for a, b in lista)


pag('Maquetas', cab('maquetas', 'La web en escritorio · I',
    'Capturas de la web a 1440 × 900. El escenario WebGL con la lámina de cada capítulo, las piezas encima y la mala del '
    'altímetro a la derecha.') + '<div class="maq4">' + maq([
        ('escritorio_portada', 'Portada: el nombre sobre su reflejo'), ('escritorio_nombre', 'El nombre: paño de tienda y rótulos de khata'),
        ('escritorio_cifras', 'En cifras: la cuerda de lungta'), ('escritorio_ruta', 'La ruta normal: trazo, hitos y perfil')]) + '</div>')
pag('Maquetas', cab('maquetas', 'La web en escritorio · II') + '<div class="maq4">' + maq([
    ('escritorio_paiku', 'El Paiku Tso: faldón de capítulo y relato'), ('escritorio_base', 'Campo Base: el paño remendado'),
    ('escritorio_cumbre', 'Cumbre: la ventana de escarcha'), ('escritorio_historia', 'Historia: la khata en memoria')]) + '</div>')
pag('Maquetas', cab('maquetas', 'La web en el móvil',
    'Recortes verticales propios de cada lámina (1440 × 2880), la mala en horizontal bajo la barra y las piezas a todo el '
    'ancho. Capturas a 390 × 844, a 2x.') + '<div class="moviles">' + maq([
        ('movil_portada', 'Portada'), ('movil_cifras', 'En cifras'), ('movil_ruta', 'La ruta normal'), ('movil_cumbre', 'Cumbre')], 'tel') + '</div>')

# 31-36 · láminas
LAM = [
    ('paiku_tso', 'I', 'El macizo desde el Paiku Tso', '4 760 m · península del lago, a 62 km de la cima · SSE · tarde dorada',
     'El macizo del Shishapangma reflejado en el Paiku Tso; a la izquierda, el Molamenqing; a la derecha, el Porong Ri y el Langtang Ri. Los yaks y las lungta, en la orilla.'),
    ('campo_base', 'II', 'Campo Base Avanzado', '5 620 m · morrena del glaciar Yebokangjal · S · tarde',
     'Llega la caravana de yaks; al fondo, la vertiente norte, 2 400 m más arriba, con las dos cimas.'),
    ('campo_1', 'III', 'Campo 1', '6 360 m · repisa sobre el campo de seracs · ONO · media mañana',
     'El Porong Ri cierra el circo; detrás, el Langtang Ri, en la frontera con Nepal.'),
    ('campo_2', 'IV', 'Campo 2', '7 000 m · rellano de la cara noroeste · ONO · alba',
     'El sol, a la espalda, enciende el Porong Ri y el Langtang Ri; encima, la sombra de la Tierra y el cinturón rosa del alba.'),
    ('campo_3', 'V', 'Campo 3', '7 450 m · arista norte · NNO · medianoche',
     'La luna sobre la meseta tibetana; a 60 km brilla el Paiku Tso. Luz en las carpas.'),
    ('cumbre', 'VI', 'Cumbre', '8 008 m · cima central · SE · primera hora',
     'La arista cimera hasta la principal, 19 m más alta; en el horizonte, el Cho Oyu, el Everest, el Lhotse y el Makalu.'),
]
for k, r, t, d, x in LAM:
    pag('Láminas', f'<div class="lamina-pag"><img src="img/lam_{k}.jpg" alt=""></div><div class="pie-lamina"><span class="num-lam">{r}</span>'
        f'<div><h3>{t}</h3><span class="dm">{d}</span></div><p>{x}</p></div>', 'sin-marco lamina')

# 37 · créditos
pag('Créditos', cab('créditos', 'Créditos y licencias') + '''<div class="creditos">
<div><h3>Relieve</h3><p>Las láminas están pintadas a pincel seco por código sobre el Copernicus DEM GLO-30 y GLO-90, © DLR e.V.
2010-2014 y © Airbus Defence and Space GmbH 2014-2018, provisto bajo COPERNICUS por la Unión Europea y la ESA.</p></div>
<div><h3>Tipografías</h3><p>Gloock (Duarte Pinto), Piazzolla (Huerta Tipográfica) y DM Mono (Colophon Foundry), con la
SIL Open Font License 1.1. Van en <span class="dm">fuentes/</span> con sus licencias.</p></div>
<div><h3>Piezas</h3><p>Generadas por código en <span class="dm">codigo/plantillas.py</span>: mapas de altura iluminados, ruido
periódico y trazos a mano alzada. No copian ningún motivo textil concreto.</p></div>
<div><h3>Regenerar</h3><p><span class="dm">tokens.py</span> (tokens), <span class="dm">fuentes.py</span> (fuentes),
<span class="dm">plantillas.py</span> y <span class="dm">web.py</span> (piezas), <span class="dm">manual_imagenes.py</span>,
<span class="dm">maquetas.js</span>, <span class="dm">manual.py</span> y <span class="dm">manual_pdf.js</span> (este manual).</p></div>
<div><h3>Datos</h3><p>Las cifras y la historia de la web están contrastadas con fuentes publicadas; la tabla de procedencia está
en el README de la web.</p></div>
<div><h3>Serie</h3><p>Octava web de «Los 14 ochomiles». Cada pico tiene su identidad; esta, Paiku, solo vale para el
Shishapangma.</p></div></div>
<div class="paquete"><h3>El paquete</h3><ul>
<li><span class="dm">Shishapangma_manual_Paiku.pdf</span> este manual</li>
<li><span class="dm">tokens.json · tokens.css</span> colores con su uso, fuentes, escala, espacios, radios, sombras, movimiento y contrastes</li>
<li><span class="dm">plantillas/</span> las 18 piezas en WebP a 2x, <span class="dm">plantillas.json</span> con su zona segura y <span class="dm">plantillas.css</span></li>
<li><span class="dm">piezas.css · muestrario.html</span> el contenido dentro de las piezas y todas con texto real</li>
<li><span class="dm">fuentes/</span> Gloock, Piazzolla y DM Mono en woff2, con <span class="dm">fuentes.css</span> y las licencias OFL</li>
<li><span class="dm">codigo/</span> todo lo necesario para regenerar tokens, fuentes, piezas y este manual</li></ul></div>''')

# ------------------------------------------------------------------------------------------------ índice
sec, ind = None, ''
for i, (s, _, _) in enumerate(paginas, 1):
    if s and s != sec and s not in ('Índice',):
        ind += f'<li><span>{s}</span><i></i><b>{i:02d}</b></li>'
        sec = s
paginas[1] = ('Índice', cab('índice', 'Contenido') + f'<ol class="indice">{ind}</ol>' +
              '<p class="nota">Las páginas de plantillas siguen el orden de las familias: tienda negra, hielo, khata, lungta y pangden.</p>', '')

N = len(paginas)
cuerpo = ''
for i, (s, h, cls) in enumerate(paginas, 1):
    marco = '' if 'sin-marco' in cls else (f'<div class="corrido"><span>Paiku · manual de identidad</span><span>{s}</span></div>'
                                          f'<div class="folio"><span>Shishapangma · 8 027 m</span><b>{i:02d} / {N:02d}</b></div>')
    cuerpo += f'<section class="pag {cls}"><div class="friso-pangden tope"></div>{marco}<div class="contenido">{h}</div></section>\n'

doc = f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Paiku · manual de identidad</title>
<link rel="stylesheet" href="../fuentes/fuentes.css"><link rel="stylesheet" href="../tokens.css">
<link rel="stylesheet" href="../plantillas/plantillas.css"><link rel="stylesheet" href="../piezas.css">
<link rel="stylesheet" href="piezas_manual.css"><link rel="stylesheet" href="manual.css">
</head><body>
{cuerpo}</body></html>
'''
open(os.path.join(ID, 'manual', 'manual.html'), 'w', encoding='utf-8').write(doc)
print(f'manual.html: {N} páginas')
