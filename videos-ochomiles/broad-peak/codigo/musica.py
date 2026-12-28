"""musica.py — «La segunda vez». Una línea que sube dos veces al mismo sitio.

    python3 musica.py ../salida/musica.wav                 la obra entera (89 s)
    python3 musica.py ../salida/fragmento.wav 53.2 87.4    un tramo

Tres reglas sostienen la partitura:

  · La cima es siempre la misma nota, fa sostenido. El tema es el perfil de la cresta leído de izquierda a derecha: la (Norte), re (Central),
    si (el collado), mi (Rocky Summit), fa sostenido (la cima). En 1957 Diemberger viene de esa nota y Buhl va hacia ella; en 1984 se
    vuelve a oír. En 1988 la trompa sube hasta mi y ahí acaba. En 2013 sube otra vez, al doble de lento, pasa el mi y llega.
  · Lo estrecho suena en el centro y al unísono; lo ancho, abierto en el acorde y en los dos lados. El primer unísono se abre con la misma
    curva con la que la montaña se da la vuelta (L · sen θ).
  · El mi de 1988 no se mueve en veinticinco años, pero el bajo baja por terceras: es fundamental, tercera, quinta, séptima, novena,
    undécima y decimotercera. La nota es la misma; cada vez está más lejos de su suelo.

Partitura original; no cita ni imita ninguna obra. Trompa, clarinete, flauta, cuerdas y arpa suenan con MuseScore_General (MIT). El vidrio, el
hielo, el viento, la nieve y el cepillo son síntesis propia.
"""
import sys

import numpy as np

import guion as GU
import sonido as S

SR, F32 = S.SR, S.F32
B = lambda c, p=0.0: (c - 1) * GU.COMPAS + p * GU.PULSO    # compás (desde 1) y pulso (desde 0)
NOTA = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
n_ = lambda s: 12 * (int(s[-1]) + 1) + NOTA[s[0]] + s.count('#') - s.count('b')
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
LUCES = tuple(x - GU.CALDERON for x in GU.LUCES)          # esta partitura no sabe nada del calderón: se empalma después (calderon.py)
DUR = GU.SIN_CALDERON + 1.0
P = GU.PULSO


# ---------------------------------------------------------------- síntesis
def hilo(f, amp, lado=0.0, seed=1, parciales=((1, 1.0), (2.0, .16), (2.756, .10), (3.0, .05), (5.404, .035)), abre=.6, aire=.05):
    """vidrio frotado: f y amp son curvas de la misma longitud que el audio (o de un tramo). Dos copias algo desafinadas a los lados"""
    r = np.random.default_rng(seed)
    n = len(f)
    t = np.arange(n) / SR
    vib = 1 + .0016 * np.sin(2 * np.pi * (4.1 + r.uniform(-.4, .4)) * t + r.uniform(0, 6)) * np.clip(t / 1.2, 0, 1)
    y = np.zeros((n, 2))
    for l, sg in ((0, -1), (1, 1)):
        for h, a in parciales:
            d = 1 + sg * abre * r.uniform(.0004, .0014)
            y[:, l] += a * np.sin(2 * np.pi * np.cumsum(f * h * d * vib) / SR + r.uniform(0, 6.28)) * (f * h < 13000)
    if aire:
        b = S.filtro(r.standard_normal((n, 2)), 'band', (max(60, f.mean() * .9), min(16000, f.mean() * 3.2)))
        y += aire * b * 2.5
    a = (np.clip(lado, -1, 1) + 1) * np.pi / 4
    return (y * amp[:, None] * np.array((np.cos(a), np.sin(a))) * 1.414 * .09).astype(F32)


def pon(y, t, x):
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, len(y) - i)]
    y[i:i + len(x)] += x


def pan(x, p=0.0):
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return (x[:, None] * np.stack([np.cos(a), np.sin(a)], -1) if np.ndim(a) else x[:, None] * np.array((np.cos(a), np.sin(a)))).astype(F32)


def nota_vidrio(y, t0, t1, m, g, lado=0.0, sube=.8, cae=1.6, seed=1, m1=None, tg=None, **k):
    """una nota de vidrio que entra y sale despacio; si se da m1, resbala hasta ella en el tramo tg"""
    n = int((t1 - t0 + cae) * SR)
    t = np.arange(n) / SR
    f = np.full(n, float(m))
    if m1 is not None:
        u = np.clip((t - tg[0]) / (tg[1] - tg[0]), 0, 1)
        f = m + (m1 - m) * u * u * (3 - 2 * u)
    a = np.clip(t / sube, 0, 1) ** 1.5 * np.clip((t1 - t0 + cae - t) / cae, 0, 1) ** 1.5
    pon(y, t0, hilo(hz(f), a * g, lado, seed, **k))


