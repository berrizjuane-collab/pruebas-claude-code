"""pintor.py — el pintor de trazos que además graba lo que hace.

Cada trazo queda registrado (recorrido, ancho, color, cerdas, pasada) en el orden exacto en que se
pintó. El cuadro final no es más que ese registro reproducido hasta el final; el video es el mismo
registro reproducido despacio. Por eso el último fotograma del video y la ilustración coinciden.

El trazo se dibuja como lo haría un pincel seco: tres cerdas marcadas (±0,40·w, ancho 0,17·w, ±16),
cerdas finas, extremos deshilachados y menos pintura al final del recorrido, donde el color solo agarra
en las crestas del grano del lienzo.
"""
import numpy as np
from numba import njit, prange

from base import F32, blur, lum

#            cielo  nube  montaña  roca  lejano cercano
LARGO = np.array([8.0, 3.0, 4.5, 4.0, 4.0, 4.0], F32)
RUMBO = np.array([-0.30, 0.0, np.pi / 2, 0.5, -0.12, -0.12], F32)
SECO = {1: 0.95, 2: 0.80, 3: 0.55, 4: 0.30, 5: 0.12, 7: 0.25}

PINCEL, PLANO, HEBRA, GOMA = 0, 1, 2, 3  # tipos de trazo. GOMA no pone color: levanta la pintura y deja ver lo que hay en el lienzo B

_TAB = np.random.default_rng(20210709).random(65536).astype(F32)


# ---------------------------------------------------------------- registro
class Registro:
    """lista de trazos en orden. Los recorridos van en píxeles del cuadro final (sin SS)."""
    CAMPOS = ('ini', 'cnt', 'w0', 'w1', 'c0', 'c1', 'tipo', 'fase', 'sem', 'seco', 'masc')

    def __init__(self):
        self.P, self.bloques, self.np = [], [], 0

    def anade(self, P, cnt, w0, w1, c0, c1, tipo, fase, sem, seco=0.0, masc=0):
        """P: (total_puntos, 2) concatenados; cnt: puntos por trazo; el resto, por trazo o constante"""
        n = len(cnt)
        if n == 0:
            return
        esc = lambda x, t: np.broadcast_to(np.asarray(x, t), (n,)).copy()
        col = lambda c: np.broadcast_to(np.asarray(c, F32), (n, 3)).copy()
        cnt = np.asarray(cnt, np.int32)
        ini = self.np + np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int64)
        self.P.append(np.asarray(P, F32).reshape(-1, 2))
        self.np += int(cnt.sum())
        self.bloques.append(dict(ini=ini, cnt=cnt, w0=esc(w0, F32), w1=esc(w1, F32), c0=col(c0), c1=col(c1),
                                 tipo=esc(tipo, np.uint8), fase=esc(fase, np.uint8), sem=esc(sem, np.uint32),
                                 seco=esc(seco, F32), masc=esc(masc, np.int8)))

    def junta(self):
        d = {k: np.concatenate([b[k] for b in self.bloques]) for k in self.CAMPOS}
        d['P'] = np.concatenate(self.P)
        return d

    def __len__(self):
        return sum(len(b['cnt']) for b in self.bloques)


# ---------------------------------------------------------------- dibujo
@njit(fastmath=True, inline='always')
def _ss(a, b, x):
    t = (x - a) / (b - a)
    if t < 0:
        t = 0.0
    elif t > 1:
        t = 1.0
    return t * t * (3 - 2 * t)


@njit(fastmath=True, inline='always')
def _r(tab, k):
    return tab[k & 65535]


