"""gente.py — lo común a todas las personas de la pieza: brazos, piernas y manos que se colocan solos, cejas y lo que se lleva en la cabeza."""
import time

import bpy
import numpy as np

import piezas as K
from anorak import *
from cuerpo import Cuerpo, dedos, ik, rot
from ropa import camara, pases, sol, vacia

ss = K.ss
X, Y, Z = np.eye(3)


def peso(c, huesos, W=None):
    W = c.W if W is None else W
    return sum(W[:, c.ib[b]] for b in huesos)


def brazos(c, p, r, metas):
    """metas: {lado: (mano, codo)}: resuelve el brazo entero para que la muñeca llegue a su sitio"""
    c.posa(p, 1.0, r)
    for l, (mano, codo) in metas.items():
        a, b = ik(c, f'upperarm01.{l}', f'lowerarm01.{l}', f'wrist.{l}', mano, codo)
        p[f'upperarm01.{l}'], p[f'lowerarm01.{l}'] = [('a', a)], [('a', b)]
        c.posa(p, 1.0, r)
    return p


def piernas(c, p, r, metas):
    c.posa(p, 1.0, r)
    for l, (pie, rod) in metas.items():
        a, b = ik(c, f'upperleg01.{l}', f'lowerleg01.{l}', f'foot.{l}', pie, rod)
        p[f'upperleg01.{l}'] = p[f'upperleg02.{l}'] = [('a', a)]
        p[f'lowerleg01.{l}'] = [('a', b)]
        c.posa(p, 1.0, r)
    return p


def suaviza(P, n=12):
    """curva de Catmull–Rom por los puntos"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = Q[i - 1:i + 3]
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def ojo_ref(c):
    return c.V[np.unique([i for f in c.G['helper-l-eye'] for i in f])].mean(0)


def casquete(c, m, idx=2, baja=-0.32, sube=0.0, holgura=0.006, pliegue=0.0, canal=0.0, nuca=0.0, grueso=0.003, seed=2, sub=1, bulto=None, frente=0.0, cerca=1.1):
    """tela o pelo ceñidos al cráneo. baja: hasta qué ángulo desciende; sube: cuánto despeja la frente; nuca: cuánto cae por detrás"""
    n, k = 96, 44
    d = ojo_ref(c) - np.array((0.031, 0.8115, 0.120))
    ce = np.array((0, 0.832, 0.045)) + (0, d[1], d[2])
    P = c.V[np.unique([i for f in c.G['body'] for i in f])]
    P = P[(P[:, 1] > 0.80 + d[1]) & ((P[:, 1] > 0.85 + d[1]) | (np.abs(P[:, 0]) < 0.08))]
    D = P - ce
    L = np.linalg.norm(D, axis=1)
    dn = D / L[:, None]
    r = np.random.default_rng(seed).random(8) * 6.28
    V = []
    for i in range(k):
        q = 1 - i / (k - 1)
        for j in range(n):
            az = 2 * np.pi * j / n
            fr, at = max(0, np.cos(az)), max(0, -np.cos(az))
            e0 = baja - nuca * at + frente * fr ** cerca
            el = e0 + (np.pi / 2 - e0) * i / (k - 1)
            u = np.array((np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)))
            w = np.exp((dn @ u - 1) * 260)
            rr = (w * L).sum() / w.sum()
            pl = pliegue * (np.sin(5 * az + 7 * el + r[0]) + 0.7 * np.sin(9 * az - 6 * el + r[1]) + 0.5 * np.sin(3 * az + 13 * el + r[2])) * (0.3 + 0.7 * at) + canal * np.cos(az * 34)
            b = bulto(az, el) if bulto else 0.0
            V.append(ce + u * (rr + holgura + pl + b) + (0, sube * fr ** 1.2 * q ** 2.2, 0))
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    o = nueva('casquete', bl(np.array(V) @ c.Rg['head'].T + c.Tg['head'] + c.raiz), F)
    o.modifiers.new('g', 'SOLIDIFY').thickness = grueso
    return K.pon(o, m, idx, sub)


def en_cabeza(c, P):
    """de coordenadas relativas al centro de los ojos (reposo) al mundo, siguiendo la cabeza"""
    e = ojo_ref(c)
    return (np.asarray(P, float) + (0, e[1], e[2])) @ c.Rg['head'].T + c.Tg['head'] + c.raiz


def cejas(c, malla, color=(0.03, 0.018, 0.012), grueso=0.0036, dens=2.6e6, largo=0.0075):
    e = ojo_ref(c)
    def m(v):
        x = np.abs(v[:, 0])
        eje_ = e[1] + 0.025 + 0.06 * np.clip(x - 0.012, 0, 0.022) - 0.22 * np.clip(x - 0.036, 0, 1)
        gr = grueso * ss(0.054, 0.030, x) + 0.0008
        return 0.8 * ss(1.25, 0.55, np.abs(v[:, 1] - eje_) / gr) * ss(0.010, 0.017, x) * ss(0.054, 0.046, x) * (v[:, 2] > e[2] - 0.03)
    K.pelo('cejas', c, malla, m, dens, largo, lambda v: np.c_[np.sign(v[:, 0]), np.full(len(v), 0.30), np.full(len(v), -0.2)], 0.00007, color, 2, 0.25)


def orienta(c, p, r, l, hacia, dorso_a, reposo):
    """gira antebrazo y muñeca para que la mano apunte a `hacia` con el dorso mirando a `dorso_a`. reposo: normal del dorso en reposo"""
    p[f'lowerarm02.{l}'], p[f'wrist.{l}'] = [], [('a', hacia)]
    g = 0.0
    e = np.asarray(hacia, float) / np.linalg.norm(hacia)
    q = np.asarray(dorso_a, float) - e * (np.asarray(dorso_a, float) @ e)
    q /= np.linalg.norm(q)
    for _ in range(4):
        c.posa(p, 1.0, r)
        d = c.Rg[f'wrist.{l}'] @ reposo
        d -= e * (d @ e)
        d /= np.linalg.norm(d)
        g += np.degrees(np.arctan2(np.cross(d, q) @ e, d @ q))
        g = (g + 180) % 360 - 180
        p[f'lowerarm02.{l}'], p[f'wrist.{l}'] = [('t', 0.5 * g)], [('a', hacia), ('t', 0.5 * g)]
    c.posa(p, 1.0, r)
    return p


def pega(c, V, F, W, P, fuera=0.004, n=3):
    """empuja los puntos P fuera de la piel (V ya posados): para que collares y mechones descansen sobre el cuerpo"""
    from scipy.spatial import cKDTree
    N = normales(V, F)
    t = cKDTree(V)
    P = np.asarray(P, float).copy()
    for _ in range(n):
        d, i = t.query(P)
        h = ((P - V[i]) * N[i]).sum(1)
        P += N[i] * np.clip(fuera - h, 0, None)[:, None] * (d < 0.06)[:, None]
    return P


def alisa_borde(P, F, n=14):
    """quita la sierra que deja el corte de la malla: relaja los bordes libres a lo largo de sí mismos"""
    from collections import Counter
    e = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f)))
    b = np.array([k for k, v in e.items() if v == 1])
    if not len(b):
        return P
    P = P.copy()
    s0 = np.zeros((len(P), 1)); np.add.at(s0, b.ravel(), 1)
    k = s0[:, 0] > 0
    for _ in range(n):
        s = np.zeros_like(P)
        np.add.at(s, b[:, 0], P[b[:, 1]]); np.add.at(s, b[:, 1], P[b[:, 0]])
        P[k] = 0.4 * P[k] + 0.6 * s[k] / s0[k]
    return P
