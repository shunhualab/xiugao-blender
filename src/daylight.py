"""
[INPUT]: 读取 geometry.MATERIALS、relief 地表材质和 campus.studio 的场景。
[OUTPUT]: build(scene) 写入高角度日光、谷地体积、云层漂移和生态池波纹。
[POS]: 全机位共用天空、曝光和地表。为瓷砖和门窗提供投影与色卡，不重复建材质。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import radians

import bpy

from geometry import MATERIALS, rgba


# --- 颜色为未受光的底色。色卡中的阴影不重复写入底色。 ---
FINISHES = {
    '米黄砖': ('dbcb9c', .49), '骨白': ('d7d5c9', .73), '瓷白': ('deded7', .55),
    '香槟': ('a98f66', .48), '砂岩': ('b49d81', .77), '檐线': ('dcd8ca', .57),
    '屋面': ('682e23', .78), '琉璃': ('ad5124', .45), '青蓝': ('5d9eab', .52),
    '脊瓦': ('77a4aa', .48), '檐底': ('5c5e5e', .64), '墙裙': ('354646', .48),
    '窗': ('49575d', .14), '幕墙': ('435967', .12), '天空窗': ('627883', .15),
    '窗框': ('b8b9b0', .38), '银': ('d7d9d9', .22), '铝': ('b8bdbd', .34),
    '光伏': ('182334', .21), '铁': ('3a4144', .47), '黑拱': ('424d55', .51),
    '红字': ('bd1d2c', .42), '门柱': ('922525', .44), '蓝字': ('254969', .45),
    '金字': ('dbb76e', .34), '深绿': ('234e41', .60), '标线': ('e1e0d6', .74),
    '石材': ('bdbbb3', .68), '花岗岩': ('888887', .52), '路沿': ('c4c1b7', .72),
    '砖带': ('975954', .64), '路面': ('545558', .85), '银灰': ('979c98', .44),
    '球场': ('307665', .79), '塑胶': ('7f3729', .82), '胶面': ('953b2c', .83),
    '橡胶': ('946152', .77), '座黄': ('d99220', .43), '座绿': ('23836f', .44),
    '座蓝': ('2c71a4', .46), '池水': ('304c47', .11),
    '草地': ('405923', .94), '绿茵': ('2b5b2c', .91), '草纹': ('396c34', .91),
    '山林': ('28402d', .94),
    '绿篱': ('405e28', .84), '树池': ('514a35', .90), '花灌': ('733431', .79),
    '桂花': ('6c812c', .80), '春叶': ('547228', .81), '香樟': ('29472b', .83),
    '松绿': ('335234', .81), '枝干': ('574432', .87), '银杏': ('c8a643', .78),
    '浅黄': ('bead52', .79), '枫红': ('984332', .78),
}
METALS = {'银': .96, '铝': .87, '银灰': .68, '窗框': .48, '金字': .76,
          '铁': .50, '黑拱': .24, '青蓝': .19, '香槟': .28, '光伏': .28}
GLAZING = {'窗', '幕墙', '天空窗'}
GROUND = {'草地', '山林'}
LAWN = {'绿茵', '草纹', '绿篱', '树池', '花灌'}
PAVING = {'路面', '球场', '胶面', '塑胶', '橡胶'}
JOINTS = {
    '石材': (.60, .60, .004, .003),
    '砖带': (.30, .30, .003, .002),
}


def _node(tree, kind, label, x, y):
    node = tree.nodes.new('ShaderNode' + kind)
    node.label = label
    node.location = x, y
    return node


def _drift(tree, vector, label, velocity, x, y):
    drift = _node(tree, 'VectorMath', label, x, y)
    drift.operation = 'ADD'
    tree.links.new(vector, drift.inputs[0])
    for index, speed in enumerate(velocity):
        if speed:
            curve = drift.inputs[1].driver_add('default_value', index)
            curve.driver.expression = f'{-speed} * (frame - 1) / 24.0'
    return drift.outputs[0]


def _clouds(tree, sky):
    # --- P06 碎云按世界方向分布。云层散射参与照明、反射和透射。 ---
    coord = _node(tree, 'TexCoord', '天球方向', -1560, -170)
    stretch = _node(tree, 'VectorMath', '横向云带', -1350, -170)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1.1, 1, 3.6)
    tree.links.new(coord.outputs['Generated'], stretch.inputs[0])
    stretch.location.x = -1550
    coord.location.x = -1760
    flow = _drift(tree, stretch.outputs[0], '云层漂移', (.00165, .00052, 0), -1340, -170)
    field = _noise(tree, flow, '云团与细丝', 3.8, -1130, -170)
    field.node.inputs['Detail'].default_value = 5
    field.node.inputs['Roughness'].default_value = .59
    field.node.inputs['Distortion'].default_value = .24
    cover = _range(tree, field, '薄云散射', (0, 1), -900, -170)
    cover.node.interpolation_type = 'SMOOTHSTEP'
    cover.node.inputs['From Min'].default_value = .465
    cover.node.inputs['From Max'].default_value = .568
    elevation = _node(tree, 'SeparateXYZ', '天顶分量', -1130, -640)
    tree.links.new(coord.outputs['Generated'], elevation.inputs[0])
    altitude = _range(tree, elevation.outputs['Z'], '近地平线云量衰减', (0, 1), -900, -640)
    altitude.node.inputs['From Max'].default_value = .26
    mask = _node(tree, 'Math', '上半球云量', -670, -220)
    mask.operation = 'MULTIPLY'
    tree.links.new(altitude, mask.inputs[0])
    tree.links.new(cover, mask.inputs[1])
    scatter = _node(tree, 'MixRGB', '云层散射辐亮度', -470, 100)
    scatter.blend_type = 'ADD'
    scatter.inputs[2].default_value = (8.4, 8.8, 9.5, 1)
    tree.links.new(mask.outputs[0], scatter.inputs[0])
    tree.links.new(sky.outputs['Color'], scatter.inputs[1])
    return scatter.outputs[0]


def _valley_air(scene):
    # --- 封闭体积只定义空气范围。场景中的反射、透射和光照共用同一介质。 ---
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 130))
    volume = bpy.context.object
    volume.name = '谷地空气 | 均匀散射'
    volume.scale = (1850, 1850, 230)
    volume.display_type = 'WIRE'
    volume['仅体积介质'] = True
    medium = bpy.data.materials.new('大气 | 谷地薄霭')
    if not medium.node_tree:
        medium.use_nodes = True
    volume.data.materials.append(medium)
    tree = medium.node_tree
    tree.nodes.clear()
    scatter = _node(tree, 'VolumeScatter', '近地层空气', -270, 0)
    scatter.inputs['Color'].default_value = (.80, .88, .96, 1)
    scatter.inputs['Density'].default_value = 1/7200
    scatter.inputs['Anisotropy'].default_value = .28
    output = _node(tree, 'OutputMaterial', '谷地体积', 0, 0)
    tree.links.new(scatter.outputs[0], output.inputs['Volume'])
    scene.cycles.volume_bounces = 1


def _sky(scene):
    # --- 太阳盘由 Cycles 单独采样。停用展台灯，避免第二套投影。 ---
    for obj in scene.objects:
        if obj.type == 'LIGHT' and obj.data.type == 'SUN' and obj.name == '斜阳':
            obj.hide_render = obj.hide_viewport = True
    tree = scene.world.node_tree
    tree.nodes.clear()
    sky = _node(tree, 'TexSky', '内院日光 | 海拔取近似值', -900, 360)
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = True
    sky.sun_rotation = radians(208)
    sky.sun_elevation = radians(72)
    sky.sun_size = radians(.95)
    sky.sun_intensity = .53
    sky.altitude = 350
    sky.aerosol_density = 1.15
    background = _node(tree, 'Background', '室外日光归一化', -230, 100)
    background.inputs['Strength'].default_value = .072
    output = _node(tree, 'OutputWorld', '日光', 30, 100)
    tree.links.new(_clouds(tree, sky), background.inputs['Color'])
    tree.links.new(background.outputs[0], output.inputs['Surface'])
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = .66
    scene.view_settings.use_white_balance = True
    scene.view_settings.white_balance_temperature = 5650
    scene.view_settings.white_balance_tint = 10


def _range(tree, value, label, limits, x, y):
    remap = _node(tree, 'MapRange', label, x, y)
    remap.inputs['To Min'].default_value, remap.inputs['To Max'].default_value = limits
    tree.links.new(value, remap.inputs['Value'])
    return remap.outputs[0]


def _noise(tree, position, label, scale, x, y):
    noise = _node(tree, 'TexNoise', label, x, y)
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 2.5
    tree.links.new(position, noise.inputs['Vector'])
    return noise.outputs['Fac']


def _tint(color, factor):
    return tuple(channel * factor for channel in color[:3]) + (1,)


def _blend(tree, factor, first, second, label, x, y):
    mix = _node(tree, 'MixRGB', label, x, y)
    tree.links.new(factor, mix.inputs[0])
    for slot, source in zip(mix.inputs[1:3], (first, second)):
        if isinstance(source, str):
            slot.default_value = rgba(source)
        else:
            tree.links.new(source, slot)
    return mix.outputs[0]


def _ground(tree, geometry, shader):
    position = geometry.outputs['Position']
    distance = _node(tree, 'VectorMath', '距校园原点 | 米', -1960, 1000)
    distance.operation = 'LENGTH'
    tree.links.new(position, distance.inputs[0])
    woods = _noise(tree, position, '山林斑块 | 220 m', 1/220, -1960, 750)
    offset = _range(tree, woods, '林线起伏 | 米', (-450, 450), -1730, 740)
    extent = _node(tree, 'Math', '林缘位置', -1490, 990)
    extent.operation = 'ADD'
    tree.links.new(distance.outputs['Value'], extent.inputs[0])
    tree.links.new(offset, extent.inputs[1])
    forest = _range(tree, extent.outputs[0], '草地至山林', (0, 1), -1240, 965)
    forest.node.interpolation_type = 'SMOOTHSTEP'
    forest.node.inputs['From Min'].default_value = 490
    forest.node.inputs['From Max'].default_value = 1210

    patches = _noise(tree, position, '草色与树丛 | 14 m', 1/14, -1960, 320)
    patches.node.inputs['Detail'].default_value = 4
    details = _noise(tree, position, '草簇 | 0.32 m', 3.125, -1960, -120)
    growth = _blend(tree, forest, details, patches, '枝叶尺度', -990, 270)
    cover = _blend(tree, forest, patches, woods, '植被尺度', -990, 530)
    variation = _node(tree, 'Math', '植被混生', -780, 490)
    variation.operation = 'ADD'
    tree.links.new(cover, variation.inputs[0])
    tree.links.new(growth, variation.inputs[1])
    density = _range(tree, variation.outputs[0], '疏密变化', (0, 1), -580, 490)
    density.node.inputs['From Min'].default_value = .72
    density.node.inputs['From Max'].default_value = 1.28
    low = _blend(tree, forest, '24411b', '112b24', '阴湿翠色', -810, 980)
    high = _blend(tree, forest, '627032', '405732', '向阳黄绿', -810, 745)
    green = _blend(tree, density, low, high, '草坡与林冠', -360, 880)

    tree.links.new(green, shader.inputs['Base Color'])
    rough = _range(tree, variation.outputs[0], '草木粗糙度', (.79, .99), -345, 315)
    rough.node.inputs['From Max'].default_value = 2
    tree.links.new(rough, shader.inputs['Roughness'])
    shader.inputs['Specular IOR Level'].default_value = .055
    grass = _range(tree, details, '草毡 | 米', (0, .044), -1510, -470)
    canopy = _range(tree, patches, '林冠 | 米', (0, 2.8), -1280, -470)
    depth = _blend(tree, forest, grass, canopy, '地表高度 | 米', -990, -20)
    bump = _node(tree, 'Bump', '冠层起伏', -75, 140)
    bump.inputs['Strength'].default_value = .56
    bump.inputs['Distance'].default_value = 1
    tree.links.new(depth, bump.inputs['Height'])
    tree.links.new(bump.outputs[0], shader.inputs['Normal'])


def _wall_axes(tree, geometry):
    # --- 墙面以水平切向和高度排砖，转角与弧面共用竖向砖距。 ---
    normal = geometry.outputs['True Normal']
    position = geometry.outputs['Position']
    tangent = _node(tree, 'VectorMath', '水平切向', -1860, 790)
    tangent.operation = 'CROSS_PRODUCT'
    tangent.inputs[1].default_value = (0, 0, 1)
    tree.links.new(normal, tangent.inputs[0])
    along = _node(tree, 'VectorMath', '沿墙距离', -1660, 790)
    along.operation = 'DOT_PRODUCT'
    tree.links.new(tangent.outputs[0], along.inputs[0])
    tree.links.new(position, along.inputs[1])
    height = _node(tree, 'SeparateXYZ', '米制标高', -1660, 520)
    tree.links.new(position, height.inputs[0])
    plane = _node(tree, 'CombineXYZ', '立面坐标', -1450, 790)
    tree.links.new(along.outputs['Value'], plane.inputs['X'])
    tree.links.new(height.outputs['Z'], plane.inputs['Y'])
    vertical = _node(tree, 'VectorMath', '水平压顶识别', -1450, 570)
    vertical.operation = 'LENGTH'
    tree.links.new(tangent.outputs[0], vertical.inputs[0])
    axes = _node(tree, 'Mix', '压顶改用平面坐标', -1240, 790)
    axes.data_type = 'VECTOR'
    tree.links.new(vertical.outputs['Value'], axes.inputs[0])
    tree.links.new(position, axes.inputs[4])
    tree.links.new(plane.outputs[0], axes.inputs[5])
    return axes.outputs[1]


def _tiles(tree, geometry, key, color):
    width, height, half_gap, depth = JOINTS[key]
    vector = geometry.outputs['Position']
    tile = _node(tree, 'TexBrick', '对缝铺贴 | 米', -960, 770)
    tile.offset = 0
    tile.squash = 1
    tile.inputs['Scale'].default_value = 1
    tile.inputs['Brick Width'].default_value = width
    tile.inputs['Row Height'].default_value = height
    tile.inputs['Mortar Size'].default_value = half_gap
    tile.inputs['Mortar Smooth'].default_value = .58
    tile.inputs['Color1'].default_value = _tint(color, .87)
    tile.inputs['Color2'].default_value = _tint(color, 1.10)
    tile.inputs['Mortar'].default_value = _tint(color, .32)
    tree.links.new(vector, tile.inputs['Vector'])
    joint = _node(tree, 'Bump', '凹缝', -620, -220)
    joint.invert = True
    joint.inputs['Distance'].default_value = depth
    joint.inputs['Strength'].default_value = .64
    tree.links.new(tile.outputs['Fac'], joint.inputs['Height'])
    return tile.outputs['Color'], joint.outputs['Normal']


def _ripples(tree, geometry, shader):
    shader.inputs['IOR'].default_value = 1.333
    shader.inputs['Transmission Weight'].default_value = .16
    speed = .047
    normal = None
    for row, (velocity, scale, depth) in enumerate((
            ((-.34*speed, speed, 0), (.93, 2.35, 1), .019),
            ((.118, .042, 0), (8.3, 3.28, 1), .0042))):
        level = 670-620*row
        flow = _drift(tree, geometry.outputs['Position'], ('水流', '风纹')[row], velocity, -1010, level)
        direction = _node(tree, 'VectorMath', '波纹方向', -810, level)
        direction.operation = 'MULTIPLY'
        direction.inputs[1].default_value = scale
        tree.links.new(flow, direction.inputs[0])
        wave = _noise(tree, direction.outputs[0], '水面起伏', 1, -610, level)
        wave.node.inputs['Detail'].default_value = 2
        bump = _node(tree, 'Bump', '波高 | 米', -360+row*200, level)
        bump.inputs['Strength'].default_value = .68
        bump.inputs['Distance'].default_value = depth*.52
        tree.links.new(wave, bump.inputs['Height'])
        if normal is not None:
            tree.links.new(normal, bump.inputs['Normal'])
        normal = bump.outputs['Normal']
    tree.links.new(normal, shader.inputs['Normal'])


def _surface(tree, geometry, shader, key, color, roughness):
    position = geometry.outputs['Position']
    base, normal = None, None
    if key in JOINTS:
        base, normal = _tiles(tree, geometry, key, color)
    # --- 大尺度褪色与近景颗粒分开。强度范围以线性反照率为准。 ---
    scale, variation, grain, relief = .65, .23, 92, .00032
    if key in LAWN:
        scale, variation, grain, relief = .24, .92, 34, .014
        shader.inputs['Specular IOR Level'].default_value = .10
    elif key in PAVING:
        scale, variation, grain, relief = .21, .56, 104, .0032
        shader.inputs['Specular IOR Level'].default_value = .22
    elif key in JOINTS or key in {'砂岩', '花岗岩', '路沿'}:
        scale, variation, grain, relief = .94, .36, 144, .00062
    elif key in {'屋面', '琉璃'}:
        scale, variation, grain, relief = .28, .73, 15, .003
        shader.inputs['Specular IOR Level'].default_value = .17 if key == '屋面' else .35
    weather = _noise(tree, position, '日晒与色差', scale, -970, 270)
    pores = _noise(tree, position, '表面颗粒', grain, -970, -210)
    details = _node(tree, 'Math', '双尺度平均', -720, 240)
    details.operation = 'ADD'
    tree.links.new(weather, details.inputs[0])
    tree.links.new(pores, details.inputs[1])
    tone = _range(tree, details.outputs[0], '反照率变化', (1 - variation, 1 + variation), -500, 370)
    tone.node.inputs['From Max'].default_value = 2
    multiply = _node(tree, 'VectorMath', '底色与风化', -220, 560)
    multiply.operation = 'SCALE'
    if base is not None:
        tree.links.new(base, multiply.inputs[0])
    else:
        multiply.inputs[0].default_value = color[:3]
    tree.links.new(tone, multiply.inputs['Scale'])
    tree.links.new(multiply.outputs[0], shader.inputs['Base Color'])
    matte = _range(tree, weather, '粗糙度变化', (roughness - .09, roughness + .09), -230, 220)
    tree.links.new(matte, shader.inputs['Roughness'])
    bump = _node(tree, 'Bump', '毫米起伏', -220, -150)
    bump.inputs['Strength'].default_value = .38
    bump.inputs['Distance'].default_value = relief
    tree.links.new(pores, bump.inputs['Height'])
    if normal is not None:
        tree.links.new(normal, bump.inputs['Normal'])
    tree.links.new(bump.outputs[0], shader.inputs['Normal'])


def _finish(material, key, swatch, roughness):
    color = rgba(swatch)
    material.diffuse_color = color
    material.metallic = METALS.get(key, 0)
    material.roughness = roughness
    if key in GLAZING or key in {'米黄砖', '窗框'}:
        return
    tree = material.node_tree
    tree.nodes.clear()
    shader = _node(tree, 'BsdfPrincipled', key, 60, 360)
    shader.inputs['Base Color'].default_value = color
    shader.inputs['Metallic'].default_value = material.metallic
    shader.inputs['Roughness'].default_value = roughness
    output = _node(tree, 'OutputMaterial', '表面', 420, 360)
    tree.links.new(shader.outputs[0], output.inputs['Surface'])
    if key in GROUND:
        shader.location.x = 340
        output.location.x = 680
        geometry = _node(tree, 'NewGeometry', '地表坐标 | 米', -2180, 580)
        _ground(tree, geometry, shader)
    elif key == '池水':
        geometry = _node(tree, 'NewGeometry', '水面坐标 | 米', -1250, 340)
        _ripples(tree, geometry, shader)
    elif key not in METALS and key not in {'红字', '蓝字', '标线', '座黄', '座绿', '座蓝'}:
        geometry = _node(tree, 'NewGeometry', '世界坐标 | 米', -1250, 120)
        _surface(tree, geometry, shader, key, color, roughness)


def build(scene):
    _sky(scene)
    _valley_air(scene)
    for key, (swatch, roughness) in FINISHES.items():
        material = MATERIALS.get(key) or bpy.data.materials.get(key)
        if material and material.node_tree and not material.name.startswith(('植·', '院·')):
            _finish(material, key, swatch, roughness)
