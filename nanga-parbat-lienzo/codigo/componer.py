"""componer.py — junta el render de Cycles con el aire: rayo de sol, polvo y vapor; y lo revela.

    python3 componer.py base salida.png [exposición] [--sin-aire]     (base.exr, base_z.exr y base_aux.npz)
"""
import sys

import cv2
import numpy as np

import haz
import vapor
from base import F32, blur, smooth
from revelado import guarda, lee_exr, revela

SOL_RGB = np.array((1.0, 0.80, 0.56), F32)


def _detras(z, cerca):
    """profundidad de lo que tapa el primer término, rellenada desde los bordes hacia dentro"""
    v = (~cerca).astype(F32)
    out, falta = np.where(cerca, 0, z).astype(F32), cerca.copy()
    s = 6.0
    while falta.any() and s < 900:
        p = blur(v, s)
        q = falta & (p > 0.05)
        out[q] = (blur(np.where(cerca, 0, z).astype(F32), s) / np.maximum(p, 1e-4))[q]
        falta &= ~q
        s *= 2.2
    out[falta] = np.median(z[~cerca]) if (~cerca).any() else 5.0
    return out


def _alfa(cam, z, zc, n=5):
    """cobertura del primer término tal como la ve la lente: cada capa, con su círculo de confusión"""
    a = np.ones(z.shape, F32)
    b = np.linspace(max(0.15, float(z.min())), zc, n + 1)
    for i in range(n):
        m = ((z >= b[i] - (1e-3 if i == 0 else 0)) & (z < b[i + 1])).astype(F32)
        if m.any():
            a *= 1 - blur(m, max(0.5, float(cam.coc(np.array(0.5 * (b[i] + b[i + 1])))) * 0.25))
    return 1 - a


def haz_con_lente(cam, z, f_rayo):
    """el rayo se recorta contra lo cercano con el mismo desenfoque que la lente pone en esos objetos"""
    z = np.minimum(z, 12.0)                               # el cielo está a 10¹⁰ m y difuminarlo rompe la aritmética
    zc = 0.66 * cam.foco
    cerca = z < zc
    if cerca.mean() < 0.002:
        return f_rayo(z)
    al = _alfa(cam, z, zc)
    return f_rayo(_detras(z, cerca)) * (1 - al) + f_rayo(np.minimum(z, zc).astype(F32)) * al


def aire(base, t=0.0, k_haz=1.0, k_polvo=1.0, k_vapor=1.0, vap=None):
    """→ imagen lineal con el aire puesto"""
    x = lee_exr(base + '.exr')['rgb'].astype(F32)
    z = lee_exr(base + '_z.exr')['z'].astype(F32)
    a = np.load(base + '_aux.npz', allow_pickle=True)
    cam = haz.Camara.de(a['cam'].item())
    s, P, C = a['sol'], a['paños'], a['cajas']
    ram = haz.ramas_de(a['ramas'].item() if 'ramas' in a else None)
    k = max(1, cam.W // 960)
    g3 = haz.ruido3()
    r = haz_con_lente(cam, z, lambda q: haz.rayo(cam, q, s, P, C, ram, k=k, t=t, g3=g3))
    f = haz.fase(cam, s)
    # el aire iluminado suma luz y, muy poco, vela lo de detrás
    L = (0.190 * k_haz * r * f)[..., None] * SOL_RGB
    x = x * np.exp(-0.018 * k_haz * r)[..., None] + L
    p = haz.polvo(cam, z, s, P, C, ram, t=t, brillo=k_polvo)
    x = x + (7.5 * p * f)[..., None] * SOL_RGB
    if k_vapor:
        d = vapor.simula(1)[0] if vap is None else vap
        m = vapor.pon(cam, z, a['chai'], d)
        # luz que recibe el vapor: la del sol donde le da, y un resto de cielo
        b = np.asarray(a['chai'], float)
        h = np.linspace(0.02, 0.5, 12)
        v = haz._ve(b + np.c_[0 * h, 0 * h, h], s, P, C, *ram)
        yy = cam.proyecta(b + np.c_[0 * h, 0 * h, h])[1]
        sol = np.interp(np.arange(cam.H), yy[::-1], v[::-1]).astype(F32)[:, None]
        al = 1 - np.exp(-3.2 * k_vapor * m)
        lz = (1.15 * sol * np.minimum(f, 3))[..., None] * SOL_RGB + 0.10 * np.array((0.85, 0.95, 1.1), F32)
        x = x * (1 - 0.35 * al)[..., None] + lz * al[..., None]
    return x, cam, z


if __name__ == '__main__':
    base, out = sys.argv[1], sys.argv[2]
    ex = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    x, cam, z = aire(base)
    assert np.isfinite(x).all(), 'hay píxeles que no son números'
    guarda(revela(x, ex, contraste=1.22, satura=1.14, halos=0.09, granof=0.008), out)
