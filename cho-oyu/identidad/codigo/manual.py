#!/usr/bin/env python3
"""El manual de la identidad «Meseta» del Cho Oyu: manual/manual.html (+ manual.css y piezas_manual.css), que
manual_pdf.js imprime en A4 apaisado.

    python3 manual_imagenes.py .. ../../laminas [másteres]   # láminas y piezas en JPEG (manual/img/)
    node maquetas.js ../.. ../manual/img                      # capturas de la web
    python3 manual.py ..                                      # este script
    node manual_pdf.js ../manual/manual.html ../Cho_Oyu_manual_Meseta.pdf

Todo sale de los mismos archivos que usa la web: tokens.json, plantillas/plantillas.json, horizonte_cima.json y el
texto real de contenido.py.
"""
import html
import json
import os
import re
import sys

from contenido import FAMILIAS, PIEZAS

IDENT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MAN = os.path.join(IDENT, 'manual')
TOK = json.load(open(os.path.join(IDENT, 'tokens.json')))
META = json.load(open(os.path.join(IDENT, 'plantillas', 'plantillas.json')))
HZ = json.load(open(os.path.join(IDENT, 'horizonte_cima.json')))
NB = ' '
e = html.escape

LAMINAS = [
    ('I', 'El Cho Oyu desde Tingri', '4 390 m, el cerro del viejo dzong, a 54 km de la cima, mirando al sur', 'tarde'),
    ('II', 'Nangpa La', '5 930 m, sobre el collado del paso de la sal, mirando al este', 'media tarde'),
    ('III', 'Campo Base Avanzado', '5 660 m, en la morrena: la cara noroeste entera', 'tarde'),
    ('IV', 'Campo 1', '6 400 m, el hombro de la arista noroeste, hacia la barrera de hielo', 'última luz'),
    ('V', 'Campo 2', '7 120 m, mirando al oeste: la sombra del Cho Oyu y el Shishapangma a 89 km', 'alba'),
    ('VI', 'Campo 3', '7 450 m, bajo la banda amarilla', 'medianoche, luna'),
    ('VII', 'Cumbre', '8 188 m, en el borde este de la meseta: el Everest, el Lhotse y el Makalu', 'media mañana'),
    ('VIII', 'La ruta, desde el aire', '9 800 m al oeste-noroeste: la ruta normal entera (solo web)', 'tarde'),
]
REPARTO = [   # capítulo, piezas que usa la web
    ('Portada', 'turquesa_teselas'), ('I · Tingri', 'turquesa_tabla, sal_salar_9, turquesa_esquirla'),
    ('II · Nangpa La', 'sal_ladrillo, sastrugi_meseta_9, sal_veta, turquesa_tabla_9 (memoria)'),
    ('III · Campo Base', 'sastrugi_meseta_9, sal_terron'), ('IV · Campo 1', 'sastrugi_cornisa, sastrugi_meseta_9, turquesa_cabujon'),
    ('V · Campo 2', 'luz rasante en vivo, sastrugi_meseta_9, sastrugi_costra'), ('VI · Campo 3', 'sastrugi_penacho, sastrugi_meseta_9'),
    ('VII · Cumbre', 'turquesa_tabla, sastrugi_meseta_9'), ('VIII · La ruta', 'sal_veta y el perfil'),
    ('Colofón', 'turquesa_cuentas'), ('Barra', 'turquesa_cabujon (la cota)'),
]


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def horizonte_svg(ancho=1000, alto=230, etiquetas=True, clase='hz'):
    """El horizonte real desde la cima: acimut en x, elevación aparente en y (exagerada)."""
    pts = HZ['perfil']
    a0, a1 = pts[0][0], pts[-1][0]
    els = [p[1] for p in pts]
    e0, e1 = min(min(els), -3.2), max(max(els), 1.6) + .5
    X = lambda a: (a - a0) / (a1 - a0) * ancho
    Y = lambda v: alto - 12 - (v - e0) / (e1 - e0) * (alto - 24)
    d = 'M' + ' L'.join(f'{X(a):.1f},{Y(v):.1f}' for a, v in pts)
    tierra = d + f' L{ancho},{alto} L0,{alto} Z'
    y0 = Y(0)
    s = [f'<svg class="{clase}" viewBox="0 0 {ancho} {alto}" preserveAspectRatio="none" aria-hidden="true">',
         f'<path d="{tierra}" class="hz-t"/>', f'<line x1="0" y1="{y0:.1f}" x2="{ancho}" y2="{y0:.1f}" class="hz-0"/>',
         f'<path d="{d}" class="hz-l"/>']
    if etiquetas:
        ult = []   # etiquetas ya puestas: (x, y); las cimas juntas (Everest, Lhotse, Makalu) se escalonan hacia arriba
        for c in sorted(HZ['cimas'], key=lambda c: -c['el']):
            if not (a0 <= c['az'] <= a1):
                continue
            x, y = X(c['az']), Y(c['el'])
            ty = y - 12
            while any(abs(x - ux) < 150 and abs(ty - uy) < 30 for ux, uy in ult):
                ty -= 32
            ult.append((x, ty))
            cota = f'{c["m"]:,}'.replace(',', NB)
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" class="hz-c"/>'
                     + (f'<line x1="{x:.1f}" y1="{y - 5:.1f}" x2="{x:.1f}" y2="{ty + 4:.1f}" class="hz-a"/>' if ty < y - 13 else '')
                     + f'<text x="{x:.1f}" y="{ty:.1f}" class="hz-n">{e(c["nombre"])}</text>'
                     f'<text x="{x:.1f}" y="{ty - 14:.1f}" class="hz-d">{cota} m · {str(c["km"]).replace(".", ",")} km · {c["el"]:+.1f}°</text>')
        s.append(f'<text x="4" y="{y0 - 6:.1f}" class="hz-d">0° · la horizontal de la cima</text>')
    s.append('</svg>')
    return ''.join(s)


