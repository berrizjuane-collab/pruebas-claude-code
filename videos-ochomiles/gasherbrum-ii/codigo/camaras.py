"""camaras.py — por dónde anda quien pinta. Lo usan las escenas y también las tomas: cada clave se pinta desde donde se va a ver."""
import numpy as np

import guion as GU

TC = 2 * GU.PASO


def suave(a, b, t):
    """de 0 a 1 sin arrancar ni frenar en seco"""
    u = float(np.clip((t - a) / (b - a), 0, 1))
    return u * u * u * (u * (6 * u - 15) + 10)


mez = lambda a, b, u: np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u


def anda(t):
    """A: de frente, siempre horizontal. → ojo, hacia dónde mira, f, horizonte, centro"""
    a, b = suave(3.45, 7.1, t), suave(7.0, 12.4, t)
    o = mez(mez((0.0, 1.30, 1.34), (.10, .95, 2.10), a), (.05, .93, 1.52), b)
    an = suave(3.2, 4.6, t)                                      # quien pinta también camina, de espaldas
    o = o + an * np.array((.010 * np.sin(np.pi * t / GU.PASO + .4), .006 * np.sin(2 * np.pi * t / GU.PASO + 1.0), 0))
    return o, np.array((0, 0, -1.0)), 1280.0, float(mez(mez(470, 545, a), 552, b)), float(mez(mez(960, 700, a), 690, b))


# ---------------------------------------------------------------- B: la vuelta alrededor de la carga
B0, B1 = 12.0, 14.55
PIVOTE = np.array((0.0, 0.0, -.15))
LEJOS, ALTO, HOR, CX = 5.57, .34, 662.0, 1372.0
FILA = 1.46                                                    # metros de uno a otro


def giro(t):
    return -90.0 * suave(B0 - .25, B1, t)


def caravana(t):
    if t >= B1:
        o = PIVOTE + (-LEJOS, ALTO, 0)
        return o, np.array((1.0, 0, 0)), 1280.0, HOR, CX
    o0, _, f, h0, c0 = anda(min(t, 12.4))
    a = np.radians(giro(t))
    u, v = suave(B0 - .1, B1, t), suave(B0 - .1, B1 - .15, t)
    d = 1.67 + (LEJOS - 1.67) * v
    o = PIVOTE + np.array((d * np.sin(a), 0, d * np.cos(a)))
    o[1] = o0[1] * (1 - u) + ALTO * u
    o[0] += o0[0] * (1 - u)
    return o, np.array((-np.sin(a), 0, -np.cos(a))), 1280.0, float(mez(h0, HOR, u)), float(mez(c0, CX, u))


def recorte(o, m, f, donde, W, H, esc=1.2, suelo=-.832, pie=60):
    """el trozo de cuadro donde cae alguien: misma cámara, mismo punto de vista, solo que recortado y esc veces más grande.
    donde: (x, z) de esa persona. → ojo, mira, lente, corr, en ejes de esa persona"""
    d = np.array((donde[0], 0, donde[1]), float)
    o = np.asarray(o, float) - d
    F = f * esc
    der = np.array((-m[2], 0, m[0]))                             # la derecha del cuadro
    z, x = float((-o * (1, 0, 1)) @ m), float((-o * (1, 0, 1)) @ der)
    cx = W / 2 - F * x / z
    cy = H - pie - F * (o[1] - suelo) / z                        # los pies, a un palmo del borde de abajo
    return dict(ojo=tuple(o), mira=tuple(o + m), lente=F / W * 36.0, W=W, H=H, corr=((W / 2 - cx) / W, (cy - H / 2) / W))


# ---------------------------------------------------------------- C: alrededor del fuego
PISO = -.832
FUEGO = np.array((-.12, PISO, .62))
#          x, z, hacia dónde mira (grados: 0 = hacia quien pinta; + = hacia su derecha del cuadro)
SITIOS = dict(toca=(1.02, -.05, -50.0), canta=(-.48, -.92, 11.0), ancho=(.30, -1.28, -12.0), joven=(-1.40, -.06, 50.0), quinto=(-1.30, -1.18, 34.0))
C0, C1 = 38 * GU.PASO, 52 * GU.PASO                           # el primer golpe y el último
F_C = 1850.0


