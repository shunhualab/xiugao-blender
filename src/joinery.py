"""
[INPUT]: 读取 courtyards 的薄窗和楼层标高。门扇沿用 hallway 的铰链原点。patina 提供樱桃木扫描图。
[OUTPUT]: build() 写入窗片坐标和门楣纹向。重建门漆、玻璃、窗铝及五金材质。
[POS]: 装配完成后逐网格标记窗边。旧楼实墙窗只反射。内院薄窗保留双向直透采光。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import bpy

from courtyards import FLOOR, GLASS, LEVEL
from daylight import FINISHES, GLAZING
from patina import Graph


PANE = '秀高·窗片'
CROSSPIECE = '秀高·横压条'
TIMBER = ('廊·榉木', '廊·门边')


def _crosspieces(mesh):
    slots = {mesh.materials.find(key) for key in TIMBER} - {-1}
    if not slots:
        return
    horizontal = [False] * len(mesh.vertices)
    for face in mesh.polygons:
        if face.material_index not in slots or abs(face.normal.y) < .99:
            continue
        corners = [mesh.vertices[index].co for index in face.vertices]
        width = max(point.x for point in corners) - min(point.x for point in corners)
        height = max(point.z for point in corners) - min(point.z for point in corners)
        if width > .24 and .02 < height < .10:
            for index in face.vertices:
                horizontal[index] = True
    direction = mesh.attributes.get(CROSSPIECE) or mesh.attributes.new(CROSSPIECE, 'BOOLEAN', 'POINT')
    direction.data.foreach_set('value', horizontal)


def _panes():
    for mesh in bpy.data.meshes:
        slot = mesh.materials.find(GLASS)
        if slot < 0:
            continue
        _crosspieces(mesh)
        coordinates = mesh.attributes.get(PANE) or mesh.attributes.new(PANE, 'FLOAT_VECTOR', 'POINT')
        for face in mesh.polygons:
            if face.material_index != slot:
                continue
            corners = [mesh.vertices[index].co for index in face.vertices]
            axis = 0 if abs(face.normal.y) > .9 else 1
            left = min(point[axis] for point in corners)
            base = min(point.z for point in corners)
            width = max(point[axis] for point in corners) - left
            height = max(point.z for point in corners) - base
            if min(width, height) < .1:
                continue
            for index, point in zip(face.vertices, corners):
                coordinates.data[index].vector = ((point[axis]-left)/width-.5,
                                                  (point.z-base)/height-.5, point.z-base)
        mesh.update()


def _relief(graph, height, distance):
    bump = graph.node('Bump', '表面微起伏 | 米')
    graph.link(distance, bump.inputs['Distance'])
    graph.link(.32, bump.inputs['Strength'])
    graph.link(height, bump.inputs['Height'])
    graph.link(bump.outputs[0], graph.shader.inputs['Normal'])


def _dust(graph, position, batch):
    pane = graph.node('Attribute', '各扇独立 | 半宽、半高、离下框米数')
    pane.attribute_name = PANE
    across, vertical, above = graph.xyz(pane.outputs['Vector'])
    edge = graph.math('MAXIMUM', graph.math('ABSOLUTE', across), graph.math('ABSOLUTE', vertical))
    border = graph.map(edge, .394, .49, 0, .54, '压条挡住抹布')
    bottom = graph.map(above, .014, .094, .56, 0, '下轨积灰')
    rim = graph.math('ADD', border, bottom)

    sweep = graph.vector('SUBTRACT', graph.combine(across, above, 0),
                         graph.combine(graph.map(batch, 0, 1, -.65, .65), -.18, 0))
    radius = graph.vector('LENGTH', sweep, label='擦窗弧线')
    smear = graph.noise(graph.combine(radius, batch, 0), 57, 2, label='弧形擦拭水痕')
    wipe = graph.map(smear, .27, .7, .025, .24)
    streaks = graph.vector('MULTIPLY', position, (60, 60, 3.6))
    track = graph.noise(streaks, 1, 3, label='纵向水垢')
    cloud = graph.noise(position, 8, 3, label='残灰')
    dirt = graph.map(graph.math('ADD', track, cloud), .71, 1.27, .26, 1)
    layers = graph.math('ADD', rim, wipe)
    return graph.math('MULTIPLY', layers, dirt, label='边框积灰与擦痕')


def _thin_glass():
    graph = Graph(GLASS)
    surface = graph.node('NewGeometry', '薄片两侧共用入射角')
    cosine = graph.vector('DOT_PRODUCT', surface.outputs['True Normal'], surface.outputs['Incoming'])
    grazing = graph.math('SUBTRACT', 1, graph.math('ABSOLUTE', cosine))
    fresnel = graph.math('MULTIPLY_ADD', graph.math('POWER', grazing, 5), .958, .042,
                         label='薄窗菲涅耳 | 双向')
    position = graph.node('TexCoord').outputs['Object']
    dust = _dust(graph, position, surface.outputs['Random Per Island'])
    rough = graph.map(dust, 0, 1, .055, .39, '积灰软化倒影')
    graph.link(1, graph.shader.inputs['Metallic'])
    graph.link((.94, .97, .99), graph.shader.inputs['Base Color'])
    graph.link(rough, graph.shader.inputs['Roughness'])
    direct = graph.node('BsdfTransparent', '净片直透 | 保留教室采光')
    graph.link((.929, .969, .954), direct.inputs['Color'])
    reflection = graph.node('MixShader', '直透与反射')
    graph.link(fresnel, reflection.inputs[0])
    graph.link(direct.outputs[0], reflection.inputs[1])
    graph.link(graph.shader.outputs[0], reflection.inputs[2])
    residue = graph.node('BsdfDiffuse', '附着矿物微尘')
    graph.link('ac9e84', residue.inputs['Color'])
    coating = graph.node('MixShader', '局部灰膜')
    graph.link(graph.map(dust, 0, 1, .003, .155), coating.inputs[0])
    graph.link(reflection.outputs[0], coating.inputs[1])
    graph.link(residue.outputs[0], coating.inputs[2])
    graph.link(coating.outputs[0], graph.output.inputs['Surface'])
    graph.finish()


def _backed_glass(key):
    graph = Graph(key)
    surface = graph.node('NewGeometry')
    batch = surface.outputs['Random Per Island']
    color, roughness = FINISHES[key]
    streaks = graph.vector('MULTIPLY', surface.outputs['Position'], (29, 29, 2.4))
    minerals = graph.noise(streaks, 1, label='实墙窗雨垢')
    dust = graph.map(minerals, .36, .72, 0, .115)
    polish = graph.map(batch, 0, 1, roughness-.065, roughness+.033)
    tint = graph.vector('SCALE', color, graph.map(batch, 0, 1, .64, 1.12))
    graph.link(graph.mix(dust, tint, 'a59f94'), graph.shader.inputs['Base Color'])
    graph.link(graph.math('ADD', polish, dust), graph.shader.inputs['Roughness'])
    graph.link(1.52, graph.shader.inputs['IOR'])
    graph.link(.78, graph.shader.inputs['Specular IOR Level'])
    graph.finish()


def _wear(graph, position, along, depth, level):
    door = graph.map(graph.math('ABSOLUTE', depth), .06, .16, 1, 0, '铰链原点 | 仅活动门扇')
    lock = graph.vector('SUBTRACT', graph.combine(along, level, 0), (.865, 1.02, 0))
    radius = graph.vector('LENGTH', graph.vector('MULTIPLY', lock, (1.34, 1, 1)))
    contact = graph.map(radius, .026, .254, 1, 0, '把手周围手触区')
    bottom = graph.map(level, .181, .45, .94, 0, '护板上缘鞋蹭')
    latch = graph.map(along, .964, .988, 0, .9, '锁边碰磨')
    zone = graph.math('MAXIMUM', graph.math('MAXIMUM', contact, bottom), latch)
    above = graph.math('FLOORED_MODULO', graph.math('SUBTRACT', level, FLOOR), LEVEL)
    splash = graph.map(above, .025, .20, .88, 0, '拖洗磨损门套底漆')
    rub = graph.mix(door, splash, zone)
    specks = graph.noise(position, 83, 3, label='漆面细磨损')
    scuff = graph.noise(graph.vector('MULTIPLY', position, (11, 11, 83)), 1, label='横向擦碰')
    fleck = graph.map(graph.math('ADD', specks, scuff), .89, 1.25, .10, 1)
    return graph.math('MULTIPLY', rub, fleck, label='局部露木')


def _wood(key):
    graph = Graph(key)
    position = graph.node('TexCoord').outputs['Object']
    along, depth, level = graph.xyz(position)
    seed = graph.node('ObjectInfo', '逐樘木皮偏移').outputs['Random']
    offset = graph.vector('SCALE', (.91, .67, .28), seed)
    direction = graph.node('Attribute', '压条与门楣横纹')
    direction.attribute_name = CROSSPIECE
    span = graph.math('ADD', along, depth)
    grain_axes = graph.mix(direction.outputs['Fac'], graph.combine(level, span, 0),
                           graph.combine(span, level, 0), label='顺木件长边裁切 | 米')
    fibre = graph.vector('ADD', grain_axes, offset)
    scan = graph.texture('cherry_veneer', 'diff', fibre)
    tooth = graph.texture('cherry_veneer', 'rough', fibre)
    grain = graph.map(scan, .416, .548, 0, 1, '实木明度展开')
    stain = ('5a3019', 'be8b55') if key == '廊·榉木' else ('361e15', '90613a')
    tone = graph.mix(grain, *stain, label='P01 | 蜜棕色漆')
    tint = graph.vector('SCALE', tone, graph.map(seed, 0, 1, .70, 1.21))
    wear = _wear(graph, graph.vector('ADD', position, offset), along, depth, level)
    aging = graph.noise(position, 5, 3, label='清漆老化')
    dull = graph.map(aging, .22, .76, .07, .32)
    loss = graph.math('ADD', dull, wear)
    rough = graph.map(tooth, .626, .76, .24, .43, '木孔反光')
    graph.link(graph.mix(wear, tint, 'c99b65'), graph.shader.inputs['Base Color'])
    graph.link(graph.math('MULTIPLY_ADD', loss, .31, rough), graph.shader.inputs['Roughness'])
    graph.link(graph.map(loss, 0, 1, .43, .012), graph.shader.inputs['Coat Weight'])
    graph.link(graph.map(loss, 0, 1, .175, .58), graph.shader.inputs['Coat Roughness'])
    _relief(graph, grain, .000106)
    graph.finish()


def _metal(key):
    graph = Graph(key)
    position = graph.node('TexCoord').outputs['Object']
    normal = graph.node('NewGeometry').outputs['True Normal']
    upward = graph.map(graph.xyz(normal)[2], .67, .99, 0, .32, '朝上积灰')
    if key == '院·窗铝':
        _, depth, height = graph.xyz(position)
        level = graph.math('FLOORED_MODULO', graph.math('SUBTRACT', height, FLOOR), LEVEL)
        sill = graph.map(depth, 15, 22, 1.055, .89, '廊窗与外窗下沿')
        rise = graph.math('SUBTRACT', level, sill)
        track = graph.map(graph.math('ABSOLUTE', rise), .056, .22, .44, 0, '下轨冷凝水')
        upward = graph.math('ADD', upward, track)
    brushed = key in {'廊·锁', '廊·拉丝钢'}
    axes = (7, 7, 405) if brushed else (228, 228, 4)
    grain = graph.noise(graph.vector('MULTIPLY', position, axes), 1, 2, label='型材拉丝')
    patina = graph.noise(position, 29, 3, label='氧化微斑')
    haze = graph.map(patina, .34, .68, 0, .15 if brushed else .44)
    bloom = graph.math('ADD', upward, haze)
    clean = 'd3d5d3' if key == '廊·锁' else tuple(graph.material.diffuse_color)
    color = graph.mix(graph.map(bloom, 0, 1, 0, .57), clean,
                      '948c76', label='老化氧化层')
    polish = graph.map(grain, .24, .74, .19, .37) if brushed else graph.map(grain, .24, .74, .25, .45)
    metal = graph.map(bloom, 0, 1, .90 if brushed else .66, .32 if brushed else .08)
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(graph.math('MULTIPLY_ADD', bloom, .30, polish), graph.shader.inputs['Roughness'])
    graph.link(metal, graph.shader.inputs['Metallic'])
    _relief(graph, grain, .000038)
    graph.finish()


def build():
    _panes()
    _thin_glass()
    for key in sorted(GLAZING):
        _backed_glass(key)
    for key in TIMBER:
        _wood(key)
    for key in ('院·窗铝', '窗框', '廊·拉丝钢', '廊·锁'):
        _metal(key)
