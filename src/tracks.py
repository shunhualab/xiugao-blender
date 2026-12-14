"""
[INPUT]: 复开写实工程。east_plan 提供 E 区坐标。沿用 P01、P05、W03 和 D09 的视线。
[OUTPUT]: build(scene) 返回 24 fps 的 (起帧, 末帧, 相机) 闭区间列表。
[POS]: reel 从校内花池开场。检查净距和切换帧，不保存工程。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import isfinite

import bpy
from mathutils import Vector
from east_plan import at_e


# === 帧数、画面、全幅焦距、光心首尾、瞄点首尾。弧线偏移在镜头中点取满值。 ===
SHOTS = (
    (88, '庭院晨读', 36, at_e(7.5, 6.7, 1.57), at_e(9.55, 5.75, 1.73),
     at_e(-6, -6.6, 3.3), at_e(-4.2, -7, 4.25), (.14, .09, 0)),
    (72, '南门进校', 34, (-46, -269, 1.78), (-41, -263, 1.85),
     (-25, -214, 6.1), (-25, -214, 6.7), (0, 0, 0)),
    (80, '图书馆前', 36, (-18, -179, 29), (8, -155, 25),
     (0, -64, 9), (0, -65, 10), (0, -1, 1)),
    (80, '西缘望雕塑', 32.4, (-27.4, 1.9, 1.62), (-26.6, -1.1, 1.62),
     (0, -1.8, 3.17), (0, -1.8, 3.17), (0, 0, 0)),
    (72, '镜球反打', 37, (18.6, 8.1, 1.68), (16.5, 12.3, 1.83),
     (0, 0, 4.15), (0, 0, 4.24), (.16, .08, 0)),
    (88, '教学中轴', 39, (201, -104, 78), (179, -74, 66),
     (-4, 12, 7), (-4, 16, 9), (2, 1, .5)),
    (72, '绕过花坛', 24.5, at_e(-9.72,-8.62,1.77), at_e(-7.32,-10.15,1.77),
     at_e(0,0,3.72), at_e(0,0,3.95), (0, -.11, 0)),
    (72, '廊下前行', 29, at_e(-8.6,-12.84,1.91), at_e(-5.2,-12.84,1.91),
     at_e(4,-12.58,1.91), at_e(6,-12.32,1.97), (0, 0, 0)),
    (80, '楼上回望', 25, at_e(12.66,3.15,9.6), at_e(12.57,1.15,9.51),
     at_e(-2,-1.4,4.66), at_e(-2,-2.4,4.19), (0, 0, .06)),
    (72, '卓越楼', 30, (-4, 19.8, 1.74), (.8, 22.2, 1.74),
     (0, 75, 10), (0, 75, 11), (0, 0, 0)),
    (72, '西看台', 36, (-49, 220, 1.6), (-49, 226, 1.73),
     (-151, 256, 7), (-151, 262, 8), (0, 0, 0)),
    (72, '穹顶掠影', 42, (-80, 326, 48), (-51, 338, 44),
     (6, 427, 13), (6, 431, 14), (1, -1, .4)),
    (80, '南望全校', 35, (-26, -318, 132), (-2, -352, 158),
     (-43, -11, 8), (-47, -7, 4), (0, 0, .8)),
)


def _path(start, count, entry, exit, first, last, bow):
    origin, arrival, subject, destination, curve = map(Vector, (entry, exit, first, last, bow))
    for frame in range(start-1, start+count+1):
        time = (frame-start)/(count-1)
        phase = time + .18*time*(1-time)*(2*time-1)
        eye = origin.lerp(arrival, phase) + curve*(4*phase*(1-phase))
        direction = subject.lerp(destination, phase)-eye
        if not isfinite(direction.length) or direction.length < 1:
            raise ValueError(f'{frame} 帧瞄点无效')
        yield frame, eye, direction


def _obstacles(scene):
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render or not obj.visible_get():
            continue
        matrix = obj.matrix_world.copy()
        bounds = tuple(zip(*(matrix @ Vector(corner) for corner in obj.bound_box)))
        yield obj, tuple(map(min, bounds)), tuple(map(max, bounds))


def _clearance(label, poses, obstacles):
    """先以世界包围盒剔除远景，再量光心到网格的净距。为风动枝叶另留余量。"""
    axes = tuple(zip(*(eye for _, eye, _ in poses)))
    lower, upper = tuple(map(min, axes)), tuple(map(max, axes))
    minimum = 3.0
    for obj, low, high in obstacles:
        wind = .5 if obj.data.shape_keys else 0
        if any(high[axis] < lower[axis]-minimum-wind or low[axis] > upper[axis]+minimum+wind
               for axis in range(3)):
            continue
        matrix = obj.matrix_world.copy()
        inverse = matrix.inverted_safe()
        scale = min(matrix.to_scale())
        if scale < .00001:
            continue
        for frame, eye, _ in poses:
            found, point, _, _ = obj.closest_point_on_mesh(inverse @ eye, distance=(minimum+wind)/scale)
            if not found:
                continue
            gap = (matrix @ point-eye).length-wind
            if gap < .55:
                raise ValueError(f'{label} 第 {frame} 帧距 {obj.name} 仅 {gap:.3f} 米')
            minimum = min(minimum, gap)
    return minimum


def _camera(collection, name, lens, poses):
    data = bpy.data.cameras.new(name)
    data.type = 'PERSP'
    data.sensor_width, data.lens = 36, lens
    data.clip_start = 1 if poses[0][1].z > 20 else .08
    data.clip_end = 30000
    data.dof.use_dof = True
    data.dof.aperture_fstop, data.dof.aperture_blades = 5.6, 9
    camera = bpy.data.objects.new(name, data)
    collection.objects.link(camera)
    camera.rotation_mode = 'QUATERNION'
    previous = None
    for frame, eye, direction in poses:
        rotation = direction.to_track_quat('-Z', 'Y')
        if previous is not None and previous.dot(rotation) < 0:
            rotation.negate()
        previous = rotation
        camera.location = eye
        camera.rotation_quaternion = rotation
        data.dof.focus_distance = direction.length
        camera.keyframe_insert(data_path='location', frame=frame)
        camera.keyframe_insert(data_path='rotation_quaternion', frame=frame)
        data.keyframe_insert(data_path='dof.focus_distance', frame=frame)
    for owner in (camera, data):
        animation = owner.animation_data
        strip = animation.action.layers[0].strips[0]
        for curve in strip.channelbag(animation.action_slot).fcurves:
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'
    return camera


def build(scene):
    """在复开的场景中运行一次；相机切换由首帧标记控制。"""
    if sum(shot[0] for shot in SHOTS) != 1000 or any(shot[0] < 2 for shot in SHOTS):
        raise ValueError('分镜必须连续覆盖 1 至 1000 帧')
    if any(marker.camera for marker in scene.timeline_markers):
        raise ValueError('场景已有相机标记，请复开静帧工程')
    scene.frame_start, scene.frame_end = 1, 1000
    scene.render.fps, scene.render.fps_base = 24, 1
    scene.frame_set(1)
    obstacles = tuple(_obstacles(scene))
    group = bpy.data.collections.new('11 校园纪实 | 连续分镜')
    scene.collection.children.link(group)
    segments = []
    start = 1
    for number, (count, label, lens, *geometry) in enumerate(SHOTS, 1):
        end = start+count-1
        poses = tuple(_path(start, count, *geometry))
        margin = _clearance(label, poses, obstacles)
        camera = _camera(group, f'片{number:02d}_{label}', lens, poses)
        camera['净距下界_米'] = margin
        marker = scene.timeline_markers.new(camera.name, frame=start)
        marker.camera = camera
        segments.append((start, end, camera))
        start = end+1
    for start, end, camera in segments:
        if tuple(camera.animation_data.action.frame_range) != (start-1, end+1):
            raise RuntimeError(f'{camera.name} 运动矢量采样缺帧')
        for frame in (start, end):
            scene.frame_set(frame)
            if scene.camera != camera:
                raise RuntimeError(f'{frame} 帧未切至 {camera.name}')
    scene.frame_set(1)
    return segments
