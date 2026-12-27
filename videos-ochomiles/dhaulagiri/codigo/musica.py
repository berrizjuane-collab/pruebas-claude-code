"""musica.py — «Siete». Un baile de lodge que cojea.

    python3 musica.py ../salida/musica.wav                 la obra entera (80 s)
    python3 musica.py ../salida/fragmento.wav 0 34.3       un tramo

Todo cojea igual, a cuatro escalas: las corcheas de un compás van 2 + 2 + 3; los compases de la tonada, también; la película son siete escenas de
siete compases; y desde 1985 el baile vuelve con las mismas notas a la mitad de su paso.

La tonada tiene cinco notas y empieza con un salto de octava: del río a la cumbre. La altura del sonido es la altura del sitio:

  · muy abajo, el contrabajo es el Kali Gandaki; muy arriba, el vidrio y la celesta son la cima. Entre los dos no suena nada: son los 5 600 m;
  · en medio, a la altura del lodge, vive el laúd del anfitrión, con madera, campanillas de mula y un contrabajo pellizcado;
  · dentro del vaso la montaña está boca abajo y la tonada también: los mismos saltos, hacia el otro lado;
  · seis expediciones se retiran: seis vasos boca abajo, en los seis golpes de dos compases. El séptimo golpe es un avión;
  · el motor del «Yeti» es una nota sostenida que quiere entrar en el baile y nunca llega a afinar;
  · la cordada de 1960 es un canon a seis voces: entra una por compás, como los nombres;
  · en 1969 el baile se para y solo queda el río. En 1985 vuelve a dos voces, despacio.

Partitura original: no cita ni imita ninguna pieza thakali, nepalí ni de otro origen. Contrabajo, fagot, clarinete, celesta, dulcémele y acordeón
suenan con MuseScore_General (MIT); el laúd, las campanillas, la madera, los vasos, la mosca, el motor, la brocha, los pasos, el viento y el río son síntesis propia.
"""
import sys

import numpy as np
from numba import njit

import guion as GU
import sonido as S

SR, F32 = S.SR, S.F32
E = GU.CORCHEA
c = GU.c
DUR = GU.TOTAL + .6
N = int(DUR * SR)
hz = lambda m: 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)
SOL, LA, SI, RE, MI = 55, 57, 59, 62, 64                                   # sol 3, la 3, si 3, re 4, mi 4

# la tonada, de siete compases: (corchea, cuánto dura, nota), en el registro del laúd
TONADA = [(0, 2, SOL), (2, 2, SOL + 12), (4, 1, MI), (5, 1, RE), (6, 1, SI),
          (7, 2, RE), (9, 2, MI), (11, 3, RE),
          (14, 2, SOL), (16, 2, SOL + 12), (18, 1, MI), (19, 1, RE), (20, 1, MI),
          (21, 2, LA + 12), (23, 2, SOL + 12), (25, 3, MI),
          (28, 1, SOL + 12), (29, 1, MI), (30, 2, RE), (32, 1, SI), (33, 1, RE), (34, 1, MI),
          (35, 2, RE), (37, 1, SI), (38, 1, LA), (39, 1, SI), (40, 1, LA), (41, 1, MI - 12),
          (42, 2, SOL), (44, 2, LA), (46, 3, SOL)]
#          un acorde por compás: bajo, quinta y lo que rasguea el laúd
ACORDES = [(31, 38, (59, 62, 67)), (31, 38, (59, 62, 67)), (31, 38, (59, 62, 67)), (36, 31, (60, 64, 67)), (28, 35, (59, 64, 67)), (38, 33, (57, 62, 66)), (31, 38, (59, 62, 67))]


def frase(compases, k0, tr=0, vel=80, paso=1.0, liga=.92, espejo=None, acento=12):
    """los compases pedidos de la tonada, puestos a partir de la corchea k0. espejo: nota sobre la que se da la vuelta. → [(t, dur, nota, fuerza)]"""
    o = []
    for j, b in enumerate(compases):
        for k, d, n in TONADA:
            if b * 7 <= k < b * 7 + 7:
                q = k - b * 7
                m = n if espejo is None else 2 * espejo - n
                o.append((k0 * E + (j * 7 + q) * E * paso, d * E * paso * liga, m + tr, vel + (acento if q == 0 else acento * .5 if q in (2, 4) else -4)))
    return o