@njit(fastmath=True)
def _trazo(C, B, M, G, diente, tab, P, w0, w1, c0, c1, tipo, sem, seco, masc, SS, U, p, y0b, y1b, dm, ar, la, lo, hi, cd):
    """dibuja un trazo (o su fracción p) dentro de la franja [y0b, y1b) del lienzo"""
    H, W = C.shape[0], C.shape[1]
    n = P.shape[0]
    rmax = 0.5 * SS * max(w0, w1)
    if rmax < 0.42:
        rmax = 0.42
    L = 0.0
    x0 = x1 = P[0, 0] * SS
    y0 = y1 = P[0, 1] * SS
    for k in range(1, n):
        ax, ay, bx, by = P[k - 1, 0] * SS, P[k - 1, 1] * SS, P[k, 0] * SS, P[k, 1] * SS
        L += ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        x0, x1, y0, y1 = min(x0, bx), max(x1, bx), min(y0, by), max(y1, by)
    m = rmax + 1.02                              # más allá no hay cobertura
    X0, X1 = max(0, int(x0 - m)), min(W, int(x1 + m) + 2)
    Y0, Y1 = max(y0b, int(y0 - m)), min(y1b, int(y1 + m) + 2)
    if X1 <= X0 or Y1 <= Y0:
        return
    bw, bh = X1 - X0, Y1 - Y0
    if bw > dm.shape[1]:
        bw = dm.shape[1]
        X1 = X0 + bw
    for i in range(bh):                          # de cada fila solo se visita lo que toca el trazo: [lo, hi)
        lo[i], hi[i] = 0, 0
    # distancia al recorrido, longitud de arco y desplazamiento lateral con signo
    s0 = 0.0
    if n == 1:
        cx, cy = P[0, 0] * SS, P[0, 1] * SS
        for i in range(bh):
            dy = Y0 + i + 0.5 - cy
            for j in range(bw):
                dx = X0 + j + 0.5 - cx
                dm[i, j] = dx * dx + dy * dy
                ar[i, j] = 0.0
                la[i, j] = dy
            lo[i], hi[i] = 0, bw
    for k in range(1, n):
        ax, ay, bx, by = P[k - 1, 0] * SS, P[k - 1, 1] * SS, P[k, 0] * SS, P[k, 1] * SS
        ex, ey = bx - ax, by - ay
        l2 = ex * ex + ey * ey
        if l2 < 1e-9:
            continue
        le = l2 ** 0.5
        i0, i1 = max(Y0, int(min(ay, by) - m)), min(Y1, int(max(ay, by) + m) + 2)
        j0, j1 = max(X0, int(min(ax, bx) - m)), min(X1, int(max(ax, bx) + m) + 2)
        oblicuo = abs(ey) > 1e-4 * le
        for i in range(i0, i1):
            py = i + 0.5 - ay
            ja, jb = j0, j1
            if oblicuo:                          # la banda de anchura 2m alrededor de la recta
                u, v = (ex * py - m * le) / ey, (ex * py + m * le) / ey
                if u > v:
                    u, v = v, u
                ja, jb = max(j0, int(np.floor(ax + u - 0.5))), min(j1, int(np.ceil(ax + v - 0.5)) + 1)
                if jb <= ja:
                    continue
            q, la_, hb_ = i - Y0, ja - X0, jb - X0
            if hi[q] <= lo[q]:
                for j in range(la_, hb_):
                    dm[q, j] = 1e12
                lo[q], hi[q] = la_, hb_
            else:
                for j in range(la_, lo[q]):
                    dm[q, j] = 1e12
                for j in range(hi[q], hb_):
                    dm[q, j] = 1e12
                lo[q], hi[q] = min(lo[q], la_), max(hi[q], hb_)
            for j in range(ja, jb):
                px = j + 0.5 - ax
                t = (px * ex + py * ey) / l2
                tc = 0.0 if t < 0 else (1.0 if t > 1 else t)
                qx, qy = px - tc * ex, py - tc * ey
                d2 = qx * qx + qy * qy
                if d2 < dm[i - Y0, j - X0]:
                    dm[i - Y0, j - X0] = d2
                    if (k == 1 and t < 0) or (k == n - 1 and t > 1):
                        ar[i - Y0, j - X0] = s0 + t * le
                    else:
                        ar[i - Y0, j - X0] = s0 + tc * le
                    la[i - Y0, j - X0] = (ex * py - ey * px) / le
        s0 += le
    Lp = L * p
    wm = 0.5 * SS * (w0 + w1)
    # cerdas marcadas del README: 3 si w ≥ 14 px, 2 si ≥ 7, 1 si ≥ 4
    nb = 0
    if tipo == 0 or tipo == 3:
        nb = 3 if wm >= 14 else (2 if wm >= 7 else (1 if wm >= 4 else 0))
    s = int(sem)
    nf = max(5.0, wm / (0.85 * U * SS))          # cerdas finas a lo ancho
    invL, iSS = 1.0 / max(L, 1e-6), 1.0 / SS
    brocha = (tipo == 0 or tipo == 3) and wm >= 3.0
    igual = w0 == w1
    liso = c0[0] == c1[0] and c0[1] == c1[1] and c0[2] == c1[2]
    conG, conM = G.shape[0] > 1, M.shape[0] > 1 and masc != 0
    # lo que no cambia de un píxel a otro: de cada cerda, su carga y dónde empieza y acaba
    nk = 0
    if brocha:
        nk = min(int(nf) + 3, cd.shape[1])
        for k in range(nk):                      # la columna k es la cerda k − 1
            cd[0, k] = _r(tab, s + (k - 1) * 7 + 11)
            cd[1, k] = 0.30 + 0.75 * _r(tab, s + (k - 1) * 13 + 501)
            cd[2, k] = -0.55 + 1.55 * _r(tab, s + (k - 1) * 17 + 907)
        for c in range(nb):
            cd[3, c] = -0.80 + 1.60 * _r(tab, s + 31 * c + 3)
            cd[4, c] = -16.0 + 32.0 * _r(tab, s + 37 * c + 5)
    r = 0.5 * SS * w0
    ir, b = 1.0 / max(r, 1e-6), 0.10 * r + 0.8
    i2b, borde = 0.5 / b, 0.17 + ir
    ig = 1.0 / (2.6 * max(wm, 1.0))
    cr0, cg0, cb0 = float(c0[0]), float(c0[1]), float(c0[2])
    dr, dg, db = float(c1[0]) - cr0, float(c1[1]) - cg0, float(c1[2]) - cb0
    d2m = (rmax + 1.0) ** 2
    esp = min(1.0, (wm / SS) / (14.0 * U)) ** 0.5
    for i in range(bh):
        y = Y0 + i
        yz = int(y * iSS)
        for j in range(lo[i], hi[i]):
            d2 = dm[i, j]
            if d2 > d2m:
                continue
            a_ = ar[i, j]
            f = a_ * invL
            f = 0.0 if f < 0 else (1.0 if f > 1 else f)
            if not igual:
                r = 0.5 * SS * (w0 + (w1 - w0) * f)
                ir, b = 1.0 / max(r, 1e-6), 0.10 * r + 0.8
                i2b, borde = 0.5 / b, 0.17 + ir
            d = d2 ** 0.5
            if r < 0.5:                          # más fino que un píxel: menos cobertura
                cov = 1.0 - d if d < 1.0 else 0.0
                cov *= 2 * r
            else:
                cov = r - d + 0.5
                cov = 0.0 if cov < 0 else (1.0 if cov > 1 else cov)
            if cov <= 0.003:
                continue
            x = X0 + j
            alto = 0.0
            dc = 0.0
            if brocha:
                q = la[i, j] * ir                # −1 … 1 a lo ancho
                fi = (q * 0.5 + 0.5) * nf + 1.0
                fi = 0.0 if fi < 0 else fi
                k0 = int(fi)
                if k0 > nk - 2:
                    k0 = nk - 2
                ft = fi - k0
                ft = 1.0 if ft > 1 else ft
                ft = ft * ft * (3 - 2 * ft)
                h0 = cd[0, k0]
                cer = h0 + (cd[0, k0 + 1] - h0) * ft      # carga de pintura de esta cerda
                # extremos deshilachados
                t = (a_ + r * cd[1, k0] + b) * i2b
                if t < 1:
                    if t <= 0:
                        continue
                    cov *= t * t * (3 - 2 * t)
                t = (Lp + r * cd[2, k0] + b - a_) * i2b
                if t < 1:
                    if t <= 0:
                        continue
                    cov *= t * t * (3 - 2 * t)
                # pincel seco: al final del trazo el color solo agarra en las crestas del grano
                if seco > 0:
                    t = (f + 0.45 * (cer - 0.5) - 0.25) * 1.25
                    if t > 0:
                        t = 1.0 if t > 1 else t
                        z = (0.75 - diente[yz, int(x * iSS)] - 1.2 * (cer - 0.5)) * (1.0 / 1.30)
                        z = 0.0 if z < 0 else (1.0 if z > 1 else z)
                        cov *= 1.0 - seco * (t * t * (3 - 2 * t)) * (z * z * (3 - 2 * z))
                if cov <= 0.003:
                    continue
                dc = (cer - 0.5) * 13.0
                for c in range(nb):
                    e = abs(q - cd[3, c])
                    if e < borde:
                        kk = (0.17 + 0.5 * ir - e) * r
                        kk = 0.0 if kk < 0 else (1.0 if kk > 1 else kk)
                        dc += kk * cd[4, c]
                # la carga varía un poco a lo largo
                g = a_ * ig + 50.0
                kg = int(g)
                fg = g - kg
                fg = fg * fg * (3 - 2 * fg)
                dc += ((_r(tab, s + kg * 19 + 77) * (1 - fg) + _r(tab, s + kg * 19 + 96) * fg) - 0.5) * 7.0
                if conG:
                    alto = (0.35 + 0.65 * cer) * (0.75 + 0.55 * _ss(0.55, 0.95, abs(q)))
            elif Lp < L - 1e-6:
                cov *= _ss(Lp + 1.0, Lp - 1.0, a_)
                if cov <= 0.003:
                    continue
            if tipo == 3:
                cr, cg, cb = float(B[y, x, 0]), float(B[y, x, 1]), float(B[y, x, 2])
            elif liso:
                cr, cg, cb = cr0 + dc, cg0 + dc, cb0 + dc
            else:
                cr, cg, cb = cr0 + dr * f + dc, cg0 + dg * f + dc, cb0 + db * f + dc
            C[y, x, 0] += (cr - C[y, x, 0]) * cov
            C[y, x, 1] += (cg - C[y, x, 1]) * cov
            C[y, x, 2] += (cb - C[y, x, 2]) * cov
            if conM:
                v = 1.0 if masc > 0 else 0.0
                M[y, x] += (v - M[y, x]) * cov
            if conG:
                G[y, x] = G[y, x] * (1 - 0.70 * cov) + cov * esp * (alto if alto > 0 else 0.6)


