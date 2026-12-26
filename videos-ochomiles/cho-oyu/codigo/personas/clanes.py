"""clanes.py — los que cruzaron con todo lo suyo. Seis figuras que asoman por la cresta: la luz del otro lado les da en la cara.

Son interpretaciones: la tradición cuenta que bajaron del Kham cuatro clanes; no dice quiénes eran ni cómo iban vestidos. El guardarropa (chubas, fajas,
gorros de borrego) viene de videos-ochomiles/manaslu/codigo/personas/sama.py.

    python clanes.py huesos | cose QUIEN | pinta QUIEN W H muestras
"""
import plantel
from plantel import *
import sama as SM
import sama_monta as SO
from mantos import *

A_ = 'macrodetails/'
NF, NU = A_ + 'asian-female-child', A_ + 'universal-female-child-averagemuscle-averageweight'
BF, BU = A_ + 'asian-male-baby', A_ + 'universal-male-baby-averagemuscle-averageweight'
MO, VI = SM.QUIEN['mujer']['formas'], SM.QUIEN['viejo']['formas']
FORMAS = dict(
    guia={AM: .35, AV: .55, VM: .10, UM: .55, UV_: .45, 'head/head-square': .45, 'chin/chin-width-incr': .6, 'nose/nose-hump-incr': .4, **HIMALAYA},
    madre={**MO, A_ + 'asian-female-old': .20, A_ + 'asian-female-young': .80, A_ + 'universal-female-old-averagemuscle-averageweight': .2, A_ + 'universal-female-young-averagemuscle-averageweight': .8},
    abuelo=VI,
    moza={AF: 1.0, UF: 1.0, 'head/head-oval': .35, **{k: v * .8 for k, v in HIMALAYA.items()}},
    nina={NF: 1.0, NU: 1.0, 'head/head-round': .3},
    carga={AM: .80, AV: .20, UM: .9, UV_: .1, 'head/head-rectangular': .35, 'chin/chin-width-incr': .4, **HIMALAYA})
for q, f in FORMAS.items():
    QUIEN[q] = dict(formas=f, gesto={}, edad=1.0)
for q in ('guia', 'abuelo', 'carga'):
    QUIEN[q]['gesto'] = gesto(**{**par('UpperLidClosed', .22), **par('LowerLidUp', .45), **par('CheekUp', .25)})
QUIEN['moza']['gesto'] = gesto(**{**par('UpperLidClosed', .12), **par('LowerLidUp', .25), **par('CheekUp', .22)})
QUIEN['madre']['gesto'] = gesto(**{**par('UpperLidClosed', .20), **par('LowerLidUp', .30), **par('InnerBrowUp', .15), **par('CheekUp', .15)})

#            chuba, camisa, orillo, faja, tez, arrugas
COL = dict(guia=((.115, .040, .034), (.46, .40, .29), (.40, .24, .06), (.05, .16, .16), 'nepali', .85), madre=((.055, .075, .115), (.40, .080, .060), (.26, .055, .045), (.36, .12, .09), 'nepali', .30),
           abuelo=((.170, .118, .078), (.40, .36, .29), (.42, .36, .27), (.24, .045, .035), 'nepali', 1.25), moza=((.20, .035, .045), (.13, .30, .27), (.55, .36, .08), (.50, .30, .06), 'nepali', .12),
           nina=((.30, .150, .045), (.44, .10, .07), (.10, .24, .23), (.30, .05, .045), 'nepali', .0), carga=((.130, .110, .090), (.36, .20, .12), (.09, .20, .20), (.42, .13, .05), 'nepali', .55))
CAM = dict(ojo=(0, 1.42, 6.0), mira=(0, 1.26, 0), foco=158)
TELA = CA + 'clan_%s_%s.npz'