def gira(g):
    a = np.radians(g)
    return np.array(((np.cos(a), 0, np.sin(a)), (0, 1, 0), (-np.sin(a), 0, np.cos(a))))


def sitio(q):
    """de los ejes de cada uno a los del corro: giro y sitio"""
    x, z, g = SITIOS[q]
    return gira(g), np.array((x, 0.0, z))


def corro(t):
    """pegada al bidón en el primer golpe; se echa atrás hasta sentarse en el corro"""
    u = suave(C0 + .30, C0 + 2.75, t)
    v = (t - C0) / (C1 - C0)
    o = mez((.575, .10, 1.62), (.02 - .10 * v, .30 + .02 * v, 3.36 - .10 * v), u)
    return o, np.array((0, 0, -1.0)), F_C, float(mez(212, 338, u)), 960.0


def desde(q, o, m):
    """la misma cámara, en los ejes de quien está sentado"""
    R, p = sitio(q)
    return (np.asarray(o, float) - p) @ R, np.asarray(m, float) @ R


def recorte_c(q, t, W, H, esc, x0, y0):
    """el trozo de cuadro que empieza en (x0, y0), esc veces más grande"""
    o, m, f, hor, cx = corro(t)
    o, m = desde(q, o, m)
    F = f * esc
    return dict(ojo=tuple(map(float, o)), mira=tuple(map(float, o + m)), lente=F / W * 36.0, W=W, H=H, corr=((W / 2 - (cx - x0) * esc) / W, ((hor - y0) * esc - H / 2) / W))


# ---------------------------------------------------------------- D: de las chispas a las estrellas, y a la montaña que descansaba detrás
D0, D1 = C1, 68 * GU.PASO                                     # del último golpe a la cordada
CARGA_G, CARGA_P = -22.0, np.array((.98, -.96, -3.05))        # la montaña, apoyada en el suelo detrás del corro: giro y sitio del cuerpo que la llevará
PIV = np.array((0.0, .93, -.45))                              # el punto de la carga alrededor del que se mira


def de_carga(o, m=None):
    """del mundo del campamento a los ejes de quien lleva la montaña"""
    R = gira(CARGA_G)
    return ((np.asarray(o, float) - CARGA_P) @ R) if m is None else ((np.asarray(o, float) - CARGA_P) @ R, np.asarray(m, float) @ R)


def alba(t):
    """la vista final, en ejes de quien la lleva: a su izquierda y un poco por debajo de la cima"""
    a = np.radians(30.0 + 1.2 * np.sin((t - 36) * .22))
    d = 2.16 - .10 * suave(36.5, 45.0, t)
    return PIV + d * np.array((np.sin(a), 0, np.cos(a))), np.array((-np.sin(a), 0, -np.cos(a))), 1850.0, 716.0 + 118.0 * suave(36.4, 38.7, t) - 448.0 * suave(41.8, 44.7, t), 1085.0      # deja cielo a los que suben; y baja con la luz, hasta quien la lleva


def noche(t):
    """C y D son un solo plano. En el mundo del campamento"""
    o0, m0, f, h0, c0 = corro(min(t, D0 + .05))
    h0 -= 48 * suave(C0 + .30, C0 + 2.75, t)                  # un poco más arriba, para que el fuego no pise el borde
    if t <= D0 + .05:
        return o0, m0, f, h0, c0
    o1, m1, _, h1, c1 = alba(t)
    R = gira(CARGA_G)
    o1, m1 = R @ o1 + CARGA_P, R @ m1
    u = suave(D0 + .05, D0 + 2.75, t)
    w = suave(D0 + .05, D0 + 1.9, t)                          # la mirada se levanta antes de que el cuerpo avance
    a0, a1 = np.arctan2(m0[0], -m0[2]), np.arctan2(m1[0], -m1[2])
    a = a0 + (a1 - a0) * u
    o = mez(o0, o1, u) + np.array((0, .55 * np.sin(np.pi * u) ** 1.5, 0))
    return o, np.array((np.sin(a), 0, -np.cos(a))), f, float(mez(h0, h1, u) + 520 * np.sin(np.pi * w) ** 2 * (1 - u)), float(mez(c0, c1, u))