@njit(parallel=True, fastmath=True, cache=True)
def _dibuja(C, B, M, G, diente, tab, P, ini, cnt, w0, w1, c0, c1, tipo, sem, seco, masc, SS, U, prog, i0, i1, nfr, perm):
    H = C.shape[0]
    alto = (H + nfr - 1) // nfr
    n = i1 - i0
    ya, yb = np.empty(n, np.float32), np.empty(n, np.float32)
    for k in prange(n):
        i = i0 + k
        a = b = P[ini[i], 1]
        for q in range(1, cnt[i]):
            y = P[ini[i] + q, 1]
            a, b = min(a, y), max(b, y)
        m = 0.65 * max(w0[i], w1[i]) + 2.0
        ya[k], yb[k] = (a - m) * SS, (b + m) * SS
    for fr in prange(nfr):
        f = perm[fr]
        y0, y1 = f * alto, min(H, (f + 1) * alto)
        if y1 <= y0:
            continue
        dm = np.empty((alto, C.shape[1] + 8), np.float32)
        ar = np.empty((alto, C.shape[1] + 8), np.float32)
        la = np.empty((alto, C.shape[1] + 8), np.float32)
        lo, hi, cd = np.zeros(alto, np.int64), np.zeros(alto, np.int64), np.empty((5, 1024), np.float64)
        for k in range(n):
            if yb[k] < y0 or ya[k] > y1:
                continue
            i = i0 + k
            p = prog[k] if prog.shape[0] > 1 else 1.0
            if p <= 0:
                continue
            _trazo(C, B, M, G, diente, tab, P[ini[i]:ini[i] + cnt[i]], w0[i], w1[i], c0[i], c1[i], tipo[i], sem[i],
                   seco[i], masc[i], SS, U, p, y0, y1, dm, ar, la, lo, hi, cd)