def planta(q):
    """cada cual subiendo, con su peso"""
    al = dict(guia=.90, madre=.86, abuelo=.86, moza=.88, nina=.62, carga=.88)[q]
    #          giro, inclina, ladea, tuerce, cabeza(baja, gira, ladea)
    po = dict(guia=(-10, 14, 2, 6, (-8, 24, 3)), madre=(6, 9, -3, -4, (12, -10, 6)), abuelo=(12, 24, 3, -4, (-16, -8, -3)), moza=(-18, 10, 2, 6, (-6, 34, 4)), nina=(8, 7, -2, 0, (-8, 10, -4)), carga=(4, 27, -2, 3, (-18, -4, 0)))[q]
    g = Persona(q, (0, 0, 0), po[0])
    g.tronco((0, al, 0), inclina=po[1], ladea=po[2], tuerce=po[3], cabeza=po[4], pelvis=5)
    d, iz = g.R @ np.array((0, 0, 1.0)), g.R @ np.array((1.0, 0, 0))
    g.d, g.iz = d, iz
    k = al / .90
    for l, s, z in (('L', 1, .20), ('R', -1, -.16)):
        g.pierna(l, np.array((0, .085 * k + (.03 if z < 0 else .10), 0)) + iz * s * .10 * k + d * z * k, d + iz * s * .1, d + (0, -.3 if z > 0 else -.8, 0))
    ho = {l: g.donde(f'upperarm01.{l}') for l in 'LR'}
    pu, flo = ((58, 70, 42), (2, 2, 0, -2, -4), (22, 28, 22)), ((24, 32, 20), (3, 3, 0, -3, -5), (8, 14, 10))
    ab = (0, 1, 0)
    if q == 'guia':                                          # un bastón largo en la derecha; la otra mano, en la faja
        g.rep['R'], g.rep['L'] = mano(g.c, g.p, 'R', *pu), mano(g.c, g.p, 'L', *flo)
        g.brazo('R', ho['R'] + d * .36 - iz * .13 - (0, .14, 0), -(0 * d) - iz * .9 - (0, .8, 0), d * .80 + iz * .5 + (0, .15, 0), iz * -.55 + d * .4 + (0, .7, 0))
        g.brazo('L', ho['L'] + d * .22 - iz * .10 - (0, .34, 0), iz * .9 - d * .3 - (0, .4, 0), -iz * .9 + d * .15 - (0, .2, 0), d * .9 + (0, .3, 0))
    if q == 'abuelo':                                        # las dos manos en el cayado
        for l, s, h, a in (('R', -1, -.16, .34), ('L', 1, -.24, .31)):
            g.rep[l] = mano(g.c, g.p, l, *pu)
            m = .5 * (ho['L'] + ho['R']) + d * a + (0, h, 0) + iz * s * .055 - iz * .02
            g.brazo(l, m, iz * s * .9 - (0, .7, 0), d * .55 - iz * s * .75 + (0, .15, 0), d * .5 + iz * s * .55 + (0, .55, 0))
    if q == 'madre':                                         # abraza el bulto
        for l, s, h, a, x in (('R', -1, -.30, .265, .085), ('L', 1, -.17, .275, -.075)):
            g.rep[l] = mano(g.c, g.p, l, *flo)
            m = .5 * (ho['L'] + ho['R']) + d * a + (0, h, 0) - iz * s * x * 1.0
            g.brazo(l, m, iz * s * .9 - (0, .6, 0), -iz * s * .92 + (0, .10 * s, 0) + d * .12, d * .92 + (0, .1, 0))
    if q == 'moza':                                          # una mano en el hatillo del hombro, la otra baja, tendida a la niña
        g.rep['R'], g.rep['L'] = mano(g.c, g.p, 'R', *pu), mano(g.c, g.p, 'L', *flo)
        g.brazo('R', ho['R'] + d * .185 + iz * .035 - (0, .02, 0), -iz * .7 - (0, .9, 0) + d * .2, -iz * .15 + (0, .85, 0) - d * .35, d * .8 - iz * .4)
        g.brazo('L', ho['L'] + d * .16 + iz * .16 - (0, .47, 0), -d * .9 + iz * .4, d * .3 + iz * .25 - (0, .9, 0), iz * .85 + d * .4)
    if q == 'nina':
        g.rep['R'], g.rep['L'] = mano(g.c, g.p, 'R', *flo), mano(g.c, g.p, 'L', *flo)
        g.brazo('R', ho['R'] + d * .13 - iz * .11 - (0, .16, 0), -d * .6 - iz * .6 - (0, .5, 0), -iz * .2 + (0, .8, 0) + d * .3, -iz * .8 + d * .4)
        g.brazo('L', ho['L'] + d * .14 + iz * .02 - (0, .27, 0), -d * .9 + iz * .4, d * .5 - (0, .8, 0), iz * .85 + d * .4)
    if q == 'carga':                                         # las manos en la correa de la frente
        for l, s in (('R', -1), ('L', 1)):
            g.rep[l] = mano(g.c, g.p, l, *pu)
            m = g.donde('head') + (0, .055, 0) + iz * s * .135 + d * .045
            g.brazo(l, m, iz * s * .8 - (0, .8, 0) + d * .5, (0, .8, 0) - d * .55 - iz * s * .2, iz * s * .8 + d * .35)
    return g


