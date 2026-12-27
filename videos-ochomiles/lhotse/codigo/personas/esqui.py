"""esqui.py — 30 de septiembre de 2018. Hilaree Nelson y Jim Morrison bajan el corredor con esquís: viraje corto, de lado a lado de la línea de caída.

Un viraje por negra: dos virajes, 1,3 s, y vuelta a empezar. La figura gira sobre su sitio; quien la lleva ladera abajo es la escena.
Son interpretaciones, no retratos: los colores no salen de fotografías. Ejes: z = ladera abajo, hacia quien mira; y = arriba; x = a la derecha.

    python3 personas/esqui.py 0|1 boceto|cose|prueba|malla|pinta …
"""
from toma import *

ALFA = np.radians(48.0)                                                                  # la pendiente del corredor
CICLO = 1.3                                                                              # dos negras
N_ = np.array((0, np.cos(ALFA), np.sin(ALFA)))                                            # perpendicular a la ladera
CAE = np.array((0, -np.sin(ALFA), np.cos(ALFA)))                                          # la línea de caída
ABRE = 66.0                                                                              # cuánto se cruzan los esquís

QUIEN['hilaree'] = dict(formas={JF: .62, VF: .38, UF: 1.0, 'head/head-oval': .35, **lados('cheek/%s-cheek-bones-incr', .30)}, edad=.55, gesto=gesto(**{**par('MouthPullUp', .45, .05), **par('MouthPullSide', .30), 'JawDrop': .22, **par('CheekUp', .3)}),
                        piel=dict(foto='middleage_lightskinned_female_diffuse.png', tinte=(.88, .66, .54), sangre=1.15, relieve=.0010), vello=(0, .002, (.30, .20, .10)), iris=(.07, .10, .13),
                        arriba=(.50, .52, .055), abajo=(.045, .055, .075), casco=(.80, .78, .72), mochila=(.045, .20, .30), guante=(.05, .05, .06), bota=(.62, .60, .55), esqui=(.80, .30, .05), pelo=(.52, .36, .17), espejo=(.42, .20, .04))
QUIEN['jim'] = dict(formas={JM: .55, VM: .45, UM: 1.0, 'head/head-oval': .20, **rasgos(.9)}, edad=.7, gesto=FRIO(JawDrop=.12), piel=dict(foto='middleage_lightskinned_male_diffuse2.png', tinte=(.88, .66, .54), sangre=1.1, relieve=.0012),
                    vello=(.55, .0065, (.10, .065, .04)), iris=(.06, .08, .10), arriba=(.030, .125, .420), abajo=(.10, .10, .11), casco=(.10, .11, .13), mochila=(.52, .12, .03), guante=(.35, .20, .09), bota=(.10, .10, .12), esqui=(.10, .11, .13), espejo=(.05, .20, .34))


def giro(t):
    """hacia dónde apuntan los esquís (grados sobre la línea de caída; + a la derecha del cuadro) y cuánto pesan: 1 en el canto, 0 en el aire"""
    f = 2 * np.pi * t / CICLO
    s, c = np.sin(f), np.cos(f)
    return ABRE * np.tanh(2.3 * s) / np.tanh(2.3), 1 - abs(c) ** 2.6, s, c