FIRMA = horizonte_svg(1000, 60, False, 'firma')
PAGS = []


def pag(cuerpo, seccion='', clase='', folio=True):
    PAGS.append((cuerpo, seccion, clase, folio))


def pieza(clave, ancho=None, zona=True, extra_cls=''):
    extra, dentro, w, _ = PIEZAS[clave]
    cls = clave.replace('_', '-')
    return (f'<div class="pieza {cls} {extra} {extra_cls}{" con-zona" if zona else ""}" '
            f'style="width:{ancho or w}px">{dentro}</div>')


# ------------------------------------------------------------------ 1 · portada
pag(f'''<img class="fondo" src="img/lamina_07.jpg" alt="">
<div class="portada-velo"></div>
<div class="portada-txt">
  <p class="kick">Los 14 ochomiles · <b>10</b> / 14 · manual de identidad</p>
  <h1>Cho<br>Oyu</h1>
  <p class="cota">8{NB}188 <span>m</span></p>
  <p class="lema">La Diosa Turquesa · identidad «Meseta»</p>
</div>
<div class="portada-hz">{horizonte_svg(1000, 120, False, 'firma')}</div>''', '', 'portada', False)

# ------------------------------------------------------------------ 2 · concepto
pag(f'''<div class="dos">
<div>
  <p class="kick">01 · concepto</p>
  <h2>La meseta cimera</h2>
  <p class="grande">La cima del Cho Oyu no es una punta: es una meseta tan ancha que hay que cruzarla hasta el borde
  del este. Solo allí, de pronto, aparece el Everest, a 29 km, con el Lhotse al lado y el Makalu detrás.</p>
  <p>La identidad cuenta esa travesía. Tres materiales de la montaña y de su gente hacen de fondo a los textos:
  la <b>nieve venteada</b> que el viento talla en la meseta, la <b>turquesa</b> de la Diosa y la <b>costra de
  sal</b> que las caravanas de yaks subían de Tingri al Nangpa La. Su firma es el <b>horizonte real</b> visto desde
  la cima, calculado sobre el relieve Copernicus: en la web es la barra de avance, por la que un punto cruza la
  meseta hasta el Everest.</p>
  <p>El tono es el de la sombra del hielo a ocho mil metros: verde muy oscuro, nieve fría, la turquesa como único
  acento vivo y la caliza de la banda amarilla para las cotas.</p>
</div>
<div class="indice">
  <p class="kick">contenido</p>
  <ol>
    <li><span>Concepto</span><i>2</i></li><li><span>La firma: el horizonte desde la cima</span><i>3</i></li>
    <li><span>Paleta</span><i>4</i></li><li><span>Contrastes</span><i>5</i></li>
    <li><span>Tipografía</span><i>6</i></li><li><span>Escala, ritmo y movimiento</span><i>7</i></li>
    <li><span>El sistema de piezas</span><i>8</i></li><li><span>Las 19 piezas, una por página</span><i>9–27</i></li>
    <li><span>Las transiciones de la web</span><i>28</i></li><li><span>La web en escritorio y en móvil</span><i>29–30</i></li>
    <li><span>Las ocho láminas</span><i>31–38</i></li><li><span>Créditos, licencias y cómo regenerarlo</span><i>39</i></li>
  </ol>
</div>
</div>''', 'Concepto')

# ------------------------------------------------------------------ 3 · la firma
pag(f'''<p class="kick">02 · la firma</p>
<h2>El horizonte desde la cima</h2>
<div class="hz-grande">{horizonte_svg(1000, 260)}</div>
<div class="tres">
  <p><b>Qué es.</b> La línea del cielo vista desde la cima del Cho Oyu (8 188 m), del acimut {HZ["perfil"][0][0]:.0f}° al
  {HZ["perfil"][-1][0]:.0f}°: un rayo por cada cuarto de grado sobre el modelo Copernicus GLO-30/90, con curvatura
  terrestre y refracción. La elevación está exagerada para que se lea.</p>
  <p><b>Dónde va.</b> Es la barra de avance de la web: un punto turquesa la recorre mientras bajas y llega al Everest
  en el capítulo de la cumbre. Es también la silueta con la que entra la lámina de la cumbre, y el filete del pie
  de cada página de este manual.</p>
  <p><b>Reglas.</b> Nunca se dibuja inventada ni simétrica: siempre sale de <code>horizonte_cima.json</code>. Va en
  nieve tenue sobre la sombra del hielo; lo recorrido, en turquesa. La horizontal de la cima, en caliza punteada.</p>
</div>''', 'La firma')

