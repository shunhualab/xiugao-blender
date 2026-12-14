"""
[INPUT]: canopy 提供树位和路网。riverside 提供校界权重。patina 提供节点和扫描图。
[OUTPUT]: build(forest, roads) 烘焙林下、轮迹、路缘和补丁图集。更新草地与校内铺装。
[POS]: 航拍地表层。按世界坐标投射积尘与磨耗。保留场线、校外道路和原广场分缝。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import hypot
from random import Random

import bpy
import numpy as np

from geometry import pairs, rgba
from patina import Graph
from plaza import PALE, RED, GREY


ATLAS = '航拍·林下_轮迹_路缘补丁'
WEST, SOUTH = -464, -264
WIDTH, HEIGHT = 672, 768
DENSITY = 4


# === R 林下裸土，G 轮迹，B 以 0.5 为界区分积尘和补丁。 ===
def _tile(pixels, east, north, rx, ry):
    left = max(0, int((east-WEST-rx)*DENSITY))
    right = min(pixels.shape[1], int((east-WEST+rx)*DENSITY)+1)
    bottom = max(0, int((north-SOUTH-ry)*DENSITY))
    top = min(pixels.shape[0], int((north-SOUTH+ry)*DENSITY)+1)
    across = (np.arange(left, right, dtype=np.float32)+.5)/DENSITY+WEST-east
    along = (np.arange(bottom, top, dtype=np.float32)[:, None]+.5)/DENSITY+SOUTH-north
    return pixels[bottom:top, left:right], across, along


def _roots(pixels, forest):
    for tree in forest.objects:
        if not tree.instance_collection:
            continue
        radius = tree.instance_collection.objects[0]['风动包络半径'] * tree.scale.x
        area, dx, dy = _tile(pixels, *tree.location.xy, radius, radius)
        distance = np.hypot(dx, dy)/radius
        root = .83*np.exp(-distance**2*15) + .33*np.maximum(0, 1-distance)
        area[:, :, 0] = np.maximum(area[:, :, 0], root)


def _tracks(pixels, width, start, end, rng):
    east, north = start
    dx, dy = end[0]-east, end[1]-north
    length = hypot(dx, dy)
    area, across, along = _tile(pixels, east+dx/2, north+dy/2, abs(dx)/2+width, abs(dy)/2+width)
    axis = (across*dx + along*dy)/length
    side = (along*dx - across*dy)/length
    bank = np.hypot(np.maximum(abs(axis)-length/2, 0), side)-width/2
    dust = np.clip(1-abs(bank-.23)/1.31, 0, 1)
    area[:, :, 2] = np.minimum(area[:, :, 2], .5-.5*dust)
    if width < 5:
        return
    offset = side + .21*np.sin(axis*.16 + rng.random()*5)
    centerline = abs(offset)-width*.228 if width >= 7 else offset
    tracks = np.exp(-((abs(centerline)-.79)/.35)**2)
    tracks *= np.clip((length/2-abs(axis))/3.2, 0, 1)
    area[:, :, 1] = np.maximum(area[:, :, 1], tracks)
    for _ in range(int(length/26+rng.random())):
        center = rng.uniform(-length*.43, length*.43)
        lateral = rng.uniform(-width*.28, width*.28)
        run, half = rng.uniform(.67, 3.8), rng.uniform(.34, 1.14)
        patch = np.maximum(abs(axis-center)-run, abs(side-lateral)-half)
        area[:, :, 2] = np.maximum(area[:, :, 2], np.clip(.74-patch*2, 0, 1))


def _atlas(forest, roads):
    pixels = np.zeros((HEIGHT*DENSITY, WIDTH*DENSITY, 4), np.float32)
    pixels[:, :, 2] = .5
    pixels[:, :, 3] = 1
    _roots(pixels, forest)
    rng = Random(827)
    for width, path in roads:
        for start, end in pairs(path):
            _tracks(pixels, width, start, end, rng)
    image = bpy.data.images.new(ATLAS, pixels.shape[1], pixels.shape[0], alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    image.filepath_raw = '//textures/'+ATLAS+'.png'
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image


def _channels(graph, position, image):
    point = graph.vector('SUBTRACT', position, (WEST, SOUTH, 0), label='地表图集西南角')
    unit = graph.vector('MULTIPLY', point, (1/WIDTH, 1/HEIGHT, 0))
    atlas = graph.node('TexImage', ATLAS)
    atlas.image = image
    atlas.extension = 'EXTEND'
    graph.link(unit, atlas.inputs['Vector'])
    return graph.xyz(atlas.outputs['Color'])


def _finish(graph, color, roughness, grain, depth):
    bump = graph.node('Bump', '地表起伏 | 米')
    graph.link(.5, bump.inputs['Strength'])
    graph.link(depth, bump.inputs['Distance'])
    graph.link(grain, bump.inputs['Height'])
    graph.link(bump.outputs[0], graph.shader.inputs['Normal'])
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(roughness, graph.shader.inputs['Roughness'])
    graph.link(.12, graph.shader.inputs['Specular IOR Level'])
    graph.finish()


def _lawn(image):
    graph = Graph('草地')
    position = graph.node('NewGeometry').outputs['Position']
    root, _, bank = _channels(graph, position, image)
    grass = graph.noise(position, 1/21, 3.8, label='水分与长势 | 21 米')
    worn = graph.noise(position, 1/2.65, 3.2, label='草斑 | 2.65 米')
    shoots = graph.noise(position, 6, 2, label='叶簇')
    vigor = graph.mix(.32, grass, worn)
    field = graph.mix(graph.map(vigor, .35, .63, 0, 1), '1b371a', '617124', label='湿草与向阳草坡')
    dry = graph.map(worn, .58, .79, 0, .62, '枯黄草斑')
    field = graph.mix(dry, field, '887237')
    rim = graph.map(bank, .12, .47, 1, 0, '路缘践踏')
    base = graph.math('MAXIMUM', root, rim)
    factor = graph.math('MULTIPLY', base, graph.map(worn, .34, .72, .61, 1.57))
    earth = graph.mix(graph.map(factor, .05, .85, 0, 1), field, '46351f', label='树根与林下落叶')
    color = graph.vector('SCALE', earth, graph.map(shoots, .28, .72, .64, 1.19))
    terrain = bpy.data.objects['秀山 · 连续实测地形与校内整平']
    if '校内比重' in terrain.data.attributes:
        weight = graph.node('Attribute', '按地形顶点渐变')
        weight.attribute_name = '校内比重'
        cover = graph.node('Attribute', '校外土壤与绿地')
        cover.attribute_name = '谷地反照率'
        outer = graph.vector('SCALE', cover.outputs['Color'], graph.map(worn, .24, .74, .34, 1.22))
        color = graph.mix(weight.outputs['Fac'], outer, color)
    _finish(graph, color, .94, shoots, .024)


def _local_material(obj, original, name, color):
    mesh = obj.data
    slot = mesh.materials.find(original)
    if slot < 0:
        raise ValueError(f'{obj.name} 缺少 {original} 槽')
    mat = mesh.materials[slot].copy()
    mat.name = '航拍·'+name
    mat.diffuse_color = rgba(color)
    mesh.materials[slot] = mat
    return Graph(mat.name)


def _tarmac(obj, image):
    graph = _local_material(obj, '路面', '沥青', '484845')
    position = graph.node('NewGeometry').outputs['Position']
    _, tread, edge = _channels(graph, position, image)
    weather = graph.noise(position, .078, 3.5, label='路段日晒老化')
    stone = graph.noise(position, 1.37, 3, label='骨料脱粒')
    grit = graph.noise(position, 73, 2, label='路面砂粒')
    fade = graph.mix(.3, weather, stone)
    tarmac = graph.mix(graph.map(fade, .33, .69, 0, 1), '313337', '62605d', label='沥青氧化')
    wear = graph.math('MULTIPLY', tread, graph.map(weather, .25, .74, .12, .48))
    color = graph.mix(wear, tarmac, '222124', label='轮迹磨光')
    dust = graph.math('MULTIPLY', graph.map(edge, .08, .49, 1, 0), graph.map(stone, .24, .76, .23, .71))
    color = graph.mix(dust, color, '84745f', label='路缘积尘')
    patch = graph.map(edge, .54, .94, 0, .78, '修补区')
    color = graph.mix(patch, color, '252729', label='新铺沥青')
    rough = graph.math('MULTIPLY_ADD', wear, -.38, graph.map(grit, .28, .72, .7, .9))
    _finish(graph, color, rough, grit, .0038)


def _traffic(obj):
    graph = _local_material(obj, '标线', '磨损白线', 'c4c2ae')
    position = graph.node('NewGeometry').outputs['Position']
    flake = graph.noise(position, 4.1, 4, label='漆面脱落')
    stretch = graph.noise(position, .29, 2, label='路段补漆时间')
    paint = graph.mix(.42, flake, stretch)
    color = graph.mix(graph.map(paint, .35, .55, .06, 1), '4a4948', 'c4c2ae')
    _finish(graph, color, .72, flake, .0014)


def _pavers(obj, key, name, old, new):
    graph = _local_material(obj, key, name, new)
    geometry = graph.node('NewGeometry')
    position = geometry.outputs['Position']
    weather = graph.noise(position, .26, 3, label='风化色差')
    scan = graph.texture('smooth_concrete_floor', 'diff', graph.vector('SCALE', position, .5))
    shade = graph.map(weather, .3, .7, .1, .96)
    tone = graph.mix(shade, old, new)
    base = graph.vector('SCALE', tone, graph.map(scan, .019, .09, .65, 1.21))
    _finish(graph, base, graph.map(scan, .019, .09, .75, .57), scan, .006)


def _plaza(key):
    # --- 在原铺装和缝隙上叠加由人流引起的明暗带。 ---
    tree = bpy.data.materials[key].node_tree
    shader = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    surface = shader.inputs['Base Color']
    base = surface.links[0].from_socket
    coords = next(node for node in tree.nodes if node.type == 'NEW_GEOMETRY')
    weather = tree.nodes.new('ShaderNodeTexNoise')
    weather.inputs['Scale'].default_value = .14
    weather.inputs['Detail'].default_value = 4
    weather.label = '面层褪色 | 7 米'
    weather.location = shader.location.x-1150, shader.location.y+780
    tone = tree.nodes.new('ShaderNodeMapRange')
    tone.label = '成片的石板新旧差'
    tone.location = shader.location.x-800, shader.location.y+780
    for value, slot in zip((.3, .72, .55, 1.08), list(tone.inputs)[1:5]):
        slot.default_value = value
    multiply = tree.nodes.new('ShaderNodeVectorMath')
    multiply.operation = 'SCALE'
    multiply.location = shader.location.x-310, shader.location.y+440
    tree.links.new(coords.outputs['Position'], weather.inputs['Vector'])
    tree.links.new(weather.outputs['Fac'], tone.inputs[0])
    tree.links.new(base, multiply.inputs[0])
    tree.links.new(tone.outputs[0], multiply.inputs['Scale'])
    tree.links.new(multiply.outputs[0], surface)


def build(forest, roads):
    atlas = _atlas(forest, roads)
    _lawn(atlas)
    street = bpy.data.objects['00 · 路缘和行车道']
    _tarmac(street, atlas)
    _traffic(bpy.data.objects['00 · 交通标线及路灯'])
    _pavers(street, '路沿', '路缘石', '575347', '949184')
    _pavers(street, '石材', '步道', '706c60', 'a9a697')
    _pavers(bpy.data.objects['P02 · 迎宾广场'], '石材', '迎宾广场', '857d72', 'c4bcaf')
    for key in (PALE, RED, GREY):
        _plaza(key)
