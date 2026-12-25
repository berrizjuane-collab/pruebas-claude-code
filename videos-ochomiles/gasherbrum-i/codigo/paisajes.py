"""paisajes.py — el material de la montaña: roca, nieve, hierba y luz sobre el relieve real."""
import numpy as np

import superficie as S
from base import F32, blur, mix, smooth

CIELO, NUBE, MONTANA, ROCA, LEJANO, CERCANO = range(6)
c_ = lambda *a: np.array(a, F32)


def material(ctx, v, az, el, nieve, roca, verde, umbral=(0.10, 0.52), roca_u=(1.05, 1.34), mota=0.40, alba=None, veta=0.30):
    """color del relieve visto por la cámara v con el sol en (az, el). nieve, roca, verde: (sombra, luz)
    alba: (z0, z1) por debajo de z0 el sol todavía no ha llegado; veta: cuánto rompe la caída el borde entre nieve y roca"""
    m, l = v.m, S.luz(v.m, az, el)
    g = v.muestra
    sh = g(l['sh'])
    luz = np.where(v.dentro, g(l['lam']) * (1 - 0.92 * sh), v.lejos(az, el))
    if alba:
        luz = luz * smooth(alba[0], alba[1], v.z + 420 * (ctx.fbm(5, 4) - 0.5))
    lit = smooth(umbral[0], umbral[1], luz)
    z, pe, ni, br, vi, nd = v.z, g(m['pend'], 0.6), g(m['nieve'], 0), g(m['brillo']), g(m['vis'], .3), g(m['ndvi'])
    ni = np.where(v.dentro, ni, smooth(4900, 5600, z))
    fino, med = ctx.vnoise(170), ctx.fbm(40, 3)
    cerca = smooth(30000, 9000, v.D)
    # roca: la que ve el satélite, más las paredes donde la nieve no se agarra
    # las costillas salientes asoman; en los canales se queda la nieve
    cos = np.clip(g(m['z'] - blur(m['z'], 5.0)) / 11.0, -1, 1)
    rs = 0.60 * pe + 0.27 * cos + 0.10 * (0.5 - med) + 0.24 * (0.5 - fino) - 1.1 * br + 0.45 * (1 - smooth(0.35, 0.9, vi)) + 0.25 * smooth(6200, 5000, z)
    ve = g(m['veta'])
    rs = rs + veta * 0.55 * np.clip(ve, -1.8, 1.8)
    ro = np.clip(np.maximum(smooth(*roca_u, rs), smooth(0.35, 0.65, 1 - ni + veta * 0.62 * ve * smooth(0.02, 0.2, ni) * smooth(0.98, 0.8, ni))) * (1 - 0.75 * smooth(0.55, 0.30, pe) * ni), 0, 1)
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None])
    # la nieve en sombra recibe el cielo: más clara cuanto más cielo ve
    nv = nv * (0.90 + 0.16 * (g(l['cie'], .8) - 0.6) / 0.4 * (1 - lit))[..., None]
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (0.94 - 0.5 * mota + mota * fino + 0.30 * np.clip(br, -.5, .5) + 0.12)[..., None]
    vg = mix(c_(*verde[0]), c_(*verde[1]), lit[..., None]) * (1.0 - 0.5 * mota + mota * fino)[..., None]
    pasto = smooth(5000, 4300, z) * smooth(1.25, 0.7, pe)
    rc = rc + (vg - rc) * (pasto * 0.85)[..., None]
    C = nv + (rc - nv) * ro[..., None]
    # el sol recién salido: rosa donde roza, crema donde pega de lleno
    C = C * (1 - (1 - c_(1.0, 0.86, 0.80)) * (smooth(0.0, 0.35, lit) * smooth(1.0, 0.45, lit))[..., None])
    ao = g(l['ao'])
    C = C * (1 - 0.42 * ao)[..., None] + c_(20, 26, 58) * (0.30 * ao)[..., None]
    return C, lit, ro, cerca
