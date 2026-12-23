"""genera_guion.py — escribe docs/propuesta.md a partir de codigo/guion.py: así la tabla nunca se queda atrás de los tiempos reales."""
import os
import sys

A = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(A, '..', 'codigo'))
import guion as G

NOMBRE = dict(medida='La medida · 1856', ketu='Ketu', cuerda='La cuerda · 1953', repisa='La repisa · 1954', serac='El serac · 2008', diez='Los diez · 2021', cuenta='La cuenta', esqueleto='El esqueleto')
MUSICA = dict(
    medida='Piedra golpeada y piano grave: mi, do, mi, mi. La línea entra con la visual y ya no se calla.',
    ketu='El motivo vuelve a los 13 s. Debajo, un paso: alguien que camina con peso.',
    cuerda='Vuelve a los 22 y a los 30. En el 30 coincide con el tirón, y la nota de la línea se tensa.',
    repisa='Casi nada: la línea, sola, y el motivo a los 37 y a los 43.',
    serac='48, 52… El hielo cruje, todo crece. En el 55 tocaba el motivo; no llega. Silencio de verdad.',
    diez='Diez voces entran una a una. Las que llegan antes al mi esperan. En el 70,4 cantan juntas y la sexta sube un semitono.',
    cuenta='Vuelve el do natural. Cuatro golpes de piedra y uno que tacha.',
    esqueleto='El motivo por última vez, solo la piedra. La línea se apaga antes que la imagen.')


def tabla():
    o = []
    for k, a, pinta, nace, ts in G.ESCENAS:
        b = G.T[k][1]
        o += [f'### {NOMBRE[k]} · {a:.0f}–{b:.0f} s', '', f'**Se pinta.** {pinta}', '', f'**Cómo nace.** {nace}', '', '**Se lee.**', '']
        o += [f'- {x:.1f} s · {t.replace(" / ", " — ")}' for x, _, t in ts]
        o += ['', f'**Suena.** {MUSICA[k]}', '']
    return '\n'.join(o)


CUERPO = f"""# Chogori · propuesta

{G.DURACION:.0f} segundos, 1920×1080, 30 fps. Un pulso por segundo.

## Tres enfoques

### A · La línea (el que recomiendo)

Todo el video es frío, menos una cosa: una recta naranja. Empieza siendo la visual de Montgomerie, la línea con la que un
hombre mide una montaña a más de doscientos kilómetros. Después es la cuerda de un porteador, la que sostiene a cinco
hombres en 1953, el borde de la repisa de Bonatti y Mehdi, la cuerda fija de 2008. Ahí se rompe. En 2021 no hay cuerda: la
línea son diez personas. Y al final vuelve a la libreta y es solo un subrayado.

La misma recta sirve para medir la montaña y para no caerse de ella. La montaña no se entera de ninguna de las dos cosas.

*A favor:* un solo objeto cuenta 165 años, cada transición tiene un motivo y el clímax se entiende sin leer nada.
*En contra:* exige disciplina. Si algo más es cálido, se pierde.

### B · Epitafio

Toda la pieza es una placa de metal que se graba: nombres, fechas, cifras. Al final se ve que todas las placas son el memorial.

*A favor:* solemne, muy unido a la identidad de la web. *En contra:* estático, con poca gente, y se parece demasiado a lo que la web ya hace.

### C · La mirada que no mira

Un único encuadre fijo de la pirámide durante {G.DURACION:.0f} segundos. Abajo pasan los siglos y las personas; ella no cambia.

*A favor:* es la indiferencia en estado puro. *En contra:* las personas quedan diminutas, y aquí hay que verles la cara. De aquí
me llevo una cosa para el A: el primer y el último encuadre son el mismo.

## El guion (enfoque A)

El motivo musical son cuatro notas: 8-6-1-1, la altura de la montaña leída como grados de una escala. Vuelve siempre igual y
cada vez un segundo antes: 10, 9, 8, 7, 6, 5, 4, 3. La vez siguiente, el serac rompe la línea.

{tabla()}
## Lo que está comprobado y lo que no

- Los {len(G.DATOS)} datos del guion están contrastados, frase a frase, con el texto de la web del K2 (`python3 codigo/guion.py`).
- El relieve de los paisajes es real: Copernicus DEM GLO-30. La luz, la nieve y las nubes son interpretación.
- El color de la cuerda es una convención del video. La de 1953 no tuvo por qué ser naranja.
- La cara de Schoening no es un retrato: es un hombre de su edad. La ropa es verosímil para la época, no está documentada prenda a prenda.
- La música está medida (volumen, picos, afinación, silencio), pero no la he podido escuchar. Ese juicio es tuyo.
"""

if __name__ == '__main__':
    if G.comprueba():
        raise SystemExit('el guion no pasa la comprobación')
    open(os.path.join(A, 'propuesta.md'), 'w', encoding='utf-8').write(CUERPO)
    print('docs/propuesta.md', len(CUERPO.split()), 'palabras')