# ---------------------------------------------------------------- lo que hay que saber hacer
@njit(cache=True)
def _granos(n, t, f, q, a, fase, sube, sr):
    y = np.zeros(n)
    for i in range(len(t)):
        k0, p = int(t[i] * sr), fase[i]
        for j in range(int(q[i] * 6 * sr)):
            if k0 + j >= n:
                break
            p += 2 * np.pi * f[i] * (1 + sube[i] * j / (q[i] * sr)) / sr
            y[k0 + j] += a[i] * np.exp(-j / (q[i] * sr)) * np.sin(p) * min(1.0, j / 8.0)
    return y


def granos(n, t, f, q, a, r, sube=None):
    return _granos(n, np.asarray(t, float), np.asarray(f, float), np.asarray(q, float), np.asarray(a, float), r.random(len(t)) * 6.28, np.zeros(len(t)) if sube is None else np.asarray(sube, float), float(SR))


@njit(cache=True)
def _modos(n, f, T, a, ph, cae, sr):
    y = np.zeros(n)
    for m in range(len(f)):
        p = ph[m]
        for i in range(n):
            t = i / sr
            p += 2 * np.pi * f[m] * (1 + cae * np.exp(-t / .020)) / sr
            y[i] += a[m] * np.exp(-6.9 * t / T[m]) * np.sin(p)
    return y


def modos(dur, f, T, a, r, cae=0.0):
    f = np.asarray(f, float)
    q = f < 17000
    return _modos(int(dur * SR), f[q], np.asarray(T, float)[q], np.asarray(a, float)[q], r.random(q.sum()) * .4, cae, float(SR))


def pon(y, t, x, g=1.0):
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    x = x[:max(0, len(y) - i)]
    y[i:i + len(x)] += x * g


def lado(x, p):
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1).astype(F32) * 1.2


def curva(pts, n=N):
    return np.interp(np.arange(n) / SR, [p[0] for p in pts], [p[1] for p in pts]).astype(F32)


def cierra(x, seg=.02):
    """que nada termine en un escalón"""
    k = min(int(seg * SR), len(x))
    x[len(x) - k:] *= np.linspace(1, 0, k, dtype=F32)[(...,) + (None,) * (x.ndim - 1)]
    return x


# ---------------------------------------------------------------- el laúd
@njit(cache=True)
def _cuerda(n, L0, frac, b, g, exc):
    L = np.zeros(L0 + 2)
    L[:L0] = exc[:L0]
    y = np.zeros(n)
    i, ant, ap, x1 = 0, 0.0, 0.0, 0.0
    k_ = (1 - frac) / (1 + frac)
    for k in range(n):
        v = L[i]
        y[k] = v
        lp = g * ((1 - b) * v + b * ant)
        ant = v
        a = k_ * lp + x1 - k_ * ap
        x1, ap = lp, a
        L[i] = a
        i = (i + 1) % L0
    return y


def laud(r, m, dur, vel=.8, pua=.13, brillo=1.0):
    """tres cuerdas dobles, púa de madera y caja de nogal con tapa de piel: ataca seco y se apaga pronto"""
    f, n = float(hz(m)), int(min(dur * 1.6 + .30, 3.2) * SR)
    y = np.zeros(n)
    for d in (-.0016, .0013):
        per = SR / (f * (1 + d)) - .5
        L0 = int(per)
        e = S.filtro(r.standard_normal(L0 * 3), 'low', min(11000, (3200 + 6200 * vel) * brillo))[L0:2 * L0]
        e = e - np.roll(e, max(1, int(pua * L0)))
        y += _cuerda(n, L0, per - L0, .30, min(.9982, .9962 ** (220 / f)), e / (np.abs(e).max() + 1e-9))
    t = np.arange(n) / SR
    y *= np.clip((dur * 1.05 + .02 - t) / .06, 0, 1) * .75 + .25 * np.clip((n - np.arange(n)) / (.2 * SR), 0, 1)
    ca = sum(g * S.filtro(y, 'band', (f0 * .85, f0 * 1.18)) for f0, g in ((168, .8), (330, .9), (720, .75), (1900, .35)))
    pi = S.filtro(r.standard_normal(n), 'band', (900, 4200)) * np.exp(-t / .0035) * .42 + .30 * np.sin(2 * np.pi * 210 * t) * np.exp(-t / .012)
    return cierra((vel * .30 * (.66 * y + .95 * ca + pi)).astype(F32), .05)


