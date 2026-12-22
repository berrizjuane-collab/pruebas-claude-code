"""exterior.py — lo que se ve de verdad por la ventana: el mismo Nanga Parbat, sin pintar.

Misma posición, mismo relieve, mismo sol y mismos árboles que el cuadro, pero con óptica en vez de pincel: reflectancia
medida por Sentinel-2, sol y cielo en unidades lineales (HDR), calima por distancia. Se guarda en lineal para que Cycles
lo desenfoque con la lente.

    python3 exterior.py [alto_px] [campo_horizontal_en_grados]   → cache/exterior.npz
"""
import os
import sys
import time

import cv2
import numpy as np

import datos
import primer_plano as pp
import terreno
from base import F32, Ctx, blur, mix, ruido1d, smooth
from objetivo import ALZA, AZ, HFOV, V_OJO, _luz_malla, cresta_lejana
from pintor import Registro, dibuja

SOL = np.array((1.42, 1.18, 0.86), F32)          # irradiancia relativa del sol bajo (nieve al sol ≈ 1)
CIELO = np.array((0.19, 0.28, 0.45), F32)        # luz del cielo en las sombras
AIRE = np.array((0.36, 0.48, 0.70), F32)         # color de la calima
BETA = np.array((0.0095, 0.0145, 0.0255), F32)      # extinción por km


