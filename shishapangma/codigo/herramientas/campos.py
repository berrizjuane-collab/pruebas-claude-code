"""Rasgos de la ruta normal (cara noroeste y arista norte) medidos sobre el GLO-30.  De aquí salen CAMPOS,
RUTA y ARISTA_CIMERA de escenas.py y la cascada de sombreado.py:

  * ruta = camino de coste mínimo del Campo Base Avanzado a la cima central que prefiere las pendientes
    suaves (el glaciar Yebokangjal, la pala de nieve, las rampas de la cara noroeste) y castiga las
    paredes de más de ~35°: es la línea por la que suben las expediciones;
  * campos = puntos de la ruta a las cotas habituales (C1 ~6 400 m, C2 ~7 000 m, C3 ~7 400 m), corridos
    hasta el rellano más cercano (pendiente mínima en 150 m a la redonda, sin salirse de la cota ±60 m);
  * Campo Base Avanzado = el rellano (< 9°) a 5 560-5 660 m más cercano a la lengua del glaciar;
  * arista cimera = crestería de la cima central a la principal;
  * cascada = el tramo de la ruta entre 5 800 y 6 300 m (campo de seracs del glaciar).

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

Z, LONS, LATS = dem.mosaico('glo30', 85.70, 28.33, 85.86, 28.52)
H, W = Z.shape
CY = 30.87
CX = 30.87 * np.cos(np.radians(28.4))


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


if __name__ == '__main__':
    PRI = cima_cerca(28.3519, 85.7825)
    CEN = cima_cerca(28.3556, 85.7778)
    print('principal', round(float(Z[PRI])), ll(*PRI), xy(*PRI), '  central', round(float(Z[CEN])), ll(*CEN), xy(*CEN))
    # Campo Base Avanzado
    LA, LO = np.meshgrid(LATS, LONS, indexing='ij')
    d = np.hypot((LA - 28.437) * 111200, (LO - 85.775) * 97800)
    m = (Z > 5560) & (Z < 5660) & (PEND < 9) & (d < 2500)
    j, i = np.unravel_index(np.argmin(np.where(m, d, np.inf)), Z.shape)
    ABC = (j, i)
    print('ABC', round(float(Z[ABC])), ll(*ABC), xy(*ABC))
    # ruta de coste mínimo: suave en el glaciar, cara en las paredes (hasta la arista norte)
    coste = 1.0 + (PEND / 22.0) ** 4 + 40.0 * (PEND > 42)
    previa = dijkstra(coste, ABC, CEN)
    zp = np.array([Z[p] for p in previa])
    campos = {}
    # C1: la repisa de la pala (la más llana a 6 300-6 500 m en 1.2 km); C2: rellano a ~7 000 m junto a la
    # ruta; C3: el hombro de la arista norte a ~7 420 m, al pie del resalte final
    for nom, z_obj, tol, radio in (('C1', 6400, 100, 40), ('C2', 7000, 60, 5), ('C3', 7420, 60, 25)):
        k = int(np.argmin(np.abs(zp - z_obj)))
        campos[nom] = rellano(previa[k], z_obj, radio, tol)
        p = campos[nom]
        print(f'{nom}: {int(Z[p])} m, {PEND[p]:.0f}°, {ll(*p)} {xy(*p)}')
    # la ruta pasa por los campos; del C3 a la cima central sigue la arista norte (crestería)
    rel = zs - ndi.gaussian_filter(zs, 6)
    ca = np.exp(-np.clip(rel, -60, 60) / 12.0) + 0.05
    ruta = dijkstra(coste, ABC, campos['C1'])[:-1] + dijkstra(coste, campos['C1'], campos['C2'])[:-1] + \
        dijkstra(coste, campos['C2'], campos['C3'])[:-1] + dijkstra(ca, campos['C3'], CEN)
    zr = np.array([Z[p] for p in ruta])
    idx = list(range(0, len(ruta), 10)) + [len(ruta) - 1]
    print('RUTA =', [xy(*ruta[k]) for k in idx])
    print('cotas ruta', [int(zr[k]) for k in idx])
    cas = [ruta[k] for k in range(len(ruta)) if 5800 <= zr[k] <= 6300][::8]
    print('CASCADA =', [(round(ll(*p)[0], 4), round(ll(*p)[1], 4)) for p in cas])
    # arista cimera
    ar = dijkstra(ca, CEN, PRI)
    print('ARISTA_CIMERA =', [xy(*p) for p in ar[::3]] + [xy(*ar[-1])], ' cotas', [int(Z[p]) for p in ar[::3]])