def esquia(t):
    """los esquís cruzan de lado a lado; el tronco mira ladera abajo y casi no se entera"""
    th, peso, s, c = giro(t)
    th2 = giro(t - .055)[0]                                                              # la cadera llega un poco después
    a = np.radians(th)
    d = np.cos(a) * CAE + np.sin(a) * np.array((1.0, 0, 0))                               # el esquí, sobre la nieve
    lado = va(np.cross(N_, d))                                                          # de un esquí al otro, por la ladera
    salta = .19 * (1 - peso) ** 1.15
    gp, cab = th if abs(th) < 1e-6 else np.degrees(np.arctan2(d[0], d[2])), np.degrees(np.arcsin(-d[1]))
    e = dict(pies={}, suelas={})
    canto = va(N_ * (1 - .52 * peso) + np.array((0, 1.0, 0)) * .52 * peso)                 # cruzados, los cantos muerden: la suela casi se nivela
    alto = .545 + .20 * (1 - peso) + .030 * np.cos(4 * np.pi * t / CICLO + .4)
    for l, sg in (('L', 1), ('R', -1)):
        q = lado * sg * .135
        up = -q @ CAE * 0 + (q[1] > 0) * .05                                             # el esquí de arriba, algo adelantado
        p = q + d * up + N_ * (salta + .020)
        e['suelas'][l] = (d, canto)
        e['pies'][l] = (p, gp, cab * (1 - .30 * (1 - peso)), (.55 * np.sin(np.radians(th2)) * .6 + sg * .10, .45, 1.0))
    cad = np.array((-.10 * np.sin(np.radians(th2)), alto + salta * .55, -.165 + .10 * (1 - peso)))
    e.update(cadera=cad, rumbo=.42 * th2, inclina=31 - 9 * (1 - peso), ladea=-7 * np.sin(np.radians(th2)), pecho=(13 + 7 * peso, -.36 * th2, 6 * np.sin(np.radians(th2))), hombros={'L': (5, 14), 'R': (5, 14)}, mira=np.array((.10 * s, -.25, 3.4)))
    # los bastones: el del lado hacia el que se va a girar se clava justo antes del salto
    ma, ba = {}, {}
    f = (t / CICLO) % 1.0
    for l, sg, f0 in (('L', 1, 0.0), ('R', -1, .5)):                                       # en f = 0 se cruza hacia +x: clava la izquierda de quien esquía
        x = (f - f0 + .5) % 1.0 - .5
        cl = np.exp(-((x + .035) / .085) ** 2)
        m = cad + np.array((sg * (.350 + .05 * cl), .130 + .12 * cl - .03 * peso, .455 + .12 * cl))
        ma[l] = (m, (sg * -.10, .02, 1.0), (sg * .75, .62, .10), (sg * .62, -.80, -.30))
        pun = m + np.array((sg * .03, 0, .07))
        abajo = va(np.array((sg * .10, -1.0, .30)) * cl + np.array((sg * .30, -.66, -.62)) * (1 - cl))
        ba[l] = (pun, abajo)
    e['manos'], e['bastones'], e['d'], e['lado'], e['peso'] = ma, ba, d, lado, peso
    return e


def esquis(c, l, d, cab_plano, col):
    """la tabla, con su punta levantada, y la fijación. Se apoya en la suela de la bota"""
    R = c.Rg[f'foot.{l}']
    pie = c.V[:13380]
    sg = 1 if l == 'L' else -1
    pie = pie[(pie[:, 1] < -.70) & (pie[:, 0] * sg > 0)]
    y0, xc, zc = pie[:, 1].min() - .052, .5 * (pie[:, 0].min() + pie[:, 0].max()), .5 * (pie[:, 2].min() + pie[:, 2].max())
    g = lambda V: V @ R.T + c.Tg[f'foot.{l}'] + c.raiz
    s = np.linspace(-.80, .92, 60)
    an = .050 + .013 * ss(.35, .80, s) + .009 * ss(-.35, -.76, s)
    an = an * np.sqrt(np.clip(1 - np.clip((s - .80) / .125, 0, 1) ** 2.4, .02, 1)) * np.sqrt(np.clip(1 - np.clip((-.74 - s) / .07, 0, 1) ** 2 * .5, .1, 1))
    al = .075 * ss(.62, .96, s) ** 1.6 * 1.6 + .022 * ss(-.70, -.82, s) + .010 * np.cos(np.clip(s / .7, -1, 1) * np.pi / 2)
    V = np.stack([np.stack([xc + k * an, y0 + al + h, zc + s], 1) for k, h in ((-1, 0), (-1, .012), (1, .012), (1, 0))], 1).reshape(-1, 3)
    F = [[i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j] for i in range(59) for j in range(4)] + [[0, 1, 2, 3], [239, 238, 237, 236]]
    o = nueva('esqui', bl(g(V)), F, False)
    ce = np.where((np.abs(np.repeat(s, 4) - .30) < .10) | (np.abs(np.repeat(s, 4) + .42) < .05), .35, 1.0)[:, None]                                 # dos franjas
    K.colorea(o, np.array(col)[None] * ce + (1 - ce) * .55)
    K.pon(o, K.material('esqui', col, .30, atributo='tono', brillo=.5, relieve=((90, .0004),)), 5)
    m = K.material('fijacion', (.10, .10, .11), .4, metal=.3, brillo=.5)
    par = [K.caja(np.array((xc, y0 + .034, zc + z)), t) for z, t in ((.155, (.062, .040, .060)), (-.150, (.058, .055, .070)))]
    V1, F1 = K.une(par)
    o = nueva('fijacion', bl(g(V1)), F1, False)
    o.modifiers.new('b', 'BEVEL').width = .008
    K.pon(o, m, 5)