def rasgueo(r, notas, dur, vel=.6, sube=False):
    n = int((dur * 1.6 + .5) * SR)
    y = np.zeros(n, F32)
    for k, m in enumerate(notas[::-1] if sube else notas):
        x = laud(r, m, dur, vel * r.uniform(.8, 1), brillo=.8)
        pon(y, k * r.uniform(.009, .014), x)
    return y


# ---------------------------------------------------------------- campanillas, vidrio, madera
def campanilla(r, f0=1480.0, vel=1.0, dur=1.1):
    """el cencerro pequeño de una mula: bronce mal afinado, con badajo de hierro"""
    ra = np.array((1.0, 1.52, 2.03, 2.71, 3.36, 4.18, 5.37, 6.62))
    x = modos(dur, f0 * ra * (1 + r.normal(0, .006, 8)), dur * .95 * ra ** -.72, np.array((.55, .30, 1.0, .42, .52, .26, .18, .10)) * r.uniform(.7, 1.2, 8), r)
    x += modos(dur, f0 * ra * (1.0035 + r.normal(0, .002, 8)), dur * .8 * ra ** -.72, np.array((.4, .2, .7, .3, .3, .2, .1, .05)), r)      # nunca suena en un solo tono: late
    t = np.arange(len(x)) / SR
    return cierra((vel * .11 * (x + S.filtro(r.standard_normal(len(x)), 'high', 5200) * np.exp(-t / .0016))).astype(F32))


def vaso(r, m=91, vel=1.0, dur=1.6, seco=False):
    """el borde de un vaso. seco: boca abajo sobre la mesa, con la madera debajo"""
    f0 = float(hz(m))
    ra = np.array((1.0, 2.32, 4.25, 6.63, 9.38))
    x = modos(dur, f0 * ra * (1 + r.normal(0, .003, 5)), (.42 if seco else 1.0) * dur * ra ** -.9, np.array((1.0, .50, .28, .14, .08)), r)
    x += .7 * modos(dur, f0 * ra * 1.0021, (.42 if seco else 1.0) * dur * .9 * ra ** -.9, np.array((1.0, .4, .2, .1, .05)), r)
    t = np.arange(len(x)) / SR
    x += S.filtro(r.standard_normal(len(x)), 'high', 4200) * np.exp(-t / .0022) * .9
    if seco:
        x += 1.3 * modos(dur, np.array((168, 291, 455, 820.)), (.16, .11, .07, .04), (1, .7, .5, .3), r, .06)
    return cierra((vel * .17 * x).astype(F32))


def madera(r, f0=190.0, vel=1.0, seca=False):
    """nudillos y cucharas sobre la mesa del lodge"""
    ra = np.array((1.0, 1.71, 2.62, 3.9, 5.6, 7.7))
    k = .45 if seca else 1.0
    x = modos(.34, f0 * ra * (1 + r.normal(0, .015, 6)), np.array((.20, .12, .080, .050, .034, .022)) * k, np.array((1, .72, .5, .34, .22, .14)) * r.uniform(.8, 1.2, 6), r, .05)
    t = np.arange(len(x)) / SR
    x += S.filtro(r.standard_normal(len(x)), 'band', (700, 5200)) * np.exp(-t / .0032) * (.9 if seca else .5)
    return cierra((vel * .26 * x).astype(F32))


def cuchara(r, vel=1.0):
    x = modos(.10, np.array((1650, 2380, 3420, 5100.)) * r.uniform(.97, 1.03), (.050, .036, .025, .016), (1, .8, .5, .3), r)
    t = np.arange(len(x)) / SR
    return cierra((vel * .13 * (x + .8 * S.filtro(r.standard_normal(len(x)), 'high', 3000) * np.exp(-t / .002))).astype(F32))


# ---------------------------------------------------------------- brocha, pasos, río, motor
def brocha(r, dur=.45, vel=1.0, seca=1.0, a=-.6, b=.6):
    """un brochazo: cerdas mojadas que se van secando. Cruza de a hacia b"""
    n = int(dur * SR)
    t = np.arange(n) / n
    x = S.filtro(r.standard_normal(n), 'band', (650, 3000)) * 1.0 + .6 * S.filtro(r.standard_normal(n), 'band', (3000, 9000)) * (.4 + .9 * t * seca)
    gr = np.interp(np.arange(n) / SR, np.linspace(0, dur, int(dur * 260) + 2), r.random(int(dur * 260) + 2))                # la cerda salta sobre el grano
    x *= (.45 + .85 * gr ** 1.5) * np.clip(t / .06, 0, 1) * np.clip((1 - t) / .22, 0, 1) ** .8
    p = (np.clip(a + (b - a) * t, -1, 1) + 1) * np.pi / 4
    return (vel * .22 * np.stack([x * np.cos(p), x * np.sin(p)], 1)).astype(F32)


