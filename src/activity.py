"""
[INPUT]: 复用 sports 的田径场原点、plaza 的铺装标高、landscape 路网和 horizon 高程。
[OUTPUT]: build(scene, grade) 在独立集合布置静态人群、停车区、车辆和街具。写入各类数量。
[POS]: 按 CX36 的疏密关系提供航拍比例参照。只共享网格，不写入实测清单。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

import bpy

from botany import FOREST
from geometry import COLORS, MATERIALS, Part, group, material, moved
from landscape import ROADS
from plaza import PAVEMENT
from sports import FIELD


GROUP = '14 校园活动 | 航拍比例参照'
JACKETS = ('校服白', '校服蓝', '训练红', '训练黄', '运动灰')
PAINT = ('珠白', '车银', '黛黑', '钛灰', '深蓝', '枣红')


def _palette():
    COLORS.update({'校服白':'e1e4ec', '校服蓝':'244776', '训练红':'c03825', '训练黄':'edbd32',
                   '运动灰':'817e7e', '运动裤':'1c2537', '肤色':'bb7853', '头发':'171316',
                   '珠白':'e6e4db', '车银':'adb5ba', '黛黑':'1e2124', '钛灰':'646869',
                   '深蓝':'284054', '枣红':'852f29', '车玻璃':'1c2c37', '胎面':'1a191a',
                   '刹车灯':'9b1b16', '街具木':'875c38', '街具钢':'39473f'})
    for key in (*PAINT, '车玻璃'):
        shader = next(node for node in material(key).node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
        shader.inputs['Roughness'].default_value = .11 if key == '车玻璃' else .26
        shader.inputs['Metallic'].default_value = .34
        shader.inputs['Coat Weight'].default_value = .48


def _person(part, jacket, stride):
    lean = abs(stride)*.29
    part.ball((0, lean, 1.17), (.215, .144, .348), jacket, 10)
    part.ball((0, lean*1.7, 1.54), (.107, .116, .133), '肤色', 8)
    part.ball((0, lean*1.7-.029, 1.61), (.116, .119, .102), '头发', 8)
    if jacket == '校服白':
        part.ball((0, lean-.125, 1.19), (.173, .103, .22), '校服蓝', 8)
    for side in (-1, 1):
        step = stride*side
        knee = (.126*side, step*.48 + abs(step)*.21, .49)
        ankle = (.132*side, step, .106+max(0, -step)*.39)
        part.beam((.093*side, 0, .97), knee, .089, '运动裤', 6)
        part.beam(knee, ankle, .071, '运动裤', 6)
        part.ball((ankle[0], step+.05, ankle[2]-.05), (.073,.132,.061), '校服白', 8)
        elbow = (.237*side, lean-step*.51, 1.097)
        part.beam((.163*side, lean, 1.367), elbow, .072, jacket, 6)
        part.beam(elbow, (.252*side, lean-step*.86+.15, .86+abs(step)*.64), .057, jacket, 6)


def _car(part, paint, tall):
    def ring(width, rear, front, height):
        return [(east, north, height) for east, north in (
            (-width+.18,rear), (width-.18,rear), (width,rear+.23), (width,front-.28),
            (width-.18,front), (-width+.18,front), (-width,front-.28), (-width,rear+.23))]

    belt = .965 if tall else .86
    cap = 1.66 if tall else 1.436
    rings = (ring(.86, -2.13, 2.16, .22), ring(.898, -2.17, 2.19, belt-.126),
             ring(.85, -2.13, 2.08, belt), ring(.836, -2 if tall else -1.72, 1.36, belt+.03),
             ring(.712, -1.78 if tall else -1.18, .645, cap-.061), ring(.68, -1.62 if tall else -1.11, .56, cap))
    for index, (bottom, top) in enumerate(zip(rings, rings[1:])):
        part.add(bottom+top, [(edge, (edge+1)%8, (edge+1)%8+8, edge+8) for edge in range(8)],
                 '车玻璃' if index == 3 else paint)
    part.face(rings[-1], paint)
    part.box(0, 2.18, .32, 1.1, .05, .23, '胎面')
    for side in (-1, 1):
        part.box(side*.568, 2.139, belt-.185, .38, .094, .127, '校服白')
        part.box(side*.581, -2.15, belt-.228, .365, .081, .143, '刹车灯')
        part.ball((side*.94, .92, belt+.1), (.136, .1, .068), paint, 8)
        part.beam((side*.843, -.24, belt), (side*.713, -.24, cap), .058, '胎面')
        for axle in (-1.397, 1.385):
            part.beam((side*.65, axle, .324), (side*.916, axle, .324), .324, '胎面', 12)
            part.beam((side*.91, axle, .324), (side*.926, axle, .324), .193, '车银', 12)


def _cycle(part, paint):
    for side in (-1, 1):
        north = .588*side
        for step in range(12):
            points = [(0, north+.28*cos(angle), .302+.28*sin(angle))
                      for angle in (step*tau/12, (step+1)*tau/12)]
            part.beam(*points, .036, '胎面', 5)
        part.beam((0, north, .302), (0, 0, .26), .032, paint)
        part.beam((0, north, .302), (0, north*.53, .82), .036, paint)
    part.beam((0, -.33, .764), (0, .35, .764), .034, paint)
    part.beam((0, .55, .32), (0, .32, 1.06), .031, '车银')
    part.box(0, .32, 1.024, .62, .049, .051, '胎面')
    part.box(0, -.341, .808, .214, .296, .085, '胎面')


def _bench(part):
    for offset in (-.18, 0, .18):
        part.box(0, offset, .41, 1.88, .16, .071, '街具木')
    for side in (-1, 1):
        part.box(.69*side, 0, 0, .13, .465, .41, '街具钢')
    part.box(1.67, 0, 0, .695, .52, .874, '街具钢')
    part.box(1.67, 0, .874, .73, .56, .052, '车银')
    for side in (-1, 1):
        part.box(1.67+side*.174, 0, .927, .235, .287, .011, '胎面')


def _parking(layer, place, rng):
    for key in ('航拍·沥青', '航拍·磨损白线'):
        MATERIALS[key] = bpy.data.materials[key]
    area = Part(layer, '体育场西北停车区')
    area.box(-202, 315, .002, 32, 78, .052, '航拍·沥青')
    for north in (282, 347):
        area.box(-223, north, .002, 11, 6, .046, '航拍·沥青')
    area.box(-202, 358, .002, 6, 8, .044, '航拍·沥青')
    trunks = [tuple(tree.location.xy) for tree in bpy.data.collections[FOREST].objects
              if -222 < tree.location.x < -182 and 269 < tree.location.y < 362]
    occupied = 0
    for east, side in ((-215, -1), (-204.74, 1), (-199.26, -1), (-189, 1)):
        area.box(east+side*2.56, 315, .054, .103, 57.3, .006, '航拍·磨损白线')
        for index in range(23):
            north = 286.4+index*2.6
            area.box(east, north, .054, 5.12, .094, .006, '航拍·磨损白线')
            if index == 22 or rng.random() < .46 or any(hypot(east-left, north+1.3-back) < 3.2 for left,back in trunks):
                continue
            heading = side*pi/2+rng.uniform(-.048,.048)
            center = east+rng.uniform(-.16,.16), north+1.3+rng.uniform(-.13,.13)
            place('轿车', _car, center, .054, heading, rng.uniform(.94,1.07), rng.choice(PAINT+PAINT[:3]), rng.random()<.39)
            occupied += 1
    area.finish()['停车数_推定'] = occupied


def _traffic(grade, place, rng):
    for start, end, amount in (((-540,507),(-269,523), 11), ((-269,523),(130,540), 21),
                                ((130,540),(289,548), 7), ((289,548),(461,552), 8)):
        heading = atan2(end[1]-start[1],end[0]-start[0])
        stride = hypot(end[0]-start[0],end[1]-start[1])/amount
        for index in range(amount):
            side = rng.choice((-1,1))
            distance = (index+rng.uniform(.25,.75))*stride
            center = moved(start, heading, distance, side*rng.choice((2.2,5.8,9.2)))
            if start == (130,540):
                level = grade(*start)+(grade(*end)-grade(*start))*distance/(stride*amount)
            else:
                level = grade(*center)
            place('轿车', _car, center, level+.19, heading+side*pi/2, rng.uniform(.93,1.09),
                  rng.choice(PAINT+PAINT[:3]), rng.random()<.35)


def build(scene, grade):
    _palette()
    rng = Random(4219)
    layer = group(GROUP)
    layer['位置依据'] = '按 CX36 估计活动密度。静态摆位，人物、车款及街具位置均为推定。'
    cache, counts = {}, {}

    def place(kind, builder, xy, base, angle, scale, *args):
        key = kind, args
        if key not in cache:
            part = Part(layer, kind)
            builder(part, *args)
            item = part.finish(smooth=kind == '人物')
            cache[key] = item.data
        else:
            item = bpy.data.objects.new('14 · '+kind, cache[key])
            layer.objects.link(item)
        item.location = (*xy, base)
        item.rotation_euler.z = angle
        item.scale = (scale,)*3
        counts[kind] = counts.get(kind, 0) + 1

    def person(xy, base, angle, coat, pace):
        place('人物', _person, xy, base, angle+rng.uniform(-.18, .18), rng.uniform(.925, 1.076),
              coat, rng.choice((-1, 1))*pace)

    for row in range(4):
        for column in range(9):
            point = moved(FIELD, .08, -15+1.34*column+rng.uniform(-.2,.2), -36+1.52*row+rng.uniform(-.26,.26))
            person(point, .182, 0, rng.choice(('训练黄', '训练黄', '校服白')), .067)
    person(moved(FIELD, 0, -10, -27), .182, pi, '训练红', .12)
    for side in (-1, 1):
        for index in range(12):
            lane = 37.11 + 1.22*(index%3) + rng.uniform(-.21, .21)
            point = moved(FIELD, 0, side*lane, side*(index*3.75-27+rng.uniform(-1.4,1.4)))
            person(point, .135, pi if side < 0 else 0, rng.choice(JACKETS[:3]), .36)
    for east, north in ((-213.5,-40), (-194.5,-72), (-204.5,131), (-223.5,163), (-204.5,195)):
        for side in (-1, 1):
            for index in range(4):
                point = east+rng.uniform(-4.7,4.7), north+side*(1.2+2.61*index+rng.uniform(-.81,.81))
                person(point, .16, pi if side > 0 else 0, '训练红' if index%2 else '校服白', .29)
    for east, north, angle, number in ((-6, -14, .17, 3), (7, 6, pi, 2), (-15, 4, -.83, 2),
                                       (2, 22, -.14, 3), (-3, 33, pi, 2), (5, 43, .3, 2)):
        for index in range(number):
            person((east+index*.94, north+rng.uniform(-.55,.55)), PAVEMENT, angle, rng.choice(JACKETS[:2]), .193)
    for road, segment, stations in ((0, 0, (148, 155, 163, 178, 185, 201)),
                                     (0, 1, (19, 26, 43, 50, 57)), (5, 0, (11, 18, 32, 49, 57)),
                                     (1, 8, (15, 23, 31, 40, 60, 67, 74, 81, 97, 105)),
                                     (10, 0, (16, 24, 58, 65, 72, 89))):
        width, path = ROADS[road]
        start, end = path[segment:segment+2]
        heading = atan2(end[1]-start[1], end[0]-start[0])
        for station in stations:
            xy = moved(start, heading, station+rng.uniform(-.45,.45), 1.42-width/2+rng.uniform(-.125,.125))
            paint = rng.choice(PAINT+PAINT[:3])
            place('轿车', _car, xy, .039+.0007*road, heading-pi/2+rng.uniform(-.035,.035),
                  rng.uniform(.955, 1.076), paint, rng.random() < .34)
    for index in range(27):
        if index not in (3, 10, 16, 17, 22):
            place('单车', _cycle, (-225+.864*index, 109.35+rng.uniform(-.12,.12)), .0425,
                  rng.uniform(-.22,.22), 1, rng.choice(PAINT))
    for side in (-1, 1):
        for north in (25, 37):
            place('座椅和果皮箱', _bench, (8.42*side, north), PAVEMENT, pi/2*side, 1)
    _parking(layer, place, rng)
    _traffic(grade, place, rng)
    for kind, count in counts.items():
        scene['航拍·'+kind] = count
    print('ACTIVITY', counts, flush=True)