def bota_esqui(c, l, col, liner=(.05, .05, .06)):
    """carcasa rígida: la concha del pie, la caña que monta encima y sus cuatro ganchos"""
    sg = 1 if l == 'L' else -1
    pi = c.V[:13380]
    pi = pi[(pi[:, 1] < -.70) & (pi[:, 0] * sg > 0)]
    y0, cx = pi[:, 1].min(), sg * .187
    n = 60
    a = np.arange(n) / n * 2 * np.pi
    sa, ca = np.sin(a), np.cos(a)
    g = lambda V, b: V @ c.Rg[b].T + c.Tg[b] + c.raiz

    def anillo(y, zt, zb, rx, xc, p, punta=0.0):
        m = .5 * (zt + zb)
        z = m + np.sign(sa) * np.abs(sa) ** (2 / p) * np.where(sa > 0, zt - m, m - zb)
        an = 1 - punta * np.clip((z - .10) / .13, 0, 1) ** 2.2 - .20 * np.clip((-.02 - z) / .055, 0, 1) ** 2 * (punta > 0)
        return np.stack([xc + np.sign(ca) * np.abs(ca) ** (2 / p) * rx * an, np.full(n, y), z], 1)

    def pared(As):
        k = len(As)
        return np.concatenate(As), [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + [list(range(n))[::-1], [(k - 1) * n + j for j in range(n)]]
    H = np.r_[-.040, -.036, -.022, -.020, 0, .02, .036, .050, .062, .075, .092, .11, .13, .145]
    frente = np.interp(H, [-.04, .036, .050, .075, .11, .145], [.232, .236, .222, .172, .120, .098])
    A = [anillo(y0 + h, zt, -.078 + .010 * ss(.05, .14, h), .054 + (.006 if h < -.021 else 0), cx, 3.0 if h < .05 else 2.6, .34) for h, zt in zip(H, frente)]
    V, F = pared(A)
    o = nueva('bota', bl(g(V, f'foot.{l}')), F)
    osc = np.repeat(H < -.021, n)[:, None]
    K.colorea(o, np.where(osc, np.array((.03, .03, .034)), np.array(col)))
    m = K.material('concha', col, .26, atributo='tono', brillo=.75, relieve=((40, .0004),))
    o.modifiers.new('b', 'BEVEL').width = .003
    K.pon(o, m, 3)
    # la caña
    E = np.linspace(y0 + .100, y0 + .335, 9)
    eje_ = lambda y: (sg * np.interp(y, [y0 + .07, y0 + .294], [.186, .170]), np.interp(y, [y0 + .07, y0 + .294], [.012, .022]))
    A = []
    for i, y in enumerate(E):
        x_, z_ = eje_(y)
        q = i / (len(E) - 1)
        A.append(anillo(y - .030 * 0, z_ + .082 + .004 * q, z_ - .080 - .004 * q, .0625 + .008 * q, x_, 2.35))
    V, F = pared(A)
    t = ss(y0 + .10, y0 + .15, V[:, 1])[:, None]
    o = nueva('bota', bl(g(V, f'lowerleg02.{l}') * t + g(V, f'foot.{l}') * (1 - t)), F)
    K.colorea(o, np.tile(np.array(col) * .93, (len(V), 1)))
    K.pon(o, m, 3)
    x_, z_ = eje_(E[-1])
    V, F = pared([anillo(E[-1] - .01, z_ + .074, z_ - .074, .062, x_, 2.2), anillo(E[-1] + .024, z_ + .080, z_ - .078, .066, x_, 2.2)])
    K.pon(nueva('botin', bl(g(V, f'lowerleg02.{l}')), F), K.material('botin', liner, .8), 3, 1)
    # ganchos y cinta
    me = K.material('gancho', (.42, .42, .45), .3, metal=.7, brillo=.6)
    for h, zt, zb, rx, b, gr in ((.066, .196, .02, .0555, 'foot', .0042), (.100, .136, .0, .0555, 'foot', .0042), (.190, None, None, .0665, 'lowerleg02', .0046), (.255, None, None, .069, 'lowerleg02', .0046), (.312, None, None, .071, 'lowerleg02', .0085)):
        y = y0 + h
        x_, z_ = eje_(y) if b != 'foot' else (cx, 0)
        q = anillo(y, z_ + .087 if zt is None else zt, z_ - .085 if zb is None else zb, rx, x_, 2.4, .2 if b == 'foot' else 0)
        q = q[(sa > -.12)] + (0, 0, .002)
        q = q[np.argsort(a[sa > -.12] + (a[sa > -.12] > 4) * -2 * np.pi)]
        if b == 'foot':
            q[:, 1] += np.linspace(-.012, .012, len(q)) * sg
        EQ.lazo(g(q, f'{b}.{l}'), gr, me if gr < .008 else K.material('cinta_b', (.04, .04, .05), .7), 3, 'gancho', 8)
        if gr < .008:
            i = np.argmax(q[:, 0] * sg)
            Vc, Fc = K.caja(q[i] + (sg * .004, 0, .020), (.009, .016, .050))
            K.pon(nueva('gancho', bl(g(Vc, f'{b}.{l}')), Fc, False), me, 3)


def baston(p, d, col=(.62, .62, .64)):
    e = va(d)
    EQ.lazo([p - e * .06, p + e * .10], .0165, K.material('mango_b', (.03, .03, .035), .7), 5, 'mango', 10)
    EQ.lazo([p + e * .10, p + e * 1.08, p + e * 1.12], [.0085, .0065, .002], K.material('baston', col, .3, metal=.6, brillo=.5), 5, 'baston', 8)
    u = va(np.cross(e, (0, 0, 1.0)))
    v = np.cross(e, u)
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    EQ.lazo(p + e * 1.02 + np.outer(.046 * np.cos(a), u) + np.outer(.046 * np.sin(a), v), .006, K.material('roseta', (.05, .05, .06), .6), 5, 'roseta', 7, True)


def coleta(c, t, col, seed=3):
    """una trenza que asoma por debajo del casco y llega tarde a cada viraje"""
    R = c.Rg['head']
    o = en_cabeza(c, np.array((0, -.070, -.150)))
    _, _, s, k = giro(t - .13)
    baja, tras = R @ np.array((0, -1.0, -.25)), np.array((-.55 * np.tanh(2 * s), .45 * abs(k), -.55))
    q = np.linspace(0, 1, 9)[:, None]
    P = o + va(baja) * .30 * q + tras * .16 * q ** 1.6
    f = np.linspace(0, 1, 60)
    P = suaviza(P, 8)
    L = np.linspace(0, 1, len(P))
    P = np.stack([np.interp(f, L, P[:, i]) for i in range(3)], 1)
    EQ.lazo(P, (.019 - .008 * f) * (1 + .22 * np.abs(np.sin(f * 24))), K.material('trenza', col, .6, brillo=.4, relieve=((420, .0012), (120, .002)), tinte=.35), 4, 'trenza', 14)


class Esqui(Toma):
    """la toma es un ciclo que se repite: la ropa se cose tres vueltas seguidas y solo se usa la última, cuando ya no recuerda cómo empezó"""
    nombre, t0, t1, paso = 'esqui', 0.0, 1.3, 1.3 / 39
    gente = [('hilaree', esquia), ('jim', esquia)]
    REVELA = dict(expo=1.14, sat=1.05)
    solo = 0
    N = 39
    muestras = 16

    def densos(self):
        return [round(self.paso * i, 4) for i in range(self.N)]

    def claves(self):
        return self.densos()[::4]

    def quienes(self, t):
        return [self.solo]

    def ruta(self, k, pieza=''):
        return f'{CA}esqui_{k}{pieza}.npz'

    def tiempos(self, k):
        return [self.paso * i for i in range(3 * self.N)]

    def cam(self, t):
        return dict(ojo=(-.90, -1.75, 5.00), mira=(.0, .60, 0), lente=48, corr=(0, 0))

    def prendas(self, k):
        c = self.figura(k).c
        cint = lambda V, s, es: np.where(es, .8 * ss(.475, .505, s), np.maximum(np.exp(-((V[:, 1] + .070) / .016) ** 2) * .7, .85 * ss(.618, .655, V[:, 1])))
        return [('_p', SA.patron(c, 'pantalon', paso=0, holgura=1.75, cinta=lambda V, s, es: np.maximum(CINTURA(V, s, es), .9 * ss(-.62, -.67, V[:, 1]))), dict(infla=1.4, suelto=.10, crece=.11, dobla=.16, calidad=5, toma=20, reposa=6)),
                ('_a', SA.patron(c, 'chaqueta', paso=0, bajo=-.105, holgura=1.95, cinta=cint), dict(infla=2.2, suelto=.05, crece=.12, dobla=.18, masa=.26, calidad=5, toma=20, reposa=6))]

    def tela(self, k, su, t):
        """la última vuelta, con los dos extremos cosidos entre sí"""
        i = self.densos().index(round(t, 4))
        P, F, d = SA.puesta(self.ruta(k, su), 2 * self.N + i)
        return i, P, F, d

    def viste(self, k, f, t):
        c, q, e = f.c, QUIEN[f.quien], f.estado(t)
        i = 2 * self.N + self.densos().index(round(t, 4))
        VE.cabeza(c, f.quien, e['mira']) if k == 0 else rostro_h(c, f.quien, e['mira'])
        Pp, Fp, Rp, ep = prenda(self.ruta(k, '_p'), i, 'pantalon', nailon('pantalon', q['abajo']), q['abajo'], quita=lambda R, es: R[:, 1] > .16, idx=3)
        P, F, R, es = prenda(self.ruta(k, '_a'), i, 'anorak', nailon('anorak', q['arriba']), q['arriba'], debajo=EQ.Bulto(Pp, Fp))
        B = EQ.Bulto(P, F)
        VE.cuello_(c, P, R, q['arriba'], .026)
        EQ.casco(c, q['casco'], enciende=False, sube=-.004 if k == 0 else .004)
        for o in list(bpy.context.scene.objects):
            if o.name.split('.')[0] in ('frontal', 'lente', 'pila', 'goma'):
                bpy.data.objects.remove(o)
        EQ.mascara(c, .008, q['espejo'])
        if q.get('pelo'):
            coleta(c, t, q['pelo'])
        EQ.mochila(c, B, q['mochila'], alto=.44, ancho=.27, fondo=.17, botella=None, seed=k + 5)
        EQ.arnes(c, np.vstack([Pp, P]), None, np.vstack([Rp, R]), np.r_[ep, es])
        g = K.material('guante', q['guante'], .55, brillo=.4, relieve=((130, .0018), (45, .004)), tinte=.2)
        for l in 'LR':
            EQ.guante(c, l, g)
            bota_esqui(c, l, q['bota'])
            esquis(c, l, e['d'], None, q['esqui'])
            baston(*e['bastones'][l])

    def decorado(self, t, fs):
        x, z = np.meshgrid(np.linspace(-3.5, 3.5, 90), np.linspace(-3.5, 3.5, 90), indexing='ij')
        i = np.arange(89 * 90).reshape(89, 90)[:, :-1].ravel()
        o = malla('nieve', np.stack([x, -np.tan(ALFA) * z, z], -1).reshape(-1, 3), np.stack([i, i + 1, i + 91, i + 90], 1))
        K.pon(o, K.material('nieve', (.80, .83, .88), .62, brillo=.2, sss=.05), 20)
        o.visible_camera = False                                                          # está para la luz que devuelve y la sombra que recibe; la pinta la escena

    def luces(self, t):
        sol(va((-.74, -.60, -.32)), 4.8, (1.0, .92, .78), .8)                              # el sol de la tarde, por la derecha de quien mira
        cielo((.34, .48, .78), .80)

    def fondo_boceto(self):
        x, z = np.meshgrid(np.linspace(-2.5, 2.5, 30), np.linspace(-2.5, 2.5, 30), indexing='ij')
        i = np.arange(29 * 30).reshape(29, 30)[:, :-1].ravel()
        return [(np.stack([x, -np.tan(ALFA) * z, z], -1).reshape(-1, 3).astype(np.float32), np.stack([i, i + 1, i + 31, i + 30], 1))]


if __name__ == '__main__':
    m = Esqui()
    m.solo = int(sys.argv.pop(1))
    m.nombre = f'esqui{m.solo}'
    m.main()
