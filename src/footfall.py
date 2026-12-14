"""
[INPUT]: 读取楼翼、院心与广场的米制铺装。patina 提供水磨石与混凝土扫描图。
[OUTPUT]: build() 写入外廊、教室、五院、东翼引道和广场的地面材质。
[POS]: 在 daylight 之后叠加通行和清扫痕迹。局部坐标定位通道。世界坐标区分楼层和朝向。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from courtyards import COURT, CORRIDOR, STONE
from east_plan import SHARED_END
from geometry import rgba
from patina import Graph
from plaza import PALE, RED, GREY


def _distance(graph, value, center):
    return graph.math('ABSOLUTE', graph.math('SUBTRACT', value, center))


def _profile(graph, distance, core, span, label=''):
    weight = graph.map(distance, core, span, 1, 0, label)
    weight.node.interpolation_type = 'SMOOTHSTEP'
    return weight


def _finish(graph, color, roughness, grain, depth):
    bump = graph.node('Bump', '磨料浅孔 | 米')
    graph.link(.36, bump.inputs['Strength'])
    graph.link(depth, bump.inputs['Distance'])
    graph.link(grain, bump.inputs['Height'])
    graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
    graph.link(color, graph.shader.inputs['Base Color'])
    graph.link(roughness, graph.shader.inputs['Roughness'])
    graph.finish()


def _routes(graph, along, across, drift):
    turn = graph.math('MAXIMUM', 0, graph.math('SUBTRACT', along, COURT))
    depth = graph.math('SUBTRACT', across, COURT)
    radius = graph.vector('LENGTH', graph.combine(turn, depth, 0), label='栏墙尽头转九十度')
    lane = _distance(graph, graph.math('ADD', radius, drift), (CORRIDOR-COURT)/2)
    gallery = _profile(graph, lane, .13, .94, '外廊通行带')
    outer = graph.math('SUBTRACT', CORRIDOR-.145, graph.math('MAXIMUM', along, across))
    gallery_edge = graph.math('MINIMUM', outer, graph.math('SUBTRACT', radius, .18))

    desk = graph.math('PINGPONG', along, 4.5, label='每间教室半跨')
    door = _profile(graph, _distance(graph, desk, 3.39), .17, .81, '两扇教室门的中心线')
    threshold = _profile(graph, _distance(graph, across, CORRIDOR), .21, 1.48)
    crossing = graph.math('MULTIPLY', threshold, door, label='门外驻足与转向')
    aisle = graph.math('PINGPONG', graph.math('SUBTRACT', across, 17.14), 1.22)
    rows = _profile(graph, aisle, .04, .62, '三列课桌之间的过道')
    classroom = graph.math('MAXIMUM', door, graph.math('MULTIPLY', rows, .74))
    room_edge = graph.math('MINIMUM', graph.math('SUBTRACT', 4.36, desk),
                           graph.math('SUBTRACT', 4.32, _distance(graph, across, 18.44)))
    inside = graph.math('GREATER_THAN', across, CORRIDOR+.06)
    route = graph.mix(inside, gallery, classroom, label='外廊与教室分区')
    wear = graph.math('MAXIMUM', route, crossing)
    edge = graph.mix(inside, gallery_edge, room_edge)
    dust = _profile(graph, edge, .005, .205, '拖布够不到的墙脚与转角')
    return wear, graph.math('MULTIPLY', dust, graph.math('SUBTRACT', 1, crossing))


def _chips(graph, local):
    grid = graph.vector('SCALE', local, 4, label='原样每米四格')
    within = graph.vector('FRACTION', grid)
    offset = graph.vector('SCALE', within, 122/128, label='每边避开三像素旧砖缝')
    trimmed = graph.vector('ADD', offset, (3/128, 3/128, 0))
    coords = graph.vector('ADD', graph.vector('FLOOR', grid), trimmed)
    uv = graph.vector('SCALE', coords, 1/8, label='保留实物铜条分格')
    aggregate = graph.texture('terrazzo_tiles', 'diff', uv)
    rough = graph.texture('terrazzo_tiles', 'rough', uv)
    ramp = graph.node('ValToRGB', '扫描骨料亮度 → 灰石、米色浆和白粒')
    stops = ramp.color_ramp.elements
    for index, (level, color) in enumerate(((.048, '353934'), (.106, '898980'), (.16, 'b8b5aa'),
                                            (.225, 'c9c7bc'), (.348, 'efede4'))):
        stop = stops[index] if index < 2 else stops.new(level)
        stop.position = level
        stop.color = rgba(color)
    graph.link(aggregate, ramp.inputs['Fac'])
    return ramp.outputs['Color'], rough


def _terrazzo():
    graph = Graph('廊·水磨石')
    local = graph.node('TexCoord', '楼翼米制坐标').outputs['Object']
    world = graph.node('NewGeometry').outputs['Position']
    along, across, height = graph.xyz(local)
    wash = graph.noise(world, .93, 3, label='拖洗后的深浅干痕')
    drift = graph.map(wash, .24, .76, -.15, .15)
    wear, dust = _routes(graph, along, across, drift)
    sway = graph.math('ADD', across, drift)
    strands = graph.vector('MULTIPLY', graph.combine(along, sway, height), (.95, 29, 1))
    wipe = graph.noise(strands, 1, 2, label='沿通道弯折的拖布细纹')
    marks = graph.mix(.61, wipe, wash, label='洗痕断续变化')
    stone, scan = _chips(graph, local)
    cloud = graph.map(marks, .31, .69, .90, 1.07)
    color = graph.mix(1, stone, cloud, 'MULTIPLY')
    mud = graph.math('MULTIPLY', dust, graph.map(wash, .27, .73, .24, .61))
    color = graph.mix(mud, color, '675744', label='墙边残尘')
    rough = graph.map(scan, .254, .317, .286, .382, '扫描骨料与灰浆的反光差')
    rough = graph.math('MULTIPLY_ADD', wear, -.152, rough, label='鞋底反复磨光')
    rough = graph.math('ADD', rough, graph.map(marks, .31, .69, -.048, .052))
    rough = graph.math('MULTIPLY_ADD', mud, .33, rough, label='尘带消光')
    _finish(graph, color, rough, stone, .00016)


def _courtyard(graph, east, north, radius):
    west = graph.math('LESS_THAN', east, -COURT-.5)
    inner = graph.math('MAXIMUM', graph.math('ABSOLUTE', east), graph.math('ABSOLUTE', north))
    drain = _distance(graph, inner, 11.24)
    drain = graph.math('MINIMUM', drain, graph.math('SUBTRACT', COURT, inner))
    planter = graph.math('SUBTRACT', radius, 3.765)
    border = graph.math('MINIMUM', planter, drain, label='花池外脚、栏根及院内排水槽')
    colonnade = _distance(graph, east, -16.88)
    link_edge = graph.math('SUBTRACT', 2.88, colonnade)
    edge = graph.mix(west, border, link_edge, label='院内与架空柱廊分区')
    orbit = _profile(graph, _distance(graph, radius, 5.32), .25, 1.77)
    south = _profile(graph, graph.math('ABSOLUTE', east), .27, 1.82)
    entry = graph.math('MULTIPLY', south, _profile(graph, north, -6.1, -3.2), label='南侧台阶入口')
    court = graph.math('MAXIMUM', orbit, entry)
    junction = graph.math('MINIMUM', colonnade, _distance(graph, north, 4.92))
    walkway = _profile(graph, junction, .22, 1.6, '连接西侧引道')
    wear = graph.mix(west, court, walkway)
    joint = graph.math('MINIMUM', graph.math('PINGPONG', east, .225), graph.math('PINGPONG', north, .225))
    through = graph.math('PINGPONG', graph.math('SUBTRACT', north, SHARED_END), (14-SHARED_END)/56)
    cross = graph.math('PINGPONG', graph.math('ADD', east, 14), .32)
    joint = graph.mix(west, joint, graph.math('MINIMUM', cross, through))
    return wear, edge, joint


def _plaza(graph, east, north, radius):
    ring = _profile(graph, _distance(graph, radius, 6.6), .6, 2.25)
    axis = _profile(graph, _distance(graph, graph.math('ABSOLUTE', east), 3.7), .48, 3.1)
    wear = graph.math('MAXIMUM', ring, axis, label='雕塑绕行与南北主轴')
    edge = graph.math('SUBTRACT', radius, 4.285, label='圆坛基石')
    joint = graph.math('MINIMUM', graph.math('PINGPONG', east, .25), graph.math('PINGPONG', north, .25))
    return wear, edge, joint


def _paving(key, routes):
    graph = Graph(key)
    local = graph.node('TexCoord', '相对院心或雕塑').outputs['Object']
    geometry = graph.node('NewGeometry')
    position = geometry.outputs['Position']
    slab = geometry.outputs['Random Per Island']
    east, north, _ = graph.xyz(local)
    radius = graph.vector('LENGTH', graph.combine(east, north, 0))
    wear, edge, joint = routes(graph, east, north, radius)
    offset = graph.vector('MULTIPLY', slab, (2.31, 4.17, 0))
    uv = graph.vector('ADD', graph.vector('SCALE', position, .5), offset, label='每块砖错开取样')
    stone = graph.texture('smooth_concrete_floor', 'diff', uv)
    scan = graph.texture('smooth_concrete_floor', 'rough', uv)
    tone = graph.map(stone, .021, .091, .63, 1.34, '取混凝土亮度，不移植红棕色')
    surface = graph.mix(1, graph.material.diffuse_color, tone, 'MULTIPLY')
    shade = graph.map(slab, 0, 1, .76, 1.17, '石板逐块明度')
    surface = graph.mix(1, surface, shade, 'MULTIPLY')
    damp = graph.noise(position, 2.3, 4, label='沿低处聚集的潮印')
    dampness = graph.map(damp, .29, .72, .065, .42)
    silt = _profile(graph, edge, .026, dampness, '积水退后沉积')
    seam = _profile(graph, joint, .006, .025, '石板边缘嵌灰')
    silt = graph.math('MAXIMUM', silt, graph.math('MULTIPLY', seam, .54))
    grime = graph.math('MULTIPLY', silt, graph.map(damp, .22, .78, .45, .90))
    color = graph.mix(grime, surface, '4c4734', label='细泥与薄苔')
    rough = graph.map(scan, .65, .71, .51, .76, '石粉与砂粒')
    polish = graph.math('MULTIPLY', wear, graph.map(damp, .24, .76, .07, .19))
    rough = graph.math('SUBTRACT', rough, polish, label='日常行走磨耗')
    rough = graph.math('MULTIPLY_ADD', grime, .145, rough)
    grit = graph.noise(position, 146, 2, label='水泥砂粒')
    grain = graph.mix(.48, grit, graph.map(stone, .021, .091, 0, 1))
    _finish(graph, color, rough, grain, .00165)


def build():
    _terrazzo()
    for key in STONE:
        _paving(key, _courtyard)
    for key in (PALE, RED, GREY):
        _paving(key, _plaza)
