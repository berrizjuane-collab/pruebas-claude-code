"""ropa.py — patrones de anorak y pantalón sobre el cuerpo, y lo común a todas las tomas: cámara, sol y pases."""
import bpy
import numpy as np

from anorak import *


def camara(ojo, mira, foco, W, H, corr=(0.0, 0.0)):
    sc = bpy.context.scene
    o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(o)
    import mathutils
    a, b = mathutils.Vector(bl(ojo)), mathutils.Vector(bl(mira))
    o.location = a
    o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    o.data.lens, o.data.sensor_width, o.data.sensor_fit = foco, 36, 'HORIZONTAL'                 # la lente manda sobre el ancho, también en vertical
    o.data.shift_x, o.data.shift_y = corr
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    return o


def vacia():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    return sc


def sol(direccion, fuerza, color, ang=1.0):
    import mathutils
    l = bpy.data.lights.new('sol', 'SUN')
    l.energy, l.color, l.angle = fuerza, color, np.radians(ang)
    o = bpy.data.objects.new('sol', l)
    o.rotation_euler = mathutils.Vector(bl(direccion)).to_track_quat('-Z', 'Y').to_euler()   # direccion: hacia donde viaja la luz
    bpy.context.scene.collection.objects.link(o)


def pases(ruta, muestras):
    sc = bpy.context.scene
    vl = sc.view_layers[0]
    vl.use_pass_object_index = vl.use_pass_normal = vl.use_pass_z = True
    im = sc.render.image_settings
    if hasattr(im, 'media_type'):
        im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format, im.color_depth = 'OPEN_EXR_MULTILAYER', '16'
    sc.render.film_transparent = True
    sc.cycles.samples = muestras
    sc.cycles.max_bounces = 6
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
