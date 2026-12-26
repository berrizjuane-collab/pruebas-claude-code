"""rio.py — el río de trazos: la pintura no se queda quieta, corre.

Un cuadro no guarda pinceladas, guarda carriles: el recorrido que haría el pincel siguiendo la forma. Por cada carril corre un tren de
pinceladas, una detrás de otra. La primera pinta el carril; las demás la siguen, y al llegar al final salen. El dibujo se queda donde está,
como la ola quieta de un río, pero la pintura que lo forma es siempre otra.

  · pintar y correr son el mismo gesto: el cuadro nace trazo a trazo y ya no se detiene;
  · cerrar la fuente de un carril es la manera de despedirse: el tren sigue, pasa y se va;
  · cada fotograma se calcula entero a partir de la hora, sin memoria: se puede empezar por cualquiera.
"""
import numpy as np
from numba import njit, prange

import pintor as PT
from base import F32, lum

NADA = 1e9


# ---------------------------------------------------------------- carriles
def arcos(P, ini, cnt):
    """longitud recorrida hasta cada punto"""
    d = np.zeros(len(P), F32)
    d[1:] = np.hypot(*np.diff(P, axis=0).T)
    d[ini] = 0
    c = np.cumsum(d, dtype=np.float64)
    return (c - np.repeat(c[ini], cnt)).astype(F32)


class Rio:
    """carriles en el orden del pintor. P: puntos (n, 2 o 3); el resto, por carril"""
    POR = ('cnt', 'w', 'col', 'col1', 'tramo', 'sem', 'seco', 'niv', 'nace', 'muere', 'pinta', 'corre', 'tren', 'brinco', 'lleno')

    def __init__(self, P, cnt, w, col, sem, niv, tramo, seco=.4, corre=1.0, col1=None, nace=-NADA, muere=NADA, pinta=.16, tren=True, brinco=9.0, lleno=1.0, arco=None):
        n = len(cnt)
        f = lambda x, t: np.broadcast_to(np.asarray(x, t), (n,)).copy()
        self.P, self.cnt = np.asarray(P, F32), np.asarray(cnt, np.int32)
        self.ini = np.concatenate([[0], np.cumsum(self.cnt)[:-1]]).astype(np.int64) if n else np.zeros(0, np.int64)
        self.w, self.col, self.sem = f(w, F32), np.broadcast_to(np.asarray(col, F32), (n, 3)).copy(), f(sem, np.uint32)
        self.col1 = self.col.copy() if col1 is None else np.broadcast_to(np.asarray(col1, F32), (n, 3)).copy()
        self.niv, self.tramo, self.seco, self.corre = f(niv, np.uint8), f(tramo, F32), f(seco, F32), f(corre, F32)
        self.nace, self.muere, self.pinta = f(nace, F32), f(muere, F32), f(pinta, F32)
        self.tren, self.brinco, self.lleno = f(tren, np.uint8), f(brinco, F32), f(lleno, F32)
        self.arco = (arcos(self.P, self.ini, self.cnt) if n else np.zeros(0, F32)) if arco is None else np.asarray(arco, F32)

    def __len__(self):
        return len(self.cnt)

    @property
    def largo(self):
        return self.arco[self.ini + self.cnt - 1]

    def medio(self):
        """el punto central de cada carril"""
        return self.P[self.ini + self.cnt // 2]

    def toma(self, q):
        q = np.nonzero(q)[0] if np.asarray(q).dtype == bool else np.asarray(q)
        cnt = self.cnt[q]
        ini = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int64) if len(q) else np.zeros(0, np.int64)
        k = np.repeat(self.ini[q] - ini, cnt) + np.arange(int(cnt.sum()))
        o = Rio.__new__(Rio)
        for c in self.POR:
            setattr(o, c, getattr(self, c)[q])
        o.P, o.arco, o.ini = self.P[k], self.arco[k], ini
        return o

    def guarda(self, f):
        np.savez(f, P=self.P, arco=self.arco, **{c: getattr(self, c) for c in self.POR})


def abre(f):
    d = np.load(f)
    o = Rio.__new__(Rio)
    for c in Rio.POR + ('P', 'arco'):
        setattr(o, c, d[c] if c in d else np.ones(len(d['cnt']), F32))
    o.ini = np.concatenate([[0], np.cumsum(o.cnt)[:-1]]).astype(np.int64)
    return o


def junta(*rs):
    rs = [r for r in rs if r is not None and len(r)]
    o = Rio.__new__(Rio)
    for c in Rio.POR + ('P', 'arco'):
        setattr(o, c, np.concatenate([getattr(r, c) for r in rs]))
    o.ini = np.concatenate([[0], np.cumsum(o.cnt)[:-1]]).astype(np.int64)
    return o