@njit(fastmath=True, inline='always')
def _abierto(sig, i, x):
    """el primer píxel de la fila i, desde x, que aún no está tapado"""
    while sig[i, x] != x:
        sig[i, x] = sig[i, sig[i, x]]
        x = int(sig[i, x])
    return x


@njit(fastmath=True)
def _debajo(B, A, T, sig, diente, tab, P, w0, w1, c0, c1, tipo, sem, seco, SS, U, p, y0b, y1b, W, dm, ar, la, lo, hi, cd):
    """el mismo trazo que _trazo, metido por debajo de los que ya están: A, lo pintado hasta ahora; T, lo que aún deja ver; sig, el siguiente píxel de la fila que no está tapado"""
    n = P.shape[0]
    rmax = 0.5 * SS * max(w0, w1)
    if rmax < 0.42:
        rmax = 0.42
    L = 0.0
    x0 = x1 = P[0, 0] * SS
    y0 = y1 = P[0, 1] * SS
    for k in range(1, n):
        ax, ay, bx, by = P[k - 1, 0] * SS, P[k - 1, 1] * SS, P[k, 0] * SS, P[k, 1] * SS
        L += ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        x0, x1, y0, y1 = min(x0, bx), max(x1, bx), min(y0, by), max(y1, by)
    m = rmax + 1.02                              # más allá no hay cobertura
    X0, X1 = max(0, int(x0 - m)), min(W, int(x1 + m) + 2)
    Y0, Y1 = max(y0b, int(y0 - m)), min(y1b, int(y1 + m) + 2)
    if X1 <= X0 or Y1 <= Y0:
        return
    bw, bh = X1 - X0, Y1 - Y0
    if bw > dm.shape[1]:
        bw = dm.shape[1]
        X1 = X0 + bw
    for i in range(bh):                          # de cada fila solo se visita lo que toca el trazo: [lo, hi)
        lo[i], hi[i] = 0, 0
    # distancia al recorrido, longitud de arco y desplazamiento lateral con signo
    s0 = 0.0
    if n == 1:
        cx, cy = P[0, 0] * SS, P[0, 1] * SS
        for i in range(bh):
            dy = Y0 + i + 0.5 - cy
            for j in range(bw):
                dx = X0 + j + 0.5 - cx
                dm[i, j] = dx * dx + dy * dy
                ar[i, j] = 0.0
                la[i, j] = dy
            lo[i], hi[i] = 0, bw
    for k in range(1, n):
        ax, ay, bx, by = P[k - 1, 0] * SS, P[k - 1, 1] * SS, P[k, 0] * SS, P[k, 1] * SS
        ex, ey = bx - ax, by - ay
        l2 = ex * ex + ey * ey
        if l2 < 1e-9:
            continue
        le = l2 ** 0.5
        i0, i1 = max(Y0, int(min(ay, by) - m)), min(Y1, int(max(ay, by) + m) + 2)
        j0, j1 = max(X0, int(min(ax, bx) - m)), min(X1, int(max(ax, bx) + m) + 2)
        oblicuo = abs(ey) > 1e-4 * le
        for i in range(i0, i1):
            py = i + 0.5 - ay
            ja, jb = j0, j1
            if oblicuo:                          # la banda de anchura 2m alrededor de la recta
                u, v = (ex * py - m * le) / ey, (ex * py + m * le) / ey
                if u > v:
                    u, v = v, u
                ja, jb = max(j0, int(np.floor(ax + u - 0.5))), min(j1, int(np.ceil(ax + v - 0.5)) + 1)
                if jb <= ja:
                    continue
            if jb <= ja:
                continue
            f_ = i - y0b
            j = _abierto(sig, f_, ja)
            if j >= jb:                          # todo tapado por trazos posteriores
                continue
            ja = j
            q, la_, hb_ = i - Y0, ja - X0, jb - X0
            if hi[q] <= lo[q]:
                for j in range(la_, hb_):
                    dm[q, j] = 1e12
                lo[q], hi[q] = la_, hb_
            else:
                for j in range(la_, lo[q]):
                    dm[q, j] = 1e12
                for j in range(hi[q], hb_):
                    dm[q, j] = 1e12
                lo[q], hi[q] = min(lo[q], la_), max(hi[q], hb_)
            j = ja - 1
            while True:
                j = _abierto(sig, f_, j + 1)
                if j >= jb:
                    break
                px = j + 0.5 - ax
                t = (px * ex + py * ey) / l2
                tc = 0.0 if t < 0 else (1.0 if t > 1 else t)
                qx, qy = px - tc * ex, py - tc * ey
                d2 = qx * qx + qy * qy
                if d2 < dm[i - Y0, j - X0]:
                    dm[i - Y0, j - X0] = d2
                    if (k == 1 and t < 0) or (k == n - 1 and t > 1):
                        ar[i - Y0, j - X0] = s0 + t * le
                    else:
                        ar[i - Y0, j - X0] = s0 + tc * le
                    la[i - Y0, j - X0] = (ex * py - ey * px) / le
        s0 += le
    Lp = L * p
    wm = 0.5 * SS * (w0 + w1)
    # cerdas marcadas del README: 3 si w ≥ 14 px, 2 si ≥ 7, 1 si ≥ 4
    nb = 0
    if tipo == 0 or tipo == 3:
        nb = 3 if wm >= 14 else (2 if wm >= 7 else (1 if wm >= 4 else 0))
    s = int(sem)
    nf = max(5.0, wm / (0.85 * U * SS))          # cerdas finas a lo ancho
    invL, iSS = 1.0 / max(L, 1e-6), 1.0 / SS
    brocha = (tipo == 0 or tipo == 3) and wm >= 3.0
    igual = w0 == w1
    liso = c0[0] == c1[0] and c0[1] == c1[1] and c0[2] == c1[2]
    # lo que no cambia de un píxel a otro: de cada cerda, su carga y dónde empieza y acaba
    nk = 0
    if brocha:
        nk = min(int(nf) + 3, cd.shape[1])
        for k in range(nk):                      # la columna k es la cerda k − 1
            cd[0, k] = _r(tab, s + (k - 1) * 7 + 11)
            cd[1, k] = 0.30 + 0.75 * _r(tab, s + (k - 1) * 13 + 501)
            cd[2, k] = -0.55 + 1.55 * _r(tab, s + (k - 1) * 17 + 907)
        for c in range(nb):
            cd[3, c] = -0.80 + 1.60 * _r(tab, s + 31 * c + 3)
            cd[4, c] = -16.0 + 32.0 * _r(tab, s + 37 * c + 5)
    r = 0.5 * SS * w0
    ir, b = 1.0 / max(r, 1e-6), 0.10 * r + 0.8
    i2b, borde = 0.5 / b, 0.17 + ir
    ig = 1.0 / (2.6 * max(wm, 1.0))
    cr0, cg0, cb0 = float(c0[0]), float(c0[1]), float(c0[2])
    dr, dg, db = float(c1[0]) - cr0, float(c1[1]) - cg0, float(c1[2]) - cb0
    d2m = (rmax + 1.0) ** 2
    for i in range(bh):
        y = Y0 + i
        yz = int(y * iSS)
        f_ = y - y0b
        x = X0 + lo[i] - 1
        while hi[i] > lo[i]:
            x = _abierto(sig, f_, x + 1)
            if x >= X0 + hi[i]:
                break
            j = x - X0
            d2 = dm[i, j]
            if d2 > d2m:
                continue
            a_ = ar[i, j]
            f = a_ * invL
            f = 0.0 if f < 0 else (1.0 if f > 1 else f)
            if not igual:
                r = 0.5 * SS * (w0 + (w1 - w0) * f)
                ir, b = 1.0 / max(r, 1e-6), 0.10 * r + 0.8
                i2b, borde = 0.5 / b, 0.17 + ir
            d = d2 ** 0.5
            if r < 0.5:                          # más fino que un píxel: menos cobertura
                cov = 1.0 - d if d < 1.0 else 0.0
                cov *= 2 * r
            else:
                cov = r - d + 0.5
                cov = 0.0 if cov < 0 else (1.0 if cov > 1 else cov)
            if cov <= 0.003:
                continue
            dc = 0.0
            if brocha:
                q = la[i, j] * ir                # −1 … 1 a lo ancho
                fi = (q * 0.5 + 0.5) * nf + 1.0
                fi = 0.0 if fi < 0 else fi
                k0 = int(fi)
                if k0 > nk - 2:
                    k0 = nk - 2
                ft = fi - k0
                ft = 1.0 if ft > 1 else ft
                ft = ft * ft * (3 - 2 * ft)
                h0 = cd[0, k0]
                cer = h0 + (cd[0, k0 + 1] - h0) * ft      # carga de pintura de esta cerda
                # extremos deshilachados
                t = (a_ + r * cd[1, k0] + b) * i2b
                if t < 1:
                    if t <= 0:
                        continue
                    cov *= t * t * (3 - 2 * t)
                t = (Lp + r * cd[2, k0] + b - a_) * i2b
                if t < 1:
                    if t <= 0:
                        continue
                    cov *= t * t * (3 - 2 * t)
                # pincel seco: al final del trazo el color solo agarra en las crestas del grano
                if seco > 0:
                    t = (f + 0.45 * (cer - 0.5) - 0.25) * 1.25
                    if t > 0:
                        t = 1.0 if t > 1 else t
                        z = (0.75 - diente[yz, int(x * iSS)] - 1.2 * (cer - 0.5)) * (1.0 / 1.30)
                        z = 0.0 if z < 0 else (1.0 if z > 1 else z)
                        cov *= 1.0 - seco * (t * t * (3 - 2 * t)) * (z * z * (3 - 2 * z))
                if cov <= 0.003:
                    continue
                dc = (cer - 0.5) * 13.0
                for c in range(nb):
                    e = abs(q - cd[3, c])
                    if e < borde:
                        kk = (0.17 + 0.5 * ir - e) * r
                        kk = 0.0 if kk < 0 else (1.0 if kk > 1 else kk)
                        dc += kk * cd[4, c]
                # la carga varía un poco a lo largo
                g = a_ * ig + 50.0
                kg = int(g)
                fg = g - kg
                fg = fg * fg * (3 - 2 * fg)
                dc += ((_r(tab, s + kg * 19 + 77) * (1 - fg) + _r(tab, s + kg * 19 + 96) * fg) - 0.5) * 7.0
            elif Lp < L - 1e-6:
                cov *= _ss(Lp + 1.0, Lp - 1.0, a_)
                if cov <= 0.003:
                    continue
            if tipo == 3:
                cr, cg, cb = float(B[y, x, 0]), float(B[y, x, 1]), float(B[y, x, 2])
            elif liso:
                cr, cg, cb = cr0 + dc, cg0 + dc, cb0 + dc
            else:
                cr, cg, cb = cr0 + dr * f + dc, cg0 + dg * f + dc, cb0 + db * f + dc
            v = T[f_, x] * cov
            A[f_, x, 0] += cr * v
            A[f_, x, 1] += cg * v
            A[f_, x, 2] += cb * v
            T[f_, x] -= v
            if T[f_, x] < 2e-4:
                sig[f_, x] = x + 1


