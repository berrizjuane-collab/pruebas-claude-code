#!/usr/bin/env python3
"""Genera identidad/propuestas/plantillas_bocetos.html (etapa 3): las cinco familias de plantillas con sus
variantes, demos de movimiento y el sistema recomendado.  Incrusta el horizonte desde la cima y la red de
grietas de la costra de sal.

    python3 propuestas_plantillas.py && python3 grietas.py > ../propuestas/recursos/grietas.json && python3 bocetos.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(HERE, '..', 'propuestas', 'recursos')
t = open(os.path.join(HERE, 'bocetos.plantilla.html'), encoding='utf-8').read()
hz = json.load(open(os.path.join(REC, 'horizonte.json')))
g = json.load(open(os.path.join(REC, 'grietas.json')))
rebordes = ''.join(f'<path class="reborde" d="{s["p"]}"/>' for s in g['segs'])
grietas = ''.join(f'<path d="{s["p"]}" data-l="{s["l"]}" data-d="{s["d"]}" style="stroke-dasharray:{s["l"]};stroke-dashoffset:0"/>'
                  for s in g['segs'])
t = t.replace('{{HORIZONTE_D}}', hz['d']).replace('{{GRIETAS}}', rebordes + grietas)
# el relieve del sastrugi va incrustado: así el lienzo puede leer sus píxeles desde cualquier origen
import base64
b64 = base64.b64encode(open(os.path.join(REC, 'plantillas', 'sastrugi_meseta_altura.png'), 'rb').read()).decode()
t = t.replace("img.src = 'recursos/plantillas/sastrugi_meseta_altura.png';", "img.src = 'data:image/png;base64," + b64 + "';")
assert '{{' not in t
open(os.path.join(HERE, '..', 'propuestas', 'plantillas_bocetos.html'), 'w', encoding='utf-8').write(t)
print('plantillas_bocetos.html', len(t) // 1024, 'KB')
