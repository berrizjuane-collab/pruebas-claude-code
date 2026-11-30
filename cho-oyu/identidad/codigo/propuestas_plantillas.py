#!/usr/bin/env python3
"""Bocetos de las familias de plantillas del Cho Oyu (etapa 3): los fondos para los bloques de texto de la web.

    python3 propuestas_plantillas.py [familia ...]   # bocetos de la etapa 3, a ../propuestas/recursos/plantillas/

Cada familia sale de un material ligado a la montaña y a la identidad «Meseta»:
  sastrugi   la nieve que el viento talla en la meseta cimera
  turquesa   la piedra de la Diosa Turquesa, con su matriz en tela de araña
  sal        la costra de sal de los lagos de la meseta tibetana, la mercancía del Nangpa La
  tapial     la tierra apisonada del dzong de Tingri, con cal y la banda roja de tamarisco
  plata      la plata repujada del gau de los comerciantes y el melong, el espejo de metal
Todo es procedural y determinista (materiales.py): relieve, normales, luz rasante y especular.
"""
import os
import sys
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from materiales import (hexa, suave, mezcla, ruido, torcer, voronoi, normales, luz, difusa, especular,  # noqa: E402
                        oclusion, borde_irregular, guardar)

OUT = os.path.join(HERE, '..', 'propuestas', 'recursos', 'plantillas')
ALTURAS = {}      # campos de alturas que la página usa para reiluminar en vivo


# ------------------------------------------------------------------------------------------------ sastrugi
def _campo_sastrugi(shape, rng, escala=1.0, calma=None):
    """Crestas de nieve venteada: ruido estirado en la dirección del viento (x) y torcido, afilado en crestas,
    con la cara de barlovento (izquierda) abrupta y una rampa larga a sotavento, y festones encima."""
    H, W = shape
    n = ruido(shape, 80 * escala, rng, 4, 0.5, aniso=(1.0, 7.0))
    n = torcer(n, (ruido(shape, 220 * escala, rng, 3) - 0.5) * 120 * escala,
               (ruido(shape, 260 * escala, rng, 2) - 0.5) * 50 * escala)
    c = (1 - np.abs(2 * n - 1)) ** 3.0                                         # crestas afiladas
    k = np.exp(-np.arange(0, int(48 * escala)) / (14.0 * escala)).astype(np.float32)
    k = np.concatenate([np.zeros(len(k) - 1, np.float32), k]); k /= k.sum()
    h = ndi.convolve1d(c, k, axis=1, mode='reflect')                           # rampa a sotavento
    h += 0.25 * ruido(shape, 30 * escala, rng, 3, aniso=(1.0, 2.5)) * (0.4 + h)   # festones
    if calma is not None:
        h = h * (1 - 0.9 * calma)
    h += 0.01 * ruido(shape, 2.5, rng, 1)                                      # grano
    return h.astype(np.float32)


NIEVE_LUZ, NIEVE_MEDIA, NIEVE_SOMBRA = hexa('#F6FBF8'), hexa('#D3E7E1'), hexa('#7FA9A7')


def _pintar_nieve(h, el=17.0, relieve=60.0, frio=0.0):
    """Luz rasante desde la izquierda (oeste, a sotavento de nada: barlovento), con sombras arrojadas: se
    recorre cada fila hacia la derecha y un punto está en sombra si una cresta anterior lo tapa."""
    H, W = h.shape
    n = normales(h, relieve)
    L = luz(n, 270.0, el)
    s = difusa(n, L) / np.sin(np.radians(el))
    alt = h * relieve + np.arange(W, dtype=np.float32)[None, :] * np.tan(np.radians(el))
    tapa = np.maximum.accumulate(alt, axis=1)
    sombra = suave(0.0, 1.5, tapa - alt)
    sombra = ndi.gaussian_filter(sombra, 0.8)
    ao = oclusion(h * relieve, 5) * 0.5
    col = mezcla(NIEVE_MEDIA, NIEVE_LUZ, suave(0.35, 1.0, s))
    col = mezcla(col, hexa('#FFF9F0'), suave(1.3, 2.2, s) * (1 - sombra) * 0.7)   # caras al sol bajo, cálidas
    som = np.clip(sombra * (0.55 + 0.45 * suave(0.0, 0.6, ao)) + (1 - suave(0.0, 0.35, s)) * 0.45 * (1 - sombra), 0, 1)
    col = mezcla(col, NIEVE_SOMBRA, som)
    col = col + 35 * especular(n, L, 90)[..., None] * (1 - sombra[..., None])
    if frio:
        col = mezcla(col, hexa('#0A4F6E'), frio)
    return col


def _calma(shape, cx=0.5, cy=0.52, rx=0.36, ry=0.30):
    """La zona del texto: el viento ha dejado una placa lisa, sin crestas."""
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - cx) / rx) ** 2 + ((yy / H - cy) / ry) ** 2)
    return suave(1.15, 0.55, d)


