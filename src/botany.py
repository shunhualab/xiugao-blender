"""
[INPUT]: Tree sites, ROADS, built footprints and COURTS.
         读取原树位、道路、已建楼体和 east_plan 院心。复用 geometry 的材质库。
[OUTPUT]: build() plants the campus and provides district's shared crowns.
          在净距内配置乔木、林下层和六座花坛。滨岸林复用首档树模。
[POS]: Shared vegetation and wind for every camera in src.
       共享枝叶网格与风动。按园区分配密度，不依赖相机。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, hypot, pi, sin, tanh, tau
from random import Random

import bpy
from mathutils import Vector

from east_plan import COURTS
from geometry import COLORS, ZONES, Part, material, pairs, site
from landscape import ROADS


FOREST = '06 林木 | 共享树冠'
BARK = '植·树皮'
STEM = '植·嫩枝'
LIME = '植·旧石灰'
UP = Vector((0, 0, 1))
GOLDEN = pi * (3 - 5 ** .5)

# === P04、P05 取夏季冠色。CX35 仅取高低错层，不混入秋季黄叶。 ===
SPECIES = (
    ('香樟', 2.82, 1.52, 8.1, ('204233', '377049', '73a153')),
    ('桂木', 2.50, 1.16, 5.6, ('254629', '497736', '89aa40')),
    ('朴树', 2.95, 1.89, 8.7, ('2c502d', '577e37', '90b754')),
    ('女贞', 2.48, 1.38, 6.9, ('1d3e2c', '315e38', '609341')),
    ('银杏', 2.02, 2.16, 9.3, ('355932', '638b3b', 'a4bc52')),
    ('红叶李', 2.33, 1.17, 5.8, ('30212b', '4a303b', '7b4651')),
)
HEDGES = (('金叶', ('414e13', '82952a', 'aec440')),
          ('红檵木', ('401c26', '672637', '9c4246')))

# === 密度：主枝数、分叉数、细梢数、叶数、叶长 ===
DENSITY = ((13, 3, 5, 9, .535), (15, 4, 6, 10, .381), (17, 5, 8, 14, .267))


def _wood(key, tint):
    COLORS[key] = tint
    mat = material(key)
    if key == STEM:
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    coords = nodes.new('ShaderNodeTexCoord')
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (21, 21, 3.1)
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2
    noise.inputs['Detail'].default_value = 4
    ramp = nodes.new('ShaderNodeValToRGB')
    for stop, factor, pos in zip(ramp.color_ramp.elements, (.22, 1.71), (.28, .7)):
        stop.position = pos
        stop.color = tuple(value * factor for value in mat.diffuse_color[:3]) + (1,)
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .009
    bump.inputs['Strength'].default_value = .4
    coords.location, scale.location, noise.location = (-1100, 0), (-895, 0), (-670, 0)
    ramp.location, bump.location = (-410, 140), (-405, -170)
    links.new(coords.outputs['Object'], scale.inputs[0])
    links.new(scale.outputs[0], noise.inputs[0])
    links.new(noise.outputs[0], ramp.inputs[0])
    links.new(noise.outputs[0], bump.inputs['Height'])
    links.new(bump.outputs[0], shader.inputs['Normal'])
    links.new(ramp.outputs[0], shader.inputs['Base Color'])


def _leaves(name, colors):
    keys = []
    for idx, tint in enumerate(colors):
        key = f'植·{name}·{idx + 1}'
        keys.append(key)
        COLORS[key] = tint
        mat = material(key)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get('Principled BSDF')
        shader.inputs['Roughness'].default_value = .53
        shader.inputs['Specular IOR Level'].default_value = .23
        back = nodes.new('ShaderNodeBsdfTranslucent')
        back.inputs['Color'].default_value = mat.diffuse_color
        mix = nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .26
        back.location, mix.location = (10, 310), (365, 90)
        output = nodes.get('Material Output')
        output.location = (600, 90)
        links.new(shader.outputs[0], mix.inputs[1])
        links.new(back.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs['Surface'])
    return keys


def _radial(angle, radius=1, rise=0):
    return Vector((cos(angle) * radius, sin(angle) * radius, rise))


def _branch(part, path, radii, sides, key=BARK, axis=None):
    axis = (path[-1] - path[0]).normalized() if axis is None else axis
    across = axis.orthogonal().normalized()
    perp = axis.cross(across)
    ring = [across * cos(step * tau / sides) + perp * sin(step * tau / sides)
            for step in range(sides)]
    points = [center + offset * radius for center, radius in zip(path, radii) for offset in ring]
    faces = []
    for start in range(0, len(points) - sides, sides):
        for step in range(sides):
            first, last = start + step, start + (step + 1) % sides
            faces.append((first, last, last + sides, first + sides))
    part.add(points, faces, key)


def _shoot(part, rng, base, tip, azimuth, colors, count, length, coarse=False):
    _branch(part, (base, tip), (.024 * length, .006 * length), 3, STEM)
    phase = rng.random() * tau
    for idx in range(count):
        progress = (idx + rng.uniform(.1, .9)) / count
        root = base.lerp(tip, progress)
        angle = phase + GOLDEN * idx + rng.uniform(-.19, .19)
        run = (_radial(angle) + _radial(azimuth, .51)).normalized()
        transverse = Vector((-run.y, run.x, rng.uniform(-.6, .6))).normalized()
        size = length * rng.uniform(.75, 1.21) * (1.11 - .25 * progress)
        stem = size * (run + UP * rng.uniform(-.58, .82))
        half = transverse * size * rng.uniform(.27, .42)
        ridge = root + stem * .43
        front = root + stem - UP * size * .11
        crease = UP * size * rng.uniform(.038, .14)
        tone = rng.random() * .67 + progress * .33
        key = colors[0 if tone < .32 else 1 if tone < .74 else 2]
        if coarse:
            left, right = ridge + half - crease, ridge - half - crease
            part.add((root, right, front, left), ((0, 1, 2), (0, 2, 3)), key)
        else:
            near = ridge - stem * .13 - crease
            far = ridge + stem * .28 - crease * .9
            part.add((root, near - half, far - half * .8, front, far + half * .8, near + half),
                     ((0, 1, 2, 3), (0, 3, 4, 5)), key)


def _tree(part, rng, species, density, colors):
    _, spread, start, height, _ = SPECIES[species]
    limbs, forks, shoots, leaves, length = DENSITY[density]
    trunk = [UP * level for level in (-.03, .14, rng.uniform(.72, .99))]
    widths = [.282, .196, .152]
    phase = tau * rng.random()
    lean = _radial(phase, rng.uniform(.16, .61))
    for idx in range(limbs):
        progress = idx / (limbs - 1)
        level = start + (height - start - 1.15) * progress
        trunk.append(UP * level + lean * progress + _radial(phase + idx * 1.34, .086))
        widths.append(.12 * (1 - progress) ** .72 + .019)
    bark = LIME if density and species in (0, 2, 4) else BARK
    _branch(part, trunk[:3], widths[:3], 8 + density * 2, bark, UP)
    _branch(part, trunk[2:], widths[2:], 8 + density * 2, BARK, UP)
    for idx in range(6):
        angle = phase + idx * tau / 6
        _branch(part, (UP * .46, _radial(angle, .26, .09), _radial(angle, .56, -.041)),
                (.091, .073, .028), 5, bark)
    for idx, origin in enumerate(trunk[3:]):
        fraction = idx / (limbs - 1)
        angle = phase + GOLDEN * idx + rng.uniform(-.22, .22)
        width = spread * (1 - .81 * fraction ** 3.2) * rng.uniform(.91, 1.10)
        rise = rng.uniform(.74, 1.31) + fraction * .32
        elbow = origin + _radial(angle + rng.uniform(-.31, .31), width * .32, rise * .65)
        end = origin + _radial(angle, width * .89, rise)
        _branch(part, (origin, elbow, end), (.092 - fraction * .048, .049, .022), 6)
        for fork in range(forks):
            along = fork / (forks - 1)
            root = elbow.lerp(end, along)
            turn = angle + (-1 if fork % 2 else 1) * (1.34 - along * .53) + rng.uniform(-.34, .34)
            lift = rng.uniform(.08, .77) + .22 * fraction - .34 * along
            tip = root + _radial(turn, rng.uniform(.64, 1.17), lift)
            _branch(part, (root, tip), (.026, .01), 4)
            for step in range(shoots):
                yaw = turn + step * GOLDEN
                base = root.lerp(tip, (step + 1) / shoots)
                crown = base + _radial(yaw, rng.uniform(.39, .97), rng.uniform(-.56, .83))
                _shoot(part, rng, base, crown, yaw, colors, leaves, length, density == 0)
    # === 收拢细梢。保留内膛体积，避免单根长枝压缩整株冠幅。 ===
    for point in part.verts:
        radius = hypot(point.x, point.y)
        if radius > 2.2:
            scale = (2.2 + tanh(radius - 2.2)) / radius
            point.x *= scale
            point.y *= scale


def _understory(part, rng, colors):
    for step in range(9):
        angle = step * GOLDEN
        base = _radial(angle, .085, -.032)
        elbow = _radial(angle, .53, rng.uniform(.39, .78))
        tip = _radial(angle, rng.uniform(.54, 1.19), rng.uniform(1.2, 2.15))
        _branch(part, (base, elbow, tip), (.037, .023, .01), 4)
        for branch in range(9):
            yaw = angle + branch * GOLDEN
            root = elbow.lerp(tip, branch / 8)
            end = root + _radial(yaw, rng.uniform(.37, .72), rng.uniform(-.22, .43))
            _shoot(part, rng, root, end, yaw, colors, 10, .36, True)


def _breeze(obj, points, phase):
    obj.shape_key_add(name='静枝')
    radius = 0
    for east, north, height in points:
        bend = max(height - .85, 0) ** 2 * .0021
        radius = max(radius, hypot(east, north) + 1.55 * bend)
    obj['风动包络半径'] = radius
    for idx, (name, speed) in enumerate((('枝摇', .066), ('梢颤', .151))):
        key = obj.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1
        moved = []
        for east, north, height in points:
            bend = max(height - .85, 0) ** 2 * .0021
            if idx == 0:
                moved.extend((east + bend, north + .4 * bend, height - .04 * east * bend))
            else:
                wave = bend * sin(east * 1.6 + north * 1.23 + height * .96)
                moved.extend((east + wave * .31, north + wave * .34, height + wave * .19))
        key.data.foreach_set('co', moved)
        curve = key.driver_add('value')
        curve.driver.expression = f'sin(frame * {speed} + {phase * (idx + 1):.5f})'


# === 路面和楼体的平面净距。已有树位与补植点使用同一把尺。 ===
def _footprints():
    bounds = [(0, -54, 40, 32), (0, 12, 11.1, 37.5), (-143, 61, 25, 15),
              (-25, -214, 23, 12)]
    for zone in 'TASD':
        group = bpy.data.collections.get(ZONES[zone])
        if not group:
            continue
        for obj in group.all_objects:
            if obj.type != 'MESH' or obj.name.startswith(('T01', 'A01')):
                continue
            corners = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
            if max(point.z for point in corners) < .11:
                continue
            left, right = min(point.x for point in corners), max(point.x for point in corners)
            back, front = min(point.y for point in corners), max(point.y for point in corners)
            bounds.append(((left + right) / 2, (back + front) / 2, (right - left) / 2, (front - back) / 2))
    return bounds


def _clearance(east, north, bounds):
    gap = min(hypot(east, north) - 21.4, hypot(east, north + 144) - 25.2, 7)
    if 41 < north < 106:
        gap = min(gap, abs(hypot(east, north - 33) - 53.5) - 11.6)
    for center, along, width, depth in bounds:
        gap = min(gap, hypot(max(0, abs(east - center) - width), max(0, abs(north - along) - depth)))
    for width, path in ROADS + [(3.2, [(-127, -57), (-80, -116)])]:
        for (left, back), (right, front) in pairs(path):
            dx, dy = right - left, front - back
            along = ((east - left) * dx + (north - back) * dy) / (dx * dx + dy * dy)
            frac = max(0, min(1, along))
            gap = min(gap, hypot(east - left - frac * dx, north - back - frac * dy) - width / 2)
    return gap - .13


def _plant(col, master, name, location, angle, size, height, gap):
    width = min(size, gap / master.objects[0]['风动包络半径'])
    if width < .42:
        return False
    instance = bpy.data.objects.new(name, None)
    instance.instance_type = 'COLLECTION'
    instance.instance_collection = master
    instance.empty_display_size = .09
    instance.location = location
    instance.rotation_euler.z = angle
    instance.scale = (width, width, min(height, width * 1.47))
    col.objects.link(instance)
    return True


def _forest():
    bpy.context.view_layer.update()
    bounds = _footprints()
    col = bpy.data.collections[FOREST]
    trees = [obj for obj in col.objects if obj.type == 'MESH' and obj.name.startswith(('行道树', '园林乔木'))]
    masters, source = {}, {}
    rng = Random(2304)
    occupied = [obj.location.xy.copy() for obj in trees]
    offsets = []
    colors = [_leaves(name, palette) for name, *_, palette in SPECIES]
    for obj in trees:
        source[obj.data] = int(obj.data.name.split('乔木 ')[-1].split('.')[0]) - 1
        species = source[obj.data]
        east, north = obj.location.xy
        radius = hypot(east, north)
        if species == 5 and rng.random() < .69:
            species = rng.choice((0, 1, 3))
        density = 2 if radius < 54 else 1 if radius < 127 else 0
        index = species, density
        if index not in masters:
            label = f'植·{SPECIES[species][0]}·{density + 1}'
            master = bpy.data.collections.new(label)
            part = Part(master, '枝叶')
            shape = Random(409 + species * 31 + density * 107)
            _tree(part, shape, species, density, colors[species])
            model = part.finish(smooth=True)
            _breeze(model, part.verts, shape.random() * tau)
            masters[index] = master
        gap = _clearance(east, north, bounds)
        age = rng.uniform(1.12, 1.51) if radius < 195 else rng.uniform(1.02, 1.36)
        size = obj.scale.x * age * rng.uniform(1.09, 1.31)
        height = obj.scale.z * age * rng.uniform(.93, 1.08)
        name, location, angle = obj.name, obj.location.copy(), obj.rotation_euler.z
        bpy.data.objects.remove(obj, do_unlink=True)
        if _plant(col, masters[index], name, location, angle, size, height, gap):
            if -175 < east < 133 and -124 < north < 108:
                for step in range(rng.randint(1, 3)):
                    offsets.append(location + _radial(angle + step * GOLDEN, rng.uniform(2.9, 5.3)))
    for mesh in source:
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    for location in offsets:
        if any((location.xy - point).length_squared < 2.85 ** 2 for point in occupied):
            continue
        gap = _clearance(*location.xy, bounds)
        if gap < 1.65:
            continue
        species = rng.choice((0, 1, 2, 3))
        if species not in masters:
            master = bpy.data.collections.new('植·林下·' + SPECIES[species][0])
            part = Part(master, '低枝')
            shape = Random(1610 + species)
            _understory(part, shape, colors[species])
            _breeze(part.finish(smooth=True), part.verts, shape.random() * tau)
            masters[species] = master
        size = rng.uniform(.76, 1.58)
        if _plant(col, masters[species], '林下丛木', location, rng.random() * tau, size, size * rng.uniform(.75, 1.4), gap):
            occupied.append(location.xy.copy())


# === D09：内院扇区、外院环带。W03：中心花坛低缘和红叶内圈 ===
SECTORS = 16


def _sector(part, pattern, palettes, rng):
    plaza = pattern == '广场'
    inner, outer = (1.48, 4.02) if plaza else (0, 3.49)
    angle = tau / SECTORS
    rows = round((outer - inner) / .126)
    for row in range(rows):
        radius = inner + (row + .5) / rows * (outer - inner)
        stems = max(1, round(radius * angle / .124))
        for step in range(stems):
            azimuth = angle * (step + rng.uniform(.16, .84)) / stems
            dist = radius + rng.uniform(-.042, .042)
            if plaza:
                red = 2.1 < dist < 3.14
                soil = .61
                top = 1.48 if dist < 2.15 else 1.36 if red else 1.18
            else:
                red = 1.65 < dist < 2.93 if pattern == '环带' else pattern == '红扇'
                soil = .68
                top = 1.45 - .19 * (dist / outer) ** 3
            tip = _radial(azimuth, dist, top + rng.uniform(-.039, .036))
            root = _radial(azimuth, dist * .986, soil - .01)
            _shoot(part, rng, root, tip, azimuth, palettes[red], 15, .147)
    for layer in range(4):
        count = round(outer * angle / .11)
        for idx in range(count):
            azimuth = (idx + rng.random()) * angle / count
            level = (.7 if plaza else .78) + layer * .12
            base = _radial(azimuth, outer - .18, level - .062)
            tip = _radial(azimuth, outer + .02, level + rng.uniform(.01, .098))
            _shoot(part, rng, base, tip, azimuth, palettes[0], 7, .131)


def _beds():
    palettes = [_leaves(*hedge) for hedge in HEDGES]
    templates = {}
    beds = [(code, east, north) for code, _, east, north in COURTS] + [('P01', 0, 0)]
    for code, east, north in beds:
        col = site(code)
        for sector in range(SECTORS):
            if code == 'P01':
                pattern = '广场'
            elif code in ('T02', 'T05'):
                pattern = '环带'
            else:
                pattern = '红扇' if (sector * 4 // SECTORS) % 2 else '绿扇'
            angle = tau * sector / SECTORS + (0 if code == 'P01' else .13 if east > 0 else -.51)
            if pattern not in templates:
                part = Part(col, '灌木·' + pattern)
                _sector(part, pattern, palettes, Random(615 + len(templates)))
                plant = part.finish()
                templates[pattern] = plant.data
            else:
                plant = bpy.data.objects.new(code + ' · 灌木·' + pattern, templates[pattern])
                col.objects.link(plant)
            plant.location = (east, north, 0)
            plant.rotation_euler.z = angle


def build():
    _wood(BARK, '544b3b')
    _wood(LIME, 'a29f85')
    _wood(STEM, '525029')
    _forest()
    _beds()
