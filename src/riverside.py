"""
[INPUT]: 读取 z15、hills.npz 高程与 valley.npz 地类。沿用 v2.8 双岸控制点和 v3 找平范围。
[OUTPUT]: terrain() 重建 P06 河道和谷地，返回统一落地高程。banks() 给出双岸。
[POS]: 为 horizon 提供地形。groundskin 读取校界顶点权重，混合两种地表。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from bisect import bisect_right

import bpy
import numpy as np

from geometry import COLORS, ROOT, Part, material, pairs, rgba, site
from landscape import EDGE
from patina import Graph
from relief import ease, sample_grid


# === 正射图双岸与 WorldCover 上下游估计。每行是北坐标、西水线、东水线。 ===
SHORES = np.array([
    (-1270, 1550, 1640), (-1100, 1335, 1400), (-925, 1200, 1260),
    (-720, 1040, 1115), (-550, 892, 960), (-385, 715, 781), (-265, 621, 687),
    (-175, 537, 599), (-100, 443, 506), (-40, 365, 424), (0, 307, 364),
    (54, 253, 309), (100, 208, 259), (148, 174, 219), (200, 150, 192),
    (250, 136, 177), (300, 131, 169), (345, 130, 166), (390, 135, 173),
    (440, 149, 189), (490, 171, 213), (535, 190, 237), (605, 245, 302),
    (687, 330, 399), (744, 356, 414), (805, 338, 397), (883, 301, 352),
    (982, 252, 299), (1050, 198, 245), (1100, 90, 160), (1160, -49, 38),
    (1226, -89, -34), (1300, -65, 10), (1425, 227, 289), (1500, 411, 516),
], dtype=float)
WATER = -2.19
HERE = ROOT / 'survey'


def banks(north):
    return tuple(np.interp(north, SHORES[:, 0], edge) for edge in SHORES[:, 1:].T)


def _elevation(east, north, inland):
    with (ROOT / 'survey/terrain.xyz').open(encoding='utf8') as stream:
        samples = np.array([line.split() for line in stream], float)
    grid = samples.reshape(97, 121, 3)[::-1]
    near = sample_grid(east, north, grid[:, :, 2], grid[0, :, 0], grid[:, 0, 1])
    with np.load(HERE / 'hills.npz') as data:
        far = sample_grid(east, north, data['elevation'], data['east'], data['north'])
    delta = np.maximum.reduce([east - 420, -east - 620, north - 510, -north - 330])
    height = near + (far - near) * ease(delta / 100)
    margin = np.maximum.reduce([east - 216, -east - 468, north - 504, -north - 288])
    height *= ease(margin / 90)
    # --- 河槽外岸过渡到实测地形。桥身两端与校门找平，避免桥面埋入高岸。 ---
    reach = ease((north - SHORES[0, 0]) / 150) * ease((SHORES[-1, 0] - north) / 110)
    apron = ease((62 - inland) / 42) * reach
    height *= 1 - apron
    bed = ease((9 - inland) / 18) * reach
    return height * (1 - bed) + 2 * WATER * bed


def _campus(east, north):
    inside = np.zeros_like(east, dtype=bool)
    for (left, back), (right, front) in pairs(EDGE + EDGE[:1]):
        if back != front:
            cross = (back > north) != (front > north)
            inside ^= cross & (east < left + (right - left) * (north - back) / (front - back))
    return inside


def _landcover(mesh, east, north, inland):
    # --- 地类投到顶点，视距增大后自然过渡到低频山林。底色不带航拍阴影。 ---
    with np.load(HERE / 'valley.npz') as data:
        across, along, pixels = data['east'], data['north'], data['cover']
        columns = np.rint((east - across[0]) / (across[1] - across[0])).astype(int)
        rows = np.rint((north - along[0]) / (along[1] - along[0])).astype(int)
        codes = pixels[rows.clip(0, len(along) - 1), columns.clip(0, len(across) - 1)]
    colors = np.zeros((81, 4), np.float32)
    for code, color in ((10, '253b26'), (30, '495b2c'), (40, '616334'), (50, '4a4b42'),
                        (60, '8c754e'), (80, '354f3b')):
        colors[code] = rgba(color)
    rgb = colors[codes]
    rgb[inland < 18] = rgba('444d29')
    rgb[inland < 5] = rgba('726444')
    rgb[np.hypot(east, north) > 8400] = colors[10]
    layer = mesh.color_attributes.new(name='谷地反照率', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', rgb.ravel())
    graph = Graph('山林')
    position = graph.node('NewGeometry').outputs['Position']
    attribute = graph.node('Attribute', 'WorldCover 地类色卡')
    attribute.attribute_name = layer.name
    light = graph.noise(position, .014, 5, label='田块与坡向')
    crown = graph.noise(position, .11, 3, label='林缘树簇')
    cells = graph.node('TexVoronoi', '田埂及分块色差')
    cells.voronoi_dimensions = '2D'
    offsets = graph.noise(position, .064, 3.6, label='田界散草')
    irregular = graph.vector('ADD', position, graph.math('MULTIPLY', offsets, 5.1))
    graph.link(graph.vector('MULTIPLY', irregular, (.017, .036, 0)), cells.inputs['Vector'])
    graph.link(1, cells.inputs['Scale'])
    graph.link(.28, cells.inputs['Randomness'])
    tint = graph.map(cells.outputs['Color'], .18, .82, .64, 1.36)
    variation = graph.math('MULTIPLY', graph.map(light, .24, .73, .43, 1.35), tint)
    scale = graph.math('MULTIPLY', variation, graph.map(crown, .28, .68, .44, 1.48))
    soil = graph.mix(1, attribute.outputs['Color'], scale, 'MULTIPLY')
    treetops = graph.noise(position, .76, 2.9, label='林下枯枝与田间杂草')
    color = graph.vector('SCALE', soil, graph.map(treetops, .28, .74, .47, 1.42))
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(.91, graph.shader.inputs['Roughness'])
    graph.link(.08, graph.shader.inputs['Specular IOR Level'])
    bump = graph.node('Bump', '林冠受光')
    graph.link(graph.mix(.29, crown, treetops), bump.inputs['Height'])
    graph.link(.48, bump.inputs['Strength'])
    graph.link(1.4, bump.inputs['Distance'])
    graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
    graph.finish()


def _stream(grade):
    water = material('河水')
    water.diffuse_color = rgba('154741')
    graph = Graph(water.name)
    position = graph.node('NewGeometry').outputs['Position']
    current = graph.noise(position, .017, 3, label='江面水色')
    graph.link(graph.mix(current, '103436', '325236'), graph.shader.inputs['Base Color'])
    graph.link(1.333, graph.shader.inputs['IOR'])
    graph.link(graph.map(current, .25, .75, .085, .185), graph.shader.inputs['Roughness'])
    normal = None
    for axis, distance in (((.52, 1.8, 1), .018), ((5.4, 2.1, 1), .005)):
        wave = graph.noise(graph.vector('MULTIPLY', position, axis), 1, 2, label='水波')
        bump = graph.node('Bump', '风纹叠加')
        graph.link(wave, bump.inputs['Height'])
        graph.link(distance, bump.inputs['Distance'])
        graph.link(.72, bump.inputs['Strength'])
        if normal is not None:
            graph.link(normal, bump.inputs['Normal'])
        normal = bump.outputs['Normal']
    graph.link(normal, graph.shader.inputs['Normal'])
    graph.finish()
    river = Part(site('P06'), '梅江水面与滨河步道')
    river.strip([(right + 10, along) for along, _, right in SHORES],
                [(left - 10, along) for along, left, _ in SHORES], WATER, '河水')
    stations = np.arange(-88, 515, 2)
    west, _ = banks(stations)
    for left, right, key in ((-12, -11.4, '路沿'), (-16, -12, '滨江蓝'), (-19, -16, '砖带')):
        paths = [[(edge + offset, station, grade(edge + offset, station) + .14)
                  for station, edge in zip(stations, west)] for offset in (left, right)]
        for (start, end), (outer, inner) in zip(pairs(paths[0]), pairs(paths[1])):
            river.face([start, outer, inner, end], key)
    river.finish()


def terrain():
    COLORS.update({'山林': '28402d', '滨江蓝': '287da3'})
    # --- 河道两侧密采样，山脊保留远景轮廓。所有接地物读取同一网格。 ---
    grid_x = np.r_[-15600:-2100:180, -2100:-780:35, -780:100:9, 100:420:3, 420:980:9,
                   980:1750:19, 1750:15600:180]
    grid_y = np.r_[-15600:-1950:180, -1950:-680:31, -680:-60:8, -60:620:4, 620:1550:12, 1550:15600:180]
    east, north = np.meshgrid(grid_x, grid_y)
    west, other = banks(north)
    inland = np.maximum(west - east, east - other)
    height = _elevation(east, north, inland)
    rows, count = height.shape
    lower = np.arange(rows * count, dtype=np.int32).reshape(rows, count)[:-1, :-1].ravel()
    mesh = bpy.data.meshes.new('航拍高程 | z15 + 梅江 + 远山')
    mesh.from_pydata(np.stack([east, north, height], axis=-1).reshape(-1, 3).tolist(), [],
                     np.stack([lower, lower + 1, lower + count + 1, lower + count], axis=1).tolist())
    for key in ('草地', '山林'):
        mesh.materials.append(material(key))
    inside = _campus(east, north)
    blend = mesh.attributes.new(name='校内比重', type='FLOAT', domain='POINT')
    blend.data.foreach_set('value', inside.astype(np.float32).ravel())
    margin = inside[:-1, :-1] | inside[1:, :-1] | inside[1:, 1:] | inside[:-1, 1:]
    mesh.polygons.foreach_set('material_index', (~margin).astype(np.int32).ravel())
    mesh.polygons.foreach_set('use_smooth', np.ones(len(lower), dtype=bool))
    _landcover(mesh, east, north, inland)
    mesh.update()
    ground = bpy.data.objects['秀山 · 连续实测地形与校内整平']
    ground.data = mesh

    def grade(x_coord, y_coord):
        col = bisect_right(grid_x, x_coord) - 1
        row = bisect_right(grid_y, y_coord) - 1
        across = (x_coord - grid_x[col]) / (grid_x[col + 1] - grid_x[col])
        along = (y_coord - grid_y[row]) / (grid_y[row + 1] - grid_y[row])
        low = height[row, col] * (1 - across) + height[row, col + 1] * across
        high = height[row + 1, col] * (1 - across) + height[row + 1, col + 1] * across
        return float(low * (1 - along) + high * along)

    _stream(grade)
    return grade