BR = lambda c, l: [c.ib[f'{b}.{l}'] for b in BRAZO] + [c.ib[b] for b in c.orden if b.startswith(('finger', 'metacarpal')) and b.endswith(l)]


def cose_q(q):
    g = planta(q)
    c, p, r = g.c, g.p, g.r
    k = {'nina': .70}.get(q, 1.0)
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))[1]
    tr = lambda W, V: (W[:, BR(c, 'L') + BR(c, 'R')].sum(1) < .3) & (V[:, 1] < ho + .02)
    ci_ = c.punto('spine05')[1] + .05 * k
    base = min(c.punto('foot.L')[1], c.punto('foot.R')[1])
    manto(c, p, r, TELA % (q, 'falda'), lambda W, V: tr(W, V) & (V[:, 1] < ci_ + .05) & (V[:, 1] > base + .25 * k), lambda th: 0 * th + ci_, lambda th: 0 * th + base + .30 * k, .022 * k,
          lambda th, y, t: (.004 + .030 * np.clip((ci_ - y) / .35, 0, 1)) * SM.ondas(th, y, 3 + len(q), (5, 9, 14), (.7, .4, .2), 1.2), na=190, ny=60, cae=.0, cuadros=14, masa=.5, dobla=.8, crece=.02)
    cu, ci = c.cab['neck01'][1], c.cab['spine05'][1]
    bra = lambda W: peso(c, [f'{b}.{l}' for b in BRAZO for l in 'LR'], W)
    man = lambda W: peso(c, ['wrist.L', 'wrist.R'] + [b for b in c.orden if b.startswith(('finger', 'metacarpal'))], W)
    qu = lambda V, W: (man(W) > .55) | (V[:, 1] > cu + .050 * k) | ((V[:, 1] < ci - .12 * k) & (bra(W) < .5))
    hol = lambda V, W: k * ((.034 + .024 * np.exp(-((V[:, 1] - ci - .07 * k) / (.07 * k)) ** 2)) * (1 - bra(W)) * np.clip((cu + .05 * k - V[:, 1]) / (.07 * k), .35, 1) + .034 * bra(W))
    pin = lambda V, W: np.maximum.reduce([(V[:, 1] > cu + .025 * k) * 1.0, ((V[:, 1] < ci - .02 * k) & (bra(W) < .5)) * 1.0, (man(W) > .25) * .8])
    cose(c, p, r, 'tunica', TELA % (q, 'cuerpo'), qu, hol, pin, masa=.42, dobla=.45, tenso=15, crece=.07, quieto=20, sosten=.12)


def prenda(q, cual, mat, idx, grueso, tono=None, talle=None):
    guarda, SO.TELA = SO.TELA, CA + 'clan_%s.npz'
    x = SO.prenda(f'{q}_{cual}', mat, idx, grueso, tono, talle=talle)
    SO.TELA = guarda
    return x


