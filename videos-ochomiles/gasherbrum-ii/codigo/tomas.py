"""tomas.py — todos los instantes clave de la gente: qué cuerpo, en qué postura, desde qué cámara y con qué luz.

    python3 tomas.py lista              → las tomas y cuáles faltan
    python3 tomas.py haz anda_ 3        → hace las que empiezan así, con tres procesos a la vez
    python3 tomas.py una anda_h0        → una sola

Cada toma deja en la caché: nombre.npz (la malla), nombre.exr (el color) y nombre_t.npz (las pinceladas pegadas a la malla).
"""
import os
import subprocess
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, 'personas'))
CACHE = os.environ.get('G2_CACHE', os.path.join(AQUI, '..', 'cache')) + '/'
TOMAS = os.path.join(CACHE, 'tomas') + '/'
TC = 4 / 3
L = {}


def cam(ojo, mira, f, W, H, hor=None, cx=0.0):
    """f en píxeles; hor: a qué altura de la imagen cae el horizonte"""
    return dict(ojo=ojo, mira=mira, lente=f / W * 36.0, W=W, H=H, corr=(cx, ((hor if hor is not None else H / 2) - H / 2) / W))


# ---------------------------------------------------------------- A · anda: de frente
DE_DIA = dict(sol_=(.93, -.38, -.20), fuerza=4.8, color=(1.0, .87, .70), cielo=(.27, .42, .82), kc=.52)
C_H = cam((.07, .94, 1.50), (0.0, .94, -1), 1459, 1250, 1350, 150)
BAJA = dict(gesto=dict(UpperLidClosed=.34), cabeza=6, baja=.14)
MIRA = dict(gesto=dict(UpperLidClosed=.0, LowerLidUp=.30, CheekUp=.18, UpperLidOpen=.12, InnerBrowUp=.35, MouthPullUp=.16), cabeza=-7, mira=(.06, .93, 1.35))
for k in range(8):                                         # cuatro se pintan; las otras cuatro solo dicen por dónde pasa el cuerpo
    for l, d in (('h', BAJA), ('m', MIRA)):
        L[f'anda_{l}{k}'] = dict(quien='balti', t=k / 8 * TC, cam=C_H, que='gente', luz=DE_DIA, m=20 if k % 2 == 0 else 0, cara=1.9, **d)
L['anda_c0'] = dict(quien='balti', t=0.0, cam=cam((0.0, 1.30, 1.25), (0.0, 1.30, -1), 1480, 1180, 1450, 330), que='carga', luz=DE_DIA, m=28, sat=1.0, cae={10: .85, 11: .55})
L['anda_c1'] = dict(quien='balti', t=0.0, cam=cam((.06, .93, 1.60), (0.0, .93, -1), 1420, 1240, 1300, 560), que='carga', luz=DE_DIA, m=28, sat=1.0, cae={10: .85, 11: .55})


# ---------------------------------------------------------------- B · caravana: la vuelta y los ocho días
import camaras as CM
import guion as GU

MANANA = dict(sol_=(.42, -.52, -.76), fuerza=4.6, color=(1.0, .90, .76), cielo=(.27, .42, .82), kc=.58)
TARDE = dict(sol_=(.30, -.36, .88), fuerza=5.0, color=(1.0, .74, .47), cielo=(.26, .36, .72), kc=.62)
#         quién, qué lleva, z en la fila, x, fase (en ciclos)
FILA = [('balti', 'monte', 0.0, 0.0, 0.0), ('balti3', 'fardo', -CM.FILA - .22, .10, .40), ('balti2', 'bidon', -2 * CM.FILA - .12, -.08, .72), ('balti4', 'caja', -3 * CM.FILA - .10, .06, .20), ('balti5', 'doble', -4 * CM.FILA, -.04, .55)]


def _recorta(t, k, W=660, H=800, esc=1.2):
    o, m, f, hor, cx = CM.caravana(t)
    return CM.recorte(o, m, f, (FILA[k][3], FILA[k][2]), W, H, esc)


