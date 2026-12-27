"""pinta_prisma.py — los cuadros de la escena 3: el francés de los prismáticos y la mesa de las seis copas.

    python pinta_prisma.py fondo      cache/v_frf.npz: el Annapurna, desenfocado, a la espalda del francés (lo tiene detrás y todavía no lo sabe)
    python pinta_prisma.py nivel      cache/v_fr4.npz y v_fr11.npz: la lente izquierda, cada vez más cerca
    python pinta_prisma.py gente      salida/fr_<postura>_t.npz: las pinceladas del francés, pegadas a su cuerpo
    python pinta_prisma.py mesa       cache/v_mesa.npz
    python pinta_prisma.py copas      cache/corro.npz: las seis copas y cada retoque al darles la vuelta
"""
import sys

import cv2
import numpy as np

import fondos as FO
import madera as MD
import motor as MO
import piel as PI
from base import F32, blur, lum, mix, smooth

SAL, W, H = MO.SALIDA, 1920, 1080
LENTE = (790.0, 464.0)                                                             # la lente izquierda, en el cuadro entero


def fondo(z=1.0, x=W / 2, y=H / 2):
    """la cordillera de enfrente, vista por alguien que mira hacia el otro lado: ancha, floja, sin detalle"""
    T = FO.cuadro('annapurna').astype(F32)
    T = cv2.resize(T, (2100, 1400), interpolation=cv2.INTER_AREA)
    k = 1.06
    M = np.array([[k * z, 0, W / 2 - (x + 0) * z + 0], [0, k * z, H / 2 - y * z + 10 * z]], np.float64)
    M[0, 2] = W / 2 - x * z + z * (-520)
    M[1, 2] = H / 2 - y * z + z * 60
    T = cv2.warpAffine(T, M, (W, H), flags=cv2.INTER_AREA if z < 1.5 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    T = blur(T, 9 * z)
    l = lum(T)[..., None]
    T = (l + (T - l) * .86) * np.array((.70, .72, .78), F32) - 8
    yy = np.linspace(0, 1, H)[:, None, None].astype(F32)
    return np.clip(T * (.80 + .30 * yy), 12, 235).astype(F32)


def pinta_fondo():
    T = fondo()
    R, C = FO.pinta(T, np.zeros((H, W), np.uint8), None, 41, base=FO.lienzo(W, H, (30, 34, 46)), mano=[(58, 110, None), (34, 90, 9), (19, 74, 10)])
    FO.guarda('frf', R, C)


def compone(ruta, z=1.0, x=W / 2, y=H / 2, sat=1.1):
    T, m, I, Z = PI.objetivo(ruta + '.exr', 1.0, sat=sat)
    a = np.clip(PI.revela.lee(ruta + '.exr')[0][..., 3:4], 0, 1).astype(F32)
    return fondo(z, x, y) * (1 - a) + T * a, I, a[..., 0]


def nivel():
    for z, n in ((4, 'fr4'), (11, 'fr11')):
        T, I, a = compone(f'{SAL}fr_mira_z{z}', z, *LENTE)
        foco = (I == 5) | (cv2.dilate((I == 5).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0)
        R, C = FO.pinta(T, np.where(a > .5, 3, 0).astype(np.uint8), None, 43, base=FO.lienzo(W, H, (30, 28, 32)), foco=foco)
        FO.guarda(n, R, C)


def gente():
    for n in ('mira', 'pasmo'):
        PI.clave(f'{SAL}fr_{n}', cerca=True, sin=(20,), cara=1.1, punta=[(2.3, 34, 7.0, .10), (1.55, 26, 5.6, .06)])


def luz_mesa(C):
    T = PI.revela.tono(C[..., :3], 1.12)
    l = lum(T)[..., None]
    T = l + (T - l) * 1.06
    f = smooth(38, 4, lum(T))[..., None]
    return (T + (np.array((34, 26, 24), F32) - T) * f * .8).astype(F32)


def lee(ruta):
    import OpenEXR
    c = OpenEXR.File(ruta).parts[0].channels
    k = next((k for k in c if k in ('RGBA', 'RGB')), None)
    return c[k].pixels if k else np.stack([c[x].pixels for x in 'RGB'], -1)


CENTRO = (1250.0, 540.0)


def fibra(x0, y0, w, h):
    """el rumbo de la veta en cada píxel de una ventana del cuadro"""
    X, Y = np.meshgrid((np.arange(w) + .5 + x0 - CENTRO[0]) / MD.PXM, (np.arange(h) + .5 + y0 - CENTRO[1]) / MD.PXM)
    return MD.rumbo(X, Y).astype(F32)


def mesa():
    T = luz_mesa(lee(SAL + 'co_mesa.exr'))
    R, C = FO.pinta(T, np.full((H, W), 3, np.uint8), fibra(0, 0, W, H), 45, base=FO.lienzo(W, H, (38, 26, 22)), firme=np.full((H, W), 3.0, F32))
    FO.guarda('mesa', R, C)
    np.save(MO.CACHE + 'T_mesa.npy', T)


def copas():
    """el corro entero, y luego cada vuelta como la haría un pintor: solo se retoca lo que cambia → cache/corro.npz (trazos en orden, con el número de retoque)"""
    sys.path.insert(0, 'personas')
    from copas import ESTADOS, ventana
    C = FO.cuadro('mesa').astype(F32)
    full = np.load(MO.CACHE + 'T_mesa.npy').astype(F32)
    Rs = []

    def retoca(T, x0, y0, n):
        h, w = T.shape[:2]
        a0, b0, a1, b1 = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
        B = T.copy()
        B[b0:b1, a0:a1] = full[b0 + y0:b1 + y0, a0 + x0:a1 + x0]
        d = np.abs(blur(T, 1.2) - blur(B, 1.2)).max(-1)
        m = cv2.morphologyEx((d > 7).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
        n_, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
        for q in range(1, n_):
            if st[q, 4] < 500:
                m[lab == q] = False
        C0 = np.full((h * MO.SS, w * MO.SS, 3), 30, F32)
        C0[b0 * 2:b1 * 2, a0 * 2:a1 * 2] = C[(b0 + y0) * 2:(b1 + y0) * 2, (a0 + x0) * 2:(a1 + x0) * 2]
        vid = blur((np.abs(blur(T, .8) - blur(T, 5)).max(-1) > 7).astype(F32), 3) > .25
        R, C1 = FO.pinta(T, np.full((h, w), 3, np.uint8), None, 47 + n, base=C0, solo=m, foco=vid, mano=MO.MANO[1:], punta=((2.3, 34, 10),), log=n == 0)
        C[(b0 + y0) * 2:(b1 + y0) * 2, (a0 + x0) * 2:(a1 + x0) * 2] = C1[b0 * 2:b1 * 2, a0 * 2:a1 * 2]
        full[b0 + y0:b1 + y0, a0 + x0:a1 + x0] = T[b0:b1, a0:a1]
        R['P'] = R['P'] + np.array((x0, y0), F32)
        R['n'] = np.full(len(R['cnt']), n, np.int16)
        Rs.append(R)
        print('retoque', n, len(R['cnt']), flush=True)
    retoca(luz_mesa(lee(SAL + 'co_todas.exr')), 0, 0, 0)
    n = 0
    for i in range(6):
        x0, y0, x1, y1 = ventana(i)
        Y, X = np.mgrid[y0:y1, x0:x1].astype(F32)
        f = np.ones_like(X)
        if x1 < W:
            f *= smooth(x1 - 12, x1 - 150, X)
        if y1 < H:
            f *= smooth(y1 - 12, y1 - 100, Y)
        antes = full.copy()
        for k in ESTADOS[1:]:
            n += 1
            T = luz_mesa(lee(f'{SAL}cg_{i}_{k}.exr'))
            if k < 9:                                                                          # en el aire, la sombra se va lejos y se deshace antes de acabarse el recorte
                b = T.copy()
                ys, xs = slice(max(y0, 0), min(y1, H)), slice(max(x0, 0), min(x1, W))
                b[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0] = antes[ys, xs]
                T = b + (T - b) * f[..., None]
            retoca(T, x0, y0, n)
    o = {q: np.concatenate([R[q] for R in Rs]) for q in ('P', 'cnt', 'w0', 'c0', 'tipo', 'fase', 'sem', 'seco', 'masc', 'n')}
    o['ini'] = np.r_[0, np.cumsum(o['cnt'])[:-1]].astype(np.int64)
    # al final, lo que se sigue viendo de cada pasada: con eso empieza la escena siguiente
    M = np.zeros((H, W), np.int32)
    P = np.round(o['P'] * 8).astype(np.int32)
    for j, (a, m, w) in enumerate(zip(o['ini'], o['cnt'], o['w0'])):
        cv2.polylines(M, [P[a:a + m]], False, j + 1, max(1, int(round(.7 * w))), cv2.LINE_8, 3)
    ve = np.zeros(len(o['cnt']) + 1, bool)
    ve[np.unique(M)] = True
    print('se ven', ve[1:].sum(), 'de', len(ve) - 1)
    np.savez(MO.CACHE + 'corro.npz', **o, ve=ve[1:])
    cv2.imwrite(MO.CACHE + 'corro.jpg', MO.reduce2(C)[..., ::-1])


if __name__ == '__main__':
    q = sys.argv[1]
    dict(fondo=pinta_fondo, nivel=nivel, gente=gente, mesa=mesa, copas=copas)[q]()
