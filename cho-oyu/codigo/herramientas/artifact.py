#!/usr/bin/env python3
"""Versión de la web para publicarla como Artifact de claude.ai: sin <!doctype>/<html>/<head>/<body> (el visor
pone ese esqueleto) y con las fuentes servidas por Google Fonts (el visor solo admite fuentes de allí).

    python3 codigo/herramientas/artifact.py        (desde cho-oyu/) -> artifact.html
"""
import os
import re

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
s = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read()
cabeza = re.search(r'<head>(.*?)</head>', s, re.S).group(1)
cuerpo = re.search(r'<body>(.*?)</body>', s, re.S).group(1)
titulo = '<title>Cho Oyu</title>'                  # el visor pide un nombre corto
desc = re.search(r'<meta name="description"[^>]*>', cabeza).group(0)
enlaces = [l for l in re.findall(r'<link rel="stylesheet"[^>]*>', cabeza) if 'fuentes.css' not in l]
gf = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded:wght@400;600;800'
      '&family=Literata:ital,wght@0,400;0,600;1,400&family=Red+Hat+Mono:wght@400;500&family=Noto+Serif+Tibetan&display=swap">')
js = "<script>document.documentElement.classList.add('js')</script>"   # las piezas nacen ocultas, sin parpadeo
out = '\n'.join([titulo, '<link rel="artifact-thumbnail" href="og.jpg">', '<meta name="claude:viewport-fit-sides" content="cover">', desc,
                 '<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', gf] + enlaces + [js]) + '\n' + cuerpo.strip() + '\n'
open(os.path.join(RAIZ, 'artifact.html'), 'w', encoding='utf-8').write(out)
print('artifact.html', len(out) // 1024, 'KB')
