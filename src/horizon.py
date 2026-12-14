"""
[INPUT]: riverside 的地形与河岸。district 提供近区楼位和桥梁。valley 提供地类候选点。
[OUTPUT]: build(scene) 恢复 P06，接通道路，铺设近岸实例林、山林与街坊。返回地面高程查询函数。
[POS]: 在校内树冠和饰面之前装配远景。近区沿用正射图估算，远区只保留密度和轮廓。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import atan2, ceil, cos, hypot, radians, sin, tau
from random import Random

import bpy

import district
import entrance
from geometry import COLORS, Part, group, material, moved, pairs
from patina import Graph
from riverside import SHORES, banks, terrain
import valley


# === 南门延续原门轴，北侧环路接北桥。正射图之外的延长线仅供航拍取景。 ===
GATE = moved(entrance.ORIGIN, entrance.ANGLE, 0, entrance.APPROACH)
JUNCTION = moved(entrance.ORIGIN, entrance.ANGLE, 0, -105)
LINKS = (
    (19.3, [GATE, JUNCTION, (-77, -356), (-78, -376)]),
    (19, [(-1090, -392), (-579, -389), (-286, -383), (-78, -376), (380, -373), (686, -341)]),
    (13, [(-39, -311), JUNCTION]),
    (12, [(-245, 476), (-245, 524)]),
    (10, [(96, 470), (113, 503), (127, 540)]),
    (9, [(-271, 287), (-274, 197), (-303, 77), (-357, 74), (-558, 72)]),
    (7, [(-358, 74), (-367, 154), (-383, 257), (-385, 296)]),
    (7, [(-557, 200), (-406, 202), (-287, 204)]),
    (7, [(-550, 377), (-275, 381)]),
    (12, [(-579, -389), (-585, -596), (-597, -1100)]),
    (16, [(-545, 508), (-527, 830), (-540, 1240)]),
    (22, [(-680, 505), (-910, 513), (-1300, 545)]),
    (20, [(461, 552), (735, 564), (1120, 615)]),
    (11, [(467, 552), (469, 281), (456, 189), (402, 124)]),
    (10, [(-230, 525), (-228, 605), (-220, 807)]),
    (10, [(-520, 613), (-220, 605), (-57, 603), (87, 622), (210, 652)]),
    (9, [(109, 540), (81, 409), (88, 302), (111, 181), (153, 111), (204, 34),
         (240, 7), (306, -41), (392, -98), (483, -169), (607, -286), (686, -341)]),
)


def _clear(x_coord, y_coord, radius):
    for width, path in LINKS:
        half = radius + width / 2
        for (left, back), (right, front) in pairs(path):
            delta_x, delta_y = right - left, front - back
            east, north = x_coord - left, y_coord - back
            along = (east * delta_x + north * delta_y) / (delta_x ** 2 + delta_y ** 2)
            along = min(1, max(0, along))
            if hypot(east - along * delta_x, north - along * delta_y) < half:
                return False
    return True


def _roads(collection, grade):
    district.roads(grade, collection)
    part = Part(collection, '南门与北侧环路接道')
    for index, (width, path) in enumerate(LINKS):
        key = entrance.ROAD if index == 0 else '路面'
        for start, end in pairs(path):
            angle = atan2(end[1] - start[1], end[0] - start[0])
            length = hypot(end[0] - start[0], end[1] - start[1])
            count = ceil(length / 3)
            half = width / 2
            base = entrance.BASE if index == 0 else .097 + index * .002

            def point(station, side, extra=0.):
                east, north = moved(start, angle, station, side)
                return east, north, grade(east, north) + base + extra

            for step in range(count):
                back, front = length * step / count, length * (step + 1) / count
                for left, right, rise, finish in ((-half, half, 0, key), (-half-1, -half, -.02, '路沿'),
                                                   (half, half+1, -.02, '路沿'), (-.085, .085, .009, '门·黄线')):
                    if finish == '门·黄线' and (width < 9 or step % 3 == 0):
                        continue
                    part.face([point(back, left, rise), point(front, left, rise),
                               point(front, right, rise), point(back, right, rise)], finish)
        for east, north in path[1:-1]:
            part.disk(east, north, grade(east, north) - .22, width / 2, base + .218, key, 16)
    part.finish()


def _suburbs(grade):
    collection = group('12 谷地 | 地类估算')
    collection['数据'] = 'ESA WorldCover 2021 v200 分区。地块、轮廓与层数为估计值。'
    town = Part(collection, '统计街坊')
    rng = Random(3461)
    crowns = Part(collection, '山脚及农田防护林')
    leaves = Random(99031)
    occupied = {}
    plots = 0
    for code, east, north, density in valley.plots():
        distance = hypot(east, north)
        if code == 10 and distance < 2500 and _clear(east, north, 5):
            if SHORES[0, 0] < north < SHORES[-1, 0]:
                left, right = banks(north)
                if left - 24 < east < right + 18:
                    continue
            valley.grove(crowns, leaves, (east, north), grade, leaves.uniform(6, 13))
            continue
        if code != 50 or distance > 4900:
            continue
        radius = rng.uniform(9, 17)
        if SHORES[0, 0] < north < SHORES[-1, 0] and east < 1840:
            left, right = banks(north)
            if left - 26 - radius < east < right + 20 + radius:
                continue
        if distance < 1340 and not _clear(east, north, radius + 1):
            continue
        if distance < 920 and any(hypot(east - x_coord, north - y_coord) < radius + hypot(length, depth) / 2
                                  for x_coord, y_coord, length, depth, *_ in district.NORTH):
            continue
        key = int(east // 50), int(north // 50)
        neighbors = (item for across in range(key[0] - 1, key[0] + 2) for along in range(key[1] - 1, key[1] + 2)
                     for item in occupied.get((across, along), ()))
        if any(hypot(east - left, north - back) < radius + size + 1 for left, back, size in neighbors):
            continue
        level = grade(east, north)
        if level > 78 or abs(grade(east + radius, north) - level) > 4 or abs(grade(east, north + radius) - level) > 4:
            continue
        block = Random(71813 * int(east // 194) + int(north // 169))
        angle = .25 * sin(east / 372 + north / 284) + rng.uniform(-.035, .035) + block.choice((0, 0, tau / 4))
        odds = block.random()
        if distance < 1050:
            valley.building(town, rng, (east, north), angle, level, density, radius, odds)
        else:
            height = rng.uniform(33, 61) if odds > .947 and density >= .76 and level < 32 else rng.uniform(6, 15)
            wall = rng.choice(('谷·石灰', '谷·米灰', '谷·水泥'))
            town.box(east, north, level - 6, radius * 1.61, radius * .91, height + 6, wall, angle)
            roof = ('谷·瓦灰', '谷·蓝灰', '谷·红瓦', '街·基座')[int(east+2*north) % 4]
            town.box(east, north, level + height, radius * 1.64, radius * .94, .68, roof, angle)
        occupied.setdefault(key, []).append((east, north, radius))
        plots += 1
    town.finish()['估算组数'] = plots
    forest = crowns.finish(smooth=True)
    forest.data.materials[forest.data.materials.find('山林')] = material('谷·常绿')
    for vertex in forest.data.vertices:
        east, north, high = vertex.co
        soil = grade(east, north)
        if high > soil:
            vertex.co.z = soil + (high-soil)*leaves.uniform(.51,.92)
    forest.data.update()
    return plots


def _trees(collection, grade):
    rng = Random(5943)
    trees = [bpy.data.collections[f'植·{kind}·1'] for kind in ('香樟', '桂木', '朴树', '女贞')]
    count = 0

    def plant(east, north, size):
        nonlocal count
        if not _clear(east, north, 1.1):
            return
        for left, back, length, depth, angle, _ in district.WEST + district.SOUTH + district.NORTH:
            delta_x, delta_y = east - left, north - back
            if abs(delta_x) + abs(delta_y) > length + depth + 6:
                continue
            along = delta_x * cos(radians(angle)) + delta_y * sin(radians(angle))
            across = delta_y * cos(radians(angle)) - delta_x * sin(radians(angle))
            if abs(along) < length / 2 + 2 and abs(across) < depth / 2 + 2:
                return
        tree = bpy.data.objects.new('校外林带', None)
        tree.instance_type = 'COLLECTION'
        tree.instance_collection = rng.choice(trees)
        tree.location = east, north, grade(east, north) - .16
        tree.rotation_euler.z = rng.random() * tau
        tree.scale = size, size * rng.uniform(.8, 1.15), size * rng.uniform(.76, 1.14)
        tree.empty_display_size = .07
        collection.objects.link(tree)
        count += 1

    for station in range(-119, 699, 6):
        north = station + rng.uniform(-2, 2)
        west, other = banks(north)
        if 513 < north < 574:
            continue
        for row in range(12):
            if row > 5 and rng.random() < .62:
                continue
            plant(other + 7 + row * 6 + rng.uniform(-2.2, 2.2), north, rng.uniform(.85, 1.76))
        if north < 513:
            plant(west - rng.uniform(23, 29), north, rng.uniform(.72, 1.29))
    for east in range(-510, 136, 6):
        plant(east, 489 + (east + 520) * .044, rng.uniform(.78, 1.38))
    for east in range(-408, 358, 8):
        plant(east, -365 + rng.uniform(-2, 2), rng.uniform(.85, 1.36))
    for north in range(89, 478, 7):
        plant(-289 + rng.uniform(-2, 2), north, rng.uniform(.98, 1.37))
    for left, right, back, front, attempts in ((176, 401, 38, 487, 560), (-25, 385, -356, -74, 1720),
                                                (-553, -288, 145, 475, 235), (-462, 91, 560, 709, 295)):
        for _ in range(attempts):
            east, north = rng.uniform(left, right), rng.uniform(back, front)
            if north > 0 and east > 0 and east < banks(north)[1] + 7:
                continue
            if north < 0 and north > .79 * east - 222:
                continue
            plant(east, north, rng.uniform(.71, 1.67))
    for east in range(-16, 154, 5):
        for row in range(3):
            north = .79*east-221-row*5+rng.uniform(-1,1)
            plant(east+rng.uniform(-1,1), north, rng.uniform(.8,1.41))
    for east in range(-510, 154, 9):
        plant(east, 554 + .049*east + rng.uniform(-2,2), rng.uniform(.65,1.27))
    for north in range(-346, 475, 8):
        for east in (-14, 14):
            plant(-563+north*.038+east+rng.uniform(-.7,.7), north, rng.uniform(.65,1.2))
    return count


def _finishes():
    COLORS.update({'街·灰窗': '556269', '街·蓝窗': '4d606d', '街·深窗': '313c40', '街·红墙': '9e483b',
                   '街·基座': '686055', '街·瓦顶': '49494d', '街·粉墙': 'bcb9ad', '街·浅灰': 'a8a59d',
                   '谷·林荫': '243c21', '谷·阔叶': '374d28', '谷·常绿':'1e3827',
                   '谷·石灰': '85877e', '谷·水泥': '666d72', '谷·米灰': '857d72', '谷·红瓦': '764338',
                   '谷·瓦灰': '626e79', '谷·蓝灰': '5f778a', '谷·窗': '475563'})
    for key in ('谷·林荫', '谷·阔叶', '谷·常绿'):
        graph = Graph(material(key).name)
        geom = graph.node('NewGeometry')
        position = geom.outputs['Position']
        region = graph.noise(position, .18, 3.5, label='林下明暗')
        leaf = graph.noise(position, 1.35, 2.1, label='冠层明暗')
        cluster = graph.mix(.26, region, geom.outputs['Random Per Island'])
        light = graph.map(graph.mix(.5, cluster, leaf), .28, .75, .27, 1.98)
        mist = graph.vector('SCALE', graph.material.diffuse_color, light)
        graph.link(mist, graph.shader.inputs['Base Color'])
        graph.link(.975, graph.shader.inputs['Roughness'])
        graph.link(.018, graph.shader.inputs['Specular IOR Level'])
        bump = graph.node('Bump', '林缘碎影')
        graph.link(leaf, bump.inputs['Height'])
        graph.link(.49, bump.inputs['Strength'])
        graph.link(.69, bump.inputs['Distance'])
        graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
        graph.finish()
    for key in ('谷·石灰', '谷·米灰', '谷·水泥'):
        graph = Graph(material(key).name)
        geometry = graph.node('NewGeometry')
        east, north, height = graph.xyz(geometry.outputs['Position'])
        face = graph.math('ABSOLUTE', graph.xyz(geometry.outputs['Normal'])[2])
        rows = graph.math('LESS_THAN', graph.math('PINGPONG', height, 1.56), .88)
        bays = graph.math('PINGPONG', graph.math('ADD', east, north), 1.55)
        panes = graph.math('MULTIPLY', rows, graph.math('LESS_THAN', bays, .98))
        mask = graph.math('MULTIPLY', panes, graph.math('LESS_THAN', face, .25))
        color = graph.mix(mask, graph.material.diffuse_color, '29353c', label='远区窗带')
        age = geometry.outputs['Random Per Island']
        tint = graph.mix(age, '989794', 'fff8ed')
        graph.link(graph.mix(1, color, tint, 'MULTIPLY'), graph.shader.inputs['Base Color'])
        graph.link(.79, graph.shader.inputs['Roughness'])
        graph.finish()
    for key in ('街·粉墙', '街·浅灰', '街·红墙', '街·瓦顶', '街·基座'):
        graph = Graph(material(key).name)
        position = graph.node('NewGeometry').outputs['Position']
        stain = graph.noise(graph.vector('MULTIPLY', position, (1, 1, .32)), .22, 4, label='日晒雨淋')
        age = graph.node('ObjectInfo', '楼栋差异').outputs['Random']
        shade = graph.map(graph.math('ADD', stain, age), .1, 1.9, .56, 1.19)
        color = graph.mix(1, graph.material.diffuse_color, shade, 'MULTIPLY')
        graph.link(color, graph.shader.inputs['Base Color'])
        graph.link(.77, graph.shader.inputs['Roughness'])
        graph.finish()


def build(scene):
    grade = terrain()
    _finishes()
    collection = group('11 周边街区 | 影像估算')
    for index, plot in enumerate(district.WEST + district.SOUTH + district.NORTH):
        if plot[1] > 600 or (plot[1] < -240 and plot[0] < 0):
            palette = ('街·红墙', '街·浅灰', '街·瓦顶')
        elif plot[-1] >= 12:
            palette = ('街·粉墙', '街·基座', '街·浅灰')
        else:
            palette = ('街·浅灰', '街·基座', '谷·蓝灰' if plot[-1] == 2 else '街·瓦顶')
        district.block(collection, grade, index, plot, palette)
    _roads(collection, grade)
    scene['校外实例树'] = _trees(collection, grade)
    scene['谷地估算楼栋'] = _suburbs(grade)
    print('HORIZON:', scene['校外实例树'], 'trees,', scene['谷地估算楼栋'], 'plots', flush=True)
    return grade
