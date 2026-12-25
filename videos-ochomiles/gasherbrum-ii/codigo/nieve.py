"""nieve.py — la nieve de cerca: la cresta de la cima y el glaciar. Una altura cualquiera, su luz y sus canales de viento, listos para pintar."""
import cv2
import numpy as np

import raster as RA
from base import F32, blur, mix, smooth

c_ = lambda *a: np.array(a, F32)


def nieve(cam, altura, caja, paso, sol, luz, sombra, viento=(1.0, .25), seed=3, surco=1.0, talla=1.0):
    """→ T, rumbo del pincel, máscara. sol: hacia dónde viaja la luz. caja: x0, x1, z0, z1"""
    x0, x1, z0, z1 = caja
    x, z = np.arange(x0, x1, paso), np.arange(z0, z1, paso)
    X, Z = np.meshgrid(x, z)
    Y = altura(X, Z)
    r = np.random.default_rng(seed)
    # el viento labra la nieve en lomos alargados
    n = r.standard_normal(X.shape).astype(F32)
    a = np.arctan2(viento[1], viento[0])
    M = lambda L, s: _estira(n, a, L * talla / paso, s * talla / paso)
    sa = .55 * M(.55, .055) + .35 * M(.24, .024) + .25 * M(1.6, .20)
    h = Y + .0135 * surco * sa
    V = np.stack([X, h, Z], -1).reshape(-1, 3).astype(F32)
    H, W = X.shape
    i, j = np.meshgrid(np.arange(H - 1), np.arange(W - 1), indexing='ij')
    q = (i * W + j).ravel()
    F = np.concatenate([np.stack([q, q + W, q + 1], 1), np.stack([q + 1, q + W, q + W + 1], 1)]).astype(np.int32)
    D, T_ = RA.traza(cam, V, F)
    m = T_ >= 0
    gz, gx = np.gradient(h, paso)
    N = np.stack([-gx, np.ones_like(gx), -gz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    I, J = np.nonzero(m)
    t_, b = RA.baricentros(cam, V, F, T_, np.stack([I, J], -1))
    P = (b[..., None] * V[F[t_]]).sum(1)
    u, v = ((P[:, 0] - x0) / paso).astype(F32), ((P[:, 2] - z0) / paso).astype(F32)
    s = -np.asarray(sol, float) / np.linalg.norm(sol)
    la = np.clip(N @ s, 0, 1).astype(F32)
    g = lambda A: _lee(A, u, v)
    lam, sas = g(la), g(sa)
    lit = smooth(.10, .78, lam)[:, None]
    # la nieve no es blanca: hueso al sol, azul a la sombra, y en los surcos se junta el frío
    C = mix(c_(*sombra) * (1 + .10 * np.clip(sas, -1.5, 1.5))[:, None], c_(*luz) * (1 + .045 * np.clip(sas, -1.5, 1.5))[:, None], lit)
    T = np.zeros((cam.H, cam.W, 3), F32)
    T[I, J] = np.clip(C, 0, 255)
    # el pincel sigue el viento, visto desde aquí
    d = np.array((viento[0], 0, viento[1]))
    gX, gZ = g(gx), g(gz)
    d3 = np.stack([np.full(len(I), d[0]), d[0] * blur_(gX) + d[2] * blur_(gZ), np.full(len(I), d[2])], 1) @ cam.M
    q3 = np.stack([(J - cam.cx) / cam.f, (cam.cy - I) / cam.f], 1)
    ru = np.full((cam.H, cam.W), np.nan, F32)
    ru[I, J] = np.arctan2(-(d3[:, 1] - q3[:, 1] * d3[:, 2]), d3[:, 0] - q3[:, 0] * d3[:, 2])
    return T, ru, m, D


blur_ = lambda a: a


def _lee(A, u, v):
    """lectura bilineal en puntos sueltos"""
    H, W = A.shape
    x, y = np.clip(u, 0, W - 1.001), np.clip(v, 0, H - 1.001)
    i, j = y.astype(np.int64), x.astype(np.int64)
    a, b = (x - j).astype(F32), (y - i).astype(F32)
    return ((A[i, j] * (1 - a) + A[i, j + 1] * a) * (1 - b) + (A[i + 1, j] * (1 - a) + A[i + 1, j + 1] * a) * b).astype(F32)


def _estira(n, a, L, s):
    """ruido alargado: L a lo largo de a, s a lo ancho (en celdas)"""
    H, W = n.shape
    c = (W / 2, H / 2)
    d = int(np.hypot(H, W)) + 4
    M = cv2.getRotationMatrix2D(c, np.degrees(a), 1.0)
    M[:, 2] += (d / 2 - c[0], d / 2 - c[1])
    q = cv2.GaussianBlur(cv2.warpAffine(n, M, (d, d), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), (0, 0), sigmaX=max(L, .5), sigmaY=max(s, .5))
    q = cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return q / (q.std() + 1e-9)
