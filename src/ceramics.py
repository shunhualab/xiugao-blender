"""
[INPUT]: 读取 courtyards 墙材、weathering 图集和 patina 的灰泥扫描图。
[OUTPUT]: build() 写入四款方砖、廊下大板釉面和涂料的 Cycles 节点。
[POS]: 置于 daylight 与打包之间。共用实测楼翼坐标，不按相机重绘风化。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from courtyards import TILE, LOW_TILE, WHITE_TILE
from daylight import _wall_axes
from patina import Graph
import weathering


# --- 对照 P01 的砖排和 CX09 的滴水带。首列为砖距，单位米。 ---
FIELD = {
    TILE:       (.080, 'cab374', 'ebdba1', '514b39'),
    LOW_TILE:   (.080, 'bca669', 'dfcf90', '433e32'),
    WHITE_TILE: (.080, 'a3aeca', 'd4d9e3', '4b4d57'),
    '米黄砖':    (.066, 'c8b485', 'e2cf9f', '83785e'),
}


def _exposure(graph, image, position):
    coords = graph.node('Attribute', '各翼立面图集与迎雨权重')
    coords.attribute_name = weathering.COORDS
    vector = coords.outputs['Vector']
    weight = graph.xyz(vector)[2]
    lookup = graph.node('TexImage', '檐下积灰 / 潮痕 / 修补')
    lookup.image = image
    lookup.extension = 'EXTEND'
    graph.link(vector, lookup.inputs['Vector'])
    dust, damp, repair = graph.xyz(graph.vector('SCALE', lookup.outputs['Color'], weight))
    rain = graph.vector('MULTIPLY', position, (29, 29, 3.4), label='雨线随重力向下')
    channel = graph.noise(rain, 1, 3.7, label='渗水细股')
    streaks = graph.map(channel, .30, .72, .22, 1.35)
    damp = graph.math('MULTIPLY', damp, streaks, label='潮痕强度')
    deposit = graph.math('MULTIPLY_ADD', damp, .64, dust, label='积灰与溅水')
    return graph.map(deposit, 0, 1.12, 0, 1), damp, repair


def _finish(graph, color, roughness, height, depth, strength):
    bump = graph.node('Bump', '表面高差 | 米')
    graph.link(height, bump.inputs['Height'])
    graph.link(strength, bump.inputs['Strength'])
    graph.link(depth, bump.inputs['Distance'])
    graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(roughness, graph.shader.inputs['Roughness'])
    graph.finish()


def _grid(graph, plane, module):
    # --- 砂浆层缓慢起伏，毫米级偏差不破坏四块砖的公共十字缝。 ---
    wander = graph.node('TexNoise', '工人弹线偏差')
    graph.link(plane, wander.inputs['Vector'])
    graph.link(2.8, wander.inputs['Scale'])
    graph.link(1.3, wander.inputs['Detail'])
    offset = graph.vector('SUBTRACT', wander.outputs['Color'], .5)
    distorted = graph.vector('ADD', plane, graph.vector('SCALE', offset, .0032))
    address = graph.vector('SCALE', distorted, 1/module, label='以方砖为单位')
    index = graph.vector('FLOOR', address, label='逐砖编号')
    seed = graph.node('TexWhiteNoise', '逐砖烧色与坐浆')
    seed.noise_dimensions = '2D'
    graph.link(index, seed.inputs['Vector'])
    shade, roll, pitch = graph.xyz(seed.outputs['Color'])
    horizontal, vertical, _ = graph.xyz(graph.vector('SUBTRACT', address, index))
    distances, slopes = [], []
    for axis, variation in ((horizontal, roll), (vertical, pitch)):
        centered = graph.math('SUBTRACT', axis, .5)
        tilt = graph.math('SUBTRACT', variation, .5)
        distances.append(graph.math('ABSOLUTE', centered))
        slopes.append(graph.math('MULTIPLY', centered, tilt))
    edge = graph.math('MAXIMUM', *distances)
    mm = graph.map(edge, 0, .5, module*500, 0, label='距灰缝中心 | 毫米')
    glaze = graph.map(mm, 1.75, 3.75, 0, 1, label='釉面与灰缝')
    bevel = graph.map(mm, 1.75, 4.1, 0, 1, label='单砖边缘弧度')
    bevel.node.interpolation_type = 'SMOOTHSTEP'
    seating = graph.math('ADD', *slopes, label='手工铺贴微倾')
    level = graph.math('MULTIPLY_ADD', seating, .46, .82)
    return shade, glaze, graph.math('MULTIPLY', bevel, level)


def _tile(key, image):
    graph = Graph(key)
    surface = graph.node('NewGeometry', '校园米制表面')
    position = surface.outputs['Position']
    plane = _wall_axes(graph.tree, surface)
    module, low, high, grout = FIELD[key]
    shade, enamel, profile = _grid(graph, plane, module)
    dust, damp, _ = _exposure(graph, image, position)
    grain = graph.noise(position, 111, 2, label='水泥细砂与釉皮')
    spread = graph.noise(position, .71, 3, label='同批次釉色')
    tint = graph.math('MULTIPLY_ADD', shade, .53, graph.math('MULTIPLY', spread, .55))
    biscuit = graph.mix(tint, low, high, label='窑烧色差')
    soil = graph.mix(dust, grout, '261f1d', label='灰尘在勾缝内沉积')
    soil = graph.vector('SCALE', soil, graph.map(grain, .2, .8, .71, 1.22))
    stain = graph.map(dust, 0, 1, 0, .69 if key == LOW_TILE else .53)
    face = graph.mix(stain, biscuit, '615539', label='背阴处水渍')
    face = graph.mix(graph.map(damp, 0, 1, 0, .16), face, '4c4a2d', label='发暗的潮迹')
    color = graph.mix(enamel, soil, face)
    polish = graph.map(shade, 0, 1, .255, .395, label='釉光')
    haze = graph.math('MULTIPLY_ADD', dust, .18, polish)
    roughness = graph.mix(enamel, .82, haze, label='粗砂与烧釉')
    pores = graph.map(enamel, 0, 1, .22, .017, label='釉面封孔')
    height = graph.math('MULTIPLY_ADD', grain, pores, profile)
    _finish(graph, color, roughness, height, .0021, .52)


def _skirt(image):
    # --- 墙裙为独立网格块。保留已有两毫米灰缝，不叠加程序砖格。 ---
    graph = Graph('廊·釉面')
    surface = graph.node('NewGeometry', '墙裙实铺大板')
    position = surface.outputs['Position']
    shade = surface.outputs['Random Per Island']
    dust, damp, _ = _exposure(graph, image, position)
    kiln = graph.mix(shade, 'd6d4ca', 'e4e3db', label='逐片瓷白')
    fog = graph.map(dust, 0, 1, 0, .28)
    color = graph.mix(fog, kiln, '998a72', label='底排拖痕')
    gloss = graph.map(shade, 0, 1, .122, .205)
    roughness = graph.math('MULTIPLY_ADD', damp, .19, gloss)
    ripple = graph.noise(position, 3.6, 2.2, label='釉面大板不平')
    lippage = graph.math('MULTIPLY_ADD', shade, .7, ripple)
    _finish(graph, color, roughness, lippage, .0019, .51)


def _paint(image):
    graph = Graph('院·亚光漆')
    surface = graph.node('NewGeometry', '檐下抹灰')
    position = surface.outputs['Position']
    plane = _wall_axes(graph.tree, surface)
    albedo = graph.texture('grey_plaster_02', 'diff', plane)
    matte = graph.texture('grey_plaster_02', 'rough', plane)
    dust, damp, patch = _exposure(graph, image, position)
    grain = graph.noise(position, 38, 3.2, label='滚涂颗粒')
    tint = graph.map(albedo, .09, .51, .84, 1.11, label='灰泥明度校准')
    paint = graph.vector('SCALE', 'e7e0d1', tint)
    old = graph.mix(graph.map(dust, 0, 1, 0, .48), paint, '655746', label='檐下飞灰')
    old = graph.mix(graph.map(damp, 0, 1, 0, .18), old, '655337', label='构件流挂')
    fresh = graph.map(patch, .19, .81, 0, .76, label='旧孔批补')
    color = graph.mix(fresh, old, 'eeeae1')
    texture = graph.map(matte, .18, .97, .55, .87)
    roughness = graph.math('MULTIPLY_ADD', fresh, .08, texture)
    height = graph.math('MULTIPLY_ADD', grain, .16, albedo)
    _finish(graph, color, roughness, height, .00135, .38)


def build():
    image = weathering.bake()
    for key in FIELD:
        _tile(key, image)
    _skirt(image)
    _paint(image)