ORBITA = [12 + j * TC / 4 for j in range(8)]
for k, (qu, ll, z, x, fa) in enumerate(FILA):
    com = dict(quien=qu, mas=dict(lleva=ll), **BAJA)
    for j, t in enumerate(ORBITA):                          # cada instante, desde donde está la cámara en ese instante
        if k and j not in (2, 4, 6):                                          # los de detrás se ven menos: cada medio ciclo basta
            continue
        g = 1.9 if (k == 0 and j < 3) else 1.5 if k == 0 and j < 5 else 1.0
        c_ = CM.recorte(*CM.caravana(t)[:3], (x, z), int(660 * g), int(800 * g) if j else 1300, 1.2 if j > 2 else 1.0, pie=60 if j > 2 else (-500, -330, -60)[j] if k == 0 else 60)
        L[f'orb{k}_{j}'] = dict(com, t=((j / 4 + fa) % 1.0) * TC, cam=c_, que=['gente', 'carga'], luz=DE_DIA, m=12, cara=1.1, cae={10: .85, 11: .55})
    for q in range(8):
        for l, luz in (('m', MANANA), ('t', TARDE)):
            if q % 2 == 0:
                L[f'dia{k}{l}{q}'] = dict(com, t=q / 8 * TC, cam=_recorta(20, k), que='gente', luz=luz, m=12, cara=.8)
        if q % 2:
            L[f'dia{k}m{q}'] = dict(com, t=q / 8 * TC, cam=_recorta(20, k), que='gente', luz=MANANA, m=0)
    for l, luz in (('m', MANANA), ('t', TARDE)):
        L[f'dia{k}{l}c'] = dict(com, t=0.0, cam=_recorta(20, k), que='carga', luz=luz, m=14, sat=1.0, cae={10: .85, 11: .55})


for n in [n for n in L if n.startswith('dia') and n[4] == 't']:                  # la tarde se hace a la vez que la mañana: es la misma postura con otro sol
    L[n]['con'] = n[:4] + 'm' + n[5:]
    L[L[n]['con']]['otras'] = [n]


# ---------------------------------------------------------------- C · bidones: el corro
#                                       trozo de cuadro (x0, y0, ancho, alto) en la cámara final y cuánto se amplía
CORRO = dict(toca=(1130, 150, 780, 930, 1.25), canta=(500, 380, 500, 560, 1.5), ancho=(890, 330, 440, 560, 1.5), joven=(0, 370, 560, 660, 1.5), quinto=(210, 400, 440, 520, 1.5))
for q_, (x0, y0, w, h, e) in CORRO.items():
    com = dict(tipo='corro', cual=q_, que='gente', cam=CM.recorte_c(q_, 30.0, int(w * e), int(h * e), e, x0, y0))
    for p_ in dict(toca=('aa', 'ab', 'ba', 'aac'), canta=('calla', 'canta', 'calla_c')).get(q_, ('abre', 'cierra', 'abre_c')):
        L[f'cor_{q_}_{p_}'] = dict(com, pose=p_, m=20, expo=1.0, cara=1.0)
for p_ in ('aa', 'ab'):                                     # el primer golpe, de cerca
    L[f'cor_toca_{p_}_c'] = dict(tipo='corro', cual='toca', que='gente', pose=p_, m=24, cara=1.7, cam=CM.recorte_c('toca', CM.C0, 1650, 1296, 1.2, 420, 0))


L['tambor'] = dict(tipo='tambor', que='carga', m=24, cam=CM.recorte_c('toca', CM.C0, 1100, 1150, 1.0, 640, 420))
_c = CM.corro(30.0)
_o, _m = CM.de_carga(_c[0]), _c[1] @ CM.gira(CM.CARGA_G)
L['lum_monte_f'] = dict(tipo='monte', que='carga', luz='fuego', m=24, sat=1.0, cae={10: .85, 11: .55}, cam=CM.recorte_v(_o, _m, *_c[2:], 780, 900, 1.5, 960, 60))
_d = CM.alba(41.0)
for l_ in ('noche', 'alba'):
    L[f'lum_monte_{l_}'] = dict(tipo='monte', que='carga', luz=l_, m=28, sat=1.0, cae={10: .85, 11: .55}, cam=CM.recorte_v(*_d, 1430, 1560, 1.12, 540, 0))