def fardo(c, donde, R, r, col, seed, idx=5, lista=None):
    """un bulto de lana atado: ovoide apretado por dos cuerdas"""
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(.02, np.pi - .02, 33))
    q = np.random.default_rng(seed)
    f = q.random(6) * 6.28
    e = 1 + .05 * np.sin(3 * u + f[0] + 2 * np.cos(v)) + .035 * np.sin(7 * u + 5 * v + f[1]) + .02 * np.sin(13 * v + f[2])
    P = np.stack([np.sign(np.cos(u)) * np.abs(np.cos(u)) ** .8 * np.sin(v) ** .7, np.cos(v), np.sign(np.sin(u)) * np.abs(np.sin(u)) ** .8 * np.sin(v) ** .7], -1) * e[..., None] * r
    for y0 in (-.42, .38):
        P[..., [0, 2]] *= (1 - .10 * np.exp(-((P[..., 1:2] / r[1] - y0) / .07) ** 2))
    n = P.shape
    g = np.arange(n[0] * n[1]).reshape(n[:2])
    F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    o = nueva('fardo', bl(P.reshape(-1, 3) @ np.asarray(R).T + donde), F.tolist())
    if lista is not None:
        yy = P[..., 1].ravel() / r[1]
        K.colorea(o, np.where((np.sin(yy * 17 + seed) > .45)[:, None], np.array(lista), np.array(col)))
    K.pon(o, SO.LANA(f'fardo{seed}', col, tinte=.3) if lista is None else SO.LANA(f'fardo{seed}', atributo='tono', tinte=.3), idx, 1)
    for y0 in (-.42, .38):
        t = np.linspace(0, 2 * np.pi, 60)
        s = np.sqrt(max(0, 1 - y0 * y0)) ** .7 * .93
        C = np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8 * r[0] * s, 0 * t + y0 * r[1], np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .8 * r[2] * s], 1) @ np.asarray(R).T + donde
        V, Q = K.tubo(C, .008, 8, False)
        K.pon(nueva('soga', bl(V), Q), K.material('soga', (.34, .25, .14), .8, relieve=((300, .002),), tinte=.3), 6)


