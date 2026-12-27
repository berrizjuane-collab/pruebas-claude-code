"""toma.py — una toma: quién sale, cómo se planta, qué lleva puesto, dónde está quien mira y qué luz hay.

    python3 personas/<toma>.py boceto t1,t2…   la postura, en gris y al momento
    python3 personas/<toma>.py cose k          la ropa de la persona k, simulada durante toda la toma
    python3 personas/<toma>.py prueba t1,t2…   el color, pequeño y deprisa
    python3 personas/<toma>.py malla i n       la forma de cada instante (uno de cada n, empezando en i)
    python3 personas/<toma>.py pinta i n | t,  el color de cada instante clave y sus pinceladas
    python3 personas/<toma>.py repinta t,      solo las pinceladas
"""
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import bpy
import cv2

import equipo as EQ
import raster as RA
import sastre as SA
import vestir as VE
from figura import *
from montanero import manopla, polaina
from alpinista import gafas
import ropa as HZ

W, H = 1920, 1080


def malla(nom, V, F, C=None):
    """una malla grande, sin pasar por listas. V en ejes del cuerpo"""
    me = bpy.data.meshes.new(nom)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', bl(V).astype(np.float32).ravel())
    F = np.asarray(F, np.int32)
    k = F.shape[1]
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * k)
    me.polygons.foreach_set('loop_total', np.full(len(F), k, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.update()
    me.validate()
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    if C is not None:
        K.colorea(o, C)
    return o


def cielo(col, fuerza):
    w = bpy.context.scene.world.node_tree.nodes['Background']
    w.inputs[0].default_value, w.inputs[1].default_value = (*col, 1), fuerza


def panel(sitio, mira, fuerza, col, lado):
    import mathutils
    l = bpy.data.lights.new('panel', 'AREA')
    l.energy, l.color, l.size = fuerza, col, lado
    o = bpy.data.objects.new('panel', l)
    o.location = bl(sitio)
    o.rotation_euler = mathutils.Vector(bl(np.asarray(mira, float) - sitio)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    bpy.context.scene.collection.objects.link(o)


def prenda(ruta, i, nom, m, col=None, grueso=.0025, debajo=None, quita=None, pluma=False, idx=2, sub=1, costura=.55):
    """la prenda cosida, en el instante i, puesta. debajo: Bulto de lo que va por dentro. → puntos, caras, reposo, manga"""
    P, F, d = SA.puesta(ruta, i)
    P = alisa_borde(alisa(P, F, 1, .4), F)
    R, es = d['R'], d['manga']
    if debajo is not None:
        P, _ = debajo.fuera(P, .010, lejos=.12)
    if quita is not None:
        fu = quita(R, es)
        F = [f for f in F if not any(fu[j] for j in f)]
    o = nueva(nom, bl(P), F)
    if col is not None:
        C = np.tile(np.array(col, float), (len(P), 1))
        if pluma:
            C *= 1 - costura * d['hilo'][:, None]
        z = np.exp(-(np.abs(R[:, 0]) / .006) ** 2) * (R[:, 2] > 0) * (R[:, 1] > .0)                   # la cremallera
        K.colorea(o, np.clip(C * (1 - .6 * z[:, None]), 0, 1))
    o.modifiers.new('g', 'SOLIDIFY').thickness = grueso
    K.pon(o, m, idx, sub)
    return P, F, R, es


CINTURA = lambda V, s, es: np.exp(-((V[:, 1] - .165) / .030) ** 2)                                 # sin cinturón, los pantalones se caen: comprobado


def nailon(nom, col, atributo='tono'):
    return K.material(nom, col, .48, atributo=atributo, brillo=.26, relieve=((760, .0003), (60, .0012)), tinte=.08, pelusa=.18)


def algodon(nom, col, atributo='tono'):
    return K.material(nom, col, .84, atributo=atributo, brillo=.18, relieve=((700, .0005), (55, .0030)), tinte=.18, pelusa=.25)


class Toma:
    nombre, t0, t1, paso, cada = '', 0.0, 1.0, .1, 5
    REVELA = {}
    fijo = ('roca', 'nieve', 'suelo')                                                    # lo que no se mueve: va aparte, a muro.py
    muestras = 16

    def densos(self):
        return [round(self.t0 + self.paso * i, 2) for i in range(int(round((self.t1 - self.t0) / self.paso)) + 1)]

    def claves(self):
        return self.densos()[::self.cada]

    def cam(self, t):
        raise NotImplementedError

    def quienes(self, t):
        return range(len(self.gente))

    def figura(self, k):
        if k not in self._f:
            self._f[k] = Figura(*self.gente[k][:2], *(self.gente[k][3:4]))
        return self._f[k]

    _f = {}

    def ruta(self, k, pieza=''):
        return f'{CA}{self.nombre}_{k}{pieza}.npz'

    def i(self, t, k=0):
        return self.densos().index(round(t, 2))

    def prendas(self, k):
        """[(sufijo, patrón, opciones de SA.cose)]"""
        raise NotImplementedError

    def tiempos(self, k):
        return self.densos()

    def viste(self, k, f, t):
        raise NotImplementedError

    def decorado(self, t, fs):
        pass

    def luces(self, t):
        pass

    def monta(self, t):
        vacia()
        self._f.clear()
        fs = {}
        for k in self.quienes(t):
            f = self.figura(k)
            antes = {x.name for x in bpy.context.scene.objects}
            f.pose(t)
            self.viste(k, f, t)
            VE.etiqueta(antes, k)
            fs[k] = f
        self.decorado(t, fs)
        self.luces(t)
        c = self.cam(t)
        camara(c['ojo'], c['mira'], c['lente'], W, H, c.get('corr', (0, 0)))
        return fs

    def solo_fijo(self):
        for o in bpy.context.scene.objects:
            if o.type in ('MESH', 'CURVES') and o.name.split('.')[0] not in self.fijo:
                o.visible_camera = False

    def fondo_boceto(self):
        """[(V, F)] de lo que hay alrededor, para la vista en gris"""
        return []

    def boceto(self, ts, cam=None, nom='toma', n=3, esc=.62):
        tira = []
        for t in ts:
            c = cam or self.cam(t)
            ca_ = RA.CamaraB(W // 2, H // 2, c['ojo'], c['mira'], c['lente'], c.get('corr', (0, 0)))
            Vs, Fs, q, k0 = [], [], [], 0
            for V, F in self.fondo_boceto():
                F = np.asarray(F)
                F = F if F.shape[1] == 3 else np.concatenate([F[:, :3], F[:, [0, 2, 3]]])
                Vs.append(V); Fs.append(F + k0); q += [0] * len(F); k0 += len(V)
            for k in self.quienes(t):
                f = self.figura(k)
                f.pose(t)
                B = f.c.piel(slice(0, 13380))
                Fb = np.array([t_ for g in f.c.G['body'] for t_ in ((g[0], g[1], g[2]), (g[0], g[2], g[-1]))])
                Vs.append(B); Fs.append(Fb + k0); q += [1] * len(Fb); k0 += len(B)
                e = {l: round(float(e[0]), 3) for l, e in f.estira.items() if e[0] > .03}
                if e:
                    print(t, f.quien, 'no llega', e)
            V_, F_, q = np.concatenate(Vs).astype(np.float32), np.concatenate(Fs).astype(np.int32), np.array(q)
            Z_, T = RA.traza(ca_, V_, F_)
            nn = RA.normales_t(V_, F_)
            l = va((-.45, .75, .5))
            s = np.clip((nn @ l) * np.sign((nn * (np.array(c['ojo']) - V_[F_[:, 0]])).sum(1)), 0, 1)
            im = np.repeat(np.where(T >= 0, 40 + 200 * s[T], 25)[..., None], 3, -1)
            im[(T >= 0) & (q[T] == 1)] *= (.75, .9, 1.0)
            im = np.clip(im, 0, 255).astype(np.uint8)
            cv2.putText(im, f'{t:.2f}', (8, 22), 0, .6, (90, 220, 255), 1)
            tira.append(cv2.resize(im, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA))
        tira += [tira[0] * 0] * (-len(tira) % n)
        cv2.imwrite(f'{VER}boceto_{nom}.jpg', np.vstack([np.hstack(tira[i:i + n]) for i in range(0, len(tira), n)]))

    def main(self):
        q, r = sys.argv[1], sys.argv[2:]
        lista = lambda s: [float(x) for x in s.split(',') if x]
        if q == 'boceto':
            self.boceto(lista(r[0]), nom=r[1] if len(r) > 1 else self.nombre)
        elif q == 'cose':
            for k in [int(x) for x in r[0].split(',')]:
                f = self.figura(k)
                for su, pt, o in self.prendas(k):
                    if len(r) > 1 and su not in r[1:]:
                        continue
                    SA.cose(f, self.ruta(k, su), pt, self.tiempos(k), **o)
        elif q == 'prueba':
            import revela
            tira = []
            for t in lista(r[0]):
                ini = time.time()
                self.monta(t)
                bpy.context.scene.render.resolution_percentage = 50
                HZ.pases(f'{CA}prueba.exr', 12)
                C = revela.lee(f'{CA}prueba.exr')[0]
                im = revela.tono(C[..., :3], self.REVELA.get('expo', 1.0)) * np.clip(C[..., 3:], 0, 1) + 60 * (1 - np.clip(C[..., 3:], 0, 1))
                tira.append(np.clip(im, 0, 255)[..., ::-1].astype(np.uint8))
                print(t, f'{time.time() - ini:.0f} s', flush=True)
            n = min(2, len(tira))
            tira += [tira[0] * 0] * (-len(tira) % n)
            cv2.imwrite(f'{VER}prueba_{self.nombre}.jpg', np.vstack([np.hstack(tira[i:i + n]) for i in range(0, len(tira), n)]), [1, 90])
        elif q == 'detalle':                                                             # un trozo a tamaño real: t x0,x1,y0,y1 (fracciones, y hacia abajo)
            import revela
            t, (x0, x1, y0, y1) = float(r[0]), lista(r[1])
            self.monta(t)
            re_ = bpy.context.scene.render
            re_.use_border = re_.use_crop_to_border = True
            re_.border_min_x, re_.border_max_x, re_.border_min_y, re_.border_max_y = x0, x1, 1 - y1, 1 - y0
            HZ.pases(f'{CA}detalle.exr', 24)
            C = revela.lee(f'{CA}detalle.exr')[0]
            im = revela.tono(C[..., :3], self.REVELA.get('expo', 1.0)) * np.clip(C[..., 3:], 0, 1) + 60 * (1 - np.clip(C[..., 3:], 0, 1))
            cv2.imwrite(f'{VER}detalle_{r[2] if len(r) > 2 else self.nombre}.jpg', np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
        elif q in ('malla', 'pinta'):
            import piel
            ts = lista(r[0]) if ',' in r[0] or '.' in r[0] else (self.densos() if q == 'malla' else self.claves())[int(r[0])::int(r[1])]
            for t in ts:
                ru = f'{CA}{self.nombre}_{t:05.2f}'
                if (q == 'malla' and os.path.exists(ru + '.npz')) or (q == 'pinta' and '.' not in r[0] and os.path.exists(ru + '_t.npz')):
                    continue
                ini = time.time()
                self.monta(t)
                exporta(ru, dict(W=W, H=H, corr=(0, 0), **self.cam(t)) if 'corr' not in self.cam(t) else dict(W=W, H=H, **self.cam(t)))
                if q == 'pinta':
                    HZ.pases(ru + '.exr', self.muestras)
                    self.solo_fijo()
                    bpy.context.scene.render.resolution_percentage = 50
                    HZ.pases(ru + '_r.exr', self.muestras)
                    piel.clave(ru, seed=int(t * 100), **self.REVELA)
                print(self.nombre, t, f'{time.time() - ini:.0f} s', flush=True)
        elif q == 'repinta':
            import piel
            for t in lista(r[0]):
                piel.clave(f'{CA}{self.nombre}_{t:05.2f}', seed=int(t * 100), **self.REVELA)
        elif q == 'base':
            self.base()