L['lum_pila'] = dict(tipo='pila', que='carga', m=20, cam=CM.recorte_v(*_c, 2112, 700, 1.1, 0, 300))
for k in range(4):                                             # amanece y él ya la lleva puesta
    L[f'lum_gente{k}'] = dict(quien='balti', t=k / 4 * TC, que='gente', luz=dict(sol_=(-.90, -.36, -.22), fuerza=5.0, color=(1.0, .66, .40), cielo=(.27, .38, .80), kc=.50), m=22, cam=CM.recorte_v(*_d, 1000, 1180, 1.25, 330, 480), gesto=dict(UpperLidClosed=.10, LowerLidUp=.35, CheekUp=.25), cabeza=-3, cara=1.5)


# ---------------------------------------------------------------- D · los tres de 1956, un ciclo. E · la cresta, 1975. G · el glaciar, 2011
CI = GU.PASO * 2
for k in range(4):
    L[f'ini_{k}'] = dict(tipo='cordada', cual='ini56', que='gente', t=.6667 + k / 4 * CI, m=18, esc=.8, cam=CM.lateral((.02, .06, 0), 7.0, 460, 560, 262), luz=dict(d=(-.80, -.30, -.38), fuerza=5.2, color=(1.0, .74, .50), cielo=(.30, .42, .85), kc=.60))
    L[f'inv_{k}'] = dict(tipo='cordada', cual='inv11', que='gente', t=.6667 + k / 4 * CI, m=20, cara=.8, cam=CM.lateral11(560, 640, 300), luz=dict(d=(.62, -.47, .10), fuerza=2.9, color=(1.0, .95, .88), cielo=(.34, .44, .78), kc=.95), suelo='glaciar')
    L[f'inv_m{k}'] = dict(L[f'inv_{k}'], t=.6667 + (k + .5) / 4 * CI, m=0)
HAL = [45.3333 + k / 4 * CI for k in range(4)]                                  # recoge cuerda: un ciclo que se repite
HAL2 = [52.6667, 53.0, 53.3333, 53.6667, 54.0, 54.3333, 54.6667, 55.0, 55.6667, 56.3333, 57.0, 57.6667]
ANA = [45.3333 + k * GU.PASO for k in range(13)] + HAL2[3:]
ANAm = [45.3333 + k * GU.PASO / 3 for k in range(37) if k % 3]
nom = lambda q, t: f'{q}_{round(t * 100):04d}'
for t_ in HAL + HAL2:
    L[nom('hal', t_)] = dict(tipo='cordada', cual='halina', que='gente', t=t_, m=18, cara=1.0, suelo='cresta', cam=CM.en75(CM.H_ + (.10, 0, 0), 1000, 1120, 1.12))
for t_ in [45.3333 + (k + .5) / 4 * CI for k in range(4)]:
    L[nom('hal', t_)] = dict(L[nom('hal', HAL[0])], t=t_, m=0)
for t_ in ANA + ANAm:
    L[nom('ana', t_)] = dict(tipo='cordada', cual='anna', que='gente', t=t_, m=18 if t_ in ANA else 0, cara=1.0, suelo='cresta', cam=CM.en75(CM.anna_en(t_), 860, 1080, 1.12))


# ---------------------------------------------------------------- J · Moro aparta la nieve, visto desde debajo
MOR = [70.80, 71.40, 72.05, 72.40, 73.02, 73.36, 73.80, 74.42, 75.15, 75.60, 76.0]
MORm = [70.45, 70.56, 70.64, 70.72, 70.88, 71.0, 71.17, 71.7, 71.88, 71.97, 72.13, 72.22, 72.32, 72.48, 72.57, 72.68, 72.85, 73.16, 73.28, 73.44, 73.53, 73.64, 74.0, 74.2, 74.62, 74.8, 74.95, 75.05, 75.25, 75.4, 75.8]
LUZ_J = dict(d=(-.52, -.46, .72), fuerza=11.0, color=(1.0, .94, .84), cielo=(.40, .52, .86), kc=.72, relleno=(((.25, .30, -1.0), .95, (.90, .93, 1.0), 60), ((.62, -.30, .72), 5.0, (.74, .86, 1.0), 12)))
for t_ in MOR + MORm:
    o_, m_, f_, h_, c_x = CM.bajo70(t_)
    L[nom('mor', t_)] = dict(tipo='cordada', cual='moro', que='gente', t=t_, m=20 if t_ in MOR else 0, cara=1.35, expo=1.12, luz=LUZ_J, cam=CM.recorte_v(o_, m_, f_, h_, c_x, 1411, 1054, .85, 260, -60))


