"""
[INPUT]: courtyards 的楼翼网格给出窗台、栏顶石、滴水带和立管坐标。
[OUTPUT]: bake() 打包风化图。为对应墙面写入同名 CORNER 坐标和迎雨权重。
[POS]: ceramics 以米制表面叠加细节。图集只存积灰、潮痕和修补，不存阴影。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import ceil

import bpy
import numpy as np

from courtyards import FLOOR, LEVEL, CORRIDOR, OUTER, LOW_TILE


ATLAS = '秀高·檐下积灰_潮痕_补灰'
COORDS = '秀高·立面风化坐标'
# --- 各翼独立排版。栏墙横向加密，保留压顶接缝的窄水迹。 ---
CELL_WIDTH, CELL_HEIGHT = 2048, 272
OUTSIDE = (0, 768, 16)
INSIDE = (768, 480, 16)
GALLERY = (1248, 800, 32)
VERTICAL = 16
MARGIN = 4


def _surface_caps(mesh, name):
    slot = mesh.materials.find(name)
    if slot == -1:
        return
    for poly in mesh.polygons:
        if poly.material_index != slot or poly.normal.z < .99:
            continue
        points = [mesh.vertices[index].co for index in poly.vertices]
        along, across, height = zip(*points)
        yield min(along), max(along), min(across), max(across), max(height)


def _streak(channel, center, top, radius, length, strength, density, drift=0):
    # --- 在落水点附近积分。按高度收窄，防止雨线形成硬边矩形。 ---
    height, width = channel.shape
    column = center*density + width/2
    row = top*VERTICAL + MARGIN
    span = (2.8*radius+abs(drift))*density
    left, right = max(0, int(column-span)), min(width, ceil(column+span))
    bottom, end = max(0, int(row-length*VERTICAL)), min(height, ceil(row))
    if left >= right or bottom >= end:
        return
    horizontal = (np.arange(left, right)+.5-column)/density
    fall = np.maximum((row-np.arange(bottom, end)[:, None]-.5)/(length*VERTICAL), 0)
    profile = (horizontal-drift*fall)/(radius*(1-.38*fall))
    channel[bottom:end, left:right] += strength*np.maximum(1-fall, 0)**1.3*np.exp(-profile**2)


class Panel:
    def __init__(self, cell, layout, rng):
        offset, width, self.density = layout
        self.rng = rng
        self.dust, self.damp, self.patch = (cell[:, offset:offset+width, index] for index in range(3))
        self.height = (np.arange(CELL_HEIGHT)[:, None]+.5-MARGIN)/VERTICAL
        self.along = (np.arange(width)+.5-width/2)/self.density

    def _irregular(self, pitch):
        knots = np.arange(self.along[0]-pitch, self.along[-1]+pitch, pitch)
        return np.interp(self.along, knots, self.rng.uniform(0, 1, len(knots)))

    def _band(self, channel, top, depth, strength, left=None, right=None):
        streak = .30+.49*self._irregular(.36)+.43*self._irregular(.075)
        section = slice(None) if left is None else slice(*np.searchsorted(self.along, (left, right)))
        fall = top-self.height
        channel[:, section] += strength*streak[section]*np.exp(-np.abs(fall)/depth)*(fall > -.035)

    def _leak(self, center, top, strength):
        rand = self.rng.uniform
        _streak(self.damp, center, top, rand(.045,.12), rand(.32,.80), strength, self.density)
        for _ in range(self.rng.integers(2, 6)):
            _streak(self.dust, center+rand(-.12,.12), top, rand(.023,.061),
                    rand(.14,.82), strength*rand(.35,.79), self.density, rand(-.035,.035))

    def _mend(self, center, height):
        # --- 凿补只出现在旧孔、窗角和渗水接头旁。 ---
        radius = self.rng.uniform(.09,.24)
        width = max(0, int((center-radius*2)*self.density+len(self.along)/2))
        end = min(len(self.along), width+ceil(4*radius*self.density))
        edge = self._irregular(.07)[width:end]
        distance = np.abs(self.along[width:end]-center)/radius + .32*edge
        relief = np.abs(self.height-height)/(.48*radius+.035) + .25*edge
        self.patch[:, width:end] += np.clip((1.28-np.maximum(distance, relief))*3, 0, 1)

    def _base(self, strength):
        rise = .10+.25*self._irregular(.42)+.10*self._irregular(.055)
        self.damp += strength*np.clip(1-(self.height-.28)/rise, 0, 1)**1.3

    def rail(self, mesh, pipe_x):
        self._base(.90)
        for left, right, _, _, top in _surface_caps(mesh, '院·栏顶石'):
            cap = top-.066
            # --- P01 的压顶下有窄灰线。仅部分板缝持续渗水。 ---
            self._band(self.dust, cap, .096, .59, left-.003, right+.003)
            if self.rng.random() < .27:
                self._leak(right, cap, self.rng.uniform(.32,.82))
        for left, right, _, _, top in _surface_caps(mesh, LOW_TILE):
            self._band(self.dust, top, .090, 1.38, left, right)
            self._band(self.damp, top, .29, .61, left, right)
            for center in self.rng.uniform(left, right, 17):
                self._leak(center, top, self.rng.uniform(.27,.87))
        for center in (-pipe_x, pipe_x):
            for floor in range(5):
                top = FLOOR+floor*LEVEL+(.83 if floor==0 else 1.04)
                _streak(self.damp, center, top, .31, 2.65, .81, self.density)
                self._leak(center, top-.51, .83)

    def wall(self, mesh, exterior, pipe_x):
        self._base(.81 if exterior else .29)
        for floor in range(4):
            soffit = FLOOR+floor*LEVEL+3.38
            self._band(self.dust, soffit, .22, .72 if exterior else .52)
            if not exterior:
                self._leak(pipe_x, soffit-.26, .47)
                if self.rng.random() < .35:
                    self._mend(pipe_x-.12, soffit-.49)
        for left, right, near, far, top in _surface_caps(mesh, '银灰'):
            if right-left < 1 or abs((far-near)-.35) > .002:
                continue
            if (near > CORRIDOR+1) != exterior:
                continue
            self._band(self.dust, top, .12, .81 if exterior else .38, left, right)
            for edge in (left, right):
                self._leak(edge, top, self.rng.uniform(.46,.92) if exterior else .28)
                if self.rng.random() < .14:
                    self._mend(edge, top-.17)


def _project(mesh, pixels, origin, rail):
    # --- 按面角写坐标；窗洞侧壁、压顶水平面和背墙不拉伸迎雨面图案。 ---
    height, width, _ = pixels.shape
    vertex = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get('co', vertex.ravel())
    corners = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get('vertex_index', corners)
    normals = np.empty((len(mesh.polygons), 3), dtype=np.float32)
    mesh.polygons.foreach_get('normal', normals.ravel())
    counts = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get('loop_total', counts)
    along, across, elevation = vertex[corners].T
    facing = np.repeat(normals[:, 1], counts)
    slots = [(GALLERY, np.where(facing < -.99, 1, .29*(facing > .99)))] if rail else [
        (OUTSIDE, (across > OUTER) & (facing > .99)),
        (INSIDE, (across < CORRIDOR) & (facing < -.99)),
    ]
    coords = np.zeros((len(corners), 3), dtype=np.float32)
    for (offset, span, density), weights in slots:
        active = (weights > 0) & (np.abs(along)*density < span/2-2)
        coords[active, 0] = (origin[0]+offset+span/2+along[active]*density)/width
        coords[active, 1] = (origin[1]+MARGIN+elevation[active]*VERTICAL)/height
        coords[active, 2] = weights[active]
    attribute = mesh.attributes.get(COORDS) or mesh.attributes.new(COORDS,'FLOAT_VECTOR','CORNER')
    attribute.data.foreach_set('vector', coords.ravel())
    mesh.update()


def _wings():
    result = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        for role in ('悬挑廊板和瓷砖栏墙', '实墙与窗框', '管线吊架和照明'):
            if role in obj.name:
                key = (*obj.location.xy, round(obj.rotation_euler.z, 4))
                result.setdefault(key, {})[role] = obj.data
    return [result[key] for key in sorted(result)]


def _pipe_axis(pipes, name):
    left, right, *_ = next(_surface_caps(pipes, name))
    return (left+right)/2


def bake():
    wings = _wings()
    if not wings:
        raise ValueError('先装配楼翼，再生成风化图。')
    height, width = CELL_HEIGHT*ceil(len(wings)/2), CELL_WIDTH*2
    pixels = np.zeros((height, width, 4), dtype=np.float32)
    pixels[:, :, 3] = 1
    for index, wing in enumerate(wings):
        start, bottom = (index % 2)*CELL_WIDTH, (index // 2)*CELL_HEIGHT
        cell = pixels[bottom:bottom+CELL_HEIGHT, start:start+CELL_WIDTH]
        rng = np.random.default_rng(7091+index)
        pipes = wing['管线吊架和照明']
        rail = wing['悬挑廊板和瓷砖栏墙']
        Panel(cell, GALLERY, rng).rail(rail, _pipe_axis(pipes, '骨白'))
        _project(rail, pixels, (start, bottom), True)
        if '实墙与窗框' in wing:
            wall = wing['实墙与窗框']
            center = _pipe_axis(pipes, '院·暗红管')
            for layout in (INSIDE, OUTSIDE):
                Panel(cell, layout, rng).wall(wall, layout == OUTSIDE, center)
            _project(wall, pixels, (start, bottom), False)
    np.clip(pixels, 0, 1, out=pixels)
    image = bpy.data.images.get(ATLAS)
    if image is None:
        image = bpy.data.images.new(ATLAS, width, height, alpha=False)
    elif tuple(image.size) != (width, height):
        image.scale(width, height)
    image.colorspace_settings.name = 'Non-Color'
    image.filepath_raw = '//textures/'+ATLAS+'.png'
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    print('WEATHER:', len(wings), 'wings;', width, height, 'pixels;', image.packed_file.size, 'bytes')
    return image