def lineal(c):
    c = np.asarray(c, F32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(F32)


class _E:
    pass


def vista_real(H=1440, hfov=100.0, seed=8126, log=print):
    f = (H * 1.5 / 2) / np.tan(np.radians(HFOV) / 2)          # misma focal que un cuadro 3:2 de este alto
    W = int(2 * f * np.tan(np.radians(hfov) / 2))
    k = H * 1.5 / W
    u_cuadro = lambda u: (u - 0.5) / k + 0.5
    ctx = Ctx(W, H, seed + 5)
    ctx.U = float(np.sqrt(1.5 * H * H)) / 1946.0
    q = W / (H * 1.5)                                         # para que el ruido tenga la escala del cuadro
    fb = lambda fr, o=4, **kw: ctx.fbm(float(fr * q ** 0.5), o, **kw)
    m = terreno.mallas()
    lz = _luz_malla(m)
    V = terreno.Vista(W, H, AZ, hfov, V_OJO, alza=ALZA, malla=m)
    d, km = V.dist, V.dist / 1000.0
    u, v = ctx.uv()
    uc = u_cuadro(u)
    log(f'  relieve {W}×{H}')
    g = lambda key, src=lz: V.muestra(src[key])
    lam, sh, pend, ao, ao2 = g('lam'), g('sh'), g('pend'), g('ao'), g('ao2')
    z, nieve, ndvi, refl = V.muestra(m['z']), V.muestra(m['nieve']), V.muestra(m['ndvi']), V.muestra(m['rgb'])
    ls = refl.mean(-1)
    det, fino = V.muestra(m['roca_det']), fb(150, 2)
    # nieve o roca, con la misma regla que el cuadro
    alt = smooth(4300, 5200, z)
    rs = (0.60 * pend + 0.95 * np.clip((0.80 - ls) / 0.42, 0, 1) - 2.4 * g('ls_loc') + 0.40 * (fb(9, 3) - 0.5) + 0.95 * (0.52 - det)
          + 0.40 * (g('estratos') - 0.5) + 0.30 * (fino - 0.5))
    roca = np.maximum(smooth(1.14, 1.58, rs) * alt + (1 - alt) * (1 - nieve), (1 - nieve) * smooth(0.2, 0.7, 1 - nieve))
    roca = np.clip(roca * (1 - 0.8 * smooth(0.55, 0.30, pend) * alt), 0, 1)[..., None]
    piedra = np.array((0.205, 0.170, 0.145), F32) * (0.62 + 0.76 * fino)[..., None]
    alta = np.array((0.86, 0.87, 0.88), F32) * (1 - roca) + piedra * roca
    baja = np.clip(refl * 1.05, 0.012, 0.9) * (0.75 + 0.5 * fino)[..., None]
    A = baja + (alta - baja) * np.maximum(alt, nieve)[..., None]
    sol = np.clip(lam, 0, 1) * (1 - 0.94 * sh)
    amb = np.clip(1 - 0.55 * ao - 0.30 * ao2, 0.2, 1)
    L = A * (sol[..., None] * SOL + amb[..., None] * CIELO)
    # calima: más densa en el valle y hacia el sol
    dens = 1 + 1.1 * smooth(4200, 2600, z)
    tr = np.exp(-BETA * (km * dens)[..., None])
    haciasol = smooth(0.75, -0.55, uc)[..., None]
    aire = AIRE * (1 + 0.42 * haciasol * np.array((1.35, 1.1, 0.8), F32))
    L = L * tr + aire * (1 - tr)
    # --- cielo
    el = np.degrees(np.arctan((V.cy - v * H) / V.f))
    t = smooth(6, 34, el)[..., None]
    S = mix(np.array((0.335, 0.470, 0.690), F32), np.array((0.080, 0.170, 0.410), F32), smooth(3, 30, el)[..., None]) * (1 + 0.40 * haciasol * (1 - 0.6 * t))
    ci = smooth(0.52, 0.86, fb(2.0, 5, sx=0.5, sy=2.2)) * 0.30
    S = S + (np.array((1.0, 0.97, 0.94), F32) - S) * ci[..., None]
    L = np.where((d > 0)[..., None], L, S)
    # --- niebla del valle
    v_n = 0.584 + 0.022 * (ruido1d(np.clip(uc[0], 0, 1), 4, 77) - 0.5)
    b = smooth(0.34, 0.66, fb(3, 4, sx=0.45, sy=1.6)) * smooth(0.045, 0, np.abs(v - v_n[None, :])) * smooth(3300, 5200, d) * (d > 0)
    L = L + (np.array((0.80, 0.82, 0.86), F32) - L) * (0.55 * b)[..., None]
    # --- árboles: el mismo bosque; se pinta sobre negro y sobre blanco para sacar su transparencia
    e = _E()
    e.ctx, e.V, e.m, e.lz, e.u_cuadro = ctx, V, m, lz, u_cuadro
    rng = np.random.default_rng(seed + 6)
    bl = [pp.bosque(e, rng)[0]]
    W0 = H * 1.5
    extra = [(-0.10, 0.93, 0.62), (-0.17, 0.90, 0.44), (-0.26, 0.95, 0.78), (-0.33, 0.89, 0.40), (-0.42, 0.92, 0.55), (-0.52, 0.94, 0.70),
             (1.09, 0.93, 0.62), (1.17, 0.90, 0.46), (1.24, 0.96, 0.82), (1.33, 0.90, 0.42), (1.42, 0.93, 0.66), (1.55, 0.92, 0.58)]
    r2 = np.random.default_rng(77)
    lista = [p for p in pp.PINOS] + [(a, b_, c, 0.24, r2.uniform(0.125, 0.155), r2.normal(0, 0.008), r2.random()) for a, b_, c in extra]
    for (a, vp, h, copa, an, inc, ab) in sorted(lista, key=lambda p: p[1]):
        hp = h * H
        bl.append(pp.pino(rng, ctx.U, ((a - 0.5) * k + 0.5) * W, vp * H, hp, vp * H, niveles=int(np.clip(14 + hp / ctx.U / 38, 16, 40)), ramas=10,
                          densidad=float(np.clip(hp / ctx.U / 900, 0.55, 1)), copa=copa, ancho=an, incl=inc, abierto=ab))
    # --- el prado, delante del bosque y detrás de los pinos
    vl = cresta_lejana(np.clip(uc[0], -0.05, 1.05))
    s = np.clip((v - vl[None, :]) / (1 - vl[None, :]), 0, 1)
    hierba = mix(np.array((0.150, 0.205, 0.060), F32), np.array((0.060, 0.105, 0.028), F32), (s ** 0.6)[..., None])
    hierba = hierba * (0.55 + 0.9 * fb(24, 4, sx=0.5, sy=1.6))[..., None] * (0.75 + 0.5 * fb(3.2, 3))[..., None]
    so = np.zeros((H, W), F32)
    kk = v > 0.80
    so[kk] = pp.sombra_arboles(((u[kk] - 0.5) / k + 0.5) * W0, v[kk] * H, W0, H)
    so = blur(so, 3 * ctx.U)
    pr = hierba * ((1 - 0.85 * so)[..., None] * SOL * 0.95 + CIELO)
    flor = (ctx.rng.random((H, W)) < 0.010 * smooth(0.05, 0.5, s)).astype(F32)
    pr = pr + blur(flor, 0.8 * ctx.U)[..., None] * 1.6 * (1 - 0.8 * so)[..., None]
    al = np.clip((v - vl[None, :]) * H + 0.5, 0, 1)[..., None]
    z0 = ctx.normal(1.0)
    diente = (z0 / z0.std()).astype(F32)

    def capa(lista_):
        r = pp.junta(lista_, 7)
        o = np.argsort(r['clave'], kind='stable')
        r = pp.ordena(r, o)
        R = Registro()
        R.anade(pp.aplana(r), r['cnt'], r['w0'], r['w1'], r['c0'], r['c1'], r['tipo'], 1, rng.integers(0, 2 ** 31, len(r['cnt'])), r['seco'] * 0.4, 0)
        j = R.junta()
        n, bco = np.zeros((H, W, 3), F32), np.full((H, W, 3), 255.0, F32)
        dibuja(n, j, 0, len(R), diente, 1, ctx.U)
        dibuja(bco, j, 0, len(R), diente, 1, ctx.U)
        a_ = np.clip(1 - (bco - n).mean(-1) / 255.0, 0, 1)[..., None]
        return lineal(np.clip(n / np.maximum(a_, 0.05), 0, 255)), a_
    ca, aa = capa(bl[:1])
    ca = ca * np.array((0.40, 0.46, 0.36), F32)
    L = L + (ca - L) * aa
    L = L + (pr - L) * al
    cb, ab_ = capa(bl[1:])
    L = L + (cb * np.array((0.42, 0.47, 0.36), F32) - L) * ab_
    log('  árboles y prado')
    return dict(L=np.clip(L, 0, 4).astype(np.float16), f=V.f, cx=V.cx, cy=V.cy, az=AZ, W=W, H=H)


def cuadro_ventana():
    f = os.path.join(datos.CACHE, 'exterior.npz')
    d = np.load(f)
    return {k: d[k] for k in d.files}


if __name__ == '__main__':
    t0 = time.time()
    H = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
    r = vista_real(H, float(sys.argv[2]) if len(sys.argv) > 2 else 100.0)
    np.savez(os.path.join(datos.CACHE, 'exterior.npz'), **r)
    print(f'{time.time() - t0:.0f} s', r['L'].shape)
    if len(sys.argv) > 3:
        from PIL import Image
        L = np.asarray(r['L'], F32)
        x = np.clip(L * 0.9, 0, None)
        x = 1 - np.exp(-1.35 * x)
        x = np.clip(x, 0, 1) ** (1 / 2.2)
        Image.fromarray((x * 255).astype(np.uint8)).resize((r['W'] // 3, r['H'] // 3), Image.LANCZOS).save(sys.argv[3])