# ---------------------------------------------------------------- K · la vuelta, sin carga
LUZ_K = dict(sol_=(.76, -.53, -.40), fuerza=4.9, color=(1.0, .90, .76), cielo=(.28, .42, .80), kc=.60)
SONRIE = dict(UpperLidClosed=.02, LowerLidUp=.42, CheekUp=.46, MouthPullUp=.40, InnerBrowUp=.22)
VUE = [('balti', 0.0, 0.0, 0.0), ('balti3', -1.15, -2.7, .45), ('balti2', 1.45, -4.1, .80), ('balti4', -2.6, -5.6, .15), ('balti5', .55, -7.4, .60)]      # quién, x, z, fase (en ciclos)
com = dict(ropa='ligero', paso='LIGERO', que='gente', luz=LUZ_K, gesto=SONRIE, cabeza=1)
RK = [80.0 + k / 3 for k in range(22)]                                          # el primero: cada cuarto de ciclo, desde donde está la cámara en ese instante
for k, r_ in enumerate(RK):
    t_ = CM.cuando_k(r_)
    z_ = CM.anda_k(r_)
    L[f'vue0_{k:02d}'] = dict(com, quien='balti', t=(r_ / TC % 1.0) * TC, m=14 if k < 14 else 20, cara=1.0 if k < 14 else 1.3, mira=tuple(CM.vuelta(t_)[0] - (0, 0, z_)), cam=CM.recorte_k(t_, z_), mas=dict(carga_=False, tirantes=False, banda=True))
for j in range(8):
    L[f'vue0_g{j}'] = dict(com, quien='balti', t=j / 8 * TC, m=0, cam=CM.recorte_k(82, 0), mas=dict(carga_=False, tirantes=False, banda=True))
for k, (q_, x_, z_, fa) in enumerate(VUE):
    if k:
        for j in range(8):
            L[f'vue{k}_{j}'] = dict(com, quien=q_, t=j / 8 * TC, m=12 if j % 2 == 0 else 0, cara=.8, mira=(0, .5, 9), cam=CM.recorte_k(84.6, CM.anda_k(84.6) + z_, x_, 860.0), mas=dict(carga_=False, tirantes=False, banda=k == 3))


# ---------------------------------------------------------------- K · la mano que suelta el nudo
LUZ_N = dict(d=(.60, -.66, -.46), fuerza=4.6, color=(1.0, .92, .80), cielo=(.30, .42, .78), kc=.70)
o_, m_, f_, h_, c_x = CM.bajo70(76.0)
for n_ in ('coge', 'tira'):
    L[f'nud_{n_}'] = dict(tipo='nudo', que='gente', pose=n_, m=24, cerca=True, luz=LUZ_N, cam=CM.recorte_v(o_, m_, f_, h_, c_x, 1440, 1040, 1.30, 880, 320))


def hecha(n):
    q = L[n]
    fin = '_t.npz' if q.get('m', 20) else '.npz'
    return all(os.path.exists(TOMAS + n + s + fin) for s in ([''] if isinstance(q['que'], str) else ['_' + x for x in q['que']]))