def bota(r, vel=1.0):
    """una bota en nieve dura"""
    n, m = int(.40 * SR), 190
    ro = np.where(r.random(m) < .4, np.abs(r.normal(0, .014, m)), .07 + np.abs(r.normal(0, .045, m)))
    x = granos(n, ro, np.exp(r.normal(np.log(1450), .5, m)).clip(300, 9000), np.exp(r.normal(np.log(.0021), .5, m)).clip(.0005, .008), r.exponential(1, m) * np.exp(-ro / .12), r) * .10
    t = np.arange(n) / SR
    x += .34 * np.sin(2 * np.pi * np.cumsum(56 + 60 * np.exp(-t / .018)) / SR) * np.exp(-t / .05)
    return cierra((vel * x).astype(F32), .05)


def rio(dur, seed=5):
    """el Kali Gandaki oído desde arriba: un rumor ancho y, si se escucha bien, el agua"""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    y = np.zeros((n, 2), F32)
    for f0, f1, g in ((70, 240, .55), (240, 700, .85), (700, 1900, .45), (1900, 5200, .16)):
        b = S.filtro(r.standard_normal((n, 2)), 'band', (f0, f1))
        m = np.stack([np.interp(np.arange(n) / SR, np.linspace(0, dur, int(dur * 3) + 2), r.random(int(dur * 3) + 2)) for _ in range(2)], 1)
        y += (b * g * (.62 + .55 * m)).astype(F32)
    m = int(dur * 34)
    for l in (0, 1):                                                                          # burbujas: cada una sube de tono al cerrarse
        y[:, l] += (.075 * granos(n, r.random(m) * dur, np.exp(r.normal(np.log(620), .45, m)), np.exp(r.normal(np.log(.016), .4, m)), r.exponential(1, m) ** 1.3, r, r.uniform(.02, .10, m))).astype(F32)
    return y * .5


def motor(f, cuerpo, amp, seed=6):
    """mosca o avión, que es cuestión de tamaño. f: explosiones por segundo; cuerpo: 0, un zumbido; 1, un seis cilindros con su hélice"""
    r = np.random.default_rng(seed)
    n = len(f)
    ji = np.interp(np.arange(n) / SR, np.linspace(0, n / SR, int(n / SR * 24) + 2), r.normal(0, 1, int(n / SR * 24) + 2))
    ph = np.cumsum(f * (1 + .0045 * ji)) / SR
    y = np.zeros(n)
    for h in range(1, 40):
        fh = f * h
        form = 1 / (1 + ((fh - 210) / 260) ** 2) + .45 / (1 + ((fh - 760) / 420) ** 2) + .16 / (1 + ((fh - 2300) / 900) ** 2)
        mosca = .55 * np.exp(-((np.log(fh) - np.log(1250)) / .75) ** 2) + (h == 1) * .10
        y += (cuerpo * form * h ** -.35 + (1 - cuerpo) * mosca) * np.sin(2 * np.pi * h * ph + h * h * .7) * (fh < 9000)
    # un cilindro que no va como los otros, y el aire que corta la hélice
    y *= 1 + cuerpo * .28 * np.sin(2 * np.pi * ph / 6) * np.sign(np.sin(2 * np.pi * ph / 3)) + (1 - cuerpo) * .18 * ji.clip(-1, 1)
    y += cuerpo * .55 * S.filtro(r.standard_normal(n), 'band', (180, 1500)) * (.5 + .5 * np.sin(2 * np.pi * ph / 2)) ** 2
    return (y * amp * .20).astype(F32)