def crac(fuerza=1.0, seed=1, n=9, largo=.30, grave=58.0):
    """hielo que se parte: en una lámina, los agudos corren más que los graves, y cada grieta suena como un silbido que cae"""
    r = np.random.default_rng(seed)
    N = int(1.6 * SR)
    y = np.zeros((N, 2), F32)
    t = np.arange(N) / SR
    for k in range(n):
        d = 0 if k == 0 else r.exponential(largo / 3)
        f0, f1, ta = r.uniform(3800, 8200), r.uniform(150, 420), r.uniform(.012, .040)
        q = np.maximum(t - d, 0)
        f = f1 + (f0 - f1) * np.exp(-q / ta)
        x = np.sin(2 * np.pi * np.cumsum(f * (t >= d)) / SR) * np.exp(-q / r.uniform(.03, .11)) * (t >= d) * np.clip(q / .0006, 0, 1)
        y += pan(x * (1.0 if k == 0 else r.uniform(.12, .55)), 0 if k == 0 else r.uniform(-.9, .9))
    g = r.standard_normal((N, 2)) * np.exp(-t / .006)[:, None]
    y += .8 * g.astype(F32)
    x = np.sin(2 * np.pi * np.cumsum(grave * (1 + 1.4 * np.exp(-t / .03))) / SR) * np.exp(-t / .26) * np.clip(t / .002, 0, 1)
    return (fuerza * .22 * (y + 1.5 * pan(x))).astype(F32)


def escarcha(y, a, b, dens, g=.02, seed=4, lado=(-.9, .9), banda=(2600, 9500)):
    """crujiditos: la escarcha que crece"""
    r = np.random.default_rng(seed)
    t = a
    while t < b:
        t += r.exponential(1 / max(1e-3, dens((t - a) / (b - a))))
        m = int(.03 * SR)
        q = np.arange(m) / SR
        f = r.uniform(*banda)
        x = np.sin(2 * np.pi * f * q * (1 - 1.5 * q)) * np.exp(-q / r.uniform(.0012, .007))
        pon(y, t, pan(x * g * r.uniform(.2, 1) ** 1.5, r.uniform(*lado)))