# ------------------------------------------------------------------ 4 · paleta
fichas = []
for nombre, c in TOK['color'].items():
    r, g, b = hexrgb(c['valor'])
    claro = (r * .299 + g * .587 + b * .114) > 140
    fichas.append(f'''<div class="color{' claro' if claro else ''}" style="background:{c['valor']}">
  <b>{e(nombre)}</b><code>{c['valor']}</code><code>rgb {r} {g} {b}</code><span>{e(c['uso'])}</span>
  <em>ΔE₀₀ {TOK['distancia_serie'].get(nombre, 0):.1f} a la serie</em></div>''')
pag(f'''<p class="kick">03 · paleta</p><h2>Ocho colores, un acento</h2>
<div class="paleta">{''.join(fichas)}</div>
<p class="nota">ΔE₀₀: distancia CIEDE2000 al color más cercano de los 191 de las otras webs de la serie y de las propuestas
no elegidas. Los acentos quedan a 10 o más; los neutros, a 6 o más. La turquesa es el único color vivo: la cota del
momento, los enlaces, el punto del horizonte y la ruta.</p>''', 'Paleta')

# ------------------------------------------------------------------ 5 · contrastes
filas = []
for c in TOK['contraste']:
    t, f, ra = c['texto'], c['fondo'], c['ratio']
    nivel = 'AAA' if ra >= 7 else 'AA' if ra >= 4.5 else 'AA grande' if ra >= 3 else 'solo decorativo'
    ct, cf = TOK['color'][t]['valor'], TOK['color'][f]['valor']
    filas.append(f'<tr><td><span class="muestra" style="background:{cf};color:{ct}">Aa 8{NB}188</span></td>'
                 f'<td>{e(t)}</td><td>{e(f)}</td><td class="num">{ra:.2f}{NB}:{NB}1</td><td>{nivel}</td></tr>')
pag(f'''<p class="kick">04 · contrastes</p><h2>Se lee a ocho mil metros</h2>
<table class="contrastes"><thead><tr><th>muestra</th><th>texto</th><th>fondo</th><th>contraste</th><th>WCAG 2</th></tr></thead>
<tbody>{''.join(filas)}</tbody></table>
<p class="nota">Sobre las piezas (nieve, turquesa y sal) el texto va siempre en sombra del hielo, por encima de 9 : 1 en
sus zonas seguras. Sobre las láminas, el texto lleva la sombra <code>--sombra-texto-sobre-lamina</code> y un velo.</p>''',
    'Contrastes')

# ------------------------------------------------------------------ 6 · tipografía
pag(f'''<p class="kick">05 · tipografía</p><h2>Ancha como la meseta</h2>
<div class="tipos">
  <div><p class="t-nombre">Unbounded</p><p class="t-muestra un">Cho Oyu<br>8{NB}188</p>
    <p>Títulos, nombres de capítulo y cifras grandes. 800 para titulares, 600 para la cota y las cifras medianas, 400 en
    rótulos grandes. Su anchura es la de la meseta cimera.</p><code>--fuente-titulo</code></div>
  <div><p class="t-nombre">Literata</p><p class="t-muestra li">La meseta es tan ancha que hay que <i>cruzarla</i>.</p>
    <p>El texto de lectura: 400 y 600, y la cursiva 400 para las citas, los títulos de libros y la memoria. Pensada
    para leer largo en pantalla, con un aire de libro de viajes.</p><code>--fuente-texto</code></div>
  <div><p class="t-nombre">Red Hat Mono</p><p class="t-muestra rh">28.0942 N · 86.6608 E<br>C2 · 7 120 m · 11°</p>
    <p>Cotas, coordenadas, fichas, rótulos y el pie de las láminas: 400 y 500, en versalitas espaciadas para los
    rótulos de las piezas.</p><code>--fuente-cotas</code></div>
</div>
<p class="nota">Las tres son SIL Open Font License 1.1 y van en <code>fuentes/</code> en woff2 por subconjuntos (latín y latín
extendido). El nombre tibetano, <span class="bo">ཇོ་བོ་དབུ་ཡག</span>, usa un subconjunto de Noto Serif Tibetan con solo sus
ocho signos (4 KB).</p>''', 'Tipografía')

# ------------------------------------------------------------------ 7 · escala, ritmo y movimiento
tam = ''.join(f'<div class="esc"><code>--tam-{k}</code><span style="font-size:{re.findall(r"([0-9.]+)rem", v)[-1]}rem">'
              f'{ {"xl": "Cumbre", "xxl": "Cima", "cifra": "8 188"}.get(k, "La Diosa Turquesa") }</span><i>{e(v)}</i></div>'
              for k, v in TOK['tamano'].items())
esp = ''.join(f'<div class="esp"><i style="width:{v}"></i><code>--esp-{k} · {v}</code></div>' for k, v in TOK['espacio'].items())


