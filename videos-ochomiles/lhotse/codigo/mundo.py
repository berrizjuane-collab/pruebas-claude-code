"""mundo.py — pinceladas clavadas en la montaña: cada trazo es una curva de tres dimensiones sobre el relieve real. Viene de videos-ochomiles/broad-peak/.

Un cuadro normal se pinta mirando desde un sitio. Aquí la cámara se mueve, así que cada pincelada vive en la ladera (sigue la
caída del agua, mide metros y no píxeles) y en cada fotograma se proyecta de nuevo. La montaña gira y el pincel gira con ella.
"""
import cv2
import numpy as np
from numba import njit, prange

import relieve as R
import superficie as S
from base import F32, Ctx, blur, lum, mix, smooth
from pintor import dibuja

c_ = lambda *a: np.array(a, F32)
K = 6                                                      # puntos de cada curva


# ---------------------------------------------------------------- color del terreno, visto desde arriba
#             nieve (sombra, luz)                roca (sombra, luz)              mármol (sombra, luz)             oclusión
LUCES = dict(
    noche=(((13, 18, 38), (66, 84, 126)), ((8, 9, 18), (40, 43, 62)), ((40, 30, 22), (150, 110, 52)), (5, 7, 18)),
    alba=(((44, 56, 92), (150, 164, 192)), ((22, 24, 38), (92, 86, 88)), ((82, 60, 36), (206, 158, 78)), (16, 22, 48)),
    dia=(((86, 106, 146), (247, 240, 224)), ((40, 42, 56), (150, 128, 104)), ((112, 82, 46), (226, 174, 86)), (22, 32, 60)),
    sol=(((66, 80, 118), (250, 226, 176)), ((34, 34, 48), (184, 136, 82)), ((104, 74, 42), (232, 178, 84)), (24, 26, 48)),
    sombra=(((50, 62, 94), (120, 134, 162)), ((20, 22, 34), (74, 72, 82)), ((70, 54, 38), (140, 110, 66)), (12, 16, 36)),
)


def tinta(az, el, luz='dia', seed=5, contraste=1.0, sol=None):
    """mapa de color de la malla fina con el sol (o la luna) en (az, el). sol: mapa 0..1 que sustituye a la luz directa. → color, luz, roca"""
    m = S.malla_viva()
    l = S.luz(m, az, el)
    g = Ctx(S.NX, S.NY, seed)
    z, pe, ni, br, ve = m['z'], m['pend'], m['nieve'], m['brillo'], m['veta']
    nieve, roca, marmol, hondo = LUCES[luz] if isinstance(luz, str) else luz
    di = l['lam'] * (1 - .95 * l['sh']) if sol is None else sol
    lit = smooth(.03, .58, di) ** contraste
    fino, med = g.vnoise(900), g.fbm(200, 3)
    cos = np.clip((z - blur(z, 6.0)) / 8.0, -1, 1)
    # dónde asoma la roca: manda el satélite; la pendiente, el filo de las aristas y las vetas lo matizan
    rs = 1.25 * (1 - ni) + .34 * np.clip(pe - 1.0, -.6, 1.6) + .30 * cos - .55 * br + .22 * np.clip(ve, -1.8, 1.8) + .22 * (.5 - fino) + .10 * (.5 - med)
    # la cresta y la pirámide de la cumbre son roca en la que se agarra la nieve
    rs = rs + .55 * smooth(8180, 8420, z) * smooth(.9, 1.5, pe) + .30 * smooth(130, 20, m['arista']) * smooth(.8, 1.6, pe)
    # el corredor de la cumbre: una lengua de nieve de veinte o treinta metros, encajada entre paredes de roca
    en = smooth(7905, 7990, z)
    co = np.exp(-(m['corr'] / (13.0 + 7.0 * smooth(8300, 7950, z) + 5.0 * (med - .5))) ** 2) * en
    rs = rs + .62 * smooth(15, 30, m['corr']) * smooth(150, 45, m['corr']) * en - 2.2 * co
    ro = np.clip(smooth(.72, 1.16, rs), 0, 1) * smooth(.25, .55, pe)
    lit = np.maximum(lit, co * .82)
    nv = mix(c_(*nieve[0]), c_(*nieve[1]), lit[..., None])
    nv = nv * (.92 + .36 * (l['cie'] - .6) * (1 - lit) + .10 * (fino - .5))[..., None]
    rc = mix(c_(*roca[0]), c_(*roca[1]), lit[..., None]) * (.78 + .44 * fino + .22 * np.clip(br, -.5, .5))[..., None]
    # la Banda Amarilla: capas de mármol; la nieve solo la tapa a trozos. En la cara sur no se pinta: la web la cuenta en la oeste
    ba = m['banda'] * smooth(-40, 60, _al_norte())
    capas = .5 + .5 * np.sin(m['capa'] * 34 + 5.0 * med + 1.6 * fino)
    mm = mix(c_(*marmol[0]), c_(*marmol[1]), np.clip(lit * .80 + .10 + .22 * (capas - .5), 0, 1)[..., None]) * (.84 + .32 * fino)[..., None]
    tapa = np.clip(smooth(.30, .62, .50 * (1 - ni) + .30 * capas + .34 * fino + .16 * ve * .5 + .12 * (pe - .8)), 0, 1)
    C = nv + (rc - nv) * ro[..., None]
    C = C + (mm - C) * (ba * (.30 + .70 * tapa))[..., None]
    ao = l['ao']
    C = C * (1 - .40 * ao)[..., None] + c_(*hondo) * (.34 * ao)[..., None]
    return C.astype(F32), lit.astype(F32), ro.astype(F32)