def viste_q(q):
    g = planta(q)
    c = g.c
    ch, ca, ori, fa, tz, arr = COL[q]
    k = {'nina': .70}.get(q, 1.0)
    ho = .5 * (c.punto('upperarm01.L') + c.punto('upperarm01.R'))
    antes = set(bpy.data.objects)
    mira = dict(guia=(-3.0, .4, 5), madre=(.05, .55, 1.0), abuelo=(1.0, 1.2, 6), moza=(2.2, .6, 3), nina=(-.8, 1.7, 5), carga=(.2, .7, 6))[q]
    malla = SO.tez(c, tz, None, arr, 9 + len(q), frio=.75)
    cejas(c, malla, (.025, .016, .012) if q != 'abuelo' else (.20, .185, .17), .0028 if q in ('madre', 'moza', 'nina') else .0038, 1.8e6)
    ojos(c, g.aqui(mira), iris=(.05, .028, .018))
    eje = np.eye(3)
    ch, ca = np.array(ch), np.array(ca)

    def tono(R, P):
        x, y, z = (P - ho).T / k
        dentro = (z > 0) & (y > -.20) & (np.abs(x - .012) < .085 * np.clip((y + .20) / .195, 0, 2) ** .85)
        return np.where((dentro | (np.abs(R[:, 0]) > .43 * k))[:, None], ca, ch)
    tl = (c.punto('spine05')[[0, 2]], c.punto('spine05')[1] + .035 * k, .17)
    _, P, F, R = prenda(q, 'cuerpo', SO.LANA('chuba', atributo='tono', tinte=.30), 2, .006 * k, tono, tl)
    prenda(q, 'falda', SO.LANA('falda_c', tuple(ch * .92), tinte=.30), 2, .007 * k, talle=tl)
    or_ = K.material('borrego', ori, 1.0, brillo=.03, relieve=((520, .0030), (170, .0085), (60, .0080)), tinte=.35, pelusa=.7) if q in ('abuelo', 'guia') else SO.LANA('orillo', ori, tinte=.15)
    w = .056 if q in ('abuelo', 'guia') else .028
    SO.solapa(P, F, c, eje, ho, [(.100 * k, .064 * k), (.084 * k, -.01), (.042 * k, -.118 * k), (-.020 * k, -.206 * k), (-.080 * k, -.272 * k)], or_, w * k, .014 * k)
    SO.solapa(P, F, c, eje, ho, [(-.092 * k, .064 * k), (-.074 * k, -.01), (-.038 * k, -.100 * k), (.000, -.168 * k)], or_, w * .95 * k, .012 * k)
    SO.faja(c, *SO.tronco(P, F, R), c.punto('spine05')[1] + .035 * k, .092 * k, SO.LANA('faja', fa, tinte=.22), vueltas=5, hol=.013 * k, seed=len(q))
    pe = K.material('trenza', (.030, .021, .018), .45, brillo=.5, relieve=((260, .0018), (90, .003)), tinte=.35)
    if q in ('madre', 'moza'):
        casquete(c, pe, 3, baja=-.30, frente=.74, holgura=.0055, pliegue=.0010, canal=.0014, nuca=.40)
        co = (.33, .050, .042) if q == 'madre' else (.07, .27, .26)
        lim = lambda az: -.56 - .22 * max(0, -np.cos(az)) + 1.02 * max(0, np.cos(az)) ** 2.4
        casquete(c, SO.LANA('panuelo', co, tinte=.22), 4, baja=-.56, frente=1.02, cerca=2.4, holgura=.013, pliegue=.0036, nuca=.22,
                 bulto=lambda az, el: .009 * np.exp(-((el - lim(az) - .05) / .06) ** 2) + .012 * np.exp(-((el - 1.2) / .5) ** 2))
        Vp = ho + np.array((0, .050, .035))
        for ra, ca_, rr, col in ((.078, .070, .0066, (.055, .30, .29)), (.090, .125, .0084, (.50, .055, .030))):
            t = np.linspace(-np.pi * .62, np.pi * .62, 100)
            z = np.c_[ra * np.sin(t), .028 - ca_ * np.clip(np.cos(t), 0, 1) ** 1.3, .012 + ra * .80 * np.cos(t)] + Vp
            h = np.array([SO.sobre_rapido(P, F, x + (0, 0, .5), np.array((0, 0, -1.0)))[0] for x in z])
            ad = (h - z)[:, 2] > -.03
            z[ad] = h[ad] + (0, 0, rr * .9)
            z, _ = SO.ciñe(z, z, 9)
            cuentas(z, rr, K.material(f'cuenta{rr}', col, .35, brillo=.5, tinte=.35), 5)
    elif q == 'nina':
        casquete(c, pe, 3, baja=-.30, frente=.70, holgura=.005, pliegue=.0010, canal=.0014, nuca=.40)
        casquete(c, SO.LANA('gorro_n', (.36, .060, .050), tinte=.25), 4, baja=-.10, frente=.50, holgura=.016, pliegue=.003, nuca=.25, bulto=lambda az, el: .022 * np.exp(-((el - 1.35) / .4) ** 2))
    else:
        casquete(c, pe if q != 'abuelo' else K.material('pelo_v', (.16, .15, .14), .7, relieve=((300, .002),), tinte=.4), 3, baja=-.26, frente=.74, holgura=.004, canal=.0012, nuca=.40)
        co = dict(abuelo=(.150, .055, .035), guia=(.060, .150, .150), carga=(.36, .29, .19))[q]
        casquete(c, SO.LANA('fieltro', co, tinte=.25), 4, baja=.10, frente=.46, holgura=.022, pliegue=.0040, nuca=.05, bulto=lambda az, el: .030 * np.exp(-((el - 1.30) / .55) ** 2))
        if q != 'carga':
            bo = K.material('borrego2', (.42, .36, .27) if q == 'abuelo' else (.21, .12, .065), 1.0, brillo=.03, relieve=((520, .0030), (170, .0085), (60, .0080)), tinte=.35, pelusa=.7)
            rz = SM.RNG(6).random((4, 3)) * 6.28
            la = lambda az, el: .0040 * (np.sin(41 * az + 9 * np.sin(17 * el) + rz[0, 0]) * np.sin(33 * el + 5 * np.sin(13 * az)) + .8 * np.sin(23 * az + 31 * el + rz[1, 0]))
            ala = lambda az, el: el - (-.44 - .02 * max(0, -np.cos(az)) + .92 * max(0, np.cos(az)) ** 2.2)
            casquete(c, bo, 4, baja=-.44, frente=.92, cerca=2.2, holgura=.014, pliegue=.0010, nuca=.02, bulto=lambda az, el: .034 * np.exp(-((ala(az, el) - .17) / .19) ** 4) + la(az, el) - .034 * K.ss(.36, .50, ala(az, el)))
    ma = K.material('madera', (.20, .125, .075), .7, brillo=.25, relieve=((70, .003), (260, .001)), tinte=.45)
    if q in ('guia', 'abuelo'):
        a = np.mean([c.punto(f'finger{i}-2.R') for i in (2, 3, 4)] + [c.punto('metacarpal2.R', True)], 0)
        d = np.array((-.03, 1.0, -.10)) if q == 'guia' else np.array((.02, 1.0, -.12))
        d = d / np.linalg.norm(d)
        t = np.linspace(-1.2, .55 if q == 'guia' else .30, 60)
        V, Q = K.tubo(a + t[:, None] * d + np.c_[.008 * np.sin(6 * t), 0 * t, .006 * np.sin(5 * t + 1)], .0155 * (1 + .10 * np.sin(23 * t)), 14)
        K.pon(nueva('baston', bl(V), Q), ma, 6, 1)
    esp = c.punto('spine03')
    if q == 'carga':                                         # el fardo, más alto que él, y la correa en la frente
        Rr = rot(X, 20)
        fardo(c, esp + Rr @ np.array((0, .14, -.36)), Rr, np.array((.300, .40, .200)), (.40, .33, .22), 3, lista=(.30, .065, .045))
        fardo(c, esp + Rr @ np.array((.02, .60, -.33)), Rr @ rot(Z, 84), np.array((.115, .315, .12)), (.09, .19, .19), 5)
        h = c.punto('head')
        for s in (1, -1):
            z = suaviza(en_cabeza(c, [(0, .078, .098), (.062 * s, .078, .066), (.092 * s, .082, -.010)]).tolist() + [list(esp + Rr @ np.array((.20 * s, .46, -.24)))], 16)
            V, Q = ribete(z, np.tile((s * .7, .25, .6), (len(z), 1)), .052, .008)
            K.pon(nueva('correa', bl(V), Q), K.material('correa', (.26, .15, .08), .8, relieve=((200, .002),), tinte=.3), 6, 1)
    if q == 'moza':                                          # el hatillo, al hombro
        Rr = rot(Y, 18) @ rot(Z, 24)
        fardo(c, c.punto('upperarm01.R') + (-.01, .06, -.235), Rr, np.array((.180, .235, .150)), (.36, .27, .15), 7, lista=(.08, .17, .17))
    if q == 'guia':
        Rr = rot(X, 12) @ rot(Z, 80)
        fardo(c, esp + (0, .20, -.235), Rr, np.array((.105, .300, .110)), (.30, .10, .06), 9, lista=(.46, .38, .24))
    if q == 'madre':
        nene(c, g, ho)
    lleva_a(g, antes)
    return g