def curva(nombre, cb):
    x1, y1, x2, y2 = [float(v) for v in cb[cb.index('(') + 1:-1].split(',')]
    P = lambda x, y: (10 + x * 100, 110 - y * 80)
    a, b, c, d = P(0, 0), P(x1, y1), P(x2, y2), P(1, 1)
    return (f'<figure class="curva"><svg viewBox="0 0 120 125"><path d="M{a[0]},{a[1]} C{b[0]},{b[1]} {c[0]},{c[1]} {d[0]},{d[1]}"/>'
            f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/><line x1="{d[0]}" y1="{d[1]}" x2="{c[0]}" y2="{c[1]}"/></svg>'
            f'<figcaption><b>{nombre}</b> <code>{cb}</code></figcaption></figure>')


mov = TOK['movimiento']
pag(f'''<p class="kick">06 · escala, ritmo y movimiento</p><h2>Escala fluida</h2>
<div class="escala-grid"><div class="escala">{tam}</div>
<div><div class="espacios">{esp}</div>
<div class="curvas">{curva('suave', mov['suave'])}{curva('viento', mov['viento'])}{curva('grieta', mov['grieta'])}</div>
<p class="nota">Tiempos: corto {mov['corto']}, medio {mov['medio']}, largo {mov['largo']}. <b>Viento</b> arranca lento y barre:
el frente de nieve y las piezas de nieve. <b>Grieta</b> se pasa y vuelve: la sal que se asienta. <b>Suave</b>, todo lo
demás. Con «reducir movimiento», solo fundidos. Interlineado de lectura {TOK['interlineado']['texto']}; radios
{TOK['radio']['rotulo']} (rótulos) y {TOK['radio']['bloque']} (bloques).</p></div></div>''', 'Escala')

# ------------------------------------------------------------------ 8 · el sistema
fams = ''.join(f'''<div class="fam"><img src="img/{ejemplo}.jpg" alt=""><h3>{nombre}</h3><p>{material}.</p>
<p class="uso">{uso}</p><p class="lista">{', '.join(k.split('_', 1)[1] for k in PIEZAS if k.startswith(f + '_'))}</p></div>'''
               for (f, nombre, material, uso), ejemplo in zip(FAMILIAS, ('sastrugi_cornisa', 'turquesa_tabla', 'sal_salar')))
rep = ''.join(f'<tr><td>{e(c)}</td><td><code>{e(p)}</code></td></tr>' for c, p in REPARTO)
pag(f'''<p class="kick">07 · el sistema de piezas</p><h2>Nieve, turquesa y sal</h2>
<div class="sistema"><div class="fams">{fams}</div>
<div><table class="reparto"><thead><tr><th>capítulo</th><th>piezas</th></tr></thead><tbody>{rep}</tbody></table>
<p class="nota">Reglas: el texto largo va siempre sobre nieve (<code>sastrugi_meseta_9</code>); lo esencial y la memoria,
sobre turquesa; las cifras, fechas y tablas, sobre sal. Nunca dos turquesas seguidas, y una sola pieza de
turquesa grande por capítulo. Las piezas fijas no se deforman: se escalan con su <code>aspect-ratio</code>; las de 9 cortes
crecen con el texto.</p></div></div>''', 'Sistema')

# ------------------------------------------------------------------ 9-27 · una página por pieza
for f, nombre, _, _ in FAMILIAS:
    for clave in [k for k in PIEZAS if k.startswith(f + '_')]:
        m = META[clave]
        extra, dentro, w, para = PIEZAS[clave]
        z, zp = m['zona'], m['zona_px']
        cls = clave.replace('_', '-')
        if m.get('nueve'):
            t, r, b, l = m['nueve']
            demo = (f'<div class="nueve-demo">{pieza(clave, 560)}</div>')
            tec = f'''<dt>técnica</dt><dd>9 cortes: las esquinas quedan fijas y los bordes y el centro se repiten
(<code>round</code>), así que crece en alto y en ancho sin deformar el canto.</dd>
<dt>corte</dt><dd><code>{t} {r} {b} {l}</code> px sobre la imagen a 2x</dd>
<dt>zona segura</dt><dd>el padding de la pieza: el texto nunca pisa el canto; en pantallas estrechas borde y padding
encogen juntos</dd>
<dt>CSS</dt><dd><code>&lt;div class="pieza {cls}"&gt;…&lt;/div&gt;</code></dd>'''
        else:
            ancho = min(560, round(400 * m['ancho'] / m['alto'])) if m['alto'] > m['ancho'] * .6 else 600
            if clave == 'sastrugi_penacho':
                ancho = 250
            demo = f'<div class="fija-demo">{pieza(clave, ancho)}</div>'
            tec = f'''<dt>técnica</dt><dd>proporción fija <code>{m["ancho"]} / {m["alto"]}</code>: se escala, no se deforma</dd>
<dt>zona segura</dt><dd>x {zp[0]}–{zp[2]} px, y {zp[1]}–{zp[3]} px ({z[0]*100:.1f}–{z[2]*100:.1f} % × {z[1]*100:.1f}–{z[3]*100:.1f} %)</dd>
<dt>CSS</dt><dd><code>&lt;div class="pieza {cls}"&gt;&lt;div class="pz"&gt;…&lt;/div&gt;&lt;/div&gt;</code>: el
<code>.pz</code> lleva el padding de la zona</dd>'''
        pag(f'''<div class="ficha-pieza">
<div class="lienzo">{demo}</div>
<div class="datos"><p class="kick">{e(nombre)}</p><h2 class="h-pieza">{e(clave.split('_', 1)[1].replace('_9', ' · 9 cortes'))}</h2>
<p class="grande">{e(para)}</p>
<dl><dt>archivo</dt><dd><code>plantillas/{m['archivo']}</code> · {m['ancho']} × {m['alto']} px (2x), RGBA con sombra</dd>
<dt>uso</dt><dd>{e(m['uso'])}</dd>{tec}</dl>
<p class="leyenda-zona"><i></i> zona segura <i class="borde"></i> caja de la pieza</p></div></div>''', f'Piezas · {nombre}')