# ---------------------------------------------------------------- la partitura
def compone():
    r = np.random.default_rng(8167)
    Z_ = lambda: np.zeros((N, 2), F32)
    lodge, lejos, cerca, seco = Z_(), Z_(), Z_(), Z_()                                       # sala de madera; valle entero; sin sala; ruido de fondo
    hum = lambda s=.005: r.normal(0, s)

    def toca_laud(notas, g=1.0, p=-.12, **k):
        for t, d, m, v in notas:
            pon(lodge, t + hum(), lado(laud(r, m, d, np.clip(v / 100, .2, 1.1), **k), p + .10 * (m - 62) / 12), g)

    def muestra(notas, prog, sala, g, p=0.0, w=.7, expr=None):
        """un instrumento de la fuente de sonido, a su sitio"""
        q = [(max(0.0, t + hum(.004)), d, m, v) for t, d, m, v in notas]
        x = S.toca(q, prog, DUR, expr)
        sala += S.ancho(x, p, w) * g

    def bajo(b0, b1, vel=74, acordes=None, muertes=()):
        """el contrabajo: pom… pom… pom, en 2 + 2 + 3"""
        o = []
        for b in range(b0, b1):
            q = ACORDES[(b if acordes is None else acordes[b - b0]) % 7]
            for k, m, d in ((0, q[0], 1.7), (2, q[1], 1.6), (4, q[0], 2.2)):
                if (b, k) not in muertes:
                    o.append((c(b, k), d * E, m, vel + (8 if k == 0 else 0)))
        return o

    def mesa(b0, b1, vel=.7, densa=True, muertes=()):
        for b in range(b0, b1):
            for k, f, v in ((0, 132, 1.0), (2, 196, .72), (4, 150, .82)):
                if (b, k) not in muertes:
                    pon(lodge, c(b, k) + hum(.004), lado(madera(r, f, vel * v), .16), 1.0)
            if densa:
                for k, v in ((1, .42), (3, .46), (5, .40), (6, .66)):
                    if (b, k) not in muertes:
                        pon(lodge, c(b, k) + hum(.005), lado(cuchara(r, vel * v), .34), 1.0)

    def compas_laud(b0, b1, vel=.5, acordes=None):
        """el rasgueo, a contratiempo"""
        for b in range(b0, b1):
            q = ACORDES[(b if acordes is None else acordes[b - b0]) % 7][2]
            for k, v in ((1, .8), (3, .8), (5, .75), (6, .95)):
                pon(lodge, c(b, k) + hum(), lado(rasgueo(r, q, .8 * E, vel * v, sube=k == 6), -.30))

    def mulas(b0, b1, vel=.6, p=lambda t: 0.0, fs=(1420, 1735, 2090)):
        for b in range(b0, b1):
            for k, j, v in ((0, 0, 1.0), (2, 1, .7), (4, 0, .85), (5.5, 2, .4), (1.1, 2, .32), (3.2, 1, .28)):
                t = c(b, k) + hum(.012)
                pon(lodge, t, lado(campanilla(r, fs[j] * r.uniform(.992, 1.008), vel * v * r.uniform(.8, 1.1)), p(t)))

    # —— 1 · con el pulgar: el río y la cumbre, y nada en medio
    alto = lambda q, g: [(t, d, m + 36, v * g) for t, d, m, v in q]
    hondo = lambda q, g: [(t, d, m - 24, v * g) for t, d, m, v in q]
    q = frase(range(7), 0, vel=78)
    muestra(hondo(q, 1.10), 32, lejos, .92, -.05)                                             # contrabajo
    muestra(alto([(t, d, m - 12, v) for t, d, m, v in q], .86), 8, lejos, .52, .10)           # celesta
    for t, d, m, v in q:
        if d >= 2:
            pon(lejos, t + .004, lado(vaso(r, m + 36, .34, 2.2), .22))
    for b, v in ((0, 1.0), (1, .55)):                                                         # los primeros brochazos, en 2 + 2 + 3
        for k, a, z in ((0, -.5, .3), (2, .5, -.2), (4, -.3, .7)):
            pon(cerca, c(b, k) - .03, brocha(r, .30 + .10 * (k == 4), .85 * v, 1, a, z))
    mesa(3, 7, .46, True)
    compas_laud(3, 7, .36)
    pon(cerca, c(5, 0) - .04, brocha(r, .62, 1.5, 1.3, -.8, .5))                              # se tacha
    # —— 2 · con un vaso: la tonada, boca abajo, y luego del derecho
    toca_laud(frase((0, 1), 49, vel=78, espejo=RE), 1.0)
    muestra([(t, d, m + 24, v * .62) for t, d, m, v in frase((0, 1), 49, vel=78, espejo=RE)], 8, lodge, .40, .2)
    toca_laud(frase((2, 3, 4), 63, vel=86), 1.1)
    muestra([(t, d, m, v * .55) for t, d, m, v in frase((3, 4), 70, vel=80)], 15, lodge, .34, .25)                     # dulcémele
    muestra(bajo(7, 12, 78, (0, 1, 2, 3, 4)) + [(c(12, 0), 1.6 * E, 38, 86), (c(12, 2), 1.5 * E, 33, 78)], 32, lodge, .95)
    mesa(7, 12, .60)
    compas_laud(9, 12, .40, (2, 3, 4))
    mulas(10, 12, .26, lambda t: -.95)                                                        # se la oye venir
    mulas(12, 13, .80, lambda t: -.8 + 1.0 * (t - c(12)) / GU.COMPAS)
    muestra([(c(12, 4), 2.6 * E, 43, 82), (c(13, 2), 1.4 * E, 42, 60)], 70, lodge, .62, .1)   # el fagot, que es la mula
    for k, v in ((1.5, .5), (1.9, .34), (4.6, .42)):                                          # y ahí se queda. Una oreja
        pon(lodge, c(13, k), lado(campanilla(r, 1735, v), .15))
    toca_laud([(c(13, 5), .9 * E, SI, 66), (c(13, 6), .9 * E, RE, 74)], 1.0)
    # —— 3 · con prismáticos: los franceses, la pared, y seis vasos
    ac = [(t, d, m, v) for t, d, m, v in frase((0, 1), 98, tr=12, vel=64, liga=.80)]
    muestra(ac, 21, lodge, .30, .35)                                                          # un acordeón que mira
    for b in (14, 15):
        muestra([(c(b, k), .55 * E, m, 46) for k in (1, 3, 5, 6) for m in ACORDES[0][2]], 21, lodge, .20, .35)
    muestra(bajo(14, 16, 72, (0, 1)), 32, lodge, .92)
    mesa(14, 16, .50)
    pared = [(c(16, 0), 6.6 * E, 28, 70), (c(17, 0), 6.0 * E, 28, 64)]
    muestra(pared + [(t, d, m + 7, v - 8) for t, d, m, v in pared], 43, lejos, .95, -.1, expr=[(c(16) - .1, .5), (c(16, 3), 1.0), (c(17, 5), .8), (c(18), .2)])      # contrabajos con arco: la pared
    muestra([(t, d, m - 12, v) for t, d, m, v in frase((4, 5), 112, vel=70, liga=1.0)], 71, lodge, .50, -.2)                                                            # clarinete grave
    for b in (16, 17):
        for k, v in ((0, 1.0), (4, .7)):
            pon(lejos, c(b, k), lado(madera(r, 74, .9 * v), -.1))
    sale = [(c(17, 6) + k * E * .5, .42 * E, m, 72 - 5 * k) for k, m in enumerate((67, 71, 74, 76, 79, 83, 86))]
    muestra(sale, 21, lodge, .30, .55)                                                        # y se va al monte de enfrente
    muestra(bajo(18, 19, 64, (6,)), 32, lodge, .85)
    mesa(18, 21, .50, muertes={(b, k) for b in (19, 20) for k in (0, 2, 4)})
    for j, m in enumerate((93, 91, 88, 86, 83, 81)):                                          # seis se retiran: seis vasos, boca abajo
        b, k = 19 + j // 3, (0, 2, 4)[j % 3]
        pon(lodge, c(b, k), lado(vaso(r, m, .80, 1.1, True), -.6 + .22 * j))
        muestra([(c(b, k), 1.1 * E, (43, 40, 38, 35, 33, 31)[j], 72)], 32, lodge, .85)
    # —— 4 · con una mosca
    t = np.arange(N) / SR
    P = [(c(20, 6), 196), (c(21, 5), 200), (c(22, 4), 141), (c(23, 2), 143), (c(24, 0), 120), (c(24, 5), 70), (c(25, 0), 92), (c(25, 2), 150), (c(25, 4), 118), (c(25, 6), 152), (c(26, 1), 120), (c(26, 3), 154), (c(26, 4), 140),
         (c(26, 6), 138), (c(27, 1), 126), (c(27, 2.6), 88), (c(27, 3.2), 60)]
    f = np.exp(np.interp(t, [p[0] for p in P], np.log([p[1] for p in P])))
    f *= 1 + .006 * np.sin(2 * np.pi * 5.1 * t) * (t < c(22))
    cu = np.clip((t - c(21, 4)) / (c(22, 5) - c(21, 4)), 0, 1)
    am = curva([(c(20, 5), 0), (c(21, 0), .55), (c(21, 5), .50), (c(22, 5), 1.0), (c(23, 5), .95), (c(24, 1), .55), (c(24, 5), .16), (c(25, 0), .45), (c(25, 2), .95), (c(25, 4), .45), (c(25, 6), .95), (c(26, 1), .45), (c(26, 3), .95), (c(26, 5), .85), (c(27, 2.8), .6), (c(27, 3.2), .0)])
    tos = np.ones(N, F32)                                                                      # el 5 de mayo tose: tres veces, en 2 + 2 + 3
    for a, z in ((c(26, 6), .10), (c(27, 1), .13), (c(27, 2), .16)):
        tos *= 1 - np.clip(1 - np.abs(t - a - z / 2) / (z / 2), 0, 1).astype(F32) ** .5 * .96
    i0, i1 = int(c(20, 5) * SR), int(c(27, 3.3) * SR)
    x = motor(f[i0:i1], cu[i0:i1], (am * tos)[i0:i1])
    pa = curva([(c(20, 5), .3), (c(21, 5), 0), (c(22, 4), -.3), (c(23, 6), .3), (c(24, 5), .1), (c(25, 2), .6), (c(25, 6), -.5), (c(26, 3), .5), (c(27, 3), -.4)])[i0:i1]
    lodge[i0:i1] += np.stack([x * np.cos((pa + 1) * np.pi / 4), x * np.sin((pa + 1) * np.pi / 4)], 1).astype(F32) * .46
    toca_laud(frase(range(6), 147, vel=88), 1.05)
    muestra([(a, d, m + 12, v * .55) for a, d, m, v in frase((2, 3, 4), 161, vel=84)], 71, lodge, .42, .3)
    muestra(bajo(21, 27, 80, range(6)), 32, lodge, .95)
    mesa(21, 27, .62)
    compas_laud(22, 27, .38, (1, 2, 3, 4, 5))
    n = int(1.1 * SR)                                                                         # los esquís
    j = np.arange(n) / SR
    pon(lodge, c(24, 0) - .04, lado(S.filtro(r.standard_normal(n), 'band', (1100, 6500)) * np.clip(j / .03, 0, 1) * np.exp(-j / .34) * .30, .1))
    n = int(.9 * SR)                                                                          # y la nieve, el 5 de mayo: un golpe blando
    j = np.arange(n) / SR
    pon(lodge, c(27, 3.2), lado(S.filtro(r.standard_normal(n), 'low', 420) * np.exp(-j / .11) * .85 + .5 * np.sin(2 * np.pi * np.cumsum(58 + 40 * np.exp(-j / .03)) / SR) * np.exp(-j / .12), -.35), .85)
    for k, v in ((3.7, .5), (4.3, .34), (5.2, .2)):                                           # una tapa que rueda
        pon(lodge, c(27, k), lado(campanilla(r, 910, v, .7), -.3))
    # —— 5 · a pie: canon a seis voces. Entra una por compás, como los nombres
    VOZ = [(32, -24, .95, -.45, 86), (70, -12, .62, -.25, 80), (None, 0, 1.0, -.10, 84), (71, 12, .46, .12, 74), (15, 12, .46, .30, 76), (8, 24, .46, .45, 74)]
    for j, (pr, tr, g, p, v) in enumerate(VOZ):
        q = frase(range(6 - j), (28 + j) * 7, tr=tr, vel=v)
        if pr is None:
            toca_laud(q, g, p)
        else:
            muestra(q, pr, lodge, g, p)
    for b in range(28, 34):
        for k, v in ((0, 1.0), (2, .85), (4, .70)):                                           # paso, paso, aliento
            pon(cerca, c(b, k) + hum(.006), lado(bota(r, (.42 + .04 * (b - 28)) * v), -.3 + .3 * (k == 2)))
        mesa(b, b + 1, .30 + .05 * (b - 28), b > 29)
    G7 = [(31, 32, 104, 1.25, lodge), (43, 70, 92, .8, lodge), (55, 70, 84, .5, lodge), (67, 71, 86, .62, lodge), (71, 15, 92, .62, lodge), (79, 8, 98, .62, lejos), (91, 8, 98, .66, lejos)]
    for m, pr, v, g, sala in G7:                                                              # la cumbre: el salto de octava, todos a una
        muestra([(c(34, 0), 6.4 * E, m, v)], pr, sala, .78 * g)
    pon(lodge, c(34, 0), lado(rasgueo(r, (43, 50, 55, 59, 62, 67, 71), 6 * E, 1.0), -.15), 1.10)
    pon(lejos, c(34, 0), lado(vaso(r, 103, .7, 2.6), .1))
    pon(lejos, c(34, 0), lado(madera(r, 98, 1.0), 0))
    # —— 6 · 1969: el baile se para y solo queda el río
    corte = np.clip((GU.SILENCIO - t) / .05, 0, 1)[:, None].astype(F32)
    for y in (lodge, cerca, lejos):
        y *= corte
    e6 = curva([(0, .10), (c(3), .06), (c(7), .012), (c(34), .010), (c(34, 5), .02), (c(35, 0), .34), (c(36), .46), (c(38, 3), .46), (c(39, 2), .24), (c(42), .10), (c(45), .13), (c(48), .11), (GU.TOTAL - .35, .07), (GU.TOTAL + .25, 0)])
    seco += rio(DUR) * e6[:, None]
    # vuelve: dos voces, a la mitad del paso. Kukuczka y Czok
    L0 = 39 * 7
    vz = lambda comp, k0, **k: frase(comp, k0, paso=2.0, **k)
    toca_laud(vz((0, 1), L0, vel=62, liga=1.25), 1.0, -.25, brillo=.75)
    muestra([(a, d, m + 12, v) for a, d, m, v in vz((0,), L0 + 14, vel=50, liga=1.0)], 15, lodge, .44, .35)
    seco += S.viento([(0, 0), (c(38, 5), 0), (c(39, 3), .16), (c(41, 5), .15), (c(42, 3), .03), (c(45), .02), (DUR, 0)], DUR)
    # —— 7 · desde el mar: abajo y arriba, y el hueco; en medio, al final, el laúd
    toca_laud(vz((4,), L0 + 28, vel=58, liga=1.2), .9, -.15, brillo=.8)
    muestra([(c(43, 0), 13 * E, 40, 60), (c(45, 0), 13 * E, 38, 66), (c(47, 0), 6.4 * E, 31, 70)], 32, lejos, .85)
    muestra(hondo(vz((5, 6), L0 + 42, vel=74), 1.0), 32, lejos, .92, -.05)
    muestra(alto([(a, d, m - 12, v) for a, d, m, v in vz((5, 6), L0 + 42, vel=70)], .92), 8, lejos, .50, .12)
    rap = [(a, d, m + 24, v * .5) for a, d, m, v in frase((0, 1), 45 * 7, vel=70)]             # la misma, arriba, al paso de antes: el canon de las tres velocidades
    muestra(rap, 8, lejos, .34, .35)
    toca_laud(vz((6,), L0 + 56, vel=66, liga=1.3), .95, -.12, brillo=.85)
    pon(lejos, c(48, 1), lado(vaso(r, 91, .42, 2.4), .15))
    pon(lodge, c(48, 1), lado(rasgueo(r, (43, 50, 55, 59, 62, 67), 6 * E, .52), -.15))
    pon(lodge, c(48, 4.0), lado(campanilla(r, 1735, .42, 1.3), .30))                          # y la mula, que sigue ahí
    return lodge, lejos, cerca, seco