@njit(parallel=True, fastmath=True, cache=True)
def _dibuja_r(C, B, diente, tab, P, ini, cnt, w0, w1, c0, c1, tipo, sem, seco, SS, U, prog, i0, i1, nfr, perm):
    """lo mismo que _dibuja, del último trazo al primero: donde ya no se ve nada, no se trabaja"""
    H, W = C.shape[0], C.shape[1]
    alto = (H + nfr - 1) // nfr
    n = i1 - i0
    ya, yb = np.empty(n, np.float32), np.empty(n, np.float32)
    for k in prange(n):
        i = i0 + k
        a = b = P[ini[i], 1]
        for q in range(1, cnt[i]):
            y = P[ini[i] + q, 1]
            a, b = min(a, y), max(b, y)
        m = 0.65 * max(w0[i], w1[i]) + 2.0
        ya[k], yb[k] = (a - m) * SS, (b + m) * SS
    for fr in prange(nfr):
        f = perm[fr]
        y0, y1 = f * alto, min(H, (f + 1) * alto)
        if y1 <= y0:
            continue
        dm = np.empty((alto, C.shape[1] + 8), np.float32)
        ar = np.empty((alto, C.shape[1] + 8), np.float32)
        la = np.empty((alto, C.shape[1] + 8), np.float32)
        lo, hi, cd = np.zeros(alto, np.int64), np.zeros(alto, np.int64), np.empty((5, 1024), np.float64)
        A, T = np.zeros((y1 - y0, W, 3), np.float32), np.ones((y1 - y0, W), np.float32)
        sig = np.empty((y1 - y0, W + 2), np.uint16)
        for i in range(y1 - y0):
            for j in range(W + 2):
                sig[i, j] = j
        for k in range(n - 1, -1, -1):
            if yb[k] < y0 or ya[k] > y1:
                continue
            i = i0 + k
            p = prog[k] if prog.shape[0] > 1 else 1.0
            if p <= 0:
                continue
            _debajo(B, A, T, sig, diente, tab, P[ini[i]:ini[i] + cnt[i]], w0[i], w1[i], c0[i], c1[i], tipo[i], sem[i], seco[i], SS, U, p, y0, y1, W, dm, ar, la, lo, hi, cd)
        for i in range(y1 - y0):
            for j in range(W):
                t = T[i, j]
                if t < 1:
                    for q in range(3):
                        C[y0 + i, j, q] = A[i, j, q] + C[y0 + i, j, q] * t


