"""linea.py — la línea: una sola, naranja, de punta a punta de la pieza. Es visual, subrayado, cuerda, borde de hielo y cuerda fija;
se rompe en el segundo 55 y vuelve, para tachar, en el 75. Aquí está dónde se encuentra en cada segundo.

`en(t)` → registro de trazos para el pintor (o None). Todo en segundos del video y en píxeles.
"""
import os

import numpy as np

from base import F32, smooth
from guion import ROTURA, VUELTAS
from motor import H, U, W, c_, entra, haz, pasa, sale, une, vaiven

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'figuras')
SENAL, SOMBRA, LUZ = c_(217, 87, 43), c_(96, 34, 22), c_(248, 150, 96)
N = 200


def _pts(f):
    P = np.load(os.path.join(FIG, f + '.npz'))
    return {k: np.array((P[k][0] * W, (1 - P[k][1]) * H)) for k in P.files if P[k].shape == (2,)}


def equi(p, n=N):
    """la misma línea con n puntos equiespaciados"""
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def suave(p, n=N):
    from scipy.interpolate import CubicSpline
    p = np.asarray(p, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return equi(CubicSpline(d, p)(np.linspace(0, d[-1], 900)), n)


def normal(L):
    d = np.gradient(L, axis=0)
    d /= np.hypot(*d.T)[:, None] + 1e-6
    return np.c_[-d[:, 1], d[:, 0]]


# ------------------------------------------------------------------ las poses
_mo, _li, _ci, _re = (_pts(f) for f in ('montgomerie', 'libreta', 'cinco', 'repisa'))
DIENTE = np.array((.885 * W, .2475 * H))
MIRA = (_mo['objetivo'] + (14, 1), DIENTE)
RAYA = (_li['raya0'], _li['raya1'])
CARGA = suave(np.array([(.572, .374), (.590, .391), (.640, .385), (.720, .368), (.797, .350), (.900, .318), (1.035, .280)]) * (W, H))      # la cuerda que sujeta el fardo, por detrás de la cabeza
CINTURAS = np.array([_ci[f'cintura{i}'] for i in range(5)])
DE_PIE = _pts('bajan') if os.path.exists(os.path.join(FIG, 'bajan.npz')) else None            # bajan.npz se calcula con este mismo archivo
_e = CINTURAS[4] - CINTURAS[0]
BAJA = _e / np.hypot(*_e)                                       # ladera abajo
LADERA = float(np.arctan2(BAJA[1], BAJA[0]))
TENSA = equi(np.array([(.224, .505), (.247, .542), (.353, .761), (.539, .915), (.660, 1.015), (.800, 1.13)]) * (W, H))
LABIO = (_re['labio0'], _re['labio1'])


def fija():
    from escenarios import cuerda_fija
    q = cuerda_fija(W, H)
    q = q[q[:, 1] > .600 * H]
    return suave(np.r_[[(q[0, 0] - 4, 1.06 * H)], q[1:]])


# ------------------------------------------------------------------ 1953: cómo caen los cinco
HOLGURA, CAIDA0 = 40.0, 26.2


def cae(t):
    """cuánto ha bajado cada uno (px). Resbala el último; los demás no caen: tira de ellos la cuerda, uno a uno, según se acaba la holgura"""
    d = np.zeros(5)
    x = 20.5 * max(t - CAIDA0, 0) ** 2.3
    for i in (4, 3, 2, 1, 0):
        d[i] = x
        z = (x - HOLGURA) / 7.0
        x = 7.0 * np.log1p(np.exp(min(z, 60))) - 7.0 * np.log1p(np.exp(-HOLGURA / 7.0))
    return d


_FIN = cae(30.0)


def cuerpos(t):
    """el desplazamiento de cada figura respecto a donde está pintada"""
    return (cae(t) - _FIN + 165.0)[:, None] * BAJA


TIRON = [float(np.interp(8.0, [cae(t)[i] for t in np.arange(26, 30, .02)], np.arange(26, 30, .02))) for i in range(5)]          # cuándo le llega el tirón a cada uno


def andan(t):
    """los cinco, bajando: pasos cortos, cada uno a su compás; cuando el último resbala, los demás se paran"""
    out = []
    for i in range(5):
        x = max(min(t, 26.35 - .06 * i) - 21.6 - .17 * i, 0) / .92
        k = np.floor(x) + float(vaiven(np.clip((x - np.floor(x)) / .62, 0, 1), 2.2))
        alza = np.sin(np.pi * np.clip((x - np.floor(x)) / .62, 0, 1)) * 3.2
        out.append(BAJA * (k * 11.0 - 26.0 - 26.0) + np.array((0, -alza)))
    return np.array(out)


def muda(t):
    """de 0 (de pie) a 1 (cayendo), cada uno cuando le llega el tirón"""
    return np.array([float(smooth(T - .10, T + .20, t)) for T in TIRON])


def cinturas(t):
    m = muda(t)[:, None]
    return (np.array([DE_PIE[f'cintura{i}'] for i in range(5)]) + andan(t)) * (1 - m) + (CINTURAS + cuerpos(min(t, 30.0))) * m


def cordada(t):
    """la cuerda entre los cinco: combada mientras sobra, recta cuando ya no"""
    p = cinturas(t)
    d = cae(min(t, 30.0))
    cabo = 700 * (1 - float(vaiven((t - 22.15) / .95, 2.2)))                                                          # el cabo que sobra se recoge: debajo del último no hay nadie
    nudos = np.r_[[p[0] - BAJA * 760], p, [p[4] + BAJA * cabo]]
    hueco = np.r_[max(HOLGURA * 1.1 - d[0], 0), [max(HOLGURA - (d[i + 1] - d[i]), 0) for i in range(4)], 0]
    out = []
    for i in range(len(nudos) - 1 if cabo > 3 else len(nudos) - 2):
        a, b = nudos[i], nudos[i + 1]
        s = np.linspace(0, 1, 40)[:, None]
        L = np.hypot(*(b - a))
        f = np.sqrt(.375 * L * hueco[i]) * .62
        vi = (4.0 + .10 * f) * np.sin(2 * np.pi * (1.3 * t + .37 * i))                                             # el viento la mueve
        q = a + (b - a) * s + np.array((-.25, 1.0)) * ((f + vi) * 4 * s * (1 - s))
        out.append(q if i == 0 else q[1:])
    return equi(np.concatenate(out))


# ------------------------------------------------------------------ dibujar
def trazo(L, w, k=1.0, luz=1.0, sem=0, trenza=True):
    """la línea pintada: sombra, color y, si es gruesa, los cordones"""
    L = np.asarray(L, float)
    if len(L) < 3 or np.hypot(*np.diff(L, axis=0).T).sum() < 3:
        return None
    n = max(5, int(np.hypot(*np.diff(L, axis=0).T).sum() / 5.0))
    L = equi(L, n)
    m = min(26, n)
    ini = np.arange(0, max(n - m, 0) + 1, max(m - 4, 1))
    if ini[-1] != n - m:
        ini = np.r_[ini, n - m]
    q = L[ini[:, None] + np.arange(m)[None]]
    s = sem + np.arange(len(q)) * 131 + 7
    nn = normal(L)
    col = SENAL * k
    r = [haz(q + (0, .22 * w), 1.30 * w, SOMBRA * k, sem=s, seco=.25), haz(q, w, col, sem=s + 3, seco=.12)]
    if trenza and w > 6.5:                                                                                                    # dos cordones que se enroscan
        paso = .95 * w
        i = np.arange(0, n - 1, max(paso / 5.0, 1)).astype(int)
        d = np.gradient(L, axis=0)[i]
        d /= np.hypot(*d.T)[:, None] + 1e-6
        for of, c, g in ((0, SOMBRA * 1.35 * k, .17), (.45, LUZ * k * luz, .20)):
            c0 = L[i] + d * of * paso
            a, b = c0 - nn[i] * .46 * w - d * .34 * w, c0 + nn[i] * .46 * w + d * .34 * w
            r.append(haz(np.stack([a, (a + b) / 2, b], 1), g * w, c, sem=np.arange(len(i)) * 17 + sem, seco=.2))
    else:
        r.append(haz(q - (0, .22 * w), .34 * w, LUZ * k * luz, sem=s + 11, seco=.75))
    return une(*r)


def detras(r, tapa):
    """la línea pasa por detrás de algo: cada pincelada se corta donde tapa(x, y) dice que no se ve"""
    if r is None:
        return None
    oculto = np.asarray(tapa(*r['P'].T), bool)
    ini, cnt, de = [], [], []
    for i, (a, n) in enumerate(zip(r['ini'], r['cnt'])):
        v = np.r_[False, ~oculto[a:a + n], False]
        c = np.flatnonzero(np.diff(v.astype(int)))
        for p, q in zip(c[::2], c[1::2]):
            if q - p >= 3:
                ini.append(a + p), cnt.append(q - p), de.append(i)
    if not de:
        return None
    d = {k: (v if k == 'P' else v[de]) for k, v in r.items()}
    d['ini'], d['cnt'] = np.array(ini, r['ini'].dtype), np.array(cnt, r['cnt'].dtype)
    return d


def _rigida(a0, b0, a1, b1, q, giro=0.0, comba=0.0):
    """un palo que va de una pose a otra: el centro por un arco, el largo y el ángulo por su lado"""
    c0, c1 = (a0 + b0) / 2, (a1 + b1) / 2
    v0, v1 = b0 - a0, b1 - a1
    L = np.hypot(*v0) * (1 - q) + np.hypot(*v1) * q
    t0, t1 = np.arctan2(v0[1], v0[0]), np.arctan2(v1[1], v1[0])
    th = t0 + (t1 - t0) * q + giro * np.sin(np.pi * np.clip(q, 0, 1)) * (1 - .3 * q)
    c = c0 + (c1 - c0) * q + np.array((comba * np.sin(np.pi * np.clip(q, 0, 1)), 0))
    s = np.linspace(-.5, .5, N)[:, None]
    return c + s * L * np.array((np.cos(th), np.sin(th)))


_temblor = lambda s, t: np.sin(2 * np.pi * (9.0 * t + 1.7 * s)) * np.sin(np.pi * s) + .5 * np.sin(2 * np.pi * (13.7 * t - 2.3 * s)) * np.sin(2 * np.pi * s)
S_ = np.linspace(0, 1, N)
_F = {}


def visual(t):
    """la recta que va del objetivo a la montaña"""
    q = float(vaiven((t - 4.05) / .85, 2.4))
    a, b = MIRA
    return equi(np.array([a, a + (b - a) * max(q, .004)]))


def suelta(t):
    """se suelta por los dos cabos, cae como cae un palo y subraya"""
    q = float(entra((t - 7.0) / .86, 2.1))
    L = _rigida(*MIRA, *RAYA, q, giro=-.34, comba=-60)
    if t > 7.86:                                                                                                              # toca el papel: rebota apenas
        L = L - np.array((0, 1)) * 9 * np.exp(-(t - 7.86) * 16) * np.sin((t - 7.86) * 34)
    return L


def tensa(t):
    """del subrayado a la cuerda del fardo: tiembla, se estira y restalla en el 13"""
    base = equi(np.array(RAYA))
    q = float(entra((t - 12.55) / .45, 2.6))
    am = 7.0 * float(smooth(12.0, 12.75, t)) * (1 - q) + (10 * np.exp(-(t - 13.0) * 7) if t >= 13 else 0)
    L = base + (CARGA - base) * q
    return L + normal(L) * (am * _temblor(S_, t))[:, None]


def arranque(t):
    """el tirón: la cuerda deja el fardo y se cruza en diagonal, fuera del cuadro por los dos lados"""
    q = float(entra((t - 21.35) / .60, 2.2))
    fin = cordada(22.0)
    am = 9 * float(smooth(21.0, 21.4, t)) * (1 - q)
    L = CARGA + (fin - CARGA) * q
    return L + normal(L) * (am * _temblor(S_, t))[:, None]


def golpe(t):
    """los cinco pesan de pronto en una sola cuerda"""
    s = t - 30.0
    q = float(sale(s / .16, 2.4))
    L = cordada(30.0) * (1 - q) + TENSA * q
    am = 30 * np.exp(-s * 3.4) * np.sin(2 * np.pi * 7.5 * s) * smooth(0, .05, s)
    x = np.clip((S_ - .30) / .70, 0, 1)                                                                                       # vibra lo que hay más allá del piolet
    return L + normal(L) * (am * np.sin(np.pi * x) ** .8)[:, None]


def palmo(t):
    """lo que el alud no se lleva: un trozo del largo de una mano. Baja con la nieve y es el borde"""
    i = int(.40 * N)
    a, b = TENSA[i - 9], TENSA[i + 9]
    q = float(vaiven((t - 36.35) / .95, 2.2))
    a1 = LABIO[0] + (LABIO[1] - LABIO[0]) * .34
    b1 = LABIO[0] + (LABIO[1] - LABIO[0]) * .60
    L = _rigida(a, b, a1, b1, q)
    x = float(sale((t - 37.2) / 1.1, 3))
    if x > 0:
        c = equi(np.array(LABIO))
        k = np.linspace(.34 - .34 * x, .60 + .40 * x, N)
        L = np.c_[np.interp(k, S_, c[:, 0]), np.interp(k, S_, c[:, 1])]
        L = L + np.array((0, 1)) * (2.2 * np.sin(k * 23) + 1.6 * np.sin(k * 57 + 1))[:, None] * min(x * 2, 1)                      # el hielo no es recto
    return L


def deLabio():
    return palmo(40.0)


def levanta(t):
    """gira noventa grados y se queda de pie"""
    if 'fija' not in _F:
        _F['fija'], _F['labio'] = fija(), deLabio()
    a, b = _F['labio'], _F['fija']
    q = float(vaiven((t - 47.3) / .70, 2.6))
    q2 = float(pasa(np.clip((t - 47.3) / .92, 0, 1), .05)) if t > 47.95 else q
    ca, cb = a.mean(0), b.mean(0)
    va = a[-1] - a[0]
    vb = b[-1] - b[0]
    t0, t1 = np.arctan2(va[1], va[0]), np.arctan2(vb[1], vb[0])
    th = t0 + (t1 - t0) * q2
    f = lambda p, c, w: (p - c) @ np.array([[np.cos(w), np.sin(w)], [-np.sin(w), np.cos(w)]])                                    # gira −w… en coordenadas propias
    la, lb = f(a, ca, -t0), f(b, cb, -t1)
    lo = la * (1 - q) + lb * q
    return ca + (cb - ca) * q + f(lo, 0, th)


def en(t):
    """la línea en el segundo t"""
    if t < 4.05 or t >= ROTURA:
        return None
    if t < 7.0:
        return trazo(visual(t), 3.6 * U, luz=1.1)
    if t < 12.0:
        r = [trazo(suelta(t), 3.6 * U)]
        q = float(vaiven((t - 8.62) / .42, 2.0))                                                                              # y aprieta: el subrayado
        if q > .02:
            L = equi(np.array(RAYA))
            L = L + np.array((0, 1)) * (1.8 * np.sin(S_ * 17) + 1.1 * np.sin(S_ * 41 + 2))[:, None]
            r.append(trazo(L[:max(3, int(q * N))], 8.5 * U, trenza=False, sem=900))
        return une(*r)
    if t < 13.0:
        q = float(entra((t - 12.55) / .45, 2.6))
        return trazo(tensa(t), (8.5 + 10.5 * q) * U, trenza=q > .3, sem=900)
    if t < 13.55:
        return trazo(tensa(t), 19 * U, sem=900)
    if t < 21.2:
        return None                                                                                                           # la lleva pintada
    if t < 22.0:
        q = float(entra((t - 21.35) / .60, 2.2))
        return trazo(arranque(t), (19 - 13.5 * q) * U, sem=900)
    if t < 30.0:
        return trazo(cordada(t), 5.5 * U, sem=900)
    if t < 31.9:
        return trazo(golpe(t), (5.5 + 7.5 * float(sale((t - 30) / .16))) * U, sem=900)
    if t < 35.9:
        return None
    if t < 37.2:
        return trazo(palmo(t), 12.5 * U, sem=900)
    if t < 47.3:
        return trazo(palmo(t), (12.5 - 5.5 * float(smooth(37.2, 38.2, t))) * U, trenza=t < 37.7, sem=900)
    return trazo(levanta(t), (7.0 - 1.6 * float(smooth(47.4, 48.0, t))) * U, trenza=False, sem=900)
