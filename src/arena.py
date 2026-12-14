"""
[INPUT]: 复开 sports 的 S01、S03、S06 和 S07。读取 FIELD、HALF、台阶面及原分区色。
[OUTPUT]: build(scene) 区分场线、跑道、草皮、球场磨损。按座排长度生成单座、护栏与分格。
[POS]: 屋面装配后细化运动区。保留场地标高、跑道半径、看台坡度和原环路材质。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import floor

import bmesh
import bpy
from mathutils import Vector

from geometry import COLORS, Part, ZONES, material, site
from patina import Graph
from sports import FIELD, HALF


# --- 坐标随场地旋转，塑胶骨料在各分区连续取样。 ---
class Surface(Graph):
    def __init__(self, name, swatch):
        key = '场地·' + name
        COLORS[key] = swatch
        super().__init__(material(key).name)
        self.field = self.node('NewGeometry')
        self.point = self.field.outputs['Position']
        self.east, self.north, _ = self.xyz(self.node('TexCoord').outputs['Object'])

    def offset(self, value, center):
        return self.math('ABSOLUTE', self.math('SUBTRACT', value, center))

    def radius(self, east, north):
        return self.vector('LENGTH', self.combine(east, north, 0))

    def coat(self, color, roughness, height=None):
        self.link(color, self.shader.inputs['Base Color'])
        self.link(roughness, self.shader.inputs['Roughness'])
        if height is not None:
            bump = self.node('Bump', '胶粒与表层纤维')
            self.link(.28, bump.inputs['Strength'])
            self.link(.002, bump.inputs['Distance'])
            self.link(height, bump.inputs['Height'])
            self.link(bump.outputs['Normal'], self.shader.inputs['Normal'])
        self.finish()
        self.material['秀高·航拍'] = '3.1'
        return self.material


def _turf(name, dark, bright):
    graph = Surface(name, dark)
    side = graph.math('ABSOLUTE', graph.east)
    end = graph.math('ABSOLUTE', graph.north)
    mouth = graph.radius(graph.math('MULTIPLY', side, .63), graph.offset(end, 50.4))
    goal = graph.map(mouth, .95, 7, .86, 0, '两侧门前磨损')
    spot = graph.radius(side, graph.offset(end, 41))
    penalty = graph.map(spot, .12, 1.6, .8, 0, '罚球点磨损')
    middle = graph.map(graph.radius(side, end), .4, 5, .24, 0, '中圈踩踏')
    wear = graph.math('MAXIMUM', graph.math('MAXIMUM', goal, penalty), middle)
    fill = graph.noise(graph.point, .146, 4, label='草皮补配')
    along = graph.vector('MULTIPLY', graph.point, (.37, 3.6, 1))
    comb = graph.noise(along, 1, 2, label='横向倒伏')
    base = graph.mix(graph.map(graph.mix(.33, fill, comb), .26, .73, .05, .94), dark, bright)
    fading = graph.math('MULTIPLY', wear, graph.map(fill, .29, .65, .32, .87))
    tint = graph.mix(fading, base, '958744')
    roughness = graph.math('MULTIPLY_ADD', fading, -.19, graph.map(comb, .19, .84, .79, .94))
    return graph.coat(tint, roughness, comb)


def _rubber():
    graph = Surface('八道透气塑胶', 'b13427')
    cap = graph.math('MAXIMUM', 0, graph.math('SUBTRACT', graph.math('ABSOLUTE', graph.north), HALF))
    radius = graph.radius(graph.east, cap)
    inward = graph.math('SUBTRACT', radius, 36.50, label='距内沿米数')
    lane = graph.math('PINGPONG', inward, .61, label='同心八道')
    strip = graph.map(lane, .065, .52, .12, .95)
    frequent = graph.map(inward, .11, 8.65, .92, .25, '内圈通行频率')
    edge = graph.map(inward, -.1, .07, 0, 1)
    travel = graph.math('MULTIPLY', strip, graph.math('MULTIPLY', frequent, edge))
    bleaching = graph.noise(graph.point, .097, 3, label='大块褪色')
    grain = graph.noise(graph.point, 2.64, 2.3, label='面层颗粒')
    patch = graph.mix(.39, bleaching, grain)
    base = graph.mix(graph.map(patch, .27, .71, .05, .91), '92231d', 'cb4233')
    fade = graph.math('MULTIPLY', travel, graph.map(patch, .19, .84, .14, .51))
    color = graph.mix(fade, base, 'c45f46')
    rough = graph.math('MULTIPLY_ADD', travel, -.14, graph.map(grain, .23, .72, .78, .91))
    return graph.coat(color, rough, grain)


def _paving(name, low, high):
    graph = Surface(name, low)
    weather = graph.noise(graph.point, .19, 3.5, label='场地日晒色差')
    grit = graph.noise(graph.point, 2.5)
    age = graph.mix(.32, weather, grit)
    base = graph.mix(graph.map(age, .26, .76, .014, .992), low, high)
    if name in ('球场丙烯酸', '馆内丙烯酸'):
        if name == '馆内丙烯酸':
            width = graph.math('PINGPONG', graph.east, 22.7/2)
            along = graph.math('ABSOLUTE', graph.north)
        else:
            # --- S06 有两排，S07 有三排。取对象原点区分。 ---
            width = graph.offset(graph.math('PINGPONG', graph.east, 9.5), 9.5)
            location = graph.node('ObjectInfo').outputs['Location']
            south = graph.math('LESS_THAN', graph.xyz(location)[1], 0)
            offset = graph.math('MULTIPLY_ADD', south, 16, graph.north)
            along = graph.math('PINGPONG', offset, 16)
        arc = graph.radius(width, graph.offset(along, 10.5))
        zone = graph.map(arc, 1.4, 6.9, .47, 0, '篮下磨白')
        middle = graph.map(graph.radius(width, along), .5, 4.5, .23, 0)
        fade = graph.math('MULTIPLY', graph.math('MAXIMUM', middle, zone),
                          graph.map(age, .26, .72, .17, .9))
        base = graph.mix(fade, base, 'b6ad87')
    return graph.coat(base, graph.map(age, .25, .77, .67, .88), grit)


def _flooring():
    ground = {
        '草纹': _turf('草皮顺纹', '336a21', '568a2a'),
        '绿茵': _turf('草皮逆纹', '1a4b16', '386b1d'),
        '胶面': _rubber(),
        '球场': _paving('球场丙烯酸', '136349', '3c9b74'),
        '橡胶': _paving('球场缓冲带', '9b3e30', 'c8624d'),
        '深绿': _paving('环场缓冲带', '154434', '346954'),
        '标线': _paving('磨损场线', 'afa697', 'f4f2e4'),
    }
    indoor_coat = _paving('馆内丙烯酸', '185e44', '3e8663')
    for obj in bpy.data.collections[ZONES['S']].all_objects:
        indoor = '风雨球馆和防风格栅' in obj.name
        basketball = '室外球场群' in obj.name or indoor
        running = '八道跑道' in obj.name
        if not (running or basketball or '足球场标线' in obj.name):
            continue
        mesh = obj.data
        for index, mat in enumerate(list(mesh.materials)):
            key = mat.name
            if key not in ground or (key == '深绿' and basketball):
                continue
            if key == '标线':
                slot = len(mesh.materials)
                mesh.materials.append(ground[key])
                for poly in mesh.polygons:
                    if poly.material_index == index and .13 < poly.center.z < .24:
                        poly.material_index = slot
            else:
                mesh.materials[index] = indoor_coat if indoor and key == '球场' else ground[key]


# --- 实体座排从旧座板的上表面取宽。每排脚下的原混凝土踏步不动。 ---
def _chairs(name, dark, light):
    graph = Surface(name, dark)
    tone = graph.map(graph.field.outputs['Random Per Island'], 0, 1, .06, .91)
    base = graph.mix(tone, dark, light, label='座椅换新批次')
    return graph.coat(base, graph.map(tone, 0, 1, .37, .65))


def _seat_row(part, corners, key):
    left, right, _, inner = corners
    run = right - left
    span = run.length
    along = run.normalized()
    inward = (inner - left).normalized()
    count = max(1, floor(span / .495))
    sections = ((.55, -.35), (.53, -.03), (.12, 0), (.043, .36))
    sides = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]
    for column in range(count):
        center = left + run * ((column+.5)/count)
        points = [tuple(center + along * end + inward * step + Vector((0, 0, dz)))
                  for end in (-.219, .219) for step, dz in sections]
        part.add(points, sides, key)
    return count


def _stands():
    obj = bpy.data.objects['S01 · 环形分色看台']
    mesh = obj.data
    chairs = {
        '座蓝': _chairs('海蓝座椅', '005da2', '0079c4'),
        '座黄': _chairs('琥珀座椅', 'eb8306', 'ffbb10'),
        '座绿': _chairs('青绿座椅', '008363', '12aa88'),
    }
    slots = {mesh.materials.find(name): mat.name for name, mat in chairs.items()}
    part = Part(site('S01'), '分区座椅', FIELD)
    count = rows = 0
    model = bmesh.new()
    model.from_mesh(mesh)
    obsolete = []
    for face in model.faces:
        if face.material_index not in slots:
            continue
        obsolete.append(face)
        if face.normal.z < .999:
            continue
        corners = [vert.co.copy() for vert in face.verts]
        if (corners[0]-corners[-1]).length < .4:
            continue
        count += _seat_row(part, corners, slots[face.material_index])
        rows += 1
    if rows != 32 * 18 - 4 * 7:
        raise ValueError(f'座排面数异常：{rows}')
    bmesh.ops.delete(model, geom=obsolete, context='FACES')
    model.to_mesh(mesh)
    model.free()
    mesh.update()
    seats = part.finish()
    seats['座位数_推定'] = count
    seats['座排数'] = rows
    return count


def _barriers():
    # --- 看台外侧幕墙依原弦线等距分格。内侧贴首排布置拦杆与出入口。 ---
    obj = bpy.data.objects['S01 · 环形分色看台']
    mesh = obj.data
    slot = mesh.materials.find('幕墙')
    part = Part(site('S01'), '看台外墙分格与内场护栏', FIELD)
    for face in mesh.polygons:
        if face.material_index != slot or face.normal.z < .999:
            continue
        first, second, third, fourth = [mesh.vertices[index].co.xy for index in face.vertices]
        left, right = (first+fourth)*.5, (second+third)*.5
        span = (right-left).length
        offset = Vector((right.y-left.y, left.x-right.x)).normalized()
        outside = .585*offset
        for frac in (.29, .55, .8):
            part.line(left+outside, right+outside, 1+frac*7.9, .16, .14, '窗框')
        panels = max(1, round(span/1.56))
        for idx in range(panels):
            point = left.lerp(right, (idx+.5)/panels) + outside
            part.box(*point, 1, .14, .14, 7.9, '铁')
        # --- 圆弧首排与直道首排共用径向缺口，留出过道。 ---
        curved = span > 17
        ratio = 55.9/74.7 if curved else 1
        start = .5*(left+right)-offset*(18.57 if curved else 18.8)
        half = (right-left)*(.44*ratio)
        left, right = start-half, start+half
        for level in (1.72, 2.23):
            part.line(left, right, level, .07, .068, '银灰')
        for idx in range(9):
            part.box(*left.lerp(right, idx/8), .13, .085, .085, 2.14, '铁')
    return part.finish()


def _field_events():
    part = Part(site('S01'), '端区训练坪与跳远沙坑', FIELD)
    for side in (-1, 1):
        part.box(0, side*62.4, .136, 23.5, 10.6, .013, '场地·环场缓冲带')
        for flank in (-1, 1):
            part.box(flank*11.4, side*62.4, .149, .083, 10, .008, '场地·磨损场线')
            part.box(0, side*(62.4+flank*5), .149, 22.8, .083, .008, '场地·磨损场线')
        part.box(0, side*62.4, .149, .083, 10, .008, '场地·磨损场线')
        part.box(side*50.7, side*16, .111, 3.22, 9.3, .02, '檐线')
        part.box(side*50.7, side*16, .131, 2.98, 9.06, .01, '砂岩')
        part.box(side*50.7, -side*10, .111, 1.38, 41.9, .017, '场地·八道透气塑胶')
        part.box(side*50.7, side*9.8, .128, 1.38, .22, .009, '场地·磨损场线')
    obj = part.finish()
    obj['推定'] = '端区训练区据 P03。跑道两侧助跑带、沙坑位置按净距推定。'


def build(scene):
    _flooring()
    scene['航拍·座椅数'] = _stands()
    if not _barriers():
        raise RuntimeError('未找到看台分区外墙。')
    _field_events()