def sastrugi(rng):
    out = {}
    # meseta: la placa ancha para texto largo
    shape = (700, 1400)
    h = _campo_sastrugi(shape, rng, 1.0, _calma(shape, 0.5, 0.5, 0.38, 0.34))
    ALTURAS['sastrugi_meseta'] = h
    out['meseta'] = (_pintar_nieve(h), borde_irregular(shape, rng, 0.035, 0.012, 60))
    # cornisa: el labio de nieve que el viento deja colgando sobre la cara norte; abre los capítulos
    shape = (620, 1400)
    H, W = shape
    h = _campo_sastrugi(shape, rng, 1.0, _calma(shape, 0.5, 0.6, 0.40, 0.30))
    xx = np.arange(W, dtype=np.float32)
    perfil = 0.11 * H + 0.05 * H * np.sin(xx / W * 5.3 + 1.2) + 0.03 * H * (ruido((1, W), 90, rng, 4)[0] - 0.5) * 2
    yy = np.arange(H, dtype=np.float32)[:, None]
    alfa = suave(-1.5, 1.5, yy - perfil[None, :]) * borde_irregular(shape, rng, 0.02, 0.01, 60)
    labio = np.exp(-((yy - perfil[None, :] - 10) / 9.0) ** 2)                # el borde redondeado y brillante
    h = h + 0.9 * labio
    col = _pintar_nieve(h)
    bajo = np.exp(-((yy - perfil[None, :] - 34) / 16.0) ** 2) * 0.35         # sombra bajo el labio
    col = col * (1 - bajo[..., None])
    out['cornisa'] = (col, alfa)
    # costra de viento: placas rotas de nieve endurecida; para los datos duros (la tormenta, las congelaciones)
    shape = (760, 1200)
    f1, f2, idx, _ = voronoi(shape, 9, rng, torsion=((ruido(shape, 120, rng, 3) - .5) * 70,
                                                    (ruido(shape, 120, rng, 3) - .5) * 70))
    grieta = suave(0, 7, f2 - f1)
    off = rng.random(idx.max() + 1).astype(np.float32)
    h = _campo_sastrugi(shape, rng, 0.8, _calma(shape, 0.5, 0.5, 0.42, 0.36) * 0.6)
    grieta = suave(0, 3.5, f2 - f1)
    h = h + off[idx] * 0.05 * grieta - (1 - grieta) * 0.05
    col = _pintar_nieve(h)
    col = mezcla(hexa('#2E5F5A'), col, suave(0.0, 0.6, grieta))
    out['costra'] = (col, borde_irregular(shape, rng, 0.04, 0.02, 50))
    # penacho: vertical, con la nieve barrida en estelas; para móvil y columnas
    shape = (1400, 820)
    H, W = shape
    h = _campo_sastrugi(shape, rng, 0.9, _calma(shape, 0.5, 0.56, 0.42, 0.30))
    col = _pintar_nieve(h)
    estela = ruido(shape, 18, rng, 3, aniso=(1.0, 14.0))
    yy = np.arange(H, dtype=np.float32)[:, None] / H
    polvo = suave(0.62, 0.95, estela) * suave(0.30, 0.0, yy)
    col = mezcla(col, hexa('#F6FBF8'), polvo * 0.8)
    alfa = borde_irregular(shape, rng, 0.04, 0.016, 50) * suave(0.0, 0.10, yy + (estela - 0.5) * 0.08)
    out['penacho'] = (col, alfa)
    return out


# ------------------------------------------------------------------------------------------------ turquesa
TQ = [hexa('#3FA79C'), hexa('#5CC6BA'), hexa('#7EDBCB'), hexa('#B5EBDD')]      # de la veta honda al tiza


def _piedra_turquesa(shape, rng, celdas=90, calma=None, escala=1.0):
    """Color de la turquesa (manchas de tono y zonas de tiza) y su matriz en tela de araña: los bordes de un
    Voronoi deformado, de grosor irregular, con el núcleo pardo oscuro de limonita y un halo ocre."""
    H, W = shape
    t = ruido(shape, 160 * escala, rng, 4)
    col = mezcla(TQ[0], TQ[1], suave(0.15, 0.55, t))
    col = mezcla(col, TQ[2], suave(0.5, 0.85, t))
    tiza = suave(0.72, 0.9, ruido(shape, 60 * escala, rng, 3))
    col = mezcla(col, TQ[3], tiza * 0.6)
    # puntos de la matriz: menos densos donde va el texto
    pts = rng.random((celdas * 3, 2)) * [W, H]
    if calma is not None:
        keep = rng.random(len(pts)) > calma[np.clip(pts[:, 1].astype(int), 0, H - 1), np.clip(pts[:, 0].astype(int), 0, W - 1)] * 0.85
        pts = pts[keep][:celdas] if keep.sum() > celdas else pts[keep]
    else:
        pts = pts[:celdas]
    tor = ((ruido(shape, 70 * escala, rng, 3) - 0.5) * 50 * escala, (ruido(shape, 70 * escala, rng, 3) - 0.5) * 50 * escala)
    f1, f2, _, _ = voronoi(shape, len(pts), rng, puntos=pts, torsion=tor)
    ancho = 0.6 + 3.2 * ruido(shape, 50 * escala, rng, 3) ** 2
    vena = suave(ancho, 0.0, f2 - f1)
    halo = suave(ancho * 3.2, ancho, f2 - f1) * (1 - vena)
    huecos = suave(0.55, 0.75, ruido(shape, 30 * escala, rng, 2))                # venas que se interrumpen
    vena = vena * (0.35 + 0.65 * huecos)
    col = mezcla(col, hexa('#8C6B3E'), halo * 0.55)
    col = mezcla(col, hexa('#2B2017'), vena)
    pirita = (rng.random(shape) > 0.9993).astype(np.float32)
    pirita = ndi.gaussian_filter(pirita, 1.0) * 6 * vena
    col = mezcla(col, hexa('#E3C46A'), np.clip(pirita, 0, 1))
    return col, vena


