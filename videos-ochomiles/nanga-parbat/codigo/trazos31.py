"""trazos31.py — los treinta y un trazos del final: el mismo horizonte con que empieza la pieza y las crestas que hay debajo, sacadas del relieve.

    python3 trazos31.py salida.png     → los dibuja
"""
import cv2
import numpy as np

from base import F32, blur, lum
from motor import H, U, W, Lamina, haz

LANA = np.array((239, 230, 210), F32)


def horizonte(L):
    y = (L.D > 0).argmax(0).astype(F32)
    return blur(y[None], 3.0 * U)[0]


# por dónde pasa cada cresta (a 1920 × 1080). Entre punto y punto, la línea sigue sola el filo real entre la luz y la sombra
CRESTAS = [
    ([(1030, 302), (1105, 395), (1190, 370), (1288, 364)], 7.0), ([(878, 242), (838, 300), (792, 385)], 6.5), ([(645, 262), (652, 335), (694, 402)], 6.0),
    ([(1490, 325), (1496, 400), (1526, 470), (1502, 556)], 8.5), ([(1480, 576), (1428, 650), (1378, 716)], 6.0), ([(355, 505), (322, 550), (288, 602)], 7.0),
    ([(360, 505), (398, 570), (416, 650)], 6.0), ([(1262, 562), (1246, 640), (1130, 690)], 7.0), ([(1266, 562), (1310, 576), (1345, 602)], 5.5),
    ([(1486, 572), (1532, 640), (1590, 688)], 6.0), ([(1702, 362), (1702, 480), (1732, 592)], 6.5), ([(1046, 466), (944, 570), (806, 668)], 6.5),
    ([(1186, 376), (1122, 470), (1092, 590)], 5.5), ([(594, 402), (524, 500), (460, 532)], 5.5), ([(1244, 798), (1350, 730), (1448, 688)], 7.0),
    ([(1572, 692), (1700, 662), (1850, 650), (1914, 604)], 7.0), ([(910, 714), (860, 752), (690, 772)], 6.0)]


def crestas(L):
    from scipy.interpolate import splev, splprep
    from skimage.graph import route_through_array
    l = blur(lum(L.T.astype(F32)), 3.0 * U)
    gy, gx = np.gradient(l)
    g = np.hypot(gx, gy)
    out = []
    for pts, w in CRESTAS:
        m = np.zeros((H, W), np.uint8)
        cv2.polylines(m, [np.array(pts, np.int32)], False, 1, int(34 * U))
        coste = np.where(m > 0, 1 / (0.25 + g), 1e4)
        p = [np.array(route_through_array(coste, a[::-1], b[::-1], fully_connected=True, geometric=True)[0])[:, ::-1] for a, b in zip(pts[:-1], pts[1:])]
        p = np.concatenate(p).astype(float)
        p = p[np.r_[True, np.any(np.diff(p, axis=0) != 0, 1)]]
        tck, _ = splprep(p.T, s=len(p) * (3.2 * U) ** 2)
        out.append((np.array(splev(np.linspace(0, 1, 13), tck)).T, w))
    return out


def treintayuno():
    """→ registro de 31 trazos, y el orden en que se dan"""
    L = Lamina('prado')
    y = horizonte(L)
    g = np.random.default_rng(31)
    cr = crestas(L)
    nh = 31 - len(cr)
    # el horizonte se parte por sus cimas y sus collados: cada trazo es un gesto entre dos quiebros
    x = np.linspace(0, W, nh + 1)
    s = blur(y[None], 12 * U)[0]
    qu = np.abs(np.gradient(np.gradient(s)))
    qu = blur(qu[None], 5 * U)[0]
    for i in range(1, nh):
        a, b = int(x[i] - 46 * U), int(x[i] + 46 * U)
        x[i] = a + qu[a:b].argmax()
    P, w = [], []
    for i in range(nh):
        a, b = x[i] + g.uniform(3, 9) * U, x[i + 1] - g.uniform(3, 9) * U
        xs = np.linspace(max(a, 6), min(b, W - 7), 13)
        P.append(np.c_[xs, np.interp(xs, np.arange(W), y)])
        w.append(13.0 * g.uniform(.85, 1.15))
    for p, z in cr:
        P.append(p)
        w.append(z * 1.45)
    P = np.array(P)
    assert len(P) == 31, len(P)
    r = haz(P, np.array(w) * U, LANA * g.uniform(.90, 1.0, (31, 1)), w1=np.array(w) * U * .42, sem=np.arange(31) * 211 + 9, seco=0.22, masc=1)
    return r


if __name__ == '__main__':
    import sys

    from motor import Estudio, acabado_suelo
    est = Estudio()
    est.nuevo()
    est.acabado(acabado_suelo())
    r = treintayuno()
    est.pinta(r, 0, 31)
    cv2.imwrite(sys.argv[1], est.foto()[..., ::-1])
