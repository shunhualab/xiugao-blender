"""
[INPUT]: courtyards 的压顶、花池条砖、标语牌和管线槽。patina 提供米制节点与扫描图。
[OUTPUT]: build() 以 P01 的花池根部潮带、砖间明暗和标语红校准饰面。
[POS]: 仅对教学区独立材质着色，不改变全校共用的骨白和檐线。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from patina import Graph


def _rim(key):
    graph = Graph(key)
    surface = graph.node('NewGeometry')
    point = surface.outputs['Position']
    height = graph.xyz(point)[2]
    shade = surface.outputs['Random Per Island']
    grain = graph.noise(point, 93, 2.8, label='细砂孔隙')
    local = graph.noise(point, 5.7, 4, label='局部吸水率')
    tint = graph.mix(shade, 'bdb4a0', 'e7e1ce', label='不同批次')
    if key == '院·花池条瓷':
        rise = graph.map(local, .23, .79, .33, .45, '浇水溅泥上沿')
        tide = graph.map(height, .285, rise, 1, 0, '池底返潮')
        under = graph.map(height, .54, .609, 0, .44, '压顶下积灰')
        stained = graph.math('MAXIMUM', tide, under)
        wet = graph.math('MULTIPLY', stained, graph.map(grain, .24, .76, .68, 1.23))
        base = graph.mix(wet, tint, '29271b')
        rough = graph.map(wet, 0, 1, .34, .68)
    else:
        aggregate = graph.texture('grey_plaster_02', 'diff', point)
        grit = graph.map(aggregate, .12, .43, .64, 1.01, '石面矿物')
        base = graph.vector('SCALE', tint, grit)
        rough = graph.map(local, .27, .73, .36, .65)
    graph.link(base, graph.shader.inputs['Base Color'])
    graph.link(rough, graph.shader.inputs['Roughness'])
    bump = graph.node('Bump', '磨砂面')
    graph.link(grain, bump.inputs['Height'])
    graph.link(.00032, bump.inputs['Distance'])
    graph.link(.26, bump.inputs['Strength'])
    graph.link(bump.outputs['Normal'], graph.shader.inputs['Normal'])
    graph.finish()


def _enamel(key, fresh, bleached):
    graph = Graph(key)
    surface = graph.node('NewGeometry')
    point = surface.outputs['Position']
    swath = graph.noise(point, .58, 3.3, label='日晒退色')
    batch = graph.math('MULTIPLY_ADD', surface.outputs['Random Per Island'], .32, swath)
    fade = graph.map(batch, .35, 1.03, .04, .92)
    paint = graph.mix(fade, fresh, bleached)
    up = graph.xyz(surface.outputs['True Normal'])[2]
    dust = graph.map(up, .6, 1, 0, .42, '管顶与标牌边沿积灰')
    graph.link(graph.mix(dust, paint, '83725c'), graph.shader.inputs['Base Color'])
    graph.link(graph.map(fade, 0, 1, .38, .64), graph.shader.inputs['Roughness'])
    graph.link(.24, graph.shader.inputs['Specular IOR Level'])
    graph.finish()


def build():
    for key in ('院·花池条瓷', '院·花池压顶', '院·栏顶石'):
        _rim(key)
    _enamel('院·釉红', '820321', 'a81232')
    _enamel('院·暗红管', '422323', '73302d')