# ------------------------------------------------------------------ 28 · transiciones
pag('''<p class="kick">08 · movimiento en la web</p><h2>Tres maneras de llegar</h2>
<div class="trans">
<figure class="t-grande"><img src="img/trans_viento.jpg" alt=""><figcaption><b>Viento.</b> Los capítulos de montaña: un frente de nieve
venteada barre la lámina de oeste a este, arrastra la que se va y asienta la nueva. Ligado al scroll.</figcaption></figure>
<figure><img src="img/trans_grieta.jpg" alt=""><figcaption><b>Grieta.</b> La gente, el paso y la ruta: la lámina se cuartea
como la costra de sal desde donde está el puntero, y las losas caen una a una.</figcaption></figure>
<figure><img src="img/trans_horizonte.jpg" alt=""><figcaption><b>Horizonte.</b> Solo la cumbre: la lámina sube con la silueta
real del horizonte desde la cima, y lo primero que asoma es el Everest.</figcaption></figure>
</div>''', 'Transiciones')

# ------------------------------------------------------------------ 29-30 · la web
pag('''<p class="kick">09 · la web · escritorio</p><h2>De Tingri a la meseta</h2>
<div class="web4">
<figure><img src="img/web_portada.jpg" alt=""><figcaption>Portada: Tingri, a 54 km</figcaption></figure>
<figure><img src="img/web_tingri.jpg" alt=""><figcaption>I · turquesa y sal sobre la llanura; el Cho Oyu marcado con su cota</figcaption></figure>
<figure><img src="img/web_cba_ruta.jpg" alt=""><figcaption>III · la ruta se dibuja con el scroll, con lo que la montaña tapa en discontinua</figcaption></figure>
<figure><img src="img/web_cumbre.jpg" alt=""><figcaption>VII · en la cumbre, el Everest deja de estar «detrás, oculto»</figcaption></figure>
</div>''', 'La web')
pag('''<p class="kick">10 · la web · móvil</p><h2>En el bolsillo</h2>
<div class="movil4">
<figure><img src="img/movil_portada.jpg" alt=""><figcaption>Recorte vertical propio de cada lámina</figcaption></figure>
<figure><img src="img/movil_tingri.jpg" alt=""><figcaption>Los bordes de 9 cortes encogen con la pantalla</figcaption></figure>
<figure><img src="img/movil_c2.jpg" alt=""><figcaption>V · la luz rasante del alba sobre la nieve</figcaption></figure>
<figure><img src="img/movil_cumbre.jpg" alt=""><figcaption>La barra del horizonte, siempre abajo</figcaption></figure>
</div>''', 'La web')

# ------------------------------------------------------------------ 31-38 · láminas
for i, (num, tit, desde, luz) in enumerate(LAMINAS, 1):
    pag(f'''<img class="fondo" src="img/lamina_{i:02d}.jpg" alt="">
<div class="pie-lamina"><b>{num}</b><span><b>{e(tit)}</b> · {e(desde)} · {e(luz)}</span></div>''', '', 'lamina', False)

# ------------------------------------------------------------------ 39 · créditos
pag(f'''<p class="kick">11 · créditos</p><h2>Cómo está hecho</h2>
<div class="dos">
<div>
<p>Las láminas están pintadas a pincel seco por código sobre el modelo digital de elevación <b>Copernicus DEM GLO-30
y GLO-90</b>, © DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, provisto bajo COPERNICUS por la Unión
Europea y la ESA. Las piezas (nieve, turquesa y sal) se pintan también por código: relieve procedural, normales,
luz rasante con sombras arrojadas, especular y oclusión.</p>
<p>Fuentes: Unbounded, Literata, Red Hat Mono y Noto Serif Tibetan, SIL Open Font License 1.1 (licencias en
<code>fuentes/</code>).</p>
<p>Historia y lugares contrastados con: Wikipedia (Cho Oyu, Nangpa La, Tingri, Pasang Dawa Lama, Herbert Tichy, Claude
Kogan), Explorersweb, Alpine Journal (1953 y 1955), American Alpine Journal, Himalayan Database, Amnistía Internacional
e International Campaign for Tibet; H. Tichy, <i>Cho Oyu – Gnade der Götter</i> (Viena, 1955).</p>
</div>
<div>
<p class="kick">regenerarlo todo</p>
<pre>cd codigo
python3 tokens.py             # tokens.css / tokens.json
python3 fuentes.py ../fuentes # woff2 + OFL + fuentes.css
python3 plantillas.py         # las 19 piezas a 2x
python3 web.py                # plantillas.css
python3 muestrario.py ..      # muestrario.html
python3 manual_imagenes.py .. ../../laminas
node maquetas.js ../.. ../manual/img
python3 manual.py ..
node manual_pdf.js
python3 empaquetar_identidad.py .. ../../Cho_Oyu_identidad.zip</pre>
</div></div>''', 'Créditos')


