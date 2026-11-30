"""Rasgos de la ruta normal del Cho Oyu (ruta Tichy: arista y cara noroeste) medidos sobre el GLO-30.  De
aquí salen CAMPOS, RUTA y NANGPA de escenas.py y la barrera de hielo de sombreado.py:

  * Campo Base Avanzado = el rellano (< 9°) a 5 650-5 750 m más cercano a la lectura GPS publicada del
    campo (28°07'18" N, 86°35'59" E, ~5 700 m), en la morrena junto al glaciar que baja del Nangpa La;
  * Nangpa La = el collado del glaciar entre el Cho Oyu y la cresta del oeste: el punto de paso más bajo
    de la divisoria (silla del relieve) junto a la coordenada publicada (28°06'28" N, 86°35'17" E);
  * ruta = camino de coste mínimo del campo base avanzado a la cima que prefiere las pendientes suaves
    (la morrena, la pedrera, la arista, las palas de la cara noroeste) y castiga las paredes de más de
    ~35°: es la línea por la que suben las expediciones;
  * campos = puntos de la ruta a las cotas habituales (C1 ~6 400 m, C2 ~7 100 m, C3 ~7 450 m), corridos
    hasta el rellano más cercano (pendiente mínima en unos cientos de metros, sin salirse de la cota);
  * barrera de hielo = el tramo de la ruta entre 6 550 y 6 800 m, sobre el Campo 1.

    python3 herramientas/campos.py
"""
import os
import sys
import heapq
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import dem                 # noqa: E402
import terreno as TR       # noqa: E402

Z, LONS, LATS = dem.mosaico('glo30', 86.55, 28.05, 86.72, 28.20)
H, W = Z.shape
CY = 30.87
CX = 30.87 * np.cos(np.radians(28.1))


def rc(lat, lon):
    return int(round((LATS[0] - lat) * 3600)), int(round((lon - LONS[0]) * 3600))


def ll(r, c):
    return float(LATS[r]), float(LONS[c])


def xy(r, c):
    x, y = TR.ll2xy(*ll(r, c))
    return int(round(float(x))), int(round(float(y)))


def cima_cerca(lat, lon, r=12):
    R, C = rc(lat, lon)
    sub = Z[R - r:R + r + 1, C - r:C + r + 1]
    j, i = np.unravel_index(np.nanargmax(sub), sub.shape)
    return R - r + j, C - r + i