def mezcla(partes, sonor=-15.0):
    lodge, lejos, cerca, seco = partes
    y = lodge + S.reverbera(lodge, .62, .62, .007, 21) * .34
    y += lejos * .80 + S.reverbera(lejos, 3.4, .85, .045, 22) * .62
    y += cerca + S.reverbera(cerca, .62, .6, .006, 23) * .16
    y += seco
    y = S.filtro(y, 'high', 28)
    y = y - y.mean(0)
    L, _ = S.sonoridad(y)
    y = y * 10 ** ((sonor - L) / 20)
    y, red = S.limita(y)
    t = np.arange(len(y)) / SR
    y *= np.clip((GU.TOTAL - .004 - t) / .30, 0, 1)[:, None].astype(F32) ** .7
    return y[:int(round(GU.TOTAL * SR))], L, red


if __name__ == '__main__':
    import soundfile as sf
    y, L, red = mezcla(compone())
    a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, GU.TOTAL)
    z = y[int(a * SR):int(b * SR)].copy()
    if len(sys.argv) > 3:
        k = int(.5 * SR)
        z[-k:] *= np.linspace(1, 0, k, dtype=F32)[:, None]
    sf.write(sys.argv[1], z, SR, subtype='PCM_24')
    print(f'{len(z) / SR:.2f} s  sonoridad {S.sonoridad(z)[0]:.1f} LUFS  pico real {20 * np.log10(S.pico_real(z)):.1f} dBTP  el limitador baja como mucho {20 * np.log10(red):.1f} dB')
