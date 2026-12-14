"""
[INPUT]: 读取实景的共享树模、风动包络和 程序化绿量分布。复用 botany 的楼体净距依据。
[OUTPUT]: build(scene) 调整乔木冠幅，补植林下层，复用同一组树位生成地表图集。
[POS]: 航拍装配的校内植被层。校外共享叶材质，保留独立树位。groundskin 负责地面。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, floor, hypot, pi, sin, tau
from random import Random

import bpy

import botany
import east_plan
import groundskin
from architecture import BUTTERFLY, DORMS
from entrance import local
from geometry import pairs, rgba
from landscape import ROADS
from patina import Graph
from sports import FIELD, HALF


# === 叶背透光与树种分区。CX25 的暖色集中于银杏和朴树。 ===
PALETTES = {
    '香樟': (('193826', '234327', '365c31'), ('284726', '35572b', '537036')),
    '桂木': (('293d17', '334d1e', '50682c'), ('384c16', '56661e', '727f31')),
    '朴树': (('273e1b', '375325', '546c2a'), ('574418', '815918', 'a37a21')),
    '女贞': (('102f24', '183a26', '33532a'), ('1b3b23', '2a5127', '466b34')),
    '银杏': (('4b5c19', '747d1f', '939627'), ('856523', 'bd8b14', 'e1ad23')),
    '红叶李': (('381f1c', '4a2920', '633c2c'), ('4d2518', '672d19', '843e1c')),
}


def _leaf(species, tone, cool, warm):
    graph = Graph(f'植·{species}·{tone}')
    graph.material.diffuse_color = rgba(cool)
    info = graph.node('ObjectInfo', '每株固定色差')
    local_height = graph.xyz(graph.node('TexCoord', '随风动枝叶').outputs['Generated'])[2]
    crown = graph.map(local_height, .32, .95, .58, 1.11, '树冠向阳梢与下膛')
    region = graph.noise(info.outputs['Location'], 1/34, 1.4, label='相邻树木秋色进度')
    season = graph.mix(.36, region, info.outputs['Random'])
    onset = {'银杏': .22, '朴树': .59}.get(species, .32)
    phase = graph.map(season, onset, onset+.26, 0, 1, '不同树种变色时间')
    phase.node.interpolation_type = 'SMOOTHSTEP'
    leaf = graph.mix(phase, cool, warm, label='晚秋冠色')
    vigor = graph.map(info.outputs['Random'], 0, 1, .72, 1.29, '个体生长差异')
    light = graph.math('MULTIPLY', vigor, crown)
    color = graph.vector('SCALE', leaf, light)
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(.16, graph.shader.inputs['Specular IOR Level'])
    graph.link(.65, graph.shader.inputs['Roughness'])
    back = graph.node('BsdfTranslucent', '叶肉透光')
    graph.link(graph.vector('MULTIPLY', color, (1.14, 1.21, .77)), back.inputs['Color'])
    mix = graph.node('MixShader', '冠层双面叶片')
    graph.link(.23, mix.inputs[0])
    graph.link(graph.shader.outputs[0], mix.inputs[1])
    graph.link(back.outputs[0], mix.inputs[2])
    graph.link(mix.outputs[0], graph.output.inputs['Surface'])
    graph.finish()


def _coverage(east, north):
    band = sin(east/23 + north/39) + cos(north/17 - east/37)
    return .46 + .13*band


def _clearance(roads):
    # --- 合并重复楼翼包围盒，按 20 米网格取出局部候选，留出风动包络。 ---
    cells = {}
    for center, along, width, depth in set(botany._footprints()):
        for column in range(floor((center-width-8)/20), floor((center+width+8)/20)+1):
            for row in range(floor((along-depth-8)/20), floor((along+depth+8)/20)+1):
                cells.setdefault((column, row), []).append((center, along, width, depth))
    segments = [(start, end, width/2+.93) for width, path in roads for start, end in pairs(path)]
    segments.append(((-127, -57), (-80, -116), 1.83))

    def dormitory(east, north, free):
        # --- 蝶形宿舍两翼沿 45 度排布。世界包围盒会将楼间绿地一起封死。 ---
        for _, center, back in BUTTERFLY:
            across = abs(east-center+north-back)*cos(pi/4)
            along = abs(north-back-east+center)*cos(pi/4)
            free = min(free, hypot(max(across-18.2, 0), max(abs(along-11)-7.25, 0)),
                       hypot(max(across-5.8, 0), max(along-6.15, 0)))
        for _, center, back, length in DORMS:
            across, along = abs(east-center), north-back
            free = min(free, hypot(max(across-length/2-.75, 0), max(abs(along)-8.5, 0)),
                       hypot(max(across-5, 0), max(abs(along+8)-2.35, 0)),
                       hypot(max(abs(across-length/2+5)-2.95, 0), max(abs(along-7)-3.1, 0)))
        return free

    def gap(east, north):
        free = min(7.9, hypot(east, north)-21.7, hypot(east, north+144)-25.3)
        if 37 < north < 108:
            free = min(free, abs(hypot(east, north-33)-53.5)-11.9)
        across, along = local((east, north))
        if -61 < along < 42:
            free = min(free, abs(across)-15.8)
        if east < -243 and -117 < north < 130:
            free = dormitory(east, north, free)
        else:
            for center, along, width, depth in cells.get((floor(east/20), floor(north/20)), ()):
                free = min(free, hypot(max(abs(east-center)-width, 0), max(abs(north-along)-depth, 0)))
        if free < 1:
            return 0
        for (left, back), (right, front), margin in segments:
            dx, dy = right-left, front-back
            location = ((east-left)*dx + (north-back)*dy) / (dx*dx + dy*dy)
            fraction = max(0, min(1, location))
            free = min(free, hypot(east-left-fraction*dx, north-back-fraction*dy) - margin)
        return free - .15

    return gap


def _sites(collection, clearance, coverage, rng):
    occupied = {}
    tree_sites = []

    def occupy(east, north):
        occupied.setdefault((floor(east/6), floor(north/6)), []).append((east, north))

    def neighbor(east, north):
        return min((hypot(east-left, north-back)
                    for col in range(floor(east/6)-1, floor(east/6)+2)
                    for row in range(floor(north/6)-1, floor(north/6)+2)
                    for left, back in occupied.get((col, row), ())), default=6)

    for tree in sorted(collection.objects, key=lambda obj: obj.name):
        if not tree.instance_collection:
            continue
        east, north = tree.location.xy
        occupy(east, north)
        if '林下' in tree.instance_collection.name:
            continue
        tree_sites.append((east, north))
        gap = clearance(east, north)
        radius = tree.instance_collection.objects[0]['风动包络半径']
        spread = rng.uniform(1.04, 1.26) + .22*coverage(east, north)
        width = min(max(tree.scale.x, gap/radius), tree.scale.x*spread)
        tree.scale.x = width
        tree.scale.y = width*rng.uniform(.77, 1)
        tree.scale.z = min(tree.scale.z*rng.uniform(.91, 1.19), 1.62*width)

    def add(east, north, shrub, grove=False):
        # --- 航拍里体育场西侧留停车空地，滨江带由独立集合种植。 ---
        if not (-425 < east < 173 and -193 < north < 465):
            return False
        if north < max(.85*(east-246)+6, -.55*(east+437)-95):
            return False
        if east < -256 and north > 127 or east > min(216-.56*north, 63 if north > 110 else 180):
            return False
        if -238 < east < -177 and 264 < north < 364:
            return False
        if hypot(east-FIELD[0], max(abs(north-FIELD[1])-HALF, 0)) < 94:
            return False
        if hypot(east-6, north-430) < 56:
            return False
        if neighbor(east, north) < (1.6 if shrub else 4.15):
            return False
        cover = coverage(east, north)
        if not grove and (cover < (.23 if shrub else .34) or rng.random() > .28+.87*cover):
            return False
        gap = clearance(east, north)
        if gap < (1.04 if shrub else 1.56 if grove else 2.53):
            return False
        species = rng.choice(('香樟', '女贞', '朴树', '桂木') if shrub else
                             ('香樟', '香樟', '女贞', '朴树', '桂木', '银杏'))
        master = bpy.data.collections['植·林下·'+species if shrub else '植·'+species+'·1']
        crown = master.objects[0]['风动包络半径']
        size = min(gap/crown, rng.uniform(.68, 1.47) if shrub else rng.uniform(1.08, 1.69))
        height = size * (rng.uniform(1.01, 1.47) if grove else rng.uniform(.64, 1.28))
        if not botany._plant(collection, master, '补植·林下' if shrub else '补植·乔木',
                             (east, north, 0), rng.random()*tau, size, height, gap):
            return False
        occupy(east, north)
        return True

    rng.shuffle(tree_sites)
    trees = shrubs = 0
    # --- 宿舍两翼和条形楼间先找最宽的种植带，再沿教学楼周边按绿量插补。 ---
    nursery = []
    for left, right, back, front in ((-416, -239, -116, 124), (-170, 168, -139, 104)):
        for _ in range(2700):
            east, north = rng.uniform(left, right), rng.uniform(back, front)
            cover = coverage(east, north)
            if left > -200 and cover < .32:
                continue
            nursery.append((min(clearance(east, north), 4) + 2*cover, east, north))
    for _, east, north in sorted(nursery, reverse=True):
        if add(east, north, False, True):
            trees += 1
            tree_sites.append((east, north))
    for east, north in tree_sites:
        angle = rng.random()*tau
        distance = rng.uniform(4.7, 8.6)
        if add(east+distance*cos(angle), north+distance*sin(angle), False):
            trees += 1
    for east, north in tree_sites:
        angle = rng.random()*tau
        for step in range(rng.randrange(1, 4)):
            yaw = angle + step*.71
            distance = rng.uniform(2.2, 4.6)
            if add(east+distance*cos(yaw), north+distance*sin(yaw), True):
                shrubs += 1
    return trees, shrubs


def build(scene):
    if scene.get('林下补植') is not None:
        raise ValueError('请从实景工程重新装配航拍植被。')
    roads = list(ROADS)
    if any((145, 51) in path for _, path in roads):
        east_plan.east_roads(roads)
    for species, (cool, warm) in PALETTES.items():
        for tone, (fresh, bronze) in enumerate(zip(cool, warm), 1):
            _leaf(species, tone, fresh, bronze)
    bpy.context.view_layer.update()
    forest = bpy.data.collections[botany.FOREST]
    trees, shrubs = _sites(forest, _clearance(roads), _coverage, Random(231109))
    scene['林下补植'] = shrubs
    scene['乔木补植'] = trees
    groundskin.build(forest, roads)
    print('CANOPY:', trees, 'trees,', shrubs, 'shrubs;', len(forest.objects), 'campus instances', flush=True)