# ------------------------------------------------------------------ montaje
def armar():
    paginas = []
    for n, (cuerpo, seccion, clase, folio) in enumerate(PAGS, 1):
        pie = (f'<footer class="folio"><span>Cho Oyu · Meseta</span><span>{e(seccion)}</span><span>{n}</span></footer>'
               f'<div class="firma-pie">{FIRMA}</div>') if folio else ''
        paginas.append(f'<section class="pag {clase}">{cuerpo}{pie}</section>')
    return f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>Cho Oyu · manual de identidad Meseta</title>
<link rel="stylesheet" href="../fuentes/fuentes.css"><link rel="stylesheet" href="../tokens.css">
<link rel="stylesheet" href="piezas_manual.css"><link rel="stylesheet" href="../piezas.css">
<link rel="stylesheet" href="manual.css"></head>
<body>
{chr(10).join(paginas)}
</body></html>
'''


def piezas_manual():
    """plantillas.css con las piezas en JPEG sobre el color de la página (ver manual_imagenes.py)."""
    css = open(os.path.join(IDENT, 'plantillas', 'plantillas.css'), encoding='utf-8').read()
    css = re.sub(r'url\(([a-z_0-9]+)\.webp\)', r'url(img/\1.jpg)', css)
    return '/* Generado por manual.py: plantillas.css con las piezas en JPEG para el PDF. */\n' + css


MANUAL_CSS = r'''
@page { size: 297mm 210mm; margin: 0; }
html, body { margin: 0; background: #071A16; }
body { -webkit-print-color-adjust: exact; print-color-adjust: exact; font-family: var(--fuente-texto); color: var(--color-nieve); }
.pag { position: relative; width: 297mm; height: 210mm; overflow: hidden; box-sizing: border-box; padding: 15mm 18mm 22mm;
  background: var(--color-sombra-del-hielo); break-after: page; page-break-after: always; font-size: 10.5pt; line-height: 1.55; }
.pag + .pag { margin-top: 0; }
@media screen { .pag { margin: 0 auto 12px; box-shadow: 0 10px 30px rgba(0,0,0,.4); } }
h2 { font-family: var(--fuente-titulo); font-weight: 800; font-size: 30pt; line-height: 1; margin: 2mm 0 7mm; letter-spacing: -.005em; }
h3 { font-family: var(--fuente-titulo); font-weight: 600; font-size: 13pt; margin: 3mm 0 1mm; }
p { margin: 0 0 3mm; }
code, pre { font-family: var(--fuente-cotas); font-size: .86em; color: var(--color-caliza); }
pre { font-size: 8.6pt; line-height: 1.55; background: var(--color-abismo); padding: 5mm 6mm; border-radius: 4px; margin: 0; white-space: pre; }
.kick { font-family: var(--fuente-cotas); font-size: 8.5pt; letter-spacing: .14em; text-transform: uppercase; color: var(--color-diosa-turquesa); margin: 0; }
.grande { font-size: 13pt; line-height: 1.5; }
.nota { font-size: 9pt; color: var(--color-nieve-tenue); max-width: 175mm; }
.bo { font-family: "Noto Serif Tibetan", serif; }
.folio { position: absolute; left: 18mm; right: 18mm; bottom: 7mm; display: flex; justify-content: space-between;
  font-family: var(--fuente-cotas); font-size: 7.5pt; color: var(--color-nieve-tenue); letter-spacing: .06em; }
.firma-pie { position: absolute; left: 0; right: 0; bottom: 11mm; height: 7mm; opacity: .55; }
.firma { width: 100%; height: 100%; display: block; }
.firma .hz-t { fill: rgba(18,56,47,.7); } .firma .hz-l { fill: none; stroke: var(--color-nieve-tenue); stroke-width: 1; vector-effect: non-scaling-stroke; }
.firma .hz-0 { display: none; }
.dos { display: grid; grid-template-columns: 1.25fr 1fr; gap: 14mm; }
.tres { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8mm; font-size: 9.5pt; margin-top: 6mm; }

/* portada y láminas */
.portada, .lamina { padding: 0; }
.fondo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.portada-velo { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(7,26,22,.9), rgba(7,26,22,.55) 45%, rgba(7,26,22,0) 75%),
  linear-gradient(0deg, rgba(7,26,22,.85), rgba(7,26,22,0) 35%); }