def recorte_v(o, m, f, hor, cx, W, H, esc, x0, y0):
    """un trozo de cuadro cualquiera"""
    F = f * esc
    return dict(ojo=tuple(map(float, o)), mira=tuple(map(float, np.asarray(o) + m)), lente=F / W * 36.0, W=W, H=H, corr=((W / 2 - (cx - x0) * esc) / W, ((hor - y0) * esc - H / 2) / W))


# ---------------------------------------------------------------- E: la cresta de la cima, 1975. Ejes de la cámara: x a la derecha, y arriba, −z hacia el fondo
OJO75, F75, HOR75, CX75 = np.array((0.0, 1.12, 0.0)), 1500.0, 392.0, 960.0
H_, A_ = np.array((-.86, 0, -3.20)), np.array((-.245, 0, -3.16))                # dónde acaba cada una
LLEGA = 80 * GU.PASO                                                            # 53,33 s: hombro con hombro
VIA = np.array((1.75, 0, -1.02))                                                # por dónde sube Anna, visto desde la cima: a la derecha y un poco al fondo
VIA_ = VIA / np.linalg.norm(VIA)
SOL_E = np.array((-.75, -.64, -.16))                                            # hacia dónde va la luz: el sol, a la derecha y alto


def cresta(x, z):
    """la nieve de la cumbre: un rellano y, hacia la derecha y hacia el fondo, la pendiente por la que se sube"""
    s = (x - A_[0]) * VIA_[0] + (z - A_[2]) * VIA_[2]                             # a lo largo de la subida
    l = (x - A_[0]) * -VIA_[2] + (z - A_[2]) * VIA_[0]                            # a los lados
    q = np.maximum(s - .16, 0)
    y = -.70 * (np.sqrt(q * q + .20 ** 2) - .20)
    a = np.maximum(-(x - H_[0]) - .55, 0)
    return y - .30 * (np.sqrt(a * a + .25 ** 2) - .25) - .16 * np.maximum(np.abs(l) - .35, 0) ** 1.5 + .012 * np.sin(5.1 * x + 1.3 * z) * np.cos(4.3 * z - x)


def cima75():
    return OJO75, np.array((0, 0, -1.0)), F75, HOR75, CX75


def anna_en(t):
    """dónde está Anna sobre la nieve en el instante t (a ojo: lo justo para encuadrarla)"""
    s = max(0.0, (LLEGA - t) / (2 * GU.PASO)) * .40
    x, z = A_[0] + VIA_[0] * s, A_[2] + VIA_[2] * s
    return np.array((x, float(cresta(x, z)), z))


def en75(p, W, H, esc, sube=.86):
    """el trozo de cuadro alrededor de alguien que pisa en p"""
    o, m, f, hor, cx = cima75()
    q = p + (0, sube, 0) - o
    x, y = cx + f * q[0] / -q[2], hor - f * q[1] / -q[2]
    return recorte_v(o, m, f, hor, cx, W, H, esc, x - W / esc / 2, y - H / esc / 2)


# ---------------------------------------------------------------- G: el glaciar, febrero de 2011. Tres encordados que bajan hacia la izquierda
OJO11, F11, HOR11 = np.array((0.0, 1.15, 0.0)), 1500.0, 770.0
RUMBO11, PEND11 = -76.0, .07                                                    # hacia dónde bajan y cuánto cae el glaciar en esa dirección
D11 = np.array((np.sin(np.radians(RUMBO11)), 0, np.cos(np.radians(RUMBO11))))
S11 = np.array((4.6, 0, -11.4))                                                 # por dónde va el primero a los 59,33 s
T11 = 89 * GU.PASO