def dijkstra(coste, A, B):
    dist = np.full(Z.shape, np.inf); prev = -np.ones(Z.shape, np.int64)
    dist[A] = 0; h = [(0.0, A)]
    while h:
        d, (r, c) = heapq.heappop(h)
        if (r, c) == B:
            break
        if d > dist[r, c]:
            continue
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if (dr or dc) and 0 <= rr < H and 0 <= cc < W:
                    nd = d + coste[rr, cc] * (1.414 if dr and dc else 1)
                    if nd < dist[rr, cc]:
                        dist[rr, cc] = nd; prev[rr, cc] = r * W + c; heapq.heappush(h, (nd, (rr, cc)))
    camino = [B]
    while camino[-1] != A:
        q = prev[camino[-1]]
        camino.append((q // W, q % W))
    return camino[::-1]


zs = ndi.gaussian_filter(Z, 1.2)
gy, gx = np.gradient(zs, CY, CX)
PEND = np.degrees(np.arctan(np.hypot(gx, gy)))


def rellano(p, z_obj, radio=5, tol=60.0):
    """El punto más llano a la cota z_obj ± tol en `radio` celdas (con una pequeña penalización por distancia)."""
    r0, c0 = p
    best, bp = 1e9, p
    for r in range(r0 - radio, r0 + radio + 1):
        for c in range(c0 - radio, c0 + radio + 1):
            if abs(Z[r, c] - z_obj) < tol:
                v = PEND[r, c] + 0.8 * np.hypot(r - r0, c - c0)
                if v < best:
                    best, bp = v, (r, c)
    return bp


def silla(lat, lon, radio=25):
    """Collado: el punto de la divisoria más bajo cerca de (lat, lon).  Se busca el camino de altura máxima
    mínima entre las dos vertientes (norte y sur) y se toma su punto más alto."""
    R, C = rc(lat, lon)
    sub = zs[R - radio:R + radio + 1, C - radio:C + radio + 1]
    coste = np.exp((sub - sub.min()) / 25.0)
    n = sub.shape[0]
    # camino norte -> sur de mínima altura (la silla es su punto más alto)
    import heapq as hq
    best = None
    dist = np.full(sub.shape, np.inf); prev = {}
    h = []
    for c in range(n):
        dist[0, c] = coste[0, c]; hq.heappush(h, (coste[0, c], (0, c)))
    while h:
        d, (r, c) = hq.heappop(h)
        if r == n - 1:
            best = (r, c); break
        if d > dist[r, c]:
            continue
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if (dr or dc) and 0 <= rr < n and 0 <= cc < n:
                    nd = d + coste[rr, cc]
                    if nd < dist[rr, cc]:
                        dist[rr, cc] = nd; prev[(rr, cc)] = (r, c); hq.heappush(h, (nd, (rr, cc)))
    camino = [best]
    while camino[-1] in prev:
        camino.append(prev[camino[-1]])
    zz = [sub[p] for p in camino]
    k = int(np.argmax(zz))
    r, c = camino[k]
    return R - radio + r, C - radio + c


if __name__ == '__main__':
    CIMA = cima_cerca(28.0969, 86.6603)
    print('cima', round(float(Z[CIMA])), ll(*CIMA), xy(*CIMA))
    NANGPA = silla(28.1078, 86.5881)
    print('Nangpa La', round(float(Z[NANGPA])), f'{PEND[NANGPA]:.0f}°', ll(*NANGPA), xy(*NANGPA))
    # Campo Base Avanzado
    LA, LO = np.meshgrid(LATS, LONS, indexing='ij')
    d = np.hypot((LA - 28.1217) * 111200, (LO - 86.5997) * 98100)
    m = (Z > 5650) & (Z < 5750) & (PEND < 9) & (d < 1200)
    j, i = np.unravel_index(np.argmin(np.where(m, d, np.inf)), Z.shape)
    ABC = (j, i)
    print('ABC', round(float(Z[ABC])), f'{PEND[ABC]:.0f}°', ll(*ABC), xy(*ABC), f'a {d[ABC]:.0f} m de la lectura GPS')
    coste = 1.0 + (PEND / 22.0) ** 4 + 40.0 * (PEND > 42)
    previa = dijkstra(coste, ABC, CIMA)
    zp = np.array([Z[p] for p in previa])
    campos = {}
    for nom, z_obj, tol, radio in (('C1', 6400, 80, 12), ('C2', 7100, 70, 10), ('C3', 7450, 60, 8)):
        k = int(np.argmin(np.abs(zp - z_obj)))
        campos[nom] = rellano(previa[k], z_obj, radio, tol)
        p = campos[nom]
        print(f'{nom}: {int(Z[p])} m, {PEND[p]:.0f}°, {ll(*p)} {xy(*p)}')
    ruta = dijkstra(coste, ABC, campos['C1'])[:-1] + dijkstra(coste, campos['C1'], campos['C2'])[:-1] + \
        dijkstra(coste, campos['C2'], campos['C3'])[:-1] + dijkstra(coste, campos['C3'], CIMA)
    zr = np.array([Z[p] for p in ruta])
    idx = list(range(0, len(ruta), 8)) + [len(ruta) - 1]
    print('RUTA =', [xy(*ruta[k]) for k in idx])
    print('cotas ruta', [int(zr[k]) for k in idx])
    print('pend ruta', [int(PEND[ruta[k]]) for k in idx])
    bar = [ruta[k] for k in range(len(ruta)) if 6550 <= zr[k] <= 6800]
    print('BARRERA =', [(round(ll(*p)[0], 4), round(ll(*p)[1], 4)) for p in bar[::3]])
    np.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'ruta_ll.npy'),
            np.array([ll(*p) for p in ruta]))