_NADA = np.zeros((1, 1), F32)
_NADA3 = np.zeros((1, 1, 3), np.uint8)
_UNO = np.ones(1, F32)


def dibuja(C, reg, i0, i1, diente, SS, U, M=None, G=None, prog=None, franjas=48, B=None):
    """dibuja los trazos [i0, i1) del registro juntado `reg` sobre C (float32, a SS), en su orden. B: lo que deja ver la goma (uint8, a SS)"""
    if i1 <= i0:
        return
    perm = np.arange(franjas).reshape(4, -1).T.ravel() if franjas % 4 == 0 else np.arange(franjas)
    if M is None and G is None:                  # sin máscara ni relieve basta con lo que se ve: de arriba abajo, y lo tapado no se calcula
        _dibuja_r(C, _NADA3 if B is None else B, diente, _TAB, reg['P'], reg['ini'], reg['cnt'], reg['w0'], reg['w1'], reg['c0'], reg['c1'], reg['tipo'], reg['sem'], reg['seco'], int(SS),
                  float(U), _UNO if prog is None else prog.astype(F32), int(i0), int(i1), franjas, perm)
        return
    _dibuja(C, _NADA3 if B is None else B, _NADA if M is None else M, _NADA if G is None else G, diente, _TAB, reg['P'], reg['ini'], reg['cnt'],
            reg['w0'], reg['w1'], reg['c0'], reg['c1'], reg['tipo'], reg['sem'], reg['seco'], reg['masc'], int(SS),
            float(U), _UNO if prog is None else prog.astype(F32), int(i0), int(i1), franjas, perm)