def haz(n):
    import bpy
    import porteador as PO
    import andar as AN
    q = L[n]
    os.makedirs(TOMAS, exist_ok=True)
    f = TOMAS + n
    fs = [f] if isinstance(q['que'], str) else [f + '_' + x for x in q['que']]
    if not all(os.path.exists(a + ('.exr' if q.get('m', 20) else '.npz')) for a in fs):
        if 'gesto' in q:
            g = q['gesto']
            PO.QUIEN[q['quien']]['gesto'] = PO.GESTO(**{'JawDrop': .10, **{k: v for a, b in g.items() for k, v in ({a: b} if a in PO.musculos() else PO.par(a, b)).items()}})
        if q.get('tipo') == 'corro':
            import corro
            corro.toma(q['cual'], f, q['pose'], q['cam'], q.get('m', 20), q.get('luz', {}))
            return pinceladas(q, fs)
        if q.get('tipo') == 'cordada':
            import cordada
            cordada.toma(q['cual'], f, q['t'], q['cam'], q.get('m', 20), q.get('luz'), suelo={'cresta': CM.cresta, 'glaciar': cordada.Baja11().suelo}.get(q.get('suelo')))
            return pinceladas(q, fs)
        if q.get('tipo') == 'nudo':
            import nudo
            nudo.toma(f, q['pose'], q['cam'], q['m'], q['luz'])
            return pinceladas(q, fs)
        if q.get('tipo') == 'tambor':
            import campo
            campo.tambor(f, q['cam'], q['m'])
            return pinceladas(q, fs)
        if q.get('tipo') in ('monte', 'pila'):
            import campo
            campo.monte(f, q['cam'], q['luz'], q['m']) if q['tipo'] == 'monte' else campo.pila(f, q['cam'], q['m'])
            return pinceladas(q, fs)
        ma = PO.Paso(q['quien'], **({**PO.LIGERO, 'cara': q.get('cabeza', 1)} if q.get('paso') == 'LIGERO' else dict(cara=q.get('cabeza', -2), **q.get('paso', {}))))
        PO.toma(ma, q.get('ropa', 'balti'), f, q['t'], q['cam'], q.get('m', 20), q['luz'], que=q['que'], mira=q.get('mira'), baja=q.get('baja', 0.0), otras=[(TOMAS + x, L[x]['luz']) for x in q.get('otras', ()) if not hecha(x)], **q.get('mas', {}))
        for x in q.get('otras', ()):
            pinceladas(L[x], [TOMAS + x])
    pinceladas(q, fs)


def pinceladas(q, fs):
    import andar as AN
    for f in fs if q.get('m', 20) else []:
        if os.path.exists(f + '_t.npz'):
            continue
        AN.clave(f, esc=q.get('esc', 1.0), cae=q.get('cae') if not f.endswith('_gente') else None, cerca=q.get('cerca', False), expo=q.get('expo', 1.0), sat=1.0 if f.endswith('_carga') else q.get('sat', 1.12), cara=q.get('cara', 0.0))


if __name__ == '__main__':
    o = sys.argv[1]
    if o == 'lista':
        for n in L:
            print('✓' if hecha(n) else '·', n)
    elif o == 'una':
        haz(sys.argv[2])
    elif o == 'pinta':                                                         # solo las pinceladas, desde los renders que ya hay
        for n in [n for n in L if any(n.startswith(p) for p in sys.argv[2].split(',')) and L[n].get('m', 20)]:
            for r in [n] if isinstance(L[n]['que'], str) else [n + '_' + x for x in L[n]['que']]:
                if (len(sys.argv) < 4 or sys.argv[3] in r or (sys.argv[3] == 'carga' and L[n]['que'] == 'carga')) and os.path.exists(TOMAS + r + '.exr'):
                    os.path.exists(TOMAS + r + '_t.npz') and os.remove(TOMAS + r + '_t.npz')
                    haz(n)
    elif o == 'tira':                                                          # olvida el color y las pinceladas (no la malla) de las que empiezan así
        for n in [n for n in L if any(n.startswith(p) for p in sys.argv[2].split(',')) and L[n].get('m', 20) and L[n]['cam']['W'] < L[n]['cam']['H']]:
            for r in [n] if isinstance(L[n]['que'], str) else [n + '_' + x for x in L[n]['que']]:
                for f in (TOMAS + r + '.exr', TOMAS + r + '_t.npz'):
                    os.path.exists(f) and os.remove(f)
    elif o == 'haz':
        pre, k = sys.argv[2].split(','), int(sys.argv[3]) if len(sys.argv) > 3 else 3
        fal = [n for n in L if any(n.startswith(p) for p in pre) and not hecha(n)]
        t0, viv = time.time(), []
        print(len(fal), 'tomas por hacer', flush=True)
        env = dict(os.environ, NUMBA_NUM_THREADS='2', OPENBLAS_NUM_THREADS='1')
        while fal or viv:
            while fal and len(viv) < k:
                n = fal.pop(0)
                viv.append((n, subprocess.Popen([sys.executable, os.path.abspath(__file__), 'una', n], stdout=open(TOMAS + n + '.log', 'w') if os.path.isdir(TOMAS) else subprocess.DEVNULL, stderr=subprocess.STDOUT, env=env)))
            time.sleep(.5)
            for v in list(viv):
                if v[1].poll() is not None:
                    viv.remove(v)
                    print(v[0], 'bien' if v[1].returncode == 0 else f'FALLA ({v[1].returncode})', f'{time.time() - t0:.0f} s', flush=True)