def cepillo(dur, seed, g=.05, de=-1, banda=(700, 5200)):
    """una pasada de brocha seca de lado a lado"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = S.filtro(r.standard_normal((n + 600, 1)), 'band', banda)[600:, 0]
    x *= np.sin(np.pi * np.clip(t / dur, 0, 1) ** .7) ** 1.3 * (.75 + .25 * np.repeat(r.random(n // 180 + 1), 180)[:n])
    return pan(g * x, de * (1 - 2 * t / dur) * -.85)


def paso(seed, g=.03, p=0.0):
    r = np.random.default_rng(seed)
    n = int(.24 * SR)
    t = np.arange(n) / SR
    x = S.filtro(r.standard_normal((n + 600, 1)), 'band', (420, 3400))[600:, 0]
    x *= np.repeat(r.random(60) ** 2.5, n // 60 + 1)[:n] * np.sin(np.pi * np.clip(t / .24, 0, 1)) ** .6
    x += .9 * np.sin(2 * np.pi * 74 * t) * np.exp(-t / .03)
    return pan(g * 3 * x, p)


# ---------------------------------------------------------------- partitura
def linea(notas, liga=.10):
    """[(tiempo, nota, velocidad), …, (fin,)] → notas ligadas para fluidsynth"""
    out = []
    for a, b in zip(notas[:-1], notas[1:]):
        if a[1]:
            out.append((a[0], b[0] - a[0] + liga, n_(a[1]), a[2]))
    return out


def acorde(t0, t1, nn, v, sobra=.25):
    return [(t0, t1 - t0 + sobra, n_(x), v) for x in nn.split()]


def obra():
    y = {k: np.zeros((int(DUR * SR), 2), F32) for k in ('cerca', 'sala', 'lejos', 'voz', 'vidrio')}
    toca = lambda no, prog, ex=None: S.toca(no, prog, DUR, ex)

    # ---- 1. un unísono que se abre
    n = int((B(4) + .9) * SR)
    t = np.arange(n) / SR
    w = GU.ancho(t)
    ent = np.clip(t / .5, 0, 1) ** 1.3
    for k, (m, g, l) in enumerate((('A1', 1.0, 0), ('E2', .9, -.35), ('D3', .85, .45), ('A3', 1.0, 0), ('B3', .75, -.75), ('E4', .62, .8))):
        f = hz(57 + (n_(m) - 57) * w)
        a = ent * (.42 + .30 * np.exp(-((t - 1.9) / .5) ** 2) + .22 * w) * np.clip((B(4) + .9 - t) / 2.6, 0, 1) ** 1.2 * (1 - .35 * np.clip((t - B(3)) / 4, 0, 1))
        x = hilo(f, a * g * 1.15, 0.0, 20 + k, abre=.3)
        izq = np.clip(1 - l * w, 0, 1.6)[:, None] * (1, 0) + np.clip(1 + l * w, 0, 1.6)[:, None] * (0, 1)
        m_ = x.mean(1, keepdims=True)
        pon(y['vidrio'], 0, (m_ + (x - m_) * w[:, None]) * izq.astype(F32))
    escarcha(y['cerca'], .15, 1.85, lambda u: 3 + 60 * u ** 3, .020, 3, (-.25, .25))
    pon(y['cerca'], GU.CRAC, crac(1.25, 11, 12, .55))
    for k, (d, f) in enumerate(((.34, .40), (.71, .28), (1.30, .20), (2.15, .13))):
        pon(y['sala'], GU.CRAC + d, crac(f, 30 + k, 5, .20))

    # el tema entero, muy suave: el perfil de la cresta
    tema = linea([(B(2), 'A3', 50), (B(2, 2), 'D4', 56), (B(3), 'B3', 52), (B(3, 1), 'E4', 58), (B(3, 2), 'F#4', 60), (B(4, .3),)])
    y['voz'] += toca(tema, 60, [(0, .5), (B(2), .45), (B(3, 2), .78), (B(4), .30)]) * .60
    cu = acorde(B(2), B(3), 'A1 E2 D3 A3', 52) + acorde(B(3), B(4), 'G1 D2 B2 G3', 54)

    # ---- 2. 1957: uno baja, otro sube; se encuentran en la misma nota y suben juntos
    cl = linea([(B(4), 'F#4', 62), (B(4, 2), 'E4', 56), (B(4, 3), 'D4', 54), (B(5), 'B3', 54), (B(5, 2), 'A3', 50), (B(6), 'A3', 52), (B(6, 1.5), 'B3', 56), (B(6, 2), 'D4', 62), (B(6, 3), 'E4', 70), (B(7), 'F#4', 78), (B(8, 3.6),)])
    ce = linea([(B(5), 'D3', 66), (B(5, 2), 'E3', 68), (B(5, 3), 'F#3', 70), (B(6), 'A3', 70), (B(6, 1.5), 'G3', 70), (B(6, 2), 'A3', 76), (B(6, 3), 'C#4', 82), (B(7), 'D4', 88), (B(8), 'D4', 74), (B(8, 2), 'B3', 70), (B(9),)])
    y['voz'] += S.ancho(toca(cl, 71, [(B(4), .55), (B(5, 3), .50), (B(7), .88), (B(8), .70), (B(8, 3), .35)]), .30, .5) * .78
    y['voz'] += S.ancho(toca(ce, 42, [(B(5), .60), (B(6), .70), (B(7), .95), (B(8), .75), (B(9), .55)]), -.30, .5) * .95
    cu += acorde(B(4), B(5), 'D2 A2 D3', 42) + acorde(B(5), B(6), 'B1 F#2 D3', 44) + acorde(B(6), B(6, 2), 'A1 E2 A2', 46) + acorde(B(6, 2), B(7), 'G1 D2 B2 E3', 56)
    cu += acorde(B(7), B(8), 'D1 A1 D2 A2 F#3 A3 D4', 78) + acorde(B(8), B(8, 2), 'B0 F#1 B1 D2 A2 D3 F#3', 66) + acorde(B(8, 2), B(9), 'G1 D2 G2 B2 D3 A3', 58)
    y['lejos'] += toca(acorde(B(7), B(8), 'D3 A3', 70) + acorde(B(8), B(9), 'B2 F#3', 56), 60, [(B(7) - .2, .35), (B(7, 1.5), .85), (B(8, 2), .55), (B(9), .3)]) * .42
    for k in range(6):                                                     # los pasos de Buhl, uno cada dos pulsos
        pon(y['cerca'], B(4) + 1.9 * k + .92, paso(50 + k, .016 + .004 * k, -.45 + .05 * k))
    for k in range(3):
        pon(y['cerca'], B(4) + 1.9 * k + .86, paso(70 + k, .017, .50 - .08 * k))
    # la luz: arpegio de vidrio cuando se les pinta la cara, de los ojos hacia fuera
    for k, m in enumerate(('A4', 'D5', 'A5', 'F#5')):
        nota_vidrio(y['vidrio'], B(7) + .86 + .30 * k, B(8, 2), n_(m), .20 - .025 * k, (-1) ** k * .6, 1.2, 2.4, 60 + k)

    # ---- 3. el Chogolisa: queda una sola voz, y se corta
    ch = linea([(B(9), 'A3', 74), (B(9, 1.5), 'Bb3', 80), (B(9, 2.5), 'A3', 76), (B(9, 3.25), 'G3', 78), (B(10),)], 0)
    corta = lambda x, q, r_=.012: x * np.clip((q - np.arange(len(x)) / SR) / r_, 0, 1).astype(F32)[:, None]
    y['voz'] += corta(S.ancho(toca(ch, 42, [(B(9), .85), (B(10), 1.0)]), -.1, .4) * .95, GU.CORNISA)
    gr = toca(acorde(B(9), B(10), 'D1 A1 Eb2 Bb2', 78, 0), 49, [(B(9) - .3, .30), (B(10), .95)])
    y['sala'] += corta(gr, GU.CORNISA, .03) * .75
    y['cerca'] += S.viento([(0, .00), (B(4), .010), (B(6), .016), (B(8, 2), .020), (B(9) - .4, .06), (B(9, 1), .19), (GU.CORNISA - .1, .27), (GU.CORNISA + .15, .10), (B(10, 2), .035), (B(11), .010), (B(13), .016), (B(14), .040), (B(15), .050), (B(16, 1), .040), (B(18), .018), (B(20), .012), (B(21), .022), (B(22), .030), (B(23), .016), (B(23, 3), .008), (DUR, .0)], DUR) * 1.0
    pon(y['cerca'], GU.CORNISA, crac(1.45, 81, 10, .35, 46))
    r = np.random.default_rng(9)
    m = int(3.4 * SR)
    q = np.arange(m) / SR
    x = S.filtro(r.standard_normal((m, 2)), 'band', (34, 260)) * (np.exp(-q / .75) * np.clip(q / .04, 0, 1))[:, None] * .42 + S.filtro(r.standard_normal((m, 2)), 'band', (400, 3000)) * (np.exp(-q / .9) * np.clip(q / .25, 0, 1))[:, None] * .045
    pon(y['sala'], GU.CORNISA + .10, x.astype(F32))
    # y el clarinete repite su mitad de lo que tocaban juntos
    cl2 = linea([(B(10, 1.25), 'B3', 46), (B(10, 2.25), 'D4', 44), (B(10, 3), 'E4', 42), (B(11, .05),)])
    y['voz'] += 1.5 * S.ancho(toca(cl2, 71, [(B(10), .5), (B(10, 3), .55), (B(11), .2)]), .25, .4) * .70

    # ---- 4. 1984: la misma subida, el mismo acorde, otra compañía
    cl3 = linea([(B(11), 'A3', 58), (B(11, 1), 'B3', 60), (B(11, 2), 'D4', 64), (B(11, 3), 'E4', 70), (B(12), 'F#4', 78), (B(13, -.2),)])
    fl = linea([(B(12), 'A4', 66), (B(12, 2), 'B4', 62), (B(12, 3), 'A4', 64), (B(13),)])
    y['voz'] += S.ancho(toca(cl3, 71, [(B(11), .55), (B(12), .85), (B(13), .45)]), .28, .5) * .80
    y['voz'] += S.ancho(toca(fl, 73, [(B(12) - .1, .45), (B(12, 1), .80), (B(13), .45)]), -.32, .5) * .62
    cu += acorde(B(11), B(11, 2), 'G2 D3 G3', 46) + acorde(B(11, 2), B(12), 'A2 E3 A3', 52) + acorde(B(12), B(13), 'D2 A2 F#3 A3 D4', 68)
    ar = [(B(12) + .1187 * k, 2.6, n_(x), 62 - 2 * k) for k, x in enumerate(('D3', 'A3', 'D4', 'F#4', 'A4', 'D5'))]

    # ---- 5. 2022: la montaña entera en un compás; después, el aire
    ar += [(B(13) + .1187 * k, .5, n_(x), 74 - 3 * k) for k, x in enumerate(('A4', 'F#4', 'D4', 'A3', 'F#3', 'D3'))]
    esc = ('D3', 'E3', 'A3', 'B3', 'D4', 'E4', 'F#4', 'A4')
    pz = []
    for k in range(24):
        q_ = B(13, 1) + k * P / 8
        m = n_(esc[k % 8]) + 12 * (k // 8) * 0 + (0, 2, 5)[k // 8]
        pz.append((q_, .30, m, 58 + k))
        if k % 2 == 0:
            ar.append((q_, .6, m + 12, 50 + k))
    y['sala'] += toca(pz, 45) * .85
    y['sala'] += S.ancho(toca(ar, 46), .0, 1.2) * .72
    y['sala'] += toca([(B(13, 1) + k * P / 2, .3, n_('D2') if k < 4 else n_('E2'), 60 + 5 * k) for k in range(6)], 47, [(0, 1)]) * .30
    cu += acorde(B(13), B(14), 'D2 A2 E3', 46) + acorde(B(14), B(15, .4), 'G1 D2 B2 F#3 C#4', 62)
    y['sala'] += toca(acorde(B(14), B(15), 'F#4 B4', 54), 49, [(B(14) - .1, .3), (B(14, 1.5), .75), (B(15), .2)]) * .42
    nota_vidrio(y['vidrio'], B(14) - .1, B(15) - .6, n_('C#5'), .26, -.5, .8, 2.4, 91, m1=n_('A4'), tg=(1.6, 3.6))
    nota_vidrio(y['vidrio'], B(14), B(15) - .2, n_('F#5'), .20, .5, 1.0, 2.2, 92, m1=n_('E5'), tg=(1.9, 3.8))
    m = int(4.6 * SR)
    q = np.arange(m) / SR
    x = S.filtro(np.random.default_rng(12).standard_normal((m, 1)), 'band', (300, 2400))[:, 0] * np.clip(q / .5, 0, 1) * np.clip((4.6 - q) / 3.4, 0, 1) ** 1.5
    pon(y['sala'], B(14) - .35, pan(.058 * x, np.interp(q, (0, .9, 4.6), (0, -.7, .8))))                       # el ala que se llena

    # ---- 6. 1988: la trompa sube hasta mi. Suena a llegada; luego se abre el suelo
    tr = linea([(B(15, 1), 'A3', 70), (B(15, 3), 'D4', 76), (B(16), 'B3', 72), (B(16, 1), 'E4', 88), (B(18, .2),)])
    y['voz'] += S.ancho(toca(tr, 60, [(B(15, 1) - .1, .55), (B(16), .70), (B(16, 1), .95), (B(17), .85), (B(17, 2.5), .55), (B(18), .22)]), -.15, .6) * .95
    cu += acorde(B(15), B(16), 'E2 B2', 40) + acorde(B(16), B(16, 1), 'G2 D3', 46) + acorde(B(16, 1), B(17), 'A1 E2 A2 C#3 A3', 66) + acorde(B(17), B(18), 'D1 A1 G2 D3 A3', 56)
    escarcha(y['cerca'], B(14, 3), B(16, .6), lambda u: 6 + 52 * np.sin(np.pi * min(1, u * 1.15)) ** 2, .017, 8)
    escarcha(y['cerca'], B(16, 3.4), B(17, 2), lambda u: 46 * (1 - u) + 4, .014, 9, (0, .95))
    pon(y['sala'], B(17) - .02, crac(.55, 85, 7, .5))

    # ---- 7. veinticinco inviernos: la nota no se mueve; el suelo se va
    te = [B(18) + 7.6 * k / 7 for k in range(8)]
    ba = (('E1 E2', 'B2 E3 G3'), ('C2', 'G2 E3 B3'), ('A1', 'E2 C3 B3'), ('F1', 'C2 A2 E3'), ('D1 D2', 'A2 F3 C4'), ('B0 B1', 'F#2 D3 A3'), ('G0 G1', 'D2 B2 F3 A3'))
    for k, (g, v) in enumerate(ba):
        cu += acorde(te[k], te[k + 1], g, 60 + 5 * k, .5) + acorde(te[k], te[k + 1], v, 44 + 6 * k, .5)
    nota_vidrio(y['vidrio'], B(17, 2), B(20) - .25, n_('E4'), .62, 0, 2.2, .5, 95)
    nota_vidrio(y['vidrio'], B(18), B(20) - .25, n_('E5'), .16, .3, 3.0, .5, 96)
    for k in range(25):
        pon(y['cerca'], B(18, .35) + k * .272, cepillo(.40, 200 + k, .020 + .0011 * k, 1 if k % 2 else -1, (600 - 8 * k, 5200 - 90 * k)))
    # ---- 8. 2013: la misma línea, al doble de lento. Pasa el mi, y llega
    pon(y['cerca'], B(20), crac(1.0, 88, 10, .5))
    tr2 = linea([(B(20), 'A3', 72), (B(20, 2), 'D4', 80), (B(21), 'B3', 78), (B(21, 2), 'E4', 94), (B(22), 'F#4', 108), (B(23, .5),)])
    y['voz'] += S.ancho(toca(tr2, 60, [(B(20) - .1, .60), (B(21), .75), (B(21, 2), .92), (B(22, .5), 1.0), (B(22, 3), .72), (B(23, .5), .25)]), -.05, .6) * 1.05
    cu += acorde(B(20), B(20, 2), 'D2 A2', 44) + acorde(B(20, 2), B(21), 'B1 F#2 D3', 50) + acorde(B(21), B(21, 2), 'G1 D2 B2 G3', 60) + acorde(B(21, 2), B(22), 'A1 E2 A2 C#3 A3', 76)
    y['sala'] += toca([(B(21, 2) + k * P / 4, .3, n_('A1'), 36 + 7 * k) for k in range(8)] + [(B(22), 3.0, n_('D2'), 104), (B(22), 3.0, n_('A1'), 80)], 47) * .60
    # arriba están todos los que llegaron alguna vez; se van yendo, de uno en uno
    for k, (x, prog, v, g, l) in enumerate((('D1 A1 D2', 43, 96, .85, 0), ('D3 A3', 60, 84, .55, -.3), ('A2 F#3 A3', 48, 92, .72, .2), ('D4', 42, 88, .75, -.35), ('A4', 73, 72, .45, .4), ('F#4', 71, 84, .60, .25))):
        fin = B(22) + 1.15 + .62 * k
        y['sala'] += S.ancho(toca(acorde(B(22), fin + 1.6, x, v, 0), prog, [(B(22) - .1, .75), (B(22, .4), 1.0), (fin, .72), (fin + 1.5, 0.0)]), l, .7) * g
    y['sala'] += S.ancho(toca([(B(22) + .1187 * k, 3.5, n_(x), 84 - 3 * k) for k, x in enumerate(('D2', 'A2', 'D3', 'F#3', 'A3', 'D4', 'F#4', 'A4', 'D5'))], 46), 0, 1.2) * .62
    # la nota que faltaba, sola: la trompa se vuelve vidrio. Dura lo que dura la luz
    L0, L1 = LUCES
    nota_vidrio(y['vidrio'], B(22, 1), L1 - .05, n_('F#4'), .92, 0, 3.0, 1.1, 97, abre=.4)
    nota_vidrio(y['vidrio'], B(22, 2), L0 - .05, n_('F#5'), .22, -.5, 2.6, .7, 98)
    pon(y["sala"], L0, crac(.05, 101, 2, .04, 130))
    y['sala'] += toca(cu, 49, [(0, .55), (B(2) - .3, .30), (B(3), .55), (B(4), .42), (B(6), .55), (B(7), .92), (B(8), .75), (B(9), .3), (B(11), .45), (B(12), .85), (B(13), .5), (B(14), .75), (B(15), .35), (B(16), .5), (B(16, 1.5), .85), (B(17), .55), (B(18), .5), (B(20) - .3, 1.0), (B(20) - .05, .3), (B(20, 1), .45), (B(21, 2), .85), (B(22), .9), (B(22, .5), 0)]) * .80
    y['sala'] += toca([q_ for q_ in cu if q_[2] < 45], 43, [(0, .6), (B(18), .6), (B(20) - .1, 1.0), (B(20), .5), (B(22), .8), (B(22, .5), 0)]) * .45
    return y


# lo fuerte que tiene que sonar cada momento (LUFS de 0,4 s): el arco de la pieza, de un vistazo
ARCO = [(0, -31), (1.8, -23), (2.2, -19), (4.5, -19.5), (B(3, 2), -20), (B(4), -24), (B(5, 2), -22), (B(6, 2), -19), (B(7), -14.5), (B(8), -16), (B(8, 3), -20), (B(9), -19), (B(9, 3), -15), (B(10), -15), (B(10, .6), -25), (B(10, 1.5), -26),
        (B(11), -24), (B(11, 3), -19), (B(12), -15.5), (B(12, 3), -18), (B(13, 1), -19), (B(14), -14.5), (B(14, 2), -18), (B(15), -26), (B(15, 2), -23), (B(16, 1), -16.5), (B(17), -19), (B(17, 3), -23), (B(18, 1), -21), (B(19, 3.8), -12.5),
        (B(20), -20), (B(20, 1), -21), (B(21), -18), (B(21, 2), -15.5), (B(22), -10.5), (B(22, 1.5), -12.5), (B(23), -19), (B(23, 2), -21), (LUCES[1], -24), (DUR, -40)]


def lleva(x, k=.85, tope=11.0):
    """una mano en el volumen: acerca la sonoridad de cada momento a la del arco, despacio"""
    y = S.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    b, h = int(.4 * SR), int(.05 * SR)
    c = np.concatenate([[0], np.cumsum((y ** 2).sum(1))])
    e = (c[b::h] - c[:-b:h][:len(c[b::h])]) / b
    L = -.691 + 10 * np.log10(e + 1e-9)
    t = np.arange(len(L)) * .05 + .2
    g = np.clip(k * (np.interp(t, *zip(*ARCO)) - L), -tope, tope)
    from scipy.ndimage import gaussian_filter1d
    g = gaussian_filter1d(g, 9)                                              # 0,45 s
    return x * (10 ** (np.interp(np.arange(len(x)) / SR, t, g) / 20)).astype(F32)[:, None]


def mezcla(y, stems=False):
    s1_, s2_ = (3.6, .42, .028, 5), (6.2, .30, .060, 6)
    R = lambda q, *a: S.reverbera(y[q], *a)
    mus = .80 * y['voz'] + .42 * R('voz', *s1_) + .20 * R('voz', *s2_) + .50 * y['sala'] + .42 * R('sala', *s1_) + .20 * R('sala', *s2_) + .28 * y['lejos'] + .75 * R('lejos', *s2_) + .24 * y['vidrio'] + .16 * R('vidrio', *s2_)
    t = np.arange(len(mus)) / SR
    x = lleva(lleva(mus)) + 1.0 * (y['cerca'] + .24 * R('cerca', *s1_))
    # el arranque es estrecho de verdad: un solo punto en el centro
    w = np.clip((t - GU.CRAC) / .08, 0, 1)[:, None]
    m = x.mean(1, keepdims=True)
    x = m + (x - m) * w
    x = S.filtro(x, 'high', 28)
    n = int(GU.SIN_CALDERON * SR)
    x[n - int(1.2 * SR):n] *= np.clip((GU.SIN_CALDERON - t[n - int(1.2 * SR):n]) / 1.2, 0, 1)[:, None] ** 1.3
    x = x[:n]
    for _ in range(2):
        L, _c = S.sonoridad(x)
        x = x * 10 ** ((-16.8 - L) / 20)
        x, g = S.limita(x, .80)
    return x.astype(F32), g


if __name__ == '__main__':
    import soundfile as sf
    x, g = mezcla(obra())
    L, c = S.sonoridad(x)
    print(f'LUFS {L:.1f} · pico real {20 * np.log10(S.pico_real(x)):.2f} dBTP · limitador {20 * np.log10(g):.1f} dB')
    if len(sys.argv) > 3:
        a, b = (int(float(q) * SR) for q in sys.argv[2:4])
        x = x[a:b].copy()
        f = int(.6 * SR)
        x[:f] *= np.linspace(0, 1, f)[:, None] ** 1.5
        x[-f:] *= np.linspace(1, 0, f)[:, None]
    sf.write(sys.argv[1], x, SR, subtype='PCM_24')