def reduce_caja(C, SS):
    if SS == 1:
        return C.copy()
    H, W = C.shape[0] // SS, C.shape[1] // SS
    return C.reshape(H, SS, W, SS, -1).mean((1, 3)).reshape((H, W) + C.shape[2:])


# ---------------------------------------------------------------- orientación (§3)
def orientacion(ctx, T, reg, rumbo=None, firme=None):
    """firme: mapa 1..n que sube el contraste necesario para que un borde desvíe el pincel de su rumbo"""
    U = ctx.U
    l = blur(lum(T), 1.6 * U)
    gy, gx = np.gradient(l)
    Jxx, Jyy, Jxy = blur(gx * gx, 4 * U), blur(gy * gy, 4 * U), blur(gx * gy, 4 * U)
    ang = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy) + np.pi / 2
    en = np.sqrt(np.maximum(Jxx + Jyy, 0))
    umbral = np.where(reg == 0, 2.6 / U, 1.3 / U)
    if firme is not None:
        umbral = umbral * firme
    defecto = RUMBO[reg] + (ctx.fbm(3, 3) - 0.5) * 0.9
    defecto = np.where(reg == 1, ctx.fbm(4, 2) * 7.0, defecto)
    if rumbo is not None:
        defecto = np.where(np.isfinite(rumbo), np.nan_to_num(rumbo) + (ctx.fbm(5, 2) - 0.5) * 0.5, defecto)
    return np.where(en > umbral, ang, defecto).astype(F32)


@njit(cache=True)
def _redondea(P, cnt):
    """Chaikin: corta las esquinas de cada recorrido y respeta sus extremos"""
    n = len(cnt)
    m = np.empty(n, np.int32)
    for i in range(n):
        m[i] = cnt[i] if cnt[i] < 3 else 2 * (cnt[i] - 1)
    Q = np.empty((m.sum(), 2), np.float32)
    a = b = 0
    for i in range(n):
        c = cnt[i]
        if c < 3:
            Q[b:b + c] = P[a:a + c]
        else:
            Q[b] = P[a]
            k = b + 1
            for j in range(c - 1):
                if j > 0:
                    Q[k] = 0.75 * P[a + j] + 0.25 * P[a + j + 1]
                    k += 1
                if j < c - 2:
                    Q[k] = 0.25 * P[a + j] + 0.75 * P[a + j + 1]
                    k += 1
            Q[k] = P[a + c - 1]
        a += c
        b += m[i]
    return Q, m