def _al_norte():
    """metros al norte de la arista Nuptse–Lhotse–Shar: positivo en la cara oeste, negativo en la sur"""
    a = np.array([R.utm(lo, la) for lo, la in ((86.880, 27.9640), (86.8886, 27.9655), (86.900, 27.9620), (86.9100, 27.9600), (86.9180, 27.9593), (86.9230, 27.9588), (86.9262, 27.9608), (86.9323, 27.9611), (86.9435, 27.9586), (86.950, 27.955))])
    X, Y = S.X0 + (np.arange(S.NX) + .5) * S.P, S.Y1 - (np.arange(S.NY) + .5) * S.P
    return (Y[:, None] - np.interp(X, a[:, 0], a[:, 1])[None]).astype(F32)


@njit(parallel=True, fastmath=True, cache=True)
def _bil(a, u, v, o):
    H, W, n = a.shape[0], a.shape[1], a.shape[2]
    for k in prange(len(u)):
        x, y = min(max(u[k], 0.0), W - 1.001), min(max(v[k], 0.0), H - 1.001)
        j, i = int(x), int(y)
        p, q = x - j, y - i
        for c in range(n):
            o[k, c] = (a[i, j, c] * (1 - p) + a[i, j + 1, c] * p) * (1 - q) + (a[i + 1, j, c] * (1 - p) + a[i + 1, j + 1, c] * p) * q


def _muestra(a, x, y):
    """bilineal en coordenadas UTM"""
    u, v = ((x - S.X0) / S.P - 0.5).ravel().astype(F32), ((S.Y1 - y) / S.P - 0.5).ravel().astype(F32)
    b = a.reshape(a.shape[0], a.shape[1], -1)
    o = np.empty((len(u), b.shape[2]), F32)
    _bil(b, u, v, o)
    return o.reshape(np.shape(x) + a.shape[2:])


class Tierra:
    """el relieve grande, el de 5 m. Quien traiga otro más fino (cumbre.Suelo) ofrece lo mismo"""
    P = S.P

    def __init__(self):
        self.m = S.malla_viva()

    def muestra(self, a, x, y):
        return _muestra(a, x, y)

    def altura(self, x, y):
        return _muestra(self.m['z'], x, y).astype(float)

    def fondo(self, ojo, k=2, dmax=60000.0):
        return ojo.fondo(k, dmax)


