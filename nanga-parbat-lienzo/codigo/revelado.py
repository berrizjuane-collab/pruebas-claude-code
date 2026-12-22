"""revelado.py — el cuarto oscuro: lee el EXR lineal de Cycles y lo revela como una fotografía.

    python3 revelado.py entrada.exr salida.png [exposición]
"""
import sys

import cv2
import numpy as np

from base import F32, blur, smooth


def lee_exr(ruta):
    """→ dict con 'rgb' (H, W, 3) y, si están, 'z' y otros pases"""
    import OpenEXR
    f = OpenEXR.File(ruta)
    out = {}
    for p in f.parts:
        for k, c in p.channels.items():
            a = np.asarray(c.pixels, F32)
            kl = k.lower()
            if 'combined' in kl or k in ('RGBA', 'RGB'):
                if a.ndim == 3:
                    out['rgb'] = a[..., :3]
                else:
                    out.setdefault('_c', {})[k[-1]] = a
            elif 'depth' in kl or kl.endswith('.z') or kl.endswith('.v'):
                out['z'] = a if a.ndim == 2 else a[..., 0]
            else:
                out[k] = a
    if 'rgb' not in out:
        c = out.pop('_c')
        out['rgb'] = np.stack([c['R'], c['G'], c['B']], -1)
    return out


# ---------------------------------------------------------------- curva de película (AgX, ajuste polinómico de B. Wrensch)
_ENT = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643],
                 [0.0423282422610123, 0.878468636469772, 0.0791661274605434],
                 [0.0423756549057051, 0.0784336, 0.879142973793104]], F32)
_SAL = np.array([[1.19687900512017, -0.0980208811401368, -0.0990297440797205],
                 [-0.0528968517574562, 1.15190312990417, -0.0989611768448433],
                 [-0.0529716355144438, -0.0980434501171241, 1.15107367264116]], F32)


def agx(x, contraste=1.12, satura=1.18, pie=0.0):
    x = np.maximum(x, 0) @ _ENT.T
    x = np.clip((np.log2(np.maximum(x, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = x * x
    x4 = x2 * x2
    y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    # «revelado»: potencia y saturación alrededor de la luminancia
    y = np.maximum(y, 0) ** contraste
    l = (y @ np.array((0.2126, 0.7152, 0.0722), F32))[..., None]
    y = l + (y - l) * satura
    y = y @ _SAL.T
    return np.clip(y + pie, 0, 1).astype(F32)               # ya codificada para pantalla (≈ γ 2,2)


def halo(x, U, fuerza=0.06, umbral=1.0):
    """la luz fuerte se derrama en la lente: suma de gaussianas sobre lo que pasa de `umbral`"""
    b = np.maximum(x - umbral, 0)
    b = np.minimum(b, 6.0)
    out = 0
    for s, a in ((3, 0.35), (12, 0.30), (45, 0.22), (150, 0.13)):
        out = out + a * blur(b, s * U)
    return x + fuerza * out + 0.012 * fuerza * blur(np.minimum(x, 4.0), 260 * U)


def grano(y, U, seed=1, f=0.018):
    r = np.random.default_rng(seed)
    H, W = y.shape[:2]
    g = blur(r.standard_normal((H, W), dtype=F32), max(0.55, 0.62 * U))
    g = g / g.std()
    c = blur(r.standard_normal((H, W, 3), dtype=F32), max(0.6, 0.8 * U))
    c = c / c.std()
    l = y.mean(-1, keepdims=True)
    k = f * (0.35 + 1.0 * np.sqrt(np.clip(l * (1 - l) * 4, 0, 1)))
    return y + k * (g[..., None] * 0.85 + 0.35 * c)


def revela(x, expo=1.0, vineta=0.22, frio=(0.985, 1.0, 1.03), calido=(1.02, 1.0, 0.965), contraste=1.12, satura=1.18, halos=0.06, seed=1, granof=0.016):
    H, W = x.shape[:2]
    U = np.sqrt(W * H) / 1440.0
    x = halo(np.maximum(x, 0) * expo, U, halos)
    yy, xx = np.mgrid[0:H, 0:W].astype(F32)
    r2 = ((xx / W - 0.5) ** 2 * 1.15 + (yy / H - 0.5) ** 2) * 2
    x = x * (1 - vineta * smooth(0.12, 1.0, r2))[..., None]
    y = agx(x, contraste, satura)
    l = y.mean(-1, keepdims=True)
    y = y * (np.array(frio, F32) * (1 - l) + np.array(calido, F32) * l)       # sombras frías, luces cálidas
    y = grano(y, U, seed, granof)
    return np.clip(y, 0, 1)


def guarda(y, ruta):
    from PIL import Image
    r = np.random.default_rng(3).random(y.shape, dtype=F32) - 0.5              # tramado: sin bandas
    Image.fromarray(np.clip(y * 255 + 0.5 + r, 0, 255).astype(np.uint8)).save(ruta)


if __name__ == '__main__':
    d = lee_exr(sys.argv[1])
    print({k: (v.shape, float(np.median(v))) for k, v in d.items() if hasattr(v, 'shape')})
    guarda(revela(d['rgb'], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0), sys.argv[2])