def _pulir(col, h, vena, az=315.0, el=48.0, brillo=1.0, relieve=50.0):
    h = h - vena * 0.006                                                         # la matriz, más blanda, queda hundida
    n = normales(h, relieve)
    L = luz(n, az, el)
    d = difusa(n, L)
    out = col * (0.62 + 0.45 * d[..., None])
    out = out + 255 * 0.55 * brillo * especular(n, L, 70)[..., None]
    # reflejo de entorno: una ventana clara en la parte alta de la piedra pulida
    refl = suave(0.25, 0.9, -n[..., 1]) * suave(0.6, 0.95, n[..., 2]) * 0.0
    return out + refl[..., None] * 40


def _bisel(alfa, ancho):
    d = ndi.distance_transform_edt(alfa > 0.5).astype(np.float32)
    return suave(0, ancho, d)


def turquesa(rng):
    out = {}
    # tabla: la placa pulida para el nombre, las citas y los nombres de lugar
    shape = (680, 1300)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = 46.0
    dx = np.maximum(np.maximum(r + 26 - xx, xx - (W - 27 - r)), 0); dy = np.maximum(np.maximum(r + 26 - yy, yy - (H - 27 - r)), 0)
    alfa = suave(1.5, -1.5, np.hypot(dx, dy) - r)
    calma = _calma(shape, 0.5, 0.5, 0.36, 0.34)
    col, vena = _piedra_turquesa(shape, rng, 70, calma)
    h = _bisel(alfa, 34) * 1.0
    out['tabla'] = (_pulir(col, h, vena), alfa)
    # cabujón: la piedra en cúpula para una sola cifra
    shape = (480, 720)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = ((xx - W / 2) / (W / 2 - 14)) ** 2 + ((yy - H / 2) / (H / 2 - 14)) ** 2
    alfa = suave(1.0, 0.985, e)
    col, vena = _piedra_turquesa(shape, rng, 26, _calma(shape, 0.5, 0.5, 0.33, 0.30), 0.7)
    h = np.sqrt(np.clip(1 - e, 0, 1)) * 0.9
    out['cabujon'] = (_pulir(col, h, vena, relieve=160, brillo=1.4), alfa)
    # teselas: tira de mosaico, para separar capítulos y como pie de lámina
    shape = (220, 1400)
    H, W = shape
    col, vena = _piedra_turquesa(shape, rng, 160)
    lado, junta = 66, 6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    jit = ruido(shape, 30, rng, 2) * 2.5
    gx = np.mod(xx + jit, lado); gy = np.mod(yy - 10 + jit, lado)
    tes = suave(0.5, 2.0, np.minimum(np.minimum(gx, lado - gx), np.minimum(gy, lado - gy)) - junta / 2)
    fila = ((yy - 10) // lado).astype(int); colu = ((xx) // lado).astype(int)
    tono = np.random.default_rng(7).random((10, 40)).astype(np.float32)
    col = col * (0.88 + 0.22 * tono[np.clip(fila, 0, 9), np.clip(colu, 0, 39)])[..., None]
    col = mezcla(hexa('#1B2A24'), col, tes)                                       # la junta, oscura
    h = tes * 0.4
    alfa = ((yy > 8) & (yy < 10 + 3 * lado)).astype(np.float32)
    out['teselas'] = (_pulir(col, h, vena, relieve=20), alfa)
    # esquirla: fragmento roto con fractura concoidea mate; para notas al margen
    shape = (640, 900)
    H, W = shape
    ang = np.sort(rng.uniform(0, 2 * np.pi, 9))
    rad = rng.uniform(0.78, 1.0, 9)
    from PIL import Image, ImageDraw
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([(W / 2 + np.cos(a) * r * W * 0.47, H / 2 + np.sin(a) * r * H * 0.46) for a, r in zip(ang, rad)], fill=255)
    m = np.asarray(m, np.float32) / 255
    ruidoso = ruido(shape, 25, rng, 3)
    alfa = suave(0.45, 0.55, ndi.gaussian_filter(m, 6) + (ruidoso - 0.5) * 0.25)
    col, vena = _piedra_turquesa(shape, rng, 45, _calma(shape, 0.5, 0.5, 0.34, 0.32), 0.8)
    borde = 1 - _bisel(alfa, 28)
    concoide = np.sin(ndi.distance_transform_edt(alfa > 0.5) / 4.5) * borde
    h = (1 - borde) * 0.6 + concoide * 0.08
    col = mezcla(col, col * 0.82 + 20, borde * 0.7)                              # la fractura es mate
    out['esquirla'] = (_pulir(col, h, vena, relieve=40, brillo=1.0) * 1.0, alfa)
    return out


# ------------------------------------------------------------------------------------------------ sal
SAL_LUZ, SAL_MEDIA, SAL_SOMBRA = hexa('#F7F6F1'), hexa('#E4E0D7'), hexa('#A9A79F')


def _cristales(shape, rng, densidad=0.0016):
    """Destellos de los cristales de sal: puntos que reflejan la luz, con una cruz muy tenue."""
    pts = (rng.random(shape) < densidad).astype(np.float32) * rng.random(shape).astype(np.float32)
    brillo = ndi.gaussian_filter(pts, 0.7) * 5
    cruz = ndi.convolve(pts, np.eye(1, 9, 4).repeat(9, 0).T * 0 + _cruz(9), mode='constant') * 0.6
    return np.clip(brillo + cruz, 0, 1)


def _cruz(n):
    k = np.zeros((n, n), np.float32)
    k[n // 2, :] = np.linspace(0, 1, n // 2 + 1).tolist() + np.linspace(1, 0, n // 2 + 1)[1:].tolist()
    k[:, n // 2] = k[n // 2, :]
    return k


def _salar(shape, rng, celdas, calma=None):
    """Polígonos de la costra de sal: el agua al evaporarse la agrieta en celdas y la sal crece en los bordes,
    que quedan levantados en rebordes blancos; dentro, la costra es casi plana, con grano de cristal."""
    H, W = shape
    tor = ((ruido(shape, 90, rng, 3) - 0.5) * 34, (ruido(shape, 90, rng, 3) - 0.5) * 34)
    f1, f2, idx, pts = voronoi(shape, celdas, rng, torsion=tor)
    e = f2 - f1
    reborde = suave(16, 1.5, e)
    surco = suave(2.2, 0.0, e)
    h = reborde * 1.0 - surco * 0.8 + 0.12 * suave(0, 60, f1)
    h += 0.08 * ruido(shape, 6, rng, 2)
    if calma is not None:
        h = h * (1 - 0.55 * calma)
    tono = np.random.default_rng(3).random(idx.max() + 1).astype(np.float32)[idx]
    return h.astype(np.float32), surco, tono


def _pintar_sal(h, surco, tono, rng, relieve=14.0, az=300.0, el=40.0):
    n = normales(h, relieve)
    L = luz(n, az, el)
    d = difusa(n, L) / np.sin(np.radians(el))
    col = mezcla(SAL_SOMBRA, SAL_MEDIA, suave(0.2, 0.8, d))
    col = mezcla(col, SAL_LUZ, suave(0.8, 1.2, d))
    col = col * (0.97 + 0.05 * tono[..., None])
    col = mezcla(col, hexa('#EADCD6'), suave(0.7, 1.0, tono) * 0.35)             # celdas rosadas: barro y algas
    col = mezcla(col, hexa('#5E5A52'), surco * 0.85)                              # el fondo de la grieta
    col = col + 255 * 0.8 * _cristales(h.shape, rng)[..., None]
    return col


def sal(rng):
    out = {}
    # salar: la costra extendida, para cronologías y cifras del paso
    shape = (700, 1400)
    h, surco, tono = _salar(shape, rng, 70, _calma(shape, 0.5, 0.5, 0.38, 0.34))
    out['salar'] = (_pintar_sal(h, surco, tono, rng), borde_irregular(shape, rng, 0.035, 0.02, 40))
    # ladrillo: el bloque de sal cortado para la caravana, atado con cuerda de pelo de yak; para una cifra
    shape = (620, 1000)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    corte = ruido(shape, 8, rng, 2, aniso=(1.0, 30.0))                           # las estrías de la sierra
    h = 0.15 * corte + 0.2 * ruido(shape, 120, rng, 3)
    alfa = borde_irregular(shape, rng, 0.05, 0.022, 70, suavidad=1.0)
    h = h + _bisel(alfa, 22) * 0.8
    col = _pintar_sal(h, np.zeros(shape, np.float32), np.full(shape, 0.5, np.float32), rng, relieve=30)
    for cx in (0.22, 0.78):                                                       # las dos vueltas de cuerda
        x0 = cx * W + (ruido((1, H), 60, rng, 2)[0] - 0.5)[:, None] * 10
        banda = suave(26, 20, np.abs(xx - x0))
        trenza = 0.5 + 0.5 * np.sin((yy * 0.9 + (xx - x0) * 1.4) / 4.0)
        cuerda = mezcla(hexa('#2A1E17'), hexa('#6B5440'), trenza)
        col = mezcla(col, cuerda, banda)
        col = col * (1 - 0.25 * suave(34, 26, np.abs(xx - x0)) * (1 - banda))[..., None]
    out['ladrillo'] = (col, alfa)
    # veta: corte de la costra en capas de sal y barro; para tablas y datos en columnas
    shape = (640, 1300)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ond = (ruido(shape, 260, rng, 3) - 0.5) * 46
    y2 = yy + ond
    lam = np.floor(y2 / 14.0)                                                    # láminas de un año de evaporación
    tonos = np.random.default_rng(11).random(200).astype(np.float32)
    t = tonos[np.clip(lam.astype(int) + 20, 0, 199)]
    barro = ((t > 0.86) * suave(0.3, 0.55, ruido(shape, 160, rng, 2, aniso=(1.0, 5.0)))).astype(np.float32)
    col = mezcla(hexa('#E3DED4'), hexa('#F7F5EF'), t)
    col = mezcla(col, hexa('#9A8E7E'), barro * 0.85)
    lin = suave(1.2, 0.0, np.mod(y2, 14.0)) * 0.15                               # el filo de cada lámina
    h = 0.12 * ruido(shape, 5, rng, 2) + lin
    n = normales(h, 18)
    d = difusa(n, luz(n, 300, 40)) / np.sin(np.radians(40))
    col = col * (0.86 + 0.16 * np.clip(d, 0, 1.4))[..., None]
    col = col + 255 * 0.7 * _cristales(shape, rng, 0.001)[..., None]
    out['veta'] = (col, borde_irregular(shape, rng, 0.04, 0.02, 60))
    # terrón: un trozo de costra, para una sola cifra al margen
    shape = (460, 640)
    h, surco, tono = _salar(shape, rng, 9)
    alfa = borde_irregular(shape, rng, 0.08, 0.06, 60, suavidad=1.0)
    h = h + _bisel(alfa, 30) * 0.6
    out['terron'] = (_pintar_sal(h, surco, tono, rng, relieve=22), alfa)
    return out


# ------------------------------------------------------------------------------------------------ tapial
TIERRA = [hexa('#B39370'), hexa('#A58466'), hexa('#BE9E78'), hexa('#9C7C5E'), hexa('#AE8C69')]
CAL = hexa('#EFEDE5')


def _tapial(shape, rng, tongada=54, ruina=True):
    """Muro de tierra apisonada: tongadas (cada vertido entre los tableros del encofrado) de tono distinto, con
    la línea de compactación abajo, grava y paja, los mechinales de las agujas del encofrado y la erosión de la
    lluvia; arriba, el borde roto de la ruina."""
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ond = (ruido(shape, 300, rng, 2) - 0.5) * 10
    y2 = yy + ond
    capa = np.floor(y2 / tongada).astype(int)
    dentro = np.mod(y2, tongada) / tongada
    tonos = np.random.default_rng(5).integers(0, len(TIERRA), 64)
    base = np.stack(TIERRA)[tonos[np.clip(capa + 8, 0, 63)]]
    col = base * (0.94 + 0.10 * dentro[..., None])                               # la tongada se aprieta abajo
    comp = suave(0.10, 0.0, dentro) + suave(0.93, 1.0, dentro) * 0.5
    col = col * (1 - 0.22 * comp[..., None])
    grano = ruido(shape, 2.5, rng, 2)
    col = col * (0.9 + 0.2 * grano[..., None])
    grava = (rng.random(shape) > 0.9975).astype(np.float32)
    grava = ndi.grey_dilation(grava, size=(3, 4)) * rng.random(shape).astype(np.float32)
    col = mezcla(col, hexa('#6E5A48'), np.clip(grava * 1.4, 0, 1) * 0.8)
    paja = ndi.convolve((rng.random(shape) > 0.9992).astype(np.float32), np.eye(7, dtype=np.float32), mode='constant')
    col = mezcla(col, hexa('#D9C08E'), np.clip(paja, 0, 1) * 0.8)
    # mechinales: los huecos de las agujas del encofrado, en fila en algunas juntas
    for c in range(0, H // tongada + 1, 2):
        y0 = c * tongada - 4
        for x0 in range(int(rng.uniform(60, 160)), W, int(rng.uniform(210, 260))):
            hueco = suave(9, 6, np.abs(xx - x0)) * suave(7, 4, np.abs(yy - y0))
            col = mezcla(col, hexa('#2E2419'), hueco)
    # erosión vertical de la lluvia
    lluvia = ruido(shape, 14, rng, 3, aniso=(9.0, 1.0))
    col = col * (1 - 0.12 * suave(0.6, 0.9, lluvia)[..., None])
    alfa = np.ones(shape, np.float32)
    if ruina:
        perfil = 0.10 * H + (ruido((1, W), 120, rng, 4)[0] - 0.5) * 0.16 * H
        alfa = suave(-1.5, 1.5, yy - perfil[None, :])
    return col, alfa, y2


def _encalar(col, rng, desgaste=0.35, chorreo=True):
    """Lechada de cal a brocha: cubre casi todo, se gasta y deja ver la tierra, y chorrea desde arriba."""
    H, W = col.shape[:2]
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    capa = ruido((H, W), 90, rng, 4)
    brocha = ruido((H, W), 12, rng, 2, aniso=(1.0, 6.0))
    cubre = suave(desgaste - 0.1, desgaste + 0.1, capa * 0.8 + brocha * 0.3)
    if chorreo:
        gotas = ruido((H, W), 10, rng, 2, aniso=(14.0, 1.0))
        cubre = np.maximum(cubre, suave(0.55, 0.7, gotas) * suave(0.55, 0.05, yy / H))
    blanco = CAL * (0.93 + 0.07 * brocha[..., None])
    return mezcla(col, blanco, np.clip(cubre, 0, 1) * 0.96)


def tapial(rng):
    out = {}
    shape = (720, 1400)
    col, alfa, _ = _tapial(shape, rng)
    out['muro'] = (col, alfa * borde_irregular(shape, rng, 0.0, 0.008, 60))
    shape = (700, 1300)
    col, _, y2 = _tapial(shape, rng, ruina=False)
    col = _encalar(col, rng, 0.30)
    t = np.mod(y2, 54) / 54
    bulto = 0.4 * suave(0.0, 0.25, t) * suave(1.0, 0.7, t) + 0.5 * ruido(shape, 60, rng, 3) + 0.2 * ruido(shape, 10, rng, 2, aniso=(1.0, 5.0))
    n = normales(bulto.astype(np.float32), 9)
    d = difusa(n, luz(n, 300, 35)) / np.sin(np.radians(35))
    col = col * (0.86 + 0.16 * np.clip(d, 0, 1.3))[..., None]
    out['cal'] = (col, borde_irregular(shape, rng, 0.02, 0.01, 80))
    # penbé: la banda de ramas de tamarisco teñidas de rojo bajo el alero de templos y fortalezas
    shape = (240, 1400)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    col = np.zeros((H, W, 3), np.float32) + hexa('#5A1E1A')
    puntas = rng.random((5200, 2)) * [W, H * 0.62] + [0, H * 0.19]
    f1, _, _, _ = voronoi(shape, len(puntas), rng, puntos=puntas)
    rama = suave(4.2, 2.0, f1)
    tono = ruido(shape, 6, rng, 2)
    col = mezcla(col, mezcla(hexa('#7A2A22'), hexa('#9B3B2C'), tono), rama)
    col = col * (0.85 + 0.25 * ruido(shape, 40, rng, 2))[..., None]
    for y0, y1 in ((0, 0.17), (0.83, 1.0)):                                       # filetes de cal arriba y abajo
        franja = (yy >= y0 * H) & (yy <= y1 * H)
        col[franja] = (CAL * (0.92 + 0.08 * ruido(shape, 8, rng, 1)[..., None]))[franja]
    for x0 in np.linspace(W * 0.12, W * 0.88, 4):                               # emblemas dorados redondos
        dd = np.hypot(xx - x0, yy - H / 2)
        disco = suave(40, 37, dd)
        col = mezcla(col, mezcla(hexa('#8C6A2E'), hexa('#E2BE6A'), suave(36, 10, dd) * (0.5 + 0.5 * np.cos(dd / 4.0))), disco)
    out['penbe'] = (col, np.ones(shape, np.float32))
    # ventana: el marco negro trapezoidal sobre el muro encalado, con su cenefa de tela
    shape = (900, 900)
    H, W = shape
    col, _, _ = _tapial(shape, rng, ruina=False)
    col = _encalar(col, rng, 0.25, chorreo=False)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (yy - 0.20 * H) / (0.72 * H)
    medio = 0.30 + 0.07 * np.clip(t, 0, 1)
    marco = (t >= 0) & (t <= 1) & (np.abs(xx - W / 2) < medio * W)
    marco = ndi.gaussian_filter(marco.astype(np.float32), 1.2)
    col = mezcla(col, hexa('#191513') * (0.9 + 0.2 * ruido(shape, 30, rng, 2))[..., None], marco)
    hueco = (np.abs(xx - W / 2) < 0.205 * W) & (yy > 0.30 * H) & (yy < 0.86 * H)
    col = mezcla(col, hexa('#0B2621'), ndi.gaussian_filter(hueco.astype(np.float32), 1.0))   # dentro, la noche
    cen = (yy > 0.15 * H) & (yy < 0.235 * H) & (np.abs(xx - W / 2) < 0.34 * W)
    plie = np.mod(xx, 26) / 26
    tela = mezcla(hexa('#8E2A28'), hexa('#B23B33'), suave(0.2, 0.5, plie) * suave(0.95, 0.6, plie))
    tela = mezcla(tela, hexa('#22406E'), ((yy > 0.205 * H) & (yy < 0.222 * H)).astype(np.float32))
    col = mezcla(col, tela, cen.astype(np.float32))
    out['ventana'] = (col, borde_irregular(shape, rng, 0.02, 0.01, 80))
    return out


# ------------------------------------------------------------------------------------------------ plata
def _metal(n, claro, medio, oscuro, brillo=1.0):
    """Reflejo de estudio: el vector reflejado barre un entorno de bandas (una ventana clara arriba, una franja
    oscura, un suelo medio), de modo que cualquier curvatura de la chapa pinta reflejos vivos; más el
    especular de la luz principal."""
    rx = 2 * n[..., 2] * n[..., 0]
    ry = 2 * n[..., 2] * n[..., 1]
    t = ry * 0.85 + rx * 0.35
    env = mezcla(medio, claro, np.exp(-((t + 0.10) / 0.10) ** 2))
    env = mezcla(env, oscuro, np.exp(-((t - 0.10) / 0.08) ** 2) * 0.85)
    env = mezcla(env, claro, np.exp(-((t + 0.42) / 0.05) ** 2) * 0.6)
    env = mezcla(env, oscuro, suave(0.25, 0.6, t) * 0.7)
    L = luz(n, 315, 45)
    return env + 255 * 0.55 * brillo * especular(n, L, 80)[..., None]


PLATA = (hexa('#F4F7F6'), hexa('#7C8986'), hexa('#1F2624'))
COBRE = (hexa('#F8C9A0'), hexa('#9A5233'), hexa('#331810'))


def _martillado(shape, rng, celda=34):
    """Las huellas del martillo de aplanar: cazoletas suaves, y la chapa un poco abombada (su reflejo cambia
    de un lado a otro, como en la plata de verdad)."""
    H, W = shape
    f1, f2, _, _ = voronoi(shape, int(H * W / celda ** 2), rng)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    combo = 6.0 * (((xx / W) - 0.35) ** 2) + 2.0 * (((yy / H) - 0.4) ** 2)
    cazo = ndi.gaussian_filter(np.clip(1 - (f1 / (celda * 0.7)) ** 2, 0, 1), 2.5)
    return -cazo * 0.35 + combo * 1.6


def _repujado(shape, figuras):
    """Relieve del repujado: figuras dibujadas en PIL (cuentas, volutas, pétalos) y difuminadas."""
    from PIL import Image, ImageDraw
    H, W = shape
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    figuras(d, W, H)
    a = np.asarray(m, np.float32) / 255
    return ndi.gaussian_filter(a, 2.2) * 0.9 + ndi.gaussian_filter(a, 6) * 0.4


def _cuentas(d, W, H, m, r, paso):
    for x in np.arange(m, W - m + 1, paso):
        for y in (m, H - m):
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    for y in np.arange(m + paso, H - m, paso):
        for x in (m, W - m):
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def _voluta(d, cx, cy, R, sentido=1, fill=255, w=6):
    for k in range(5):
        r = R * (1 - k * 0.18)
        a0 = 0 if sentido > 0 else 180
        d.arc([cx - r, cy - r, cx + r, cy + r], a0 + k * 40, a0 + k * 40 + 220, fill=fill, width=w)


def _piedra(col, alfa_h, cx, cy, r, color, rng):
    H, W = col.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dd = np.hypot(xx - cx, yy - cy)
    domo = np.sqrt(np.clip(1 - (dd / r) ** 2, 0, 1))
    n = normales(domo, r * 0.9)
    L = luz(n, 315, 45)
    c = color * (0.65 + 0.45 * difusa(n, L)[..., None]) + 255 * 0.7 * especular(n, L, 50)[..., None]
    engaste = suave(r + 6, r + 3, dd) - suave(r + 1, r - 1, dd)
    out = mezcla(col, c, suave(r, r - 1.5, dd))
    return mezcla(out, hexa('#D8DEDB'), np.clip(engaste, 0, 1) * 0.8), np.maximum(alfa_h, suave(r + 6, r + 3, dd))


def plata(rng):
    out = {}
    # lámina: placa repujada con orla de cuentas y volutas en las esquinas; el centro, aplanado a martillo
    shape = (680, 1300)
    H, W = shape

    def fig(d, W, H):
        _cuentas(d, W, H, 34, 9, 30)
        d.rectangle([62, 62, W - 62, H - 62], outline=255, width=5)
        for (cx, cy, s_) in ((120, 120, 1), (W - 120, 120, -1), (120, H - 120, 1), (W - 120, H - 120, -1)):
            _voluta(d, cx, cy, 46, s_)
    h = _repujado(shape, fig) + 0.03 * _martillado(shape, rng) * (1 - 0.85 * _calma(shape, 0.5, 0.5, 0.40, 0.38))
    n = normales(h, 26)
    col = _metal(n, *PLATA)
    alfa = borde_irregular(shape, rng, 0.006, 0.0, 200, suavidad=1.0)
    for (cx, cy, c) in ((W / 2, 34, hexa('#5FC9BE')), (W / 2, H - 34, hexa('#5FC9BE')), (34, H / 2, hexa('#E2554E')), (W - 34, H / 2, hexa('#E2554E'))):
        col, _ = _piedra(col, alfa, cx, cy, 16, c, rng)
    out['lamina'] = (col, alfa)
    # gau: el relicario de los viajeros; su ventana en arco guarda la cita, la cumbre o el nombre
    shape = (1000, 820)
    H, W = shape

    def fig2(d, W, H):
        _cuentas(d, W, H, 30, 8, 28)
        d.rounded_rectangle([56, 56, W - 56, H - 56], radius=40, outline=255, width=6)
        for k in range(9):                                                        # pétalos de loto en la base
            x = 120 + k * (W - 240) / 8
            d.ellipse([x - 26, H - 150, x + 26, H - 82], outline=255, width=5)
        _voluta(d, W / 2 - 120, 130, 40, 1); _voluta(d, W / 2 + 120, 130, 40, -1)
    h = _repujado(shape, fig2) + 0.05 * _martillado(shape, rng)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    arco_c = (W / 2, 0.40 * H); R = 0.30 * W
    ventana = ((np.abs(xx - W / 2) < R) & (yy > arco_c[1]) & (yy < 0.80 * H)) | (np.hypot(xx - arco_c[0], yy - arco_c[1]) < R)
    ventana = ndi.gaussian_filter(ventana.astype(np.float32), 1.0)
    reborde = np.clip(ndi.gaussian_filter(ventana, 5) - ventana, 0, 1) * 6
    h = h * (1 - ventana) + reborde * 0.5
    n = normales(h, 26)
    col = _metal(n, *PLATA)
    col = mezcla(col, hexa('#0B2621'), ventana)                                  # dentro, la noche de la meseta
    alfa = np.ones(shape, np.float32)
    for (cx, cy, c, r) in ((W / 2, 112, hexa('#5FC9BE'), 30), (110, H / 2, hexa('#E2554E'), 18), (W - 110, H / 2, hexa('#E2554E'), 18)):
        col, _ = _piedra(col, alfa, cx, cy, r, c, rng)
    out['gau'] = (col, alfa * borde_irregular(shape, rng, 0.006, 0.0, 200))
    # melong: el espejo de metal pulido; devuelve el horizonte
    shape = (760, 760)
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dd = np.hypot(xx - W / 2, yy - H / 2)
    Rm = W / 2 - 12
    plato = 0.25 * np.sqrt(np.clip(1 - (dd / Rm) ** 2, 0, 1))
    canto = np.exp(-((dd - (Rm - 22)) / 9.0) ** 2) * 0.8
    h = plato + canto
    n = normales(h, 90)
    h = h + 0.15 * ((xx / W - 0.3) ** 2 + (yy / H - 0.3) ** 2)
    n = normales(h, 90)
    col = _metal(n, hexa('#F4F0E2'), hexa('#9C8E6C'), hexa('#2E2719'))         # bronce blanco, más cálido
    alfa = suave(Rm + 1, Rm - 1, dd)
    out['melong'] = (col, alfa)
    # chapa: plaquita de cobre remachada para una cifra
    shape = (360, 620)
    H, W = shape
    h = 0.03 * _martillado(shape, rng, 24) * (1 - 0.8 * _calma(shape, 0.5, 0.5, 0.42, 0.40))
    alfa = borde_irregular(shape, rng, 0.03, 0.004, 200, suavidad=1.0)
    h = h + _bisel(alfa, 16) * 0.6
    n = normales(h, 30)
    col = _metal(n, *COBRE)
    for (cx, cy) in ((34, 34), (W - 34, 34), (34, H - 34), (W - 34, H - 34)):
        dd = np.hypot(*np.mgrid[0:H, 0:W][::-1].astype(np.float32) - np.array([cx, cy])[:, None, None])
        col = mezcla(col, mezcla(hexa('#5A2A1A'), hexa('#F2C08E'), suave(9, 2, dd)), suave(11, 9, dd))
    out['chapa'] = (col, alfa)
    return out


FAMILIAS = {'sastrugi': sastrugi, 'turquesa': turquesa, 'sal': sal, 'tapial': tapial, 'plata': plata}


def main(nombres):
    os.makedirs(OUT, exist_ok=True)
    for i, nom in enumerate(FAMILIAS):
        if nombres and nom not in nombres:
            continue
        rng = np.random.default_rng(1954 + i)
        for var, (rgb, alfa) in FAMILIAS[nom](rng).items():
            ruta = os.path.join(OUT, f'{nom}_{var}.webp')
            guardar(rgb, alfa, ruta)
            print(nom, var, rgb.shape[1], 'x', rgb.shape[0], os.path.getsize(ruta) // 1024, 'KB', flush=True)
    from PIL import Image
    for k, h in ALTURAS.items():                     # relieve a 8 bits y mitad de tamaño, para el lienzo de la página
        h2 = ndi.zoom(h, 0.5, order=1)
        h2 = (h2 - h2.min()) / (h2.max() - h2.min() + 1e-6)
        Image.fromarray((h2 * 255).astype(np.uint8), 'L').save(os.path.join(OUT, f'{k}_altura.png'), optimize=True)


if __name__ == '__main__':
    main(sys.argv[1:])