.portada-txt { position: absolute; left: 20mm; top: 24mm; }
.portada h1 { font-family: var(--fuente-titulo); font-weight: 800; font-size: 104pt; line-height: .84; margin: 5mm 0 4mm; }
.portada .kick b { color: var(--color-nieve); font-weight: 500; }
.portada .cota { font-family: var(--fuente-titulo); font-weight: 600; font-size: 28pt; margin: 0; }
.portada .cota span { font-family: var(--fuente-cotas); font-size: 12pt; color: var(--color-caliza); }
.portada .lema { font-style: italic; font-size: 18pt; color: var(--color-diosa-turquesa); }
.portada-hz { position: absolute; left: 0; right: 0; bottom: 8mm; height: 22mm; }
.portada-hz .hz-l { stroke: var(--color-diosa-turquesa); stroke-width: 1.6; }
.portada-hz .hz-t { fill: rgba(7,26,22,.6); }
.pie-lamina { position: absolute; left: 0; right: 0; bottom: 0; display: flex; gap: 6mm; align-items: baseline; padding: 14mm 14mm 7mm;
  background: linear-gradient(0deg, rgba(7,26,22,.88), rgba(7,26,22,0)); font-family: var(--fuente-cotas); font-size: 9pt; color: var(--color-nieve); }
.pie-lamina > b { font-family: var(--fuente-titulo); font-size: 22pt; color: var(--color-diosa-turquesa); }
.pie-lamina span b { font-family: var(--fuente-titulo); font-weight: 600; font-size: 11pt; }

/* índice */
.indice ol { list-style: none; margin: 4mm 0 0; padding: 0; counter-reset: i; }
.indice li { display: flex; gap: 4mm; align-items: baseline; padding: 2mm 0; border-bottom: 1px solid var(--color-grieta); font-size: 10.5pt; }
.indice li span { flex: 1; } .indice li i { font-style: normal; font-family: var(--fuente-cotas); color: var(--color-caliza); font-size: 9pt; }

/* firma grande */
.hz-grande { background: linear-gradient(180deg, rgba(10,79,110,.35), rgba(7,26,22,0)); border-radius: 4px; padding: 12mm 0 0; }
.hz { width: 100%; height: 70mm; display: block; overflow: visible; }
.hz .hz-t { fill: rgba(18,56,47,.85); } .hz .hz-l { fill: none; stroke: var(--color-nieve); stroke-width: 1.4; vector-effect: non-scaling-stroke; }
.hz .hz-0 { stroke: var(--color-caliza); stroke-dasharray: 2 5; vector-effect: non-scaling-stroke; }
.hz .hz-c { fill: var(--color-diosa-turquesa); }
.hz .hz-a { stroke: var(--color-diosa-turquesa); stroke-width: 1; opacity: .6; }
.hz .hz-n { fill: var(--color-nieve); font-family: var(--fuente-titulo); font-weight: 600; font-size: 13px; text-anchor: middle; }
.hz .hz-d { fill: var(--color-caliza); font-family: var(--fuente-cotas); font-size: 10px; text-anchor: middle; }
.hz text.hz-d:last-child { text-anchor: start; }

/* paleta */
.paleta { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4mm; }
.color { height: 52mm; border-radius: 4px; padding: 4mm; box-sizing: border-box; display: flex; flex-direction: column; gap: 1mm;
  color: var(--color-nieve); font-size: 8.5pt; line-height: 1.35; box-shadow: inset 0 0 0 1px rgba(220,239,229,.12); }
.color.claro { color: var(--color-sombra-del-hielo); }
.color b { font-family: var(--fuente-titulo); font-weight: 600; font-size: 11pt; }
.color code { color: inherit; opacity: .85; }
.color span { margin-top: auto; }
.color em { font-style: normal; font-family: var(--fuente-cotas); font-size: 7.5pt; opacity: .75; }

/* contrastes */
table { border-collapse: collapse; width: 100%; }
.contrastes th, .reparto th { text-align: left; font-family: var(--fuente-cotas); font-weight: 500; font-size: 8pt; text-transform: uppercase;
  letter-spacing: .1em; color: var(--color-nieve-tenue); padding: 0 3mm 2mm 0; }
.contrastes td { padding: 1.6mm 3mm 1.6mm 0; border-top: 1px solid var(--color-grieta); font-size: 9.5pt; }
.contrastes .num { font-family: var(--fuente-cotas); }
.muestra { display: inline-block; padding: 1mm 4mm; border-radius: 3px; font-family: var(--fuente-titulo); font-weight: 600; font-size: 10pt;
  box-shadow: inset 0 0 0 1px rgba(220,239,229,.15); }

/* tipografía */
.tipos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10mm; }
.tipos > div { border-top: 2px solid var(--color-diosa-turquesa); padding-top: 4mm; font-size: 9.5pt; }
.t-nombre { font-family: var(--fuente-cotas); font-size: 9pt; color: var(--color-caliza); letter-spacing: .08em; }
.t-muestra { margin: 2mm 0 5mm; line-height: 1.05; }
.t-muestra.un { font-family: var(--fuente-titulo); font-weight: 800; font-size: 40pt; }
.t-muestra.li { font-family: var(--fuente-texto); font-size: 26pt; line-height: 1.2; }
.t-muestra.rh { font-family: var(--fuente-cotas); font-size: 17pt; line-height: 1.4; color: var(--color-caliza); }