def encoge(obs, ce, r, k, a):
    """deja solo lo que cae a menos de r del punto ce, a escala k, y lo lleva a a"""
    import bmesh
    from mathutils import Vector
    ce_, a_ = Vector(bl(np.array([ce]))[0]), Vector(bl(np.array([a]))[0])
    for o in obs:
        if o.type != 'MESH':
            continue
        m = bmesh.new()
        m.from_mesh(o.data)
        bmesh.ops.delete(m, geom=[v for v in m.verts if (v.co - ce_).length > r], context='VERTS')
        for v in m.verts:
            v.co = a_ + (v.co - ce_) * k
        m.to_mesh(o.data)
        m.free()


def nene(c, g, ho):
    """un niño de meses, dentro del rebozo. Es el único que mira hacia arriba"""
    b = Cuerpo({BF: 1.0, BU: 1.0, 'cheek/l-cheek-bones-incr': .3, 'cheek/r-cheek-bones-incr': .3})
    b.nombre = 'nene'
    QUIEN['nene'] = dict(formas={}, gesto=gesto(**{**par('UpperLidClosed', .0), 'JawDrop': .20, **par('InnerBrowUp', .4)}))
    p = {'root': [('g', X, -12), ('g', Z, -26), ('g', Y, -14)], 'neck02': [('g', X, -8)], 'head': [('g', X, -22), ('g', Y, 6)]}
    p.update(dict(QUIEN['nene']['gesto']))
    b.posa(p)
    sitio = .5 * (c.punto('wrist.L') + c.punto('wrist.R')) + np.array((-.055, .200, .030))
    b.posa(p, 1.0, np.zeros(3))
    V = b.piel()
    alto = V[:, 1].max() - b.punto('neck01')[1]
    print('nene: de la nuca a la coronilla', alto, 'la madre', c.piel()[:, 1].max() - c.punto('neck01')[1])
    antes = set(bpy.data.objects)
    malla = SO.tez(b, 'nepali', None, .0, 33, frio=1.0)
    cejas(b, malla, (.05, .034, .026), .0018, 7e5)
    ojos(b, b.punto('head') + np.array((.5, 3.0, 3.2)), iris=(.045, .024, .016), blanco=(.42, .37, .33))
    casquete(b, SO.LANA('gorro_b', (.52, .33, .07), tinte=.2), 4, baja=-.40, frente=.86, cerca=2.0, holgura=.010, pliegue=.002, nuca=.2, bulto=lambda az, el: .010 * np.exp(-((el - 1.3) / .4) ** 2) + .006 * np.exp(-((el + .30 - .86 * max(0, np.cos(az)) ** 2) / .12) ** 2))
    k_ = .190 / alto
    h_ = b.punto('head') + np.array((0, .25 * alto, 0))
    encoge([o for o in bpy.data.objects if o not in antes], h_, .67 * alto, k_, sitio)
    # el rebozo: una manta que lo envuelve hasta la barbilla
    a = sitio + (b.punto('neck01') - h_) * k_ + np.array((.0, -.006, .012))
    z = .5 * (c.punto('wrist.L') + c.punto('wrist.R')) + np.array((.02, -.075, -.02))
    fo = z + np.array((.115, -.105, -.045))
    P = suaviza([a, .5 * (a + z), z, fo], 24)
    s = np.linspace(0, 1, len(P))
    ra = np.interp(s, [0, .06, .30, .62, .88, 1], [.066, .083, .108, .112, .080, .030])
    V, Q = K.tubo(P, ra, 40)
    V = np.asarray(V, float)
    n = len(P)
    u = np.arange(len(V))
    V = V + (.0065 * np.sin(u * .9 + 5 * np.sin(u * .013)))[:, None] * normales(V, [list(f) for f in Q])
    o = nueva('rebozo', bl(V), Q)
    K.pon(o, SO.LANA('rebozo', (.50, .36, .20), tinte=.28, pelusa=.5), 5, 1)
    for k, (h, w) in enumerate(((.04, .030), (.20, .026), (.44, .024))):
        i = int(h * (n - 1))
        t_ = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        t_ /= np.linalg.norm(t_)
        e1 = np.cross(t_, (0, 0, 1.0)); e1 /= np.linalg.norm(e1)
        e2 = np.cross(t_, e1)
        th = np.linspace(0, 2 * np.pi, 70)
        C = P[i] + (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2) * (ra[i] + .006) + t_ * (.02 * np.sin(th + k))[:, None]
        V, Q = ribete(C, np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2, w, .011)
        K.pon(nueva('vuelta', bl(V), Q), SO.LANA(f'vuelta{k}', ((.34, .055, .045), (.50, .36, .20), (.07, .22, .21))[k], tinte=.25), 5, 1)


def luces():
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value, n.inputs[1].default_value = (.22, .50, .52, 1), .38
    sol((-.66, -.36, -.66), 3.3, (1.0, .74, .44), 2.0)               # la luz del sur, baja, de cara y desde nuestra derecha
    sol((.70, -.45, .60), 1.5, (.50, .95, .92), 4.0)                 # por detrás, el Tíbet


def pinta(q, W, H, muestras):
    vacia()
    viste_q(q)
    luces()
    camara(CAM['ojo'], CAM['mira'], CAM['foco'], W, H)
    pases(CA + f'clan_{q}.exr', muestras)


if __name__ == '__main__':
    if sys.argv[1] == 'cose':
        cose_q(sys.argv[2])
    if sys.argv[1] == 'pinta':
        pinta(sys.argv[2], *map(int, sys.argv[3:6]))
    if sys.argv[1] == 'huesos':
        cv2.imwrite(CA + 'clanes_h.jpg', np.hstack([gris([planta(q)], (300, 356, CAM['ojo'], CAM['mira'], CAM['foco'])) for q in FORMAS]))