def siembra(C, niveles, caja, seed=3, tol=95, estrato=None, tierra=None):
    """reparte trazos por el terreno. niveles: [(ancho_m, umbral)] de grueso a fino; caja: (x0, y0, x1, y1) en metros UTM.
    estrato: mapa 0..1; donde vale 1 la pincelada no baja: corre a lo largo de la capa, como la roca"""
    ti = tierra or Tierra()
    m, mu, r = ti.m, ti.muestra, np.random.default_rng(seed)
    out = []
    x0, y0, x1, y1 = caja
    ant = None
    for n, (w, thr) in enumerate(niveles, 1):
        cel = 0.72 * w
        nx, ny = int((x1 - x0) / cel), int((y1 - y0) / cel)
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        x = (x0 + (gx + r.random(gx.shape)) * cel).ravel()
        y = (y0 + (gy + r.random(gy.shape)) * cel).ravel()
        pe = mu(m['pend'], x, y)
        # en las paredes un metro de mapa son varios de ladera: hacen falta más pinceladas
        extra = np.repeat(np.arange(len(x)), 1 + r.poisson(np.clip(np.sqrt(1 + pe * pe) - 1, 0, 4)))
        x, y = x[extra] + r.normal(0, .3 * cel, len(extra)), y[extra] + r.normal(0, .3 * cel, len(extra))
        c = mu(C, x, y)
        if ant is not None:                                # lo fino, solo donde lo grueso se queda corto
            e = np.abs(c - mu(ant, x, y)).mean(1)
            k = e > thr
            x, y, c = x[k], y[k], c[k]
        ant = blur(C, 0.42 * w / ti.P)
        N = len(x)
        # el pincel baja por la ladera; en lo llano se cruza
        es = np.zeros(N, F32) if estrato is None else mu(estrato, x, y)
        L = w * r.uniform(2.6, 5.6, N) * (1.15 if n < 3 else 1.0) * (1 + .9 * es)
        sg = r.choice([-1.0, 1.0], N)
        P = np.empty((N, K, 3), F32)
        px, py, vivo, d = x.copy(), y.copy(), np.ones(N, bool), (L / (K - 1))
        gi = r.normal(0, .16, N)
        for k in range(K):
            P[:, k, 0], P[:, k, 1], P[:, k, 2] = px, py, mu(m['z'], px, py)
            vx, vy, pp = mu(m['vx'], px, py), mu(m['vy'], px, py), mu(m['pend'], px, py)
            t = smooth(0.18, 0.42, pp) * (1 - es)
            ux, uy = vx * t + vy * (1 - t), -(vy * t - vx * (1 - t))      # vy de la malla va hacia abajo en la imagen
            ux, uy = ux * np.cos(gi) - uy * np.sin(gi), ux * np.sin(gi) + uy * np.cos(gi)
            q = d / np.sqrt(1 + (pp * t) ** 2) * sg
            nx_, ny_ = px + ux * q, py + uy * q
            vivo &= np.abs(mu(C, nx_, ny_) - c).sum(1) < tol
            px, py = np.where(vivo, nx_, px), np.where(vivo, ny_, py)
        z = m['z']
        ex = 1.2 * ti.P + (1.0 if ti.P < 2 else 0)
        nor = np.stack([-(mu(z, x + ex, y) - mu(z, x - ex, y)) / (2 * ex), -(mu(z, x, y + ex) - mu(z, x, y - ex)) / (2 * ex), np.ones(N)], -1)
        nor /= np.linalg.norm(nor, axis=1, keepdims=True)
        osc = np.clip(0.40 + lum(c) / 130, 0, 1)[:, None]
        col = np.clip(c + (r.normal(0, 8, (N, 1)) + np.clip(r.normal(0, 4.5, (N, 3)), -7, 7)) * osc, 0, 255)
        out.append(dict(Q=P, w=np.full(N, w, F32) * r.uniform(.85, 1.15, N).astype(F32), col=col.astype(F32), niv=np.full(N, n, np.uint8), nor=nor.astype(F32), sem=r.integers(0, 2 ** 31, N).astype(np.uint32)))
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