/* escala */
.escala-grid { display: grid; grid-template-columns: 1.3fr 1fr; gap: 10mm; }
.esc { display: grid; grid-template-columns: 22mm 1fr; align-items: baseline; gap: 0 3mm; border-bottom: 1px solid var(--color-grieta); padding: 1mm 0; }
.esc span { font-family: var(--fuente-titulo); font-weight: 800; line-height: 1.05; white-space: nowrap; overflow: hidden; }
.esc i { grid-column: 2; font-style: normal; font-family: var(--fuente-cotas); font-size: 7pt; color: var(--color-nieve-tenue); }
.esc code { font-size: 7.5pt; }
.espacios { display: grid; gap: 1.2mm; margin-bottom: 5mm; }
.esp { display: flex; align-items: center; gap: 3mm; } .esp i { display: block; height: 3mm; background: var(--color-diosa-turquesa); border-radius: 1px; }
.esp code { font-size: 7.5pt; }
.curvas { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }
.curva { margin: 0; } .curva svg { width: 100%; height: 30mm; background: var(--color-abismo); border-radius: 3px; }
.curva path { fill: none; stroke: var(--color-diosa-turquesa); stroke-width: 2.4; }
.curva line { stroke: var(--color-caliza); stroke-width: 1; stroke-dasharray: 2 3; }
.curva figcaption { font-size: 8pt; } .curva figcaption code { font-size: 6.5pt; }

/* sistema */
.sistema { display: grid; grid-template-columns: 1.45fr 1fr; gap: 10mm; }
.fams { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5mm; }
.fam img { width: 100%; height: 30mm; object-fit: contain; }
.fam p { font-size: 9pt; } .fam .uso { color: var(--color-diosa-turquesa); font-style: italic; }
.fam .lista { font-family: var(--fuente-cotas); font-size: 7.5pt; color: var(--color-caliza); }
.reparto td { padding: 1.3mm 3mm 1.3mm 0; border-top: 1px solid var(--color-grieta); font-size: 8.8pt; vertical-align: top; }
.reparto td code { font-size: 7.6pt; }

/* fichas de pieza */
.ficha-pieza { display: grid; grid-template-columns: 1.55fr 1fr; gap: 10mm; height: 100%; }
.lienzo { display: grid; place-items: center; border-radius: 4px; background: var(--color-sombra-del-hielo);
  box-shadow: inset 0 0 0 1px var(--color-grieta); overflow: hidden; }
.fija-demo .pieza { max-width: 165mm; }
.nueve-demo { display: flex; gap: 5mm; align-items: center; }   /* sin transform: Chrome rasterizaría el border-image */
.h-pieza { font-size: 24pt; margin-bottom: 4mm; }
.datos dl { display: grid; grid-template-columns: 22mm 1fr; gap: 2mm 3mm; font-size: 9pt; margin: 4mm 0; }
.datos dt { font-family: var(--fuente-cotas); font-size: 7.8pt; text-transform: uppercase; letter-spacing: .1em; color: var(--color-nieve-tenue); padding-top: .4mm; }
.datos dd { margin: 0; } .datos dd code { font-size: 7.8pt; word-break: break-all; }
.leyenda-zona { font-family: var(--fuente-cotas); font-size: 8pt; color: var(--color-nieve-tenue); display: flex; align-items: center; gap: 2mm; }
.leyenda-zona i { width: 6mm; height: 3.5mm; background: rgba(255,92,92,.25); outline: 1px dashed #ff6b6b; display: inline-block; }
.leyenda-zona i.borde { background: none; outline: 1px dashed rgba(220,239,229,.6); margin-left: 4mm; }
.con-zona { outline: 1px dashed rgba(220,239,229,.6); }
.con-zona > .pz { background-color: rgba(255,92,92,.18); background-clip: content-box; outline: 1px dashed #ff6b6b; outline-offset: -1px; }
.con-zona.texto { background-color: rgba(255,92,92,.18); background-clip: content-box; }

/* transiciones y web */
.trans { display: grid; grid-template-columns: 2fr 1fr; grid-template-rows: auto auto; gap: 4mm 6mm; }
.trans .t-grande { grid-row: span 2; }
.trans img { height: 100%; max-height: 104mm; object-fit: cover; }
.trans figure:not(.t-grande) img { height: 42mm; }
.trans img, .web4 img { width: 100%; border-radius: 3px; display: block; }
figure { margin: 0; } figcaption { font-size: 8.8pt; color: var(--color-nieve-tenue); padding-top: 2mm; line-height: 1.45; }
figcaption b { color: var(--color-nieve); }
.web4 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 4mm 6mm; }
.web4 img { height: 61mm; object-fit: cover; }
.movil4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7mm; }
.movil4 img { width: 100%; height: 118mm; object-fit: cover; object-position: top; border-radius: 6mm; border: 2.2mm solid #000; box-sizing: border-box; display: block; }
'''

os.makedirs(MAN, exist_ok=True)
open(os.path.join(MAN, 'manual.html'), 'w', encoding='utf-8').write(armar())
open(os.path.join(MAN, 'manual.css'), 'w', encoding='utf-8').write('/* Generado por manual.py. */' + MANUAL_CSS)
open(os.path.join(MAN, 'piezas_manual.css'), 'w', encoding='utf-8').write(piezas_manual())
print('manual.html', len(PAGS), 'páginas')
