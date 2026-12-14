"""
[INPUT]: 读取 landscape.plazas 的 P01 对象。复用 geometry 的米制构件。
[OUTPUT]: build() 重建雕塑、石球、花坛石构和主轴铺装。
[POS]: 在 botany 种植前提供土面。W03、P06 定轮廓，D09 定平面。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, hypot, pi, sin, tau

import bpy

from geometry import MATERIALS, Part, arc, pairs, rgba, site


PAVEMENT = .171
STONE_RING = 11.85
RADIUS = 21
SILVER = '广·折面不锈钢'
MIRROR = '广·镜面钢球'
GRANITE = '广·浅灰凿面花岗岩'
PLINTH = '广·深灰基石'
COPING = '广·水磨压顶'
WALL = '广·褐灰花坛石'
PALE = '广·浅灰火烧板'
RED = '广·暗红嵌石'
GREY = '广·灰麻嵌石'
MORTAR = '广·填缝砂浆'
SOIL = '广·种植土'


# === 石材用米制颗粒和块间色差。钢材只改变粗糙度，不扰动反射法线。 ===
def _finish(key, hex_color, roughness, metal=0, grain=110, depth=.0015):
    material = bpy.data.materials.new(key)
    MATERIALS[key] = material
    material.use_nodes = True
    material.metallic, material.roughness = metal, roughness
    color = material.diffuse_color = rgba(hex_color)
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Metallic'].default_value = metal
    link = tree.links.new

    def node(kind, label, east, north):
        item = tree.nodes.new('ShaderNode' + kind)
        item.label, item.location = label, (east, north)
        return item

    coords = node('NewGeometry', '米制表面', -1380, 70)

    def noise(label, scale, height):
        texture = node('TexNoise', label, -1120, height)
        texture.inputs['Scale'].default_value = scale
        texture.inputs['Detail'].default_value = 3
        link(coords.outputs['Position'], texture.inputs['Vector'])
        return texture.outputs['Fac']

    weather = noise('磨耗与积尘', 2.1 if metal else .73, 480)
    variation = .046 if metal else .18
    gloss = node('MapRange', '局部磨光', -430, 480)
    gloss.inputs['To Min'].default_value = roughness - variation
    gloss.inputs['To Max'].default_value = min(1, roughness + variation)
    link(weather, gloss.inputs['Value'])
    link(gloss.outputs[0], shader.inputs['Roughness'])
    if metal:
        return

    grit = noise('晶粒及凿痕', grain, 5)
    bump = node('Bump', '石面微孔', -290, -230)
    bump.inputs['Strength'].default_value = .55
    bump.inputs['Distance'].default_value = depth
    link(grit, bump.inputs['Height'])
    link(bump.outputs[0], shader.inputs['Normal'])
    mixing = node('MixRGB', '晶粒和风化', -890, 245)
    mixing.inputs[0].default_value = .77 if key == GRANITE else .43
    link(weather, mixing.inputs[1])
    link(grit, mixing.inputs[2])
    tint = node('MixRGB', '分块色差', -690, 120)
    tint.inputs[0].default_value = .12 if key in {PALE, GREY, RED, WALL} else 0
    link(mixing.outputs[0], tint.inputs[1])
    link(coords.outputs['Random Per Island'], tint.inputs[2])
    ramp = node('ValToRGB', '云母及长石', -470, 120)
    limits = (.36, .64, .13, 1.74) if key == GRANITE else (.25, .75, .59, 1.28)
    for idx, stop in enumerate(ramp.color_ramp.elements):
        stop.position = limits[idx]
        stop.color = tuple(channel * limits[idx + 2] for channel in color[:3]) + (1,)
    link(tint.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], shader.inputs['Base Color'])


def _materials():
    _finish(SILVER, 'd3d2ca', .243, .89)
    _finish(MIRROR, 'e1e2e1', .107, .98)
    _finish(GRANITE, 'a9aaab', .63, grain=148, depth=.0034)
    _finish(PLINTH, '4d4b46', .38)
    _finish(COPING, 'a19a8c', .47)
    _finish(WALL, '82796d', .65, grain=160)
    _finish(PALE, 'c3beb5', .67)
    _finish(RED, '9d554e', .58)
    _finish(GREY, '898481', .64)
    _finish(MORTAR, '615b53', .81)
    _finish(SOIL, '463627', .9, grain=43, depth=.012)


# === P06：高臂托球，低臂外翻。D09：长边沿东西轴。 ===
# 每站给出两道纵棱的 X、Z 和中面 Y、半厚。三次样条同时插值六列。
WEST = [
    (-.56, 1.28, -.11, 1.28, -.07, .27),
    (-.53, 2.22, -.08, 2.22, -.06, .26),
    (-.44, 3.81, -.06, 3.81, -.05, .24),
    (-.36, 5.35, -.02, 5.35, -.03, .21),
    (-.32, 6.05, -.02, 6.05, -.04, .20),
    (-.36, 6.27, -.03, 6.48, -.06, .21),
    (-.64, 6.44, -.22, 6.76, -.09, .24),
    (-.95, 6.68, -.63, 6.90, -.13, .23),
    (-.94, 6.99, -.76, 7.06, -.12, .17),
    (-.78, 7.35, -.75, 7.35, -.08, .018),
]
EAST = [
    (.10, 1.28, .62, 1.28, .08, .27),
    (.08, 2.32, .57, 2.32, .07, .27),
    (.06, 3.67, .52, 3.67, .06, .24),
    (.03, 5.69, .45, 5.69, .05, .21),
    (.01, 6.39, .43, 6.39, .04, .22),
    (.04, 6.98, .48, 6.77, .03, .23),
    (.21, 7.31, .69, 7.02, .02, .25),
    (.57, 7.48, 1.07, 7.26, -.02, .26),
    (1.00, 7.62, 1.21, 7.55, -.03, .19),
    (1.28, 7.95, 1.30, 7.94, .01, .016),
]
WING = [
    (-1.11, 1.28, -.73, 1.28, -.30, .135),
    (-1.22, 1.93, -.84, 1.93, -.42, .15),
    (-1.24, 2.52, -.79, 2.42, -.57, .16),
    (-1.03, 3.13, -.62, 2.91, -.64, .174),
    (-.61, 3.63, -.23, 3.24, -.66, .185),
    (.14, 4.08, .37, 3.57, -.62, .18),
    (.85, 4.29, 1.02, 3.95, -.46, .139),
    (1.33, 4.41, 1.35, 4.38, -.19, .017),
]


def _spline(stations):
    control = [stations[0]] * 2 + stations + [stations[-1]] * 2
    for start in range(len(control) - 3):
        columns = list(zip(*control[start:start + 4]))
        for step in range(12):
            frac = step / 12
            weights = ((1 - frac)**3, 4 - 6*frac**2 + 3*frac**3,
                       1 + 3*frac + 3*frac**2 - 3*frac**3, frac**3)
            yield [sum(value * weight for value, weight in zip(row, weights)) / 6
                   for row in columns]
    yield stations[-1]


def _ribbon(part, stations, direction=1):
    front = [(-1, 0), (-.986, -.32), (-.944, -.4), (-.85, -.47),
             (-.10, -.978), (0, -1), (.10, -.978), (.85, -.47),
             (.944, -.4), (.986, -.32)]
    section = front + [(-across, -depth) for across, depth in front]
    count = len(section)
    points, faces = [], [tuple(reversed(range(count)))]
    for left, low, right, high, middle, thickness in _spline(stations):
        offset = len(points)
        for across, depth in section:
            weight = (across + 1) / 2
            points.append((direction * (left + weight * (right - left)),
                           direction * (middle + thickness * depth),
                           low + weight * (high - low)))
        if offset:
            for idx in range(count):
                first, last = offset + idx, offset + (idx + 1) % count
                faces.append((first - count, last - count, last, first))
    faces.append(tuple(range(len(points) - count, len(points))))
    part.add(points, faces, SILVER)


def _sculpture(col):
    stem = Part(col, '雕塑·折棱双臂')
    _ribbon(stem, WEST)
    _ribbon(stem, EAST)
    stem.finish(smooth=True)
    wings = Part(col, '雕塑·交叉飘带')
    for direction in (-1, 1):
        _ribbon(wings, WING, direction)
    wings.finish(smooth=True)
    ball = Part(col, '雕塑·顶端镜面球')
    ball.ball((0, 0, 7.85), (.65,) * 3, MIRROR, 128)
    ball.finish(smooth=True)


# === W03：石球底部嵌入石托。八个方位共用一套网格。 ===
def _bollards(col):
    stone = Part(col, '石球·凿面花岗岩')
    stone.ball((0, 0, PAVEMENT + .296), (.31,) * 3, GRANITE, 72)
    obj = stone.finish(smooth=True)
    seats = Part(col, '石球·嵌座')
    for idx in range(8):
        angle = idx * pi / 4
        east, north = STONE_RING * cos(angle), STONE_RING * sin(angle)
        if idx:
            obj = bpy.data.objects.new('P01 · 石球·凿面花岗岩', obj.data)
            col.objects.link(obj)
        obj.location = (east, north, 0)
        seats.disk(east, north, PAVEMENT - .012, .139, .029, PLINTH, 48)
    seats.finish(.004)


def _planter(col):
    foundation = Part(col, '圆坛·种植土和基座')
    foundation.disk(0, 0, .09, 4.07, .52, SOIL, 192)
    foundation.disk(0, 0, .59, 1.45, .65, PLINTH, 128)
    foundation.disk(0, 0, 1.24, 1.415, .13, COPING, 128)
    foundation.disk(0, 0, 1.37, 1.32, .047, SILVER, 128)
    foundation.finish(.009)
    stone = Part(col, '圆坛·弧形挂石与压顶')
    for base, height, inner, outer, count, key in [
        (.12, .113, 4.05, 4.285, 36, PLINTH),
        (.233, .382, 4.05, 4.30, 36, WALL),
        (.615, .068, 4.01, 4.328, 36, COPING),
    ]:
        for idx in range(count):
            start, end = idx * tau / count + .00075, (idx + 1) * tau / count - .00075
            outline = arc(outer, start, end, 6) + arc(inner, end, start, 6)
            stone.prism(outline, base, height, key)
    stone.finish(.006)


# === D09：方格石板在圆环和斜带处切割。所有嵌石与主铺面齐平。 ===
def _split(outline, measure, limits):
    for bound in limits:
        lower, upper = [], []
        previous = outline[-1]
        before = measure(*previous) - bound
        for point in outline:
            current = measure(*point) - bound
            if current * before < 0:
                ratio = before / (before - current)
                cut = tuple(start + ratio * (end - start) for start, end in zip(previous, point))
                lower.append(cut)
                upper.append(cut)
            if current <= 0:
                lower.append(point)
            if current >= 0:
                upper.append(point)
            previous, before = point, current
        if len(lower) >= 3:
            yield bound, lower
        if len(upper) < 3:
            return
        outline = upper


def _paver(part, outline, key):
    count = len(outline)
    center = tuple(sum(values) / count for values in zip(*outline))
    layers = ((.988, .147), (.988, PAVEMENT - .0025), (.978, PAVEMENT))
    points = [(center[0] + (east - center[0]) * ratio,
               center[1] + (north - center[1]) * ratio, level)
              for ratio, level in layers for east, north in outline]
    faces = [tuple(reversed(range(count))), tuple(range(2 * count, 3 * count))]
    for base in (0, count):
        for idx in range(count):
            left, right = base + idx, base + (idx + 1) % count
            faces.append((left, right, right + count, left + count))
    part.add(points, faces, key)


def _walkway(east, north):
    if 5 < abs(east) < 6 or abs(east) > 8.5 or abs(north) % 4 < 1:
        return RED
    return PALE


def _tile(part, square, east, north):
    aisle = abs(east) < 9
    limits = (4.25, 4.57, 11.74, 11.96, 14.04, 15.02, 20, RADIUS, 60)
    for limit, shape in _split(square, hypot, limits):
        if limit == 4.25 or (limit > RADIUS and not aisle):
            continue
        if limit == 11.74:
            if min(abs(east), abs(north)) < .125:
                _paver(part, shape, RED)
            else:
                def diagonal(horizontal, vertical):
                    return abs(horizontal) - abs(vertical)
                for cut, piece in _split(shape, diagonal, (-.093, .093, 30)):
                    _paver(part, piece, GREY if cut == .093 else PALE)
        elif limit == 11.96:
            _paver(part, shape, GREY)
        elif limit in (4.57, 15.02) or (limit == RADIUS and not aisle):
            _paver(part, shape, RED)
        elif limit > 15.02 and aisle:
            _paver(part, shape, _walkway(east, north))
        else:
            _paver(part, shape, PALE)


def _paving(col):
    mortar = Part(col, '广场·铺装砂浆床')
    mortar.disk(0, 0, -.035, RADIUS, .197, MORTAR, 320)
    mortar.box(0, 12.5, -.039, 18, 75, .20, MORTAR)
    mortar.finish()
    slabs = Part(col, '广场·拼花与主轴石板')

    def grid(start, end):
        return sorted([idx / 2 for idx in range(2 * start, 2 * end + 1) if idx] + [-.125, .125])

    for left, right in pairs(grid(-RADIUS, RADIUS)):
        east = (left + right) / 2
        for near, far in pairs(grid(-25, 50)):
            north = (near + far) / 2
            if abs(east) > 9 and hypot(east, north) > RADIUS + .36:
                continue
            square = [(left, near), (right, near), (right, far), (left, far)]
            _tile(slabs, square, east, north)
    slabs.finish()
    borders = Part(col, '主轴·列植花池')
    for side in (-1, 1):
        for offset in (-19, 19, 26, 33, 40):
            borders.box(10.5 * side, offset, -.03, 1.15, 4.6, .54, WALL)
            borders.box(10.5 * side, offset, .5, 1.03, 4.3, .37, '绿篱')
    borders.finish(.025)


def build():
    col = site('P01')
    for name in ('中心广场与主轴铺装', '不锈钢飘带', '中心球'):
        obj = col.objects['P01 · ' + name]
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    _materials()
    _paving(col)
    _planter(col)
    _bollards(col)
    _sculpture(col)
