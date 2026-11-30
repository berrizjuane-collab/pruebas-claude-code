"""Texto real para cada pieza de la identidad «Meseta»: el mismo que lleva la web del Cho Oyu (o sacado de las
mismas fuentes, en datos/investigacion.md).  Lo usan el muestrario y el manual.

Cada entrada: (clases extra de la pieza, HTML de dentro, ancho de muestra en px, para qué sirve en una frase).
Las piezas fijas llevan su contenido en un `.pz` (que tiene el padding de la zona segura); las de 9 cortes, en
párrafos sueltos o en un `.pz` sin padding (el padding lo pone la pieza).
"""

NB = ' '

PIEZAS = {
    # ------------------------------------------------------------------ nieve venteada (sastrugi)
    'sastrugi_meseta': ('', f'''<div class="pz"><p class="pz-k">V · Campo 2 · 7{NB}120 m · alba</p>
<p class="pz-x">El sol, todavía a la espalda, proyecta la sombra del Cho Oyu sobre el Tíbet: una cuña azul que se pierde
85 km hacia el oeste. Más allá, el alba enciende el Shishapangma, a 89 km.</p></div>''', 620,
        'Texto de los capítulos de montaña cuando cabe en una pieza de proporción fija.'),
    'sastrugi_meseta_9': ('texto', '''<div class="pz"><p>El Nangpa La es un collado de hielo entre el Tíbet y el valle de Thame. Para los sherpas era el camino
comercial a Tingri y el de peregrinación a Rongbuk. Por él cruzaban a lomos de yak la sal y la lana de la meseta y el
grano de los valles del sur.</p>
<p>Por aquí, según su tradición oral, bajaron del Kham los cuatro clanes que fundaron el pueblo sherpa, entre los
siglos XV y XVI.</p></div>''', 560, 'El bloque de lectura de la web: crece con el texto sin deformar el canto.'),
    'sastrugi_cornisa': ('', '''<div class="pz"><p class="pz-k">IV · última luz</p><h3 class="pz-t">Campo 1</h3>
<p class="pz-k">6 400 m · hacia la barrera de hielo</p></div>''', 620,
        'Apertura de capítulo: número, nombre y cota bajo la cornisa de nieve.'),
    'sastrugi_costra': ('', '''<div class="pz"><p class="pz-k">1954 · la tormenta</p>
<p class="pz-x">A unos 7 000 m, una tormenta rasgó las tiendas de los austriacos y a Herbert Tichy se le congelaron las
manos. Pasang Dawa Lama y Angnima Sherpa se las calentaron entre los muslos.</p></div>''', 560,
        'Datos duros y avisos: la tormenta, las congelaciones, los límites de la fidelidad.'),
    'sastrugi_penacho': ('', '''<div class="pz"><p class="pz-k">la carrera de 1954</p><h3 class="pz-t">Tres días</h3>
<p class="pz-x">Pasang Dawa Lama volvió desde Marlung por el Nangpa La en tres días, para no quedarse fuera de la
cumbre.</p></div>''', 340, 'Columna estrecha y móvil: una anécdota con su título.'),
    'sastrugi_bloque': ('', '''<div class="pz pz-centro"><p class="pz-cifra">39°</p>
<p class="pz-k">el resalte de la banda amarilla</p></div>''', 420, 'Una cifra o un dato con su rótulo.'),
    'sastrugi_ventisquero': ('', f'''<div class="pz"><p class="pz-k">VI · Campo 3 · 7{NB}450 m · medianoche</p></div>''', 760,
        'Pie de lámina y separador: una línea de rótulo sobre el ventisquero.'),
    # ------------------------------------------------------------------ turquesa
    'turquesa_tabla': ('', '''<div class="pz"><p class="pz-k">19 · X · 1954 · 15 h</p><h3 class="pz-t">Gracia de los dioses</h3>
<p class="pz-x">Herbert Tichy, Sepp Jöchler y Pasang Dawa Lama, sin oxígeno, por la arista noroeste.</p></div>''', 600,
        'Lo esencial: el nombre, la cumbre, una cita corta.'),
    'turquesa_tabla_9': ('texto memoria', '''<div class="pz"><p class="pz-k">30 de septiembre de 2006</p>
<p>Hacia las 10:30, la policía armada china abrió fuego contra un grupo de unos 75 refugiados tibetanos que cruzaban el
Nangpa La. Murió Kelsang Namtso, monja, de 17 años. Lo vieron decenas de alpinistas desde el Campo Base Avanzado.</p></div>''', 560,
        'Citas y memoria de cualquier tamaño; con la clase `memoria`, el lazo de luto.'),
    'turquesa_cabujon': ('', f'''<div class="pz pz-centro"><p class="pz-cifra">8{NB}188</p><p class="pz-k">metros · la cima</p></div>''', 360,
        'La cota del momento: en la web, el cabujón de la barra.'),
    'turquesa_esquirla': ('', '''<div class="pz"><p class="pz-k">el nombre</p>
<p class="pz-x"><span class="bo" lang="bo">ཇོ་བོ་དབུ་ཡག</span> · <i>jo bo dbu yag</i>. Casi siempre, «la Diosa Turquesa»;
también se lee «Cabeza poderosa».</p></div>''', 460, 'Notas al margen: el topónimo, la etimología.'),
    'turquesa_cuentas': ('', '', 760, 'Adorno de cierre y separador de listas: un hilo de cuentas, sin texto.'),
    'turquesa_teselas': ('', '', 760, 'Separador entre capítulos y pie de lámina: sin texto.'),
    # ------------------------------------------------------------------ costra de sal
    'sal_salar': ('', '''<div class="pz"><p class="pz-k">el paso, en fechas</p><dl class="cron">
<dt>s. XV-XVI</dt><dd>los clanes sherpas cruzan desde el Kham</dd>
<dt>1952</dt><dd>Shipton e Hillary acampan bajo el paso</dd>
<dt>1954</dt><dd>los austriacos llegan por aquí al Cho Oyu</dd>
<dt>~2009</dt><dd>se corta el comercio por el paso</dd></dl></div>''', 640,
        'Cronologías y cifras del paso de la sal.'),
    'sal_salar_9': ('texto', f'''<div class="pz"><p>Tingri es una llanura alta, a 4{NB}348 m, donde el viento levanta polvo y los rebaños pacen entre
ruinas. Durante siglos fue la última plaza tibetana antes del Nangpa La: de aquí salían las caravanas de yaks hacia
el sur, con sal y lana, y aquí llegaban los sherpas del Khumbu a cambiarlas.</p></div>''', 560,
        'Relato de la gente y datos de cualquier tamaño.'),
    'sal_ladrillo': ('', f'''<div class="pz pz-centro"><p class="pz-cifra">5{NB}716</p><p class="pz-k">metros · el collado de hielo</p></div>''', 480,
        'Una cifra grande: la cota del paso, en el ladrillo de sal atado para el yak.'),
    'sal_veta': ('', f'''<div class="pz pz-tabla"><p class="pz-k">los campos, medidos sobre el relieve</p><table class="campos">
<tr><th>CBA</th><td>5{NB}657 m</td><td>0 km</td></tr><tr><th>C1</th><td>6{NB}396 m</td><td>3,9 km</td></tr>
<tr><th>C2</th><td>7{NB}120 m</td><td>5,9 km</td></tr><tr><th>C3</th><td>7{NB}445 m</td><td>6,7 km</td></tr>
<tr><th>cima</th><td>8{NB}188 m</td><td>8,1 km</td></tr></table></div>''', 640, 'Tablas y datos en columnas.'),
    'sal_terron': ('', '''<div class="pz pz-centro"><p class="pz-cifra pz-cifra-s">177 m</p>
<p class="pz-k">del campo medido a la lectura GPS</p></div>''', 340, 'Una cifra al margen del texto.'),
    'sal_cristal': ('', f'''<div class="pz pz-centro"><p class="pz-cifra pz-cifra-s">54{NB}km</p><p class="pz-k">de Tingri a la cima</p></div>''', 340,
        'Un número dentro del cristal de sal.'),
}

FAMILIAS = [
    ('sastrugi', 'Nieve venteada', 'la nieve que el viento talla en la meseta cimera: crestas, cornisas y costras',
     'texto largo y capítulos de montaña'),
    ('turquesa', 'Turquesa', 'la piedra de la Diosa, con su matriz en tela de araña y el pulido de las cuentas',
     'lo esencial: el nombre, la cumbre, las citas y la memoria'),
    ('sal', 'Costra de sal', 'la sal de los lagos de la meseta, la mercancía de las caravanas del Nangpa La',
     'datos, cifras y cronologías; el relato de la gente'),
]