# ---------------------------------------------------------------- el tren de un instante
@njit(fastmath=True, inline='always')
def _azar(s):
    """ruido blanco de un entero"""
    s = (s ^ 61) ^ (s >> 16)
    s = (s * 9) & 0xffffffff
    s = s ^ (s >> 4)
    s = (s * 0x27d4eb2d) & 0xffffffff
    return s ^ (s >> 15)


@njit(fastmath=True, cache=True)
def _tren(P, arco, ini, cnt, w, col, col1, tramo, sem, seco, nace, muere, pinta, corre, tren, brinco, lleno, t, viento, vn, ek, sale, Q, qi, qc, qw, qv, qa, qb, qs, qd, qk):
    """→ número de pinceladas. viento: cuánto ha corrido el viento hasta t; vn: hasta que nació cada carril; ek: escala de cada carril"""
    m = p = 0
    mxp, mxq = len(Q), len(qc)
    for i in range(len(cnt)):
        u = t - nace[i]
        if u <= 0:
            continue
        a0, n = ini[i], cnt[i]
        D = arco[a0 + n - 1]
        if D <= 0:
            continue
        T, s = tramo[i], pinta[i]
        S = (D + .25 * T) * (1.0 - np.exp(-u / s)) * 1.03 + corre[i] * (viento - vn[i])          # hasta dónde ha llegado la cabeza del tren
        q = 0.0
        if t > muere[i]:                                             # la fuente se cerró: el tren se va, cada vez más deprisa
            v = t - muere[i]
            S1 = (D + .25 * T) * (1.0 - np.exp(-max(muere[i] - nace[i], 0.0) / s)) * 1.03
            e = sale * v * v * (.6 + .8 * ((sem[i] >> 9) & 255) / 255.0) + 30.0 * v
            q = e
            S = max(S, S1) + e
            if q >= D:
                continue
        if not tren[i]:
            k0 = k1 = 0
        else:
            k0, k1 = max(0, int(np.floor((S - D) / T))), int(np.floor((S - q) / T))
        for k in range(k0, k1 + 1):
            b, a = S - k * T, S - (k + lleno[i]) * T
            h = _azar((int(sem[i]) + 7919 * k) & 0xffffffff)
            mo = .55 * w[i]                                          # cada pincelada monta un poco sobre la de delante
            a, b = max(a - mo * 0.0, q), min(b + mo, D)
            a = max(a, 0.0)
            if b - a < .30 * w[i] or a >= D:
                continue
            if m >= mxq or p + n + 2 > mxp:
                return m
            # los puntos del carril que caen dentro
            j = 0
            while j < n - 2 and arco[a0 + j + 1] <= a:
                j += 1
            qi[m] = p
            c = 0
            la = arco[a0 + j + 1] - arco[a0 + j]
            f = (a - arco[a0 + j]) / la if la > 0 else 0.0
            for d in range(2):
                Q[p, d] = P[a0 + j, d] * (1 - f) + P[a0 + j + 1, d] * f
            p += 1
            c += 1
            j += 1
            while j < n - 1 and arco[a0 + j] < b:
                if arco[a0 + j] - a > .5:
                    Q[p, 0], Q[p, 1] = P[a0 + j, 0], P[a0 + j, 1]
                    p += 1
                    c += 1
                j += 1
            la = arco[a0 + j] - arco[a0 + j - 1]
            f = (b - arco[a0 + j - 1]) / la if la > 0 else 1.0
            f = min(max(f, 0.0), 1.0)
            for d in range(2):
                Q[p, d] = P[a0 + j - 1, d] * (1 - f) + P[a0 + j, d] * f
            p += 1
            c += 1
            qc[m] = c
            qw[m] = w[i] * ek[i] * (.86 + .28 * (h & 255) / 255.0)
            qv[m] = qw[m]
            z = brinco[i] * ((h >> 8 & 255) + (h >> 16 & 255) - 255) / 255.0
            fa, fb = a / D, b / D
            for d in range(3):
                x = z + .42 * brinco[i] * (((h >> (3 + 7 * d)) & 127) / 63.5 - 1.0)
                qa[m, d] = min(max(col[i, d] + (col1[i, d] - col[i, d]) * fa + x, 0.0), 255.0)
                qb[m, d] = min(max(col[i, d] + (col1[i, d] - col[i, d]) * fb + x, 0.0), 255.0)
            if lleno[i] < .95:
                o = qi[m]
                for j in range(c // 2):
                    for d in range(2):
                        x = Q[o + j, d]
                        Q[o + j, d] = Q[o + c - 1 - j, d]
                        Q[o + c - 1 - j, d] = x
                qv[m], qw[m] = qw[m], qw[m] * .35
            qs[m], qd[m], qk[m] = h, seco[i], i
            m += 1
    return m


_B = {}


def _hueco(np_, nq):
    """memoria de trabajo, una vez"""
    if _B.get('np', 0) < np_ or _B.get('nq', 0) < nq:
        np_, nq = int(np_ * 1.2), int(nq * 1.2)
        _B.update(np=np_, nq=nq, Q=np.empty((np_, 2), F32), qi=np.empty(nq, np.int64), qc=np.empty(nq, np.int32), qw=np.empty(nq, F32), qv=np.empty(nq, F32), qa=np.empty((nq, 3), F32),
                  qb=np.empty((nq, 3), F32), qs=np.empty(nq, np.uint32), qd=np.empty(nq, F32), qk=np.empty(nq, np.int64))
    return _B


def tren(r, t, viento=None, P=None, ek=None, sale=900.0):
    """las pinceladas que hay sobre los carriles r en el instante t. viento: función t → recorrido del viento (px). P: puntos ya en pantalla"""
    n = len(r)
    if n == 0:
        return None
    vi = (lambda x: 0.0 * np.asarray(x, float)) if viento is None else viento
    b = _hueco(len(r.P) * 3 + 1000, n * 9 + 1000)
    vn = np.asarray(vi(np.maximum(r.nace, -60.0)), F32)
    vn = np.broadcast_to(vn, (n,)) if vn.ndim == 0 else vn
    m = _tren(r.P if P is None else P, r.arco, r.ini, r.cnt, r.w, r.col, r.col1, r.tramo, r.sem, r.seco, r.nace, r.muere, r.pinta, r.corre, r.tren, r.brinco, r.lleno,
              float(t), float(vi(t)), np.ascontiguousarray(vn), np.ones(n, F32) if ek is None else ek.astype(F32), float(sale), b['Q'], b['qi'], b['qc'], b['qw'], b['qv'], b['qa'], b['qb'], b['qs'], b['qd'], b['qk'])
    return dict(P=b['Q'], ini=b['qi'][:m], cnt=b['qc'][:m], w0=b['qv'][:m], w1=b['qw'][:m], c0=b['qa'][:m], c1=b['qb'][:m], tipo=np.zeros(m, np.uint8), sem=b['qs'][:m], seco=b['qd'][:m],
                masc=np.zeros(m, np.int8), quien=b['qk'][:m])


def corre(C, r, t, diente, U, viento=None, P=None, ek=None, sale=900.0, SS=1, franjas=32):
    """pinta sobre C los carriles r como están en el instante t"""
    q = tren(r, t, viento, P, ek, sale)
    if q is not None and len(q['cnt']):
        PT.dibuja(C, q, 0, len(q['cnt']), diente, SS, U, franjas=franjas)
    return C


# ---------------------------------------------------------------- de un cuadro a sus carriles
def carriles(ctx, C, T, reg, theta, w, tol, thr, alarga=2.4, mascara=None, largo=None, densidad=1.0, ruido=5.0):
    """una pasada: siembra donde hace falta, sigue la forma mientras el color no cambie. w, en píxeles"""
    import cv2
    rng = ctx.rng
    H, W = reg.shape
    cel = .74 * w * np.sqrt(alarga / densidad)
    nx, ny = int(np.ceil(W / cel)), int(np.ceil(H / cel))
    gx, gy = np.meshgrid(np.arange(nx, dtype=F32), np.arange(ny, dtype=F32))
    px, py = ((gx + rng.random(gx.shape, F32)) * cel).ravel(), ((gy + rng.random(gy.shape, F32)) * cel).ravel()
    ok = (px < W) & (py < H)
    ix, iy = np.clip(px.astype(int), 0, W - 1), np.clip(py.astype(int), 0, H - 1)
    if thr is not None:
        err = np.abs(C - T).mean(2)
        k = max(1, int(round(.74 * w)))
        err = cv2.blur(err.astype(F32), (k, k), borderType=cv2.BORDER_REFLECT)
        ok &= err[iy, ix] > thr
    if mascara is not None:
        ok &= mascara[iy, ix]
    q = np.nonzero(ok)[0]
    q = q[rng.permutation(len(q))]
    n = len(q)
    if n == 0:
        return None
    px, py, ix, iy = px[q], py[q], ix[q], iy[q]
    c0 = T[iy, ix]
    os_ = np.clip(.40 + lum(c0) / 130, 0, 1)[:, None]
    col = c0 + (rng.normal(0, ruido, (n, 1)) + np.clip(rng.normal(0, .55 * ruido, (n, 3)), -6, 6)) * os_
    L = (PT.LARGO[reg[iy, ix]] if largo is None else np.full(n, largo, F32)) * rng.uniform(.7, 1.25, n)
    paso = max(.7 * w, 1.6)
    mx = np.maximum(1, np.round(L * alarga * w / paso)).astype(np.int32)
    P, cnt = _sigue(T, theta, np.ones((1, 1), np.bool_) if mascara is None else mascara, px.astype(F32), py.astype(F32), c0.astype(F32), mx, float(paso), float(tol), int(mx.max()) + 1, .42 * w)
    if w >= 6:
        P, cnt = PT._redondea(P, cnt)
    return dict(P=P, cnt=cnt, w=np.full(n, w, F32), col=np.clip(col, 0, 255).astype(F32), tramo=(L * w).astype(F32), sem=rng.integers(0, 2 ** 31, n).astype(np.uint32))


@njit(cache=True)
def _sigue(T, theta, den, px, py, c0, mx, paso, tol, S, corto):
    """de la semilla hacia los dos lados: el carril acaba donde el color deja de ser el suyo"""
    H, W = theta.shape
    n = len(px)
    A = np.empty((2, S + 1, 2), np.float32)
    P = np.empty((int((mx + 3).sum()), 2), np.float32)
    cnt = np.empty(n, np.int32)
    p = 0
    for i in range(n):
        c = np.zeros(2, np.int64)
        th = theta[int(py[i]), int(px[i])]
        for lado in range(2):
            x, y = px[i], py[i]
            dx, dy = np.cos(th), np.sin(th)
            if lado:
                dx, dy = -dx, -dy
            lim = mx[i] // 2 + (mx[i] % 2 if lado == 0 else 0)
            for k in range(lim):
                xn, yn = x + dx * paso, y + dy * paso
                if not (0 <= xn < W and 0 <= yn < H):
                    break
                jx, jy = int(xn), int(yn)
                if den.shape[0] > 1 and not den[jy, jx]:
                    break
                if abs(T[jy, jx, 0] - c0[i, 0]) + abs(T[jy, jx, 1] - c0[i, 1]) + abs(T[jy, jx, 2] - c0[i, 2]) >= tol:
                    break
                x, y = xn, yn
                A[lado, k, 0], A[lado, k, 1] = x, y
                c[lado] = k + 1
                t2 = theta[jy, jx]
                ux, uy = np.cos(t2), np.sin(t2)
                if ux * dx + uy * dy < 0:
                    ux, uy = -ux, -uy
                dx, dy = ux, uy
        # el tren corre siempre hacia donde sopla: de izquierda a derecha, o cuesta abajo
        sg = 0
        if c[0] + c[1] == 0:
            P[p, 0], P[p, 1] = px[i] - np.cos(th) * corto, py[i] - np.sin(th) * corto
            P[p + 1, 0], P[p + 1, 1] = px[i] + np.cos(th) * corto, py[i] + np.sin(th) * corto
            m = 2
        else:
            m = 0
            for k in range(c[1] - 1, -1, -1):
                P[p + m] = A[1, k]
                m += 1
            P[p + m, 0], P[p + m, 1] = px[i], py[i]
            m += 1
            for k in range(c[0]):
                P[p + m] = A[0, k]
                m += 1
        dx, dy = P[p + m - 1, 0] - P[p, 0], P[p + m - 1, 1] - P[p, 1]
        if dx + .35 * dy < 0:
            for k in range(m // 2):
                for d in range(2):
                    z = P[p + k, d]
                    P[p + k, d] = P[p + m - 1 - k, d]
                    P[p + m - 1 - k, d] = z
        cnt[i] = m
        p += m
    return P[:p], cnt


#            ancho px, tolerancia, error, seco, cuánto corre
MANO = [(34, 86, None, .72, 1.0), (18, 70, 17, .58, 1.0), (9.5, 58, 14.5, .42, .8), (5.4, 50, 14.0, .28, .6), (3.2, 42, 15.0, .16, .4)]


def pinta(ctx, T, reg, theta, diente, mano=MANO, mascara=None, base=None, alarga=2.4, foco=None, punta=(), largo=None, log=None, brinco=9.0):
    """el cuadro entero: de la brocha al pincel fino → Rio y cómo queda. foco: dónde se afina con la punta"""
    H, W = reg.shape
    C = (np.zeros((H, W, 3), F32) + T.reshape(-1, 3).mean(0) * .5) if base is None else base.astype(F32).copy()
    out = []
    for k, (w, tol, thr, seco, cor) in enumerate(list(mano) + list(punta), 1):
        m = mascara
        if k > len(mano):
            m = foco if m is None else m & foco
        c = carriles(ctx, C, T, reg, theta, w * ctx.U / .7401, tol, thr, alarga, m, largo)
        if c is None:
            continue
        r = Rio(c['P'], c['cnt'], c['w'], c['col'], c['sem'], k, c['tramo'], seco=seco, corre=cor, brinco=brinco)
        corre(C, r, 0.0, diente, ctx.U)
        out.append(r)
        if log:
            log(f'   pasada {k}: {len(r)} carriles')
    return junta(*out), C
