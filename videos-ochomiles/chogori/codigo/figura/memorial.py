"""memorial.py — el mojón de piedras y sus placas de metal, de muy cerca. Los nombres no se leen: en las placas solo hay cuentas.

    python3 memorial.py render ANCHO SALIDA.exr [muestras]
"""
from schoening import *
from equipo import _bola, _mat

ANCHO, ALTO = 3.2, 1.8                                   # metros que caben en el cuadro
# dónde va cada placa: (u, v) del centro en el cuadro, ancho y alto en fracción del alto, giro en grados
r_ = np.random.default_rng(1970)
PLACAS = []
for y_, n_, x0_, x1_ in ((.125, 7, .100, .915), (.325, 6, .085, .930), (.520, 7, .095, .905), (.715, 6, .110, .925)):
    for i_ in range(n_):
        PLACAS.append((x0_ + (x1_ - x0_) * i_ / (n_ - 1) + r_.normal(0, .013), y_ + r_.normal(0, .020), r_.uniform(.135, .225), r_.uniform(.105, .160), r_.normal(0, 5.5)))


def monta(W, H, sal, muestras=32):
    sc = E.nuevo(1)
    r = np.random.default_rng(53)
    X_ = lambda u, v: np.array(((u - .5) * ANCHO, 0, (.5 - v) * ALTO))
    # las piedras: lajas de gneis, trabadas, cada una con su cara
    pi = [tejer(nevada(_mat(f'piedra{k}', c, .85, tejido=24), .30, 14, .34), 30, .35, .004) for k, c in enumerate(((.062, .066, .080), (.085, .088, .100), (.048, .054, .070), (.105, .104, .110)))]
    y = .5 * ALTO + .12
    k = 0
    while y > -.5 * ALTO - .15:
        h = r.uniform(.085, .155)
        x = -.5 * ANCHO - .2 + r.uniform(-.1, .1)
        while x < .5 * ANCHO + .2:
            w = r.uniform(.16, .40)
            roca(pi[r.integers(4)], DM(np.array((x + w / 2, (.175 if y > -.5 else .13) + r.uniform(-.045, .035), y - h / 2))), (w * 5.4, h * 5.9, 1.7), 100 + k, 4).pass_index = 7
            k += 1
            x += w * .96
        y -= h * .93
    # las placas: chapa cortada a mano, doblada por el viento, sujeta con alambre
    me = []
    for q, (c, ru) in enumerate((((.40, .43, .47), .42), ((.30, .33, .37), .50), ((.50, .52, .55), .36), ((.22, .25, .29), .55))):
        m = nevada(_mat(f'chapa{q}', c, ru, brillo=.8), .20, 36, .22)
        m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .70
        me.append(m)
    al = _mat('alambre', (.10, .095, .09), .5, brillo=.6)
    n = 26
    pts = {}
    for i, (u, v, w, h, g) in enumerate(PLACAS):
        w, h, g = w * ALTO, h * ALTO, np.radians(g)
        a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
        z = .012 * r.normal() * a * b + .006 * np.sin(2.1 * a + r.random() * 6) * np.cos(1.7 * b + r.random() * 6)
        for s1, s2 in ((1, 1), (-1, 1), (1, -1), (-1, -1)):                      # alguna esquina levantada
            z -= r.uniform(0, .030) * (r.random() < .45) * np.clip((s1 * a + s2 * b - 1.25) / .75, 0, 1) ** 2
        a2, b2 = a * w / 2 * (1 + .010 * np.sin(5 * b + i)), b * h / 2 * (1 + .012 * np.sin(4 * a + i))
        V = np.stack([a2 * np.cos(g) - b2 * np.sin(g), -.105 + z, a2 * np.sin(g) + b2 * np.cos(g)], -1).reshape(-1, 3) + X_(u, v)
        F = [[q * n + p, q * n + p + 1, (q + 1) * n + p + 1, (q + 1) * n + p] for q in range(n - 1) for p in range(n - 1)]
        o = E.malla('placa', V, F, me[r.integers(4)], sub=1)
        o.modifiers.new('g', 'SOLIDIFY').thickness = .0022
        o.pass_index = 3
        for s in (-1, 1):
            p = X_(u, v) + (s * w * .42 * np.cos(g) - h * .40 * np.sin(g), -.110, s * w * .42 * np.sin(g) + h * .40 * np.cos(g))
            _t = tubo('alambre', [p + (0, .06, .07), p + (0, .004, .045), p + (0, -.006, .02), p, p + (0, .02, -.004)], .0022, al, 6)
            _t.pass_index = 5
        for q, (s1, s2) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            pts[f'p{i}_{q}'] = X_(u, v) + (s1 * w / 2 * np.cos(g) - s2 * h / 2 * np.sin(g), -.105, s1 * w / 2 * np.sin(g) + s2 * h / 2 * np.cos(g))
    E.luz(np.array((-2.6, -1.0, 1.6)), np.array((0, 0, 0)), 150, .5, (.95, .97, 1.0))
    E.luz(np.array((2.4, -2.4, .8)), np.array((0, 0, 0)), 34, 1.6, (.50, .64, 1.0))
    E.ambiente((.36, .46, .70), .22)
    cam = E.camara(a=np.array((0, 0, 0)), az=0, alt=0, dist=8.0, lente=36 * 8.0 / ANCHO)
    np.savez(sal.replace('.exr', '.npz'), **FI.puntos_en_cuadro(sc, cam, pts))
    pases(sal, W, H, muestras)


if __name__ == '__main__':
    W = int(sys.argv[2])
    monta(W, W * 9 // 16, os.path.abspath(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 32)