def glaciar(x, z):
    s = (x - S11[0]) * D11[0] + (z - S11[2]) * D11[2]
    return -PEND11 * s


def baja11(t, k):
    """dónde pisa el k-ésimo (0 abre camino)"""
    s = (t - T11) / GU.PASO * .40 - 1.95 * k
    p = S11 + D11 * s
    return np.array((p[0], float(glaciar(p[0], p[2])), p[2])), s


def lateral(p, D, W, H, alto, y0=0.0):
    """alguien visto de lado y de lejos, para figuras pequeñas: alto = lo que mide en píxeles una persona de 1,70"""
    p = np.array(p, float)
    f = alto * D / 1.70
    return dict(ojo=(p[0], p[1], p[2] + D), mira=(p[0], p[1], p[2]), lente=f / W * 36, W=W, H=H, corr=(0.0, 0.0))


def lateral11(W, H, alto):
    """los tres de 2011, desde donde los ve la cámara del glaciar: un poco por encima, de costado"""
    p, _ = baja11(T11 + 2.0, 1)
    d = OJO11 - (p + (0, .85, 0))
    D = np.linalg.norm(d)
    f = alto * D / 1.70 * 1.18
    o = d + (0, .90, 0)
    return dict(ojo=tuple(o), mira=(0.0, .90, 0.0), lente=f / W * 36, W=W, H=H, corr=(0.0, 0.0))


# ---------------------------------------------------------------- J: desde debajo de la nieve, 2011. Él se asoma: arriba del cuadro es hacia su cabeza
def bajo70(t):
    u = suave(73.4, 75.2, t)
    return np.array((.02, 1.06, 1.10 - .08 * u)), np.array((0, 0, -1.0)), 1500.0, 700.0, 1130.0


# ---------------------------------------------------------------- K: la vuelta. Salimos a su encuentro. En los ejes de quien anda (el suelo en −.832), él camina hacia +z
F_K, HOR_K, CX_K = 1700.0, 800.0, 1240.0
K_PARA = 130 * GU.PASO                                                          # 86,67: el último paso


def vuelta(t):
    """→ ojo, hacia dónde mira, f, horizonte, centro. El primero de la fila pasa por z = 0 a los 80,6 s"""
    u = suave(80.9, K_PARA + .25, t)
    return np.array((0.0, .33 + .215 * suave(82.5, K_PARA, t), 11.0 - 4.77 * u)), np.array((0, 0, -1.0)), F_K, HOR_K, CX_K


PASO_K = .56                                                                    # metros por paso


def reloj_k(t):
    """el reloj de sus pasos: el último talón cae a los 86,67 s y ahí se queda, sobre esa pierna"""
    a = K_PARA - 1 / 6
    return t if t < a else a + .5 * np.tanh((t - a) / .5)


def cuando_k(r):
    """en qué instante de la película marca r ese reloj"""
    a = K_PARA - 1 / 6
    return r if r < a else a + .5 * np.arctanh(min((r - a) / .5, .9965))


def anda_k(r):
    """dónde está el primero cuando su reloj marca r"""
    return (r - 80.6) / GU.PASO * PASO_K


def recorte_k(t, z, x=0.0, alto=700.0):
    """el trozo de cuadro donde está alguien que pisa en (x, z), lo bastante grande para pintarlo bien → cámara, en sus propios ejes"""
    o, m, f, hor, cx = vuelta(t)
    d = o[2] - z
    X, y0, y1 = cx + f * x / d, hor - f * (1.0 - o[1]) / d - 24, hor + f * (.832 + o[1]) / d + 24
    a, b, y0, y1 = max(X - f * .44 / d - 24, -60), min(X + f * .44 / d + 24, 1980), max(y0, -60), min(y1, 1130)
    e = float(np.clip(alto / (y1 - y0), 1.0, 2.6))
    return recorte_v(o - (x, 0, z), m, f, hor, cx, int((b - a) * e), int((y1 - y0) * e), e, a, y0)