# ---------------------------------------------------------------- cámara
class Ojo:
    """cámara libre en metros UTM. mira: punto; hfov en grados; desv: corrimiento del centro (fracción del cuadro)"""

    def __init__(self, W, H, o, mira, hfov, desv=(0.0, 0.0), giro=0.0):
        self.W, self.H, self.f = W, H, W / 2 / np.tan(np.radians(hfov) / 2)
        self.cx, self.cy = W / 2 + desv[0] * W, H / 2 + desv[1] * H
        self.o = np.array(o, float)
        d = np.array(mira, float) - self.o
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        u = np.cross(r, d)
        g = np.radians(giro)
        r, u = r * np.cos(g) + u * np.sin(g), u * np.cos(g) - r * np.sin(g)
        self.M = np.stack([r, u, d], 1)

    def pon(self, P):
        """(…, 3) metros → (…, 2) píxeles y profundidad"""
        d = P - self.o
        d[..., 2] -= (d[..., 0] ** 2 + d[..., 1] ** 2) / (2 * R.R_EF)
        c = d @ self.M
        z = np.maximum(c[..., 2], 1.0)
        return np.stack([self.cx + self.f * c[..., 0] / z, self.cy - self.f * c[..., 1] / z], -1).astype(F32), c[..., 2].astype(F32)

    def fondo(self, k=2, dmax=60000.0):
        """distancia al terreno a 1/k de resolución (0 = cielo)"""
        m, b = S.malla_viva(), R.malla_viva()
        return S._mira(m['z'], b, self.W // k, self.H // k, self.o[0], self.o[1], self.o[2], self.M, self.f / k, self.cx / k, self.cy / k, dmax, m['zmax'])


def visibles(ojo, h, D, k=2, bruma=None, wmin=1.2, wmax=60.0, cerca=50.0, tol=14.0, corta=.05, margen=40):
    """proyecta la siembra y se queda con lo que se ve. → registro listo para pintor.dibuja, de lejos a cerca dentro de cada nivel"""
    P, z = ojo.pon(h['Q'].astype(np.float64))
    c = P.mean(1)
    zc = z.mean(1)
    Hk, Wk = D.shape
    ix, iy = (c[:, 0] / k).astype(int), (c[:, 1] / k).astype(int)
    ok = (zc > cerca) & (z.min(1) > .4 * cerca) & (ix >= -margen) & (iy >= -margen) & (ix < Wk + margen) & (iy < Hk + margen)
    jx, jy = np.clip(ix, 0, Wk - 1), np.clip(iy, 0, Hk - 1)
    d = np.linalg.norm(h['Q'][:, K // 2].astype(np.float64) - ojo.o, axis=1)
    Dm = np.where(D > 0, D, 1e9)
    ok &= d < Dm[jy, jx] * 1.004 + tol
    v = (h['Q'][:, 0].astype(np.float64) - ojo.o)
    ok &= (v * h['nor']).sum(1) < 0.02 * d
    # el pincel gordo no se sale de su silueta: se mide lo que falta hasta el borde
    L = np.log(np.where(D > 0, D, 2e5))
    borde = (np.abs(cv2.Laplacian(L.astype(F32), cv2.CV_32F, ksize=1)) > corta).astype(np.uint8)
    dist = cv2.distanceTransform(1 - borde, cv2.DIST_L2, 3) * k
    i = np.nonzero(ok)[0]
    w = h['w'][i] * ojo.f / zc[i]
    qx, qy = np.clip((P[i][..., 0] / k).astype(int), 0, Wk - 1), np.clip((P[i][..., 1] / k).astype(int), 0, Hk - 1)
    libre = dist[qy, qx].min(1)
    w2 = np.minimum(w, 1.7 * libre + 2.6)
    q = w2 > np.maximum(0.30 * w, wmin)
    i, w2 = i[q], np.minimum(w2[q], wmax)
    col = h['col'][i]
    if bruma is not None:
        col = bruma(col, d[i], h['Q'][i, 0, 2])
    o = np.lexsort((-zc[i], h['niv'][i]))
    i, w2, col = i[o], w2[o], col[o]
    n = len(i)
    seco = np.array([0, .75, .55, .40, .28, .15, .1], F32)[h['niv'][i]]
    return dict(P=P[i].reshape(-1, 2), ini=np.arange(n, dtype=np.int64) * K, cnt=np.full(n, K, np.int32), w0=w2.astype(F32), w1=w2.astype(F32), c0=col.astype(F32), c1=col.astype(F32),
                tipo=np.zeros(n, np.uint8), fase=h['niv'][i], sem=h['sem'][i], seco=seco, masc=np.zeros(n, np.int8), id=i)


# ---------------------------------------------------------------- el cielo: sin distancia, solo dirección
def cielo(ojo, T, pasadas, seed=1, margen=0, largo=None, reg=None, rumbo=None, solo=None, gira=0):
    """pinta T (un cielo del tamaño del cuadro) y clava cada trazo en su dirección. solo: (pasada, máscara): desde esa pasada, solo ahí. → dict con V (dirección), w (ancho en radianes), col…"""
    import motor as MO
    from pintor import SECO, Registro, orientacion, pasada
    H, W = T.shape[:2]
    g = Ctx(W, H, seed)
    reg = np.zeros((H, W), np.uint8) if reg is None else reg
    C = np.repeat(np.repeat(blur(T, 10 * g.U), 2, 0), 2, 1).astype(F32)
    th = orientacion(g, T, reg, rumbo)
    if gira:                                                                   # de la nube a la diagonal se pasa girando la muñeca, no de golpe
        th = .5 * np.arctan2(blur(np.sin(2 * th), gira), blur(np.cos(2 * th), gira)).astype(F32)
    o = []
    for k, (w, tol, thr) in enumerate(pasadas, 1):
        p = pasada(g, C, 2, T, reg, th, w, tol, thr, None, solo[1] if solo and k >= solo[0] else None, largo)
        if p is None:
            continue
        r = Registro()
        r.anade(p['P'], p['cnt'], p['w'], p['w'], p['col'], p['col'], 0, k, p['sem'], SECO[k], 0)
        r = r.junta()
        dibuja(C, r, 0, len(r['cnt']), MO.diente() if (H, W) == (MO.H, MO.W) else g.vnoise(400), 2, g.U)
        o.append(r)
    r = MO.junta(*o)
    d = np.stack([(r['P'][:, 0] - ojo.cx) / ojo.f, (ojo.cy - r['P'][:, 1]) / ojo.f, np.ones(len(r['P']))], -1)
    r['V'] = (d @ ojo.M.T).astype(F32)
    r['f'] = float(ojo.f)
    return r


def pon_cielo(ojo, r):
    """el cielo clavado, visto por otra cámara"""
    c = r['V'].astype(np.float64) @ ojo.M
    z = np.maximum(c[:, 2], .05)
    k = ojo.f / r['f']
    o = {a: b for a, b in r.items() if a not in ('V', 'f')}
    o['P'] = np.stack([ojo.cx + ojo.f * c[:, 0] / z, ojo.cy - ojo.f * c[:, 1] / z], -1).astype(F32)
    o['w0'], o['w1'] = r['w0'] * k, r['w1'] * k
    return o
