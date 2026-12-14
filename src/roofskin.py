"""
[INPUT]: 复开 v3 校内 T、A、D、S 网格和 rooftops.SOLAR。复用 patina.Graph 与 geometry.Part。
[OUTPUT]: build(scene) 按构件分配屋面、外墙和窗片材质。增设行政楼屋面设施。调用 arena.build。
[POS]: 航拍装配层。只改校内指定网格的材质槽。保留内院薄窗、风化图集与光伏实体框架。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, pi, radians, sin

import bpy

import arena
from geometry import COLORS, Part, ZONES, material, site
from patina import Graph
from rooftops import SOLAR


# --- 局部坐标按坡向排板。世界坐标在相邻构件上连续取样。 ---
def _surface(name, swatch):
    key = '航拍·' + name
    COLORS[key] = swatch
    return Graph(material(key).name)


def _finish(graph, color, rough, metal=0, height=None, relief=.002):
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(rough, graph.shader.inputs['Roughness'])
    graph.link(metal, graph.shader.inputs['Metallic'])
    if height is not None:
        bump = graph.node('Bump', '卷板压纹与漆面起伏 | 米')
        graph.link(.38, bump.inputs['Strength'])
        graph.link(relief, bump.inputs['Distance'])
        graph.link(height, bump.inputs['Height'])
        graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
    graph.finish()
    graph.material['秀高·航拍'] = '3.1'
    return graph.material


def _solar_coords(mesh, slot):
    # --- 玻璃面四个顶点沿排方向排序。局部第二维由低端指向高端。 ---
    attribute = mesh.attributes.new('光伏·朝坡坐标', 'FLOAT_VECTOR', 'CORNER')
    count = 0
    for face in mesh.polygons:
        if face.material_index != slot:
            continue
        left, right, outer, inner = face.vertices
        downhill = mesh.vertices[left].co.z > mesh.vertices[inner].co.z
        for loop, across, near in zip(face.loop_indices, (0, 1, 1, 0), (0, 0, 1, 1)):
            attribute.data[loop].vector = (across, 1 - near if downhill else near, 0)
        count += 1
    return count


def _photovoltaic():
    graph = _surface('减反玻璃与硅片', '171e2a')
    field = graph.node('NewGeometry', '组件单体与天空入射角')
    group = field.outputs['Random Per Island']
    coords = graph.node('Attribute', '组件边框与排水方向')
    coords.attribute_name = '光伏·朝坡坐标'
    across, ascent, _ = graph.xyz(coords.outputs['Vector'])
    grain = graph.noise(field.outputs['Position'], .23, 3, label='连排积尘')
    flow = graph.noise(graph.combine(across, ascent, group), 3, label='排水冲痕')
    bottom = graph.map(ascent, .014, .19, 1, 0, '下框积尘带')
    deposit = graph.math('MULTIPLY', bottom, graph.map(flow, .32, .72, .015, .32))
    ash = graph.math('ADD', deposit, graph.map(grain, .26, .78, .008, .11))
    base = graph.mix(group, '101623', '1c2432', label='硅片批次色差')
    edge = graph.math('MINIMUM', graph.math('PINGPONG', across, .5), graph.math('PINGPONG', ascent, .5))
    base = graph.mix(graph.map(edge, .003, .021, .75, 0), base, '0e1118', label='封装胶边')
    tint = graph.mix(ash, base, '645944', label='薄灰降低反射对比')
    polish = graph.map(group, 0, 1, .111, .195)
    rough = graph.math('MULTIPLY_ADD', ash, .56, polish)
    graph.link(1.43, graph.shader.inputs['IOR'])
    graph.link(.32, graph.shader.inputs['Specular IOR Level'])
    return _finish(graph, tint, rough)


def _panels():
    glass = _photovoltaic()
    frame = _surface('光伏阳极铝边框', '7b8182')
    grain = frame.noise(frame.node('NewGeometry').outputs['Position'], .35)
    alloy = _finish(frame, frame.mix(grain, '515955', '8e9699'), .38, .66)
    collection = bpy.data.collections[SOLAR]
    collection.hide_render = collection.hide_viewport = False
    count = 0
    for obj in collection.all_objects:
        mesh = obj.data
        slot = mesh.materials.find('光伏')
        if slot < 0 or mesh.materials.find('铝') < 0:
            raise RuntimeError('光伏组件缺少玻璃或承力框：' + obj.name)
        amount = _solar_coords(mesh, slot)
        if amount != obj['组件数_模型估算']:
            raise RuntimeError('光伏面数与组件数不符：' + obj.name)
        mesh.materials[slot] = glass
        mesh.materials[mesh.materials.find('铝')] = alloy
        count += amount
    return count


# --- 基漆、褪色、积锈、板宽。不同屋顶共享安装尺度与排水算法。 ---
SHEETS = {
    '砖红彩钢': ('692d24', 'a05641', '704732', .5),
    '琉璃攒尖': ('be4717', 'ed7d30', 'b25c29', .31),
    '蓝钢压顶': ('315e6e', '74a3ab', '856452', .86),
    '宿舍锌板': ('6f7779', 'a1a39e', '6e5240', .96),
    '看台顶棚': ('97978f', 'c0bdb5', '86654b', 1),
    '风雨球馆': ('24343e', '495d65', '5b544c', .88),
    '报告厅拱顶': ('a9a492', 'dcd8cc', '784732', .68),
}


def _sheet(name):
    base, bleached, oxide, width = SHEETS[name]
    graph = _surface(name, base)
    local = graph.node('TexCoord').outputs['Object']
    along, across, level = graph.xyz(local)
    field = graph.node('NewGeometry')
    world = field.outputs['Position']
    if name in {'报告厅拱顶', '风雨球馆'}:
        along, across = across, along
    elif name == '琉璃攒尖':
        # --- 四面塔顶共用本地原点。按塔尖到檐口的射线布置釉瓦。 ---
        direction = graph.math('ARCTAN2', along, across)
        along = graph.math('MULTIPLY', direction, width * 104 / (2*pi))
        across = level
    index = graph.math('DIVIDE', along, width)
    seam = graph.math('PINGPONG', index, .5, label='板缝半距')
    lap = graph.map(seam, .007, .045, 1, 0, '搭接边')
    panels = graph.combine(graph.math('FLOOR', index), field.outputs['Random Per Island'], .53)
    batch = graph.noise(panels, 1.65, 1, label='同排分片色差')
    veil = graph.noise(world, .142, 3.2, label='连片日晒褪色')
    streak = graph.noise(graph.combine(graph.math('MULTIPLY', along, 6.9),
                                        graph.math('MULTIPLY', across, .48), level), 1, 2.6,
                         label='沿坡雨痕')
    light = graph.mix(.37, veil, batch)
    tint = graph.mix(graph.map(light, .26, .74, .04, .94), base, bleached)
    stain = graph.math('MULTIPLY_ADD', lap, .37, streak)
    ageing = graph.map(veil, .22, .8, .12, .86)
    if name == '报告厅拱顶':
        patch = graph.map(along, -2, 7, .12, 1, 'D05 拱顶一侧锈带')
        ageing = graph.math('MULTIPLY', patch, graph.map(streak, .25, .8, .26, 1))
    stain = graph.math('MULTIPLY', graph.map(stain, .545, .78, 0, .9), ageing)
    color = graph.mix(stain, tint, oxide)
    roughness = graph.math('MULTIPLY_ADD', stain, .19, graph.map(batch, .21, .79, .32, .55))
    height = graph.math('MULTIPLY_ADD', lap, .67, graph.math('MULTIPLY', streak, .22))
    return _finish(graph, color, roughness, .03 if name == '琉璃攒尖' else .18, height, .012)


def _asphalt():
    graph = _surface('行政翼防水层', '928d80')
    position = graph.node('NewGeometry').outputs['Position']
    local = graph.node('TexCoord').outputs['Object']
    radius = graph.vector('LENGTH', graph.combine(*graph.xyz(local)[:2], 0))
    offset = graph.math('ABSOLUTE', graph.math('SUBTRACT', radius, 53.5))
    runoff = graph.map(offset, 7.75, 10, 0, .72, '内外女儿墙脚')
    erosion = graph.noise(position, .3, 4, label='屋面积水印')
    grain = graph.noise(position, 2.1, 2, label='防水层修补')
    cloud = graph.mix(.46, erosion, grain)
    base = graph.mix(graph.map(cloud, .29, .72, 0, 1), '625c52', 'beb7aa')
    stain = graph.math('MULTIPLY', runoff, graph.map(erosion, .24, .74, .3, .97))
    return _finish(graph, graph.mix(stain, base, '443f36'), graph.map(grain, .22, .82, .47, .86), 0, grain)


def _dome():
    # --- CX36 暗色顶壳。沿放射肋积灰，檐口保留局部氧化。 ---
    graph = _surface('穹顶径向金属板', '474b4d')
    field = graph.node('NewGeometry')
    local = graph.node('TexCoord').outputs['Object']
    east, north, high = graph.xyz(local)
    angle = graph.math('ARCTAN2', north, east)
    sector = graph.math('MULTIPLY', angle, 96/(2*pi))
    stripe = graph.noise(graph.combine(graph.math('MULTIPLY', sector, 3),
                                       graph.math('MULTIPLY', high, .24), .5), 1, 3,
                         label='网壳径向冲刷')
    deposit = graph.noise(field.outputs['Position'], .16, 3)
    metal = graph.mix(graph.map(deposit, .22, .8, .02, .96), '33363a', '565e60')
    skirt = graph.map(high, 8, 19, .67, .05)
    runoff = graph.math('MULTIPLY', skirt, graph.map(stripe, .38, .74, .08, .91))
    color = graph.mix(runoff, metal, '906f56')
    return _finish(graph, color, graph.map(stripe, .23, .69, .29, .58), .46, stripe)


def _stucco():
    graph = _surface('外墙浅灰抹面', 'd3d1c5')
    field = graph.node('NewGeometry')
    position = field.outputs['Position']
    height = graph.xyz(position)[2]
    cloud = graph.noise(position, .22, 3.2, label='分区补灰')
    streaks = graph.vector('MULTIPLY', position, (2.65, 2.65, .29))
    wash = graph.noise(streaks, 1, 3, label='竖向雨垢')
    dirt = graph.math('ADD', graph.map(height, .23, 3.4, .46, 0, '墙根返潮'),
                      graph.map(wash, .41, .74, 0, .23))
    paint = graph.mix(graph.map(cloud, .25, .73, 0, 1), 'bbb9ac', 'e5e3d9')
    return _finish(graph, graph.mix(dirt, paint, '7b6b58'), graph.map(wash, .24, .74, .57, .82), 0, wash)


def _glass(name, dark, light):
    graph = _surface(name, dark)
    field = graph.node('NewGeometry')
    position = field.outputs['Position']
    local = graph.node('TexCoord').outputs['Object']
    east, north, level = graph.xyz(local)
    height = graph.math('DIVIDE', level, 3.45)
    bay = graph.math('FLOOR', graph.math('DIVIDE', east, 2))
    row = graph.math('FLOOR', height)
    pane = graph.noise(graph.combine(bay, row, north), 1.39, 1, label='中庭玻璃分格')
    lot = graph.mix(.44, field.outputs['Random Per Island'], pane)
    interior = graph.map(lot, .17, .79, .03, 1, '背衬明暗')
    base = graph.mix(interior, dark, light)
    downward = graph.vector('MULTIPLY', position, (4, 4, .57))
    rain = graph.noise(downward, 1, 2)
    color = graph.mix(graph.map(rain, .48, .74, 0, .07), base, '8a826f')
    graph.link(1.51, graph.shader.inputs['IOR'])
    return _finish(graph, color, graph.map(lot, .21, .8, .09, .21))


def _cladding():
    sheets = {name: _sheet(name) for name in SHEETS}
    flat, shell, paint = _asphalt(), _dome(), _stucco()
    glazing = {
        '窗': _glass('窗后暗室', '182224', '596463'),
        '幕墙': _glass('幕墙反射', '12252d', '4b646c'),
        '天空窗': _glass('天窗反射', '17262d', '53666b'),
    }
    for zone in 'TADS':
        for obj in bpy.data.collections[ZONES[zone]].all_objects:
            if obj.type != 'MESH':
                continue
            name = obj.name
            replacements = {}
            if zone in 'TAD':
                replacements.update(glazing)
                replacements.update({'琉璃': sheets['琉璃攒尖'], '屋面': sheets['砖红彩钢'],
                                     '青蓝': sheets['蓝钢压顶'], '脊瓦': sheets['蓝钢压顶']})
            if name.startswith(('A01 · 西翼', 'A01 · 东翼')):
                replacements.update({'银灰': flat, '瓷白': paint})
            elif name.startswith('D'):
                replacements['骨白'] = paint
                if '双坡屋面' in name:
                    replacements['银灰'] = sheets['宿舍锌板']
            elif name.startswith('A03 · 拱壳'):
                replacements['瓷白'] = sheets['报告厅拱顶']
            elif name.startswith('S01b · 西看台'):
                replacements['瓷白'] = sheets['看台顶棚']
            elif name.startswith('S02 · 放射纹'):
                replacements.update({'瓷白': shell, '屋面': shell})
            elif name.startswith('S03 · 拱壳'):
                replacements['黑拱'] = sheets['风雨球馆']
            elif name.startswith('S04 · 双坡'):
                replacements['屋面'] = sheets['砖红彩钢']
            for index, mat in enumerate(obj.data.materials):
                if mat and mat.name in replacements:
                    obj.data.materials[index] = replacements[mat.name]


def _services():
    # --- 防水层顶标高 20.70 米。D05 只约束设备带分布，规格与台数为推定。 ---
    for bearing in (36, 144):
        yaw = radians(bearing)
        center = (53*cos(yaw), 33+53*sin(yaw))
        part = Part(site('A01'), '屋面检修通道与风机', center, yaw + pi/2)
        deck = 20.70
        part.box(0, 0, deck, 18, .8, .075, '檐线')
        for offset in (-3.36, -2.98):
            part.beam((-8.6, offset, 21.09), (8.6, offset, 21.09), .105, '铝')
        for idx in range(6):
            along = (idx-2.5)*3.15
            part.box(along, -3.17, deck, .18, .89, .32, '铁')
            part.box(along, -1.87, deck, 1.98, 1.68, .19, '银灰')
            part.box(along, -1.87, deck+.19, 1.74, 1.42, .89, '骨白')
            part.disk(along, -1.87, deck+1.08, .57, .07, '檐底', 16)
            part.disk(along, -1.87, deck+1.15, .12, .05, '银灰', 8)
            for deg in range(0, 180, 30):
                part.box(along, -1.87, deck+1.15, 1.1, .031, .034, '银灰', radians(deg))
        part.box(-4.6, 2.6, deck, 5.2, 3.74, 2.84, '航拍·外墙浅灰抹面')
        part.box(-4.6, 2.6, deck+2.84, 5.48, 3.99, .27, '航拍·行政翼防水层')
        part.box(-1.98, 2.65, deck, .09, 1.08, 2.2, '铁')
        part.box(-4.6, .71, deck+1.1, 3.54, .12, 1.2, '航拍·窗后暗室')
        obj = part.finish()
        obj['推定'] = 'D05 高位检修间。设备数量与排布按通道净距推定。'


def build(scene):
    if scene.get('航拍·光伏片数'):
        raise RuntimeError('屋面已装配。请从原实景重新构建。')
    view = bpy.context.preferences.view
    translated = view.use_translate_new_dataname
    try:
        view.use_translate_new_dataname = False
        panels = _panels()
        if not panels:
            raise RuntimeError('缺少 CX25 实体光伏。')
        _cladding()
        _services()
        arena.build(scene)
        scene['航拍·光伏片数'] = panels
    finally:
        view.use_translate_new_dataname = translated
