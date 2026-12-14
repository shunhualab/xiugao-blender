"""
[INPUT]: 以雕塑为米制原点。参照 CX25、CX36、D01 至 D15 的覆盖范围。
[OUTPUT]: 创建并校验 32 个固定机位和三条轨道。对首帧场景检查航迹净距。
[POS]: 航拍校样与成片共用光心和焦段。只改变相机，不改场景内容。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, sin, tau

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry import group
from tracks import _camera


DIRECTIONS = ('南', '东南', '东', '东北', '北', '西北', '西', '西南')
STILLS = '15 航拍 | 32 个固定机位'
FLIGHTS = '16 航拍 | 三条航线'


def stations():
    levels = (
        ('低', (0, 18, 11), (202, 213), 54, 33),
        ('中', (-39, 59, 10), (314, 364), 112, 29),
        ('高', (-88, 104, 7), (480, 552), 215, 24),
    )
    for level, center, radius, altitude, lens in levels:
        for index, cardinal in enumerate(DIRECTIONS):
            angle = tau*index/8
            eye = center[0]+radius[0]*sin(angle), center[1]-radius[1]*cos(angle), altitude
            yield level+'空·'+cardinal, eye, center, lens
    for name, east, north, altitude, lens in (
        ('中轴', 0, 0, 118, 23), ('教学区', 3, -7, 240, 24),
        ('田径场', -98, 272, 245, 21), ('西区', -295, -7, 234, 23),
    ):
        yield '俯拍·'+name, (east, north, altitude), (east, north, 0), lens
    yield '看台与穹顶', (48, 134, 108), (-92, 283, 8), 29
    yield '东翼光伏', (181, -104, 80), (60, -4, 13), 34
    yield '生活区', (-410, -152, 99), (-289, 5, 11), 32
    yield '南门进校', (-92, -302, 72), (-15, -152, 5), 32


def fixed_camera(collection, label, eye, aim, lens):
    data = bpy.data.cameras.new(label)
    data.sensor_width, data.lens = 36, lens
    data.clip_start, data.clip_end = .5, 30000
    data.dof.use_dof = False
    camera = bpy.data.objects.new(label, data)
    collection.objects.link(camera)
    camera.location = eye
    direction = Vector(aim)-Vector(eye)
    if direction.x or direction.y:
        camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    camera['瞄点'] = aim
    return camera


def stills():
    collection = group(STILLS)
    cameras = {}
    for index, (label, eye, aim, lens) in enumerate(stations(), 1):
        name = f'航{index:02d}_{label}'
        camera = collection.objects.get(name)
        if camera is None:
            camera = fixed_camera(collection, name, eye, aim, lens)
        cameras[index] = camera
    return cameras


def check_stills():
    objects = bpy.data.collections[STILLS].objects
    if len(objects) != 32:
        raise ValueError('航拍机位数量不符')
    for index, (label, eye, aim, lens) in enumerate(stations(), 1):
        camera = objects[f'航{index:02d}_{label}']
        direction = (Vector(aim)-Vector(eye)).normalized()
        forward = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        data = camera.data
        if ((camera.matrix_world.translation-Vector(eye)).length > .001 or
                (forward-direction).length > .00001 or data.lens != lens or data.type != 'PERSP'
                or data.sensor_width != 36 or data.background_images or data.dof.use_dof):
            raise ValueError(f'{camera.name} 光心、视线或成像设置不符')
    print('STILLS:', len(objects), 'verified', flush=True)


def _orbit(phase):
    angle = tau*phase
    return (-39+314*sin(angle), 59-364*cos(angle), 112+20*sin(angle)**2), (-39, 59, 10)


def _rise(phase):
    smooth = phase*phase*(3-2*phase)
    return (0, 0, 23+227*smooth), (0, 0, 0)


def _cross(phase):
    east = -20+23*sin(phase*4.5)-47*phase**3
    north = -290+610*phase
    height = 59+35*sin(phase*2.6)+15*phase
    return (east, north, height), (east+6-26*phase, north+122, 6)


ROUTES = (
    ('飞01_环校', 1, 3601, 29, _orbit),
    ('飞02_升空', 3602, 4369, 23, _rise),
    ('飞03_穿越', 4370, 5521, 28, _cross),
)


def positions(start, end, path):
    for frame in range(start-1, end+2):
        eye, aim = path((frame-start)/(end-start))
        yield frame, Vector(eye), Vector(aim)-Vector(eye)


def flights(scene):
    if any(marker.camera for marker in scene.timeline_markers):
        raise ValueError('请从未绑定分镜的实景工程装配')
    collection = group(FLIGHTS)
    scene.frame_start, scene.frame_end = ROUTES[0][1], ROUTES[-1][2]
    scene.render.fps, scene.render.fps_base = 24, 1
    for name, start, end, lens, path in ROUTES:
        poses = tuple(positions(start, end, path))
        camera = _camera(collection, name, lens, poses)
        camera.data.dof.use_dof = False
        camera.data.clip_start = .5
        camera['航段首尾'] = (start, end)
        marker = scene.timeline_markers.new(name, frame=start)
        marker.camera = camera
    scene.frame_set(1)
    scene.camera = bpy.data.objects[ROUTES[0][0]]


def check_flights(scene):
    if (scene.frame_start, scene.frame_end, scene.render.fps) != (1, ROUTES[-1][2], 24):
        raise ValueError('航拍时间线不完整')
    markers = sorted((mark.frame, mark.camera.name) for mark in scene.timeline_markers if mark.camera)
    if markers != [(start, name) for name, start, *_ in ROUTES] or scene.render.fps_base != 1:
        raise ValueError('航拍切换点或帧率不符')
    previous_end = 0
    for name, start, end, lens, path in ROUTES:
        camera = bpy.data.objects[name]
        if start != previous_end+1 or camera.data.lens != lens or camera.data.background_images:
            raise ValueError(f'{name} 航段范围或焦段不符')
        animation = camera.animation_data
        slot = animation.action.layers[0].strips[0].channelbag(animation.action_slot)
        channels = {(curve.data_path, curve.array_index):curve for curve in slot.fcurves}
        previous_eye = None
        speed = 0
        for frame, eye, direction in positions(start, end, path):
            actual = Vector(channels['location', axis].evaluate(frame) for axis in range(3))
            rotation = direction.to_track_quat('-Z', 'Y')
            alignment = sum(rotation[axis]*channels['rotation_quaternion', axis].evaluate(frame)
                            for axis in range(4))
            if (actual-eye).length > .001 or abs(abs(alignment)-1) > .00001:
                raise ValueError(f'{name} 第 {frame} 帧位姿不符')
            if previous_eye is not None:
                speed = max(speed, 24*(actual-previous_eye).length)
            previous_eye = actual
        for frame in (start, (start+end)//2, end):
            scene.frame_set(frame)
            if scene.camera != camera:
                raise ValueError(f'第 {frame} 帧相机切换错误')
        print('FLIGHT', name, start, end, 'max m/s', round(speed, 3), flush=True)
        previous_end = end
    scene.frame_set(1)


def check_clearance(margin=3):
    samples = [eye for _, start, end, _, path in ROUTES
               for frame, eye, _ in positions(start, end, path) if start <= frame <= end]
    samples.extend(Vector(eye) for _, eye, _, _ in stations())
    points = np.asarray(samples)
    lowest = points[:, 2].min()-margin
    depsgraph = bpy.context.evaluated_depsgraph_get()
    count = 0
    for instance in depsgraph.object_instances:
        obj = instance.object
        if obj.type != 'MESH' or obj.hide_render or obj.get('仅体积介质'):
            continue
        if any(col.hide_render for col in obj.users_collection):
            continue
        matrix = instance.matrix_world.copy()
        corners = [matrix @ Vector(corner) for corner in obj.bound_box]
        if max(point.z for point in corners) < lowest:
            continue
        box = np.asarray(corners)
        candidates = np.flatnonzero(((points >= box.min(axis=0)-margin) &
                                     (points <= box.max(axis=0)+margin)).all(axis=1))
        if not len(candidates):
            continue
        inverse = matrix.inverted()
        local_limit = margin/min(matrix.to_scale())
        tree = BVHTree.FromObject(obj.original, depsgraph)
        for index in candidates:
            nearest = tree.find_nearest(inverse @ samples[index], local_limit)[0]
            if nearest is not None and (matrix @ nearest-samples[index]).length < margin:
                raise ValueError(f'光心 {index+1} 与 {obj.name} 净距小于 {margin} 米')
            count += 1
    print('CLEARANCE', len(samples), 'poses,', count, 'mesh tests,', margin, 'm at frame 1', flush=True)