# ---------------------------------------------------------------- una pasada (§4)
def pasada(ctx, C, SS, T, reg, theta, wU, tol, thr, orden=None, mascara=None, largo=None):
    """siembra, filtra por error, traza siguiendo θ y ordena. → dict con recorridos y colores"""
    rng = ctx.rng
    H, W = reg.shape
    w = wU * ctx.U
    cel = 0.74 * w
    nx, ny = int(np.ceil(W / cel)), int(np.ceil(H / cel))
    gx, gy = np.meshgrid(np.arange(nx, dtype=F32), np.arange(ny, dtype=F32))
    px = ((gx + rng.random(gx.shape, F32)) * cel).ravel()
    py = ((gy + rng.random(gy.shape, F32)) * cel).ravel()
    ok = (px < W) & (py < H)
    ix, iy = np.clip(px.astype(int), 0, W - 1), np.clip(py.astype(int), 0, H - 1)
    if thr is not None:
        import cv2
        err = np.abs(reduce_caja(C, SS) - T).mean(2)
        k = max(1, int(round(cel)))
        err = cv2.blur(err.astype(F32), (k, k), borderType=cv2.BORDER_REFLECT)
        ok &= err[iy, ix] > thr
    if mascara is not None:
        ok &= mascara[iy, ix]
    px, py, ix, iy = px[ok], py[ok], ix[ok], iy[ok]
    n = len(px)
    if n == 0:
        return None
    azar = rng.permutation(n) if orden is None else np.argsort(orden(px / W, py / H, reg[iy, ix], rng), kind='stable')
    px, py, ix, iy = px[azar], py[azar], ix[azar], iy[azar]
    c0 = T[iy, ix]
    os_ = np.clip(0.40 + lum(c0) / 130, 0, 1)[:, None]      # en lo oscuro, la misma variación sería una mancha de otro color
    col = c0 + (rng.normal(0, 8, (n, 1)) + np.clip(rng.normal(0, 4.5, (n, 3)), -6, 6)) * os_      # sin colas: un solo trazo raro se ve en todo el cuadro
    L = LARGO[reg[iy, ix]] if largo is None else np.full(n, largo, F32)
    maxs = np.maximum(1, np.round(L / 0.7 * rng.uniform(0.6, 1.25, n))).astype(int)
    S = int(maxs.max())
    P = np.empty((n, S + 1, 2), F32)
    P[:, 0, 0], P[:, 0, 1] = px, py
    cnt = np.ones(n, np.int32)
    th = theta[iy, ix]
    sg = rng.choice(np.array([-1.0, 1.0], F32), n)
    dx, dy = np.cos(th) * sg, np.sin(th) * sg
    vivo = np.ones(n, bool)
    x, y = px.copy(), py.copy()
    paso = 0.7 * w
    for k in range(1, S + 1):
        vivo &= k <= maxs
        q = np.nonzero(vivo)[0]
        if len(q) == 0:
            break
        xn, yn = x[q] + dx[q] * paso, y[q] + dy[q] * paso
        dentro = (xn >= 0) & (xn < W) & (yn >= 0) & (yn < H)
        jx, jy = np.clip(xn.astype(int), 0, W - 1), np.clip(yn.astype(int), 0, H - 1)
        sigue = dentro & (np.abs(T[jy, jx] - c0[q]).sum(1) < tol)
        vivo[q[~sigue]] = False
        q, xn, yn, jx, jy = q[sigue], xn[sigue], yn[sigue], jx[sigue], jy[sigue]
        x[q], y[q] = xn, yn
        P[q, k, 0], P[q, k, 1] = xn, yn
        cnt[q] = k + 1
        t2 = theta[jy, jx]
        ux, uy = np.cos(t2), np.sin(t2)
        gira = (ux * dx[q] + uy * dy[q]) < 0
        ux[gira] *= -1
        uy[gira] *= -1
        dx[q], dy[q] = ux, uy
    # los que se cortan al primer paso no son un sello redondo, sino un toque corto en la dirección del pincel
    q = np.nonzero(cnt == 1)[0]
    ex, ey = np.cos(th[q]) * sg[q] * 0.42 * w, np.sin(th[q]) * sg[q] * 0.42 * w
    P[q, 1, 0], P[q, 1, 1] = px[q] + ex, py[q] + ey
    P[q, 0, 0], P[q, 0, 1] = px[q] - ex, py[q] - ey
    cnt[q] = 2
    vale = np.arange(S + 1)[None, :] < cnt[:, None]
    P = P[vale]
    if wU >= 8:                                           # la muñeca no hace esquinas: se redondea el recorrido
        P, cnt = _redondea(*_redondea(P, cnt))
    return dict(P=P, cnt=cnt, w=w, col=np.clip(col, 0, 255).astype(F32),
                sem=rng.integers(0, 2 ** 31, n).astype(np.uint32))
