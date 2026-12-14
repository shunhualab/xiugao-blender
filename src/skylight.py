"""
[INPUT]: 复用 daylight 的多重散射天空、云层与谷地体积。世界坐标以北为正 Y。
[OUTPUT]: set_light(scene, key) 同步天空方位、太阳投影、云量、雾和摄影曝光。
[POS]: 航拍工程共用一套自然光。对照时只切换天气，不随相机改变灯光。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, radians, sin

import bpy
from mathutils import Vector


LIGHTS = {
    'east': (115, 40, .70, 6.3, (1, .898, .77), .030, 3.0, 5650, -.30),
    'west': (241, 32, .79, 6.9, (1, .834, .665), .040, 3.2, 5800, .02),
    'cloud': (139, 49, 16, 1.5, (1, .94, .87), .055, 9.8, 6100, .05),
}
MAIN = 'west'


def set_light(scene, key):
    heading, height, diameter, energy, color, strength, light, balance, ev = LIGHTS[key]
    azimuth, elevation = radians(heading), radians(height)
    nodes = scene.world.node_tree.nodes
    sky = next(node for node in nodes if node.type == 'TEX_SKY')
    sky.label = '航拍 | 同步太阳方位'
    sky.sun_disc = False
    sky.sun_rotation = -azimuth
    sky.sun_elevation = elevation
    sky.aerosol_density = 1.12 if key == 'cloud' else .78
    background = next(node for node in nodes if node.type == 'BACKGROUND')
    background.inputs['Strength'].default_value = strength
    scatter = next(node for node in nodes if node.label == '云层散射辐亮度')
    scatter.inputs[2].default_value = (light, light*1.03, light*1.06, 1)
    cloud = next(node for node in nodes if node.label == '薄云散射')
    cloud.inputs['From Min'].default_value = .36 if key == 'cloud' else .497
    sun = bpy.data.objects['斜阳']
    sun.hide_render = sun.hide_viewport = False
    sun.data.energy, sun.data.color = energy, color
    sun.data.angle = radians(diameter)
    direction = Vector((cos(elevation)*sin(azimuth), cos(elevation)*cos(azimuth), sin(elevation)))
    sun.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    sun.location = direction*550
    medium = bpy.data.materials['大气 | 谷地薄霭']
    volume = next(node for node in medium.node_tree.nodes if node.type == 'VOLUME_SCATTER')
    volume.inputs['Density'].default_value = 1/(8300 if key == 'cloud' else 11800)
    bpy.data.objects['谷地空气 | 均匀散射'].scale = (5600, 5600, 425)
    volume.inputs['Anisotropy'].default_value = .14
    volume.inputs['Color'].default_value = (.62, .77, .94, 1)
    settings = scene.view_settings
    settings.view_transform = 'AgX'
    settings.look = 'AgX - Medium High Contrast'
    settings.exposure = ev
    settings.use_white_balance = True
    settings.white_balance_temperature = balance
    settings.white_balance_tint = 5
    scene['航拍日光'] = key
