#!/usr/bin/env python3
"""Escribe muestrario.html: todas las piezas de la identidad «Meseta» con texto real, por familias, y un botón
que muestra sus zonas seguras.

    python3 muestrario.py ..        (desde identidad/codigo) -> ../muestrario.html

Ábrelo desde un servidor local (las piezas y las fuentes se piden por URL relativa):
    cd .. && python3 -m http.server 8000      # http://localhost:8000/muestrario.html
"""
import html
import json
import os
import sys

from contenido import FAMILIAS, PIEZAS

IDENT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
META = json.load(open(os.path.join(IDENT, 'plantillas', 'plantillas.json')))


def ficha(clave):
    m = META[clave]
    extra, dentro, ancho, para = PIEZAS[clave]
    cls = clave.replace('_', '-')
    z = m['zona']
    if m.get('nueve'):
        corte = ' · '.join(str(v) for v in m['nueve'])
        tecnica = f'9 cortes (<code>border-image</code>), corte {corte} px; crece en alto y en ancho'
    else:
        tecnica = (f'proporción fija {m["ancho"]}:{m["alto"]}; zona segura {z[0]*100:.0f}–{z[2]*100:.0f} % en x, '
                   f'{z[1]*100:.0f}–{z[3]*100:.0f} % en y')
    return f'''<figure class="ficha">
  <div class="escena"><div class="pieza {cls} {extra}" style="width:min({ancho}px,100%)">{dentro}</div></div>
  <figcaption><b>{html.escape(m["archivo"])}</b> · {m["ancho"]} × {m["alto"]} px (2x)<br>
  <span>{html.escape(para)}</span><br><span class="tec">{tecnica}</span></figcaption>
</figure>'''


secciones = []
for fam, nombre, material, uso in FAMILIAS:
    fichas = '\n'.join(ficha(k) for k in PIEZAS if k.startswith(fam + '_'))
    secciones.append(f'''<section class="familia" id="{fam}">
  <h2>{nombre}</h2><p class="material">{material} · <i>{uso}</i></p>
  <div class="rejilla">{fichas}</div>
</section>''')

pagina = f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Muestrario · Meseta</title>
<link rel="stylesheet" href="fuentes/fuentes.css">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="plantillas/plantillas.css">
<link rel="stylesheet" href="piezas.css">
<style>
  body {{ margin: 0; background: var(--color-sombra-del-hielo); color: var(--color-nieve); font-family: var(--fuente-texto); }}
  header {{ position: sticky; top: 0; z-index: 3; display: flex; align-items: center; gap: 18px; padding: 14px max(16px, 4vw);
    background: rgba(7,26,22,.92); border-bottom: 1px solid var(--color-grieta); }}
  header h1 {{ margin: 0; font-family: var(--fuente-titulo); font-weight: 800; font-size: 20px; }}
  header p {{ margin: 0 auto 0 0; font-family: var(--fuente-cotas); font-size: 12px; color: var(--color-caliza); letter-spacing: .08em; }}
  button {{ font: 500 13px var(--fuente-cotas); color: var(--color-sombra-del-hielo); background: var(--color-diosa-turquesa);
    border: 0; border-radius: 999px; padding: 8px 16px; cursor: pointer; }}
  main {{ padding: 0 max(16px, 4vw) 80px; }}
  .familia h2 {{ font-family: var(--fuente-titulo); font-weight: 800; font-size: clamp(28px, 4vw, 48px); margin: 56px 0 4px; }}
  .material {{ margin: 0 0 24px; color: var(--color-nieve-tenue); max-width: 70ch; }}
  .rejilla {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 520px), 1fr)); gap: 40px 32px; align-items: start; }}
  .ficha {{ margin: 0; display: grid; gap: 12px; }}
  .escena {{ display: grid; place-items: center; padding: 28px 12px; border-radius: 6px;
    background: radial-gradient(120% 120% at 50% 0%, #163f35, var(--color-abismo)); }}
  figcaption {{ font-family: var(--fuente-cotas); font-size: 12.5px; line-height: 1.5; color: var(--color-nieve-tenue); }}
  figcaption b {{ color: var(--color-nieve); font-weight: 500; }}
  figcaption .tec {{ color: var(--color-caliza); }}
  code {{ font-family: var(--fuente-cotas); }}
  .zonas .pieza {{ outline: 1px dashed rgba(220,239,229,.55); outline-offset: 0; }}
  .zonas .pieza > .pz, .zonas .pieza.texto {{ background-color: rgba(255, 92, 92, .2); background-clip: content-box; }}
  .zonas .pieza > .pz {{ outline: 1px dashed #ff6b6b; outline-offset: -1px; }}
</style>
</head>
<body>
<header><h1>Meseta · muestrario</h1><p>19 piezas · texto real de la web del Cho Oyu</p>
<button type="button" id="zonas" aria-pressed="false">Ver zonas seguras</button></header>
<main>
{chr(10).join(secciones)}
</main>
<script>
  const b = document.getElementById('zonas');
  b.addEventListener('click', () => {{
    const on = document.body.classList.toggle('zonas');
    b.setAttribute('aria-pressed', on); b.textContent = on ? 'Ocultar zonas seguras' : 'Ver zonas seguras';
  }});
</script>
</body>
</html>
'''
open(os.path.join(IDENT, 'muestrario.html'), 'w', encoding='utf-8').write(pagina)
print('muestrario.html', len(PIEZAS), 'piezas')
