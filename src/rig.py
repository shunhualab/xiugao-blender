"""
[INPUT]: P01、P04、P05、W01、W02、W03 构图和 east_plan 院心。
[OUTPUT]: build 创建透视机位。view_name 区分新旧镜头。check_track 核验内院净距。
[POS]: 摄影层不改变场景物体。12 检查门锁。16 至 18 核对门外、低位和教室。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from mathutils import Vector
import bpy
from geometry import group
from courtyards import P01_VIEW, COURT
from east_plan import at_e

VIEWS = [
    ('01_E区内院',*P01_VIEW,13),
    ('02_雕塑广场',(-21,-4.1,1.71),(9,1.2,4.2),34,21),
    ('03_教学中轴',(191,-88,72),(-4,14,8),39,185),
    ('04_内院反向',at_e(9.6,6.5,1.73),at_e(-5,-5,4.3),27,15),
    ('05_全校南望',(-12,-335,145),(-46,-9,6),35,356),
    ('06_场地西看台',(-48,217,1.7),(-151,268,7),35,110),
    ('07_正门',(-43,-267,1.73),(-25,-214,7.2),35,55),
    ('08_卓越楼',(-18,5,1.74),(1,75,9.35),30,64),
    ('09_廊下',at_e(-8.9,-12.8,1.91),at_e(5,-12.85,1.9),32,8),
    ('10_广场反向',(17.8,10.2,1.77),(0,0,4.21),33,20.5),
    ('11_广场南侧',(-4.5,-19.7,1.73),(0,0,4.34),34,20.2),
    ('12_锁侧木纹',at_e(6.32,-12.23,1.53),at_e(5.29,-14.10,1.48),63,2.06),
    ('13_校门内望',(-8.7,-173.1,1.76),(-25,-214,6.7),29,44),
    ('14_东翼三院',(82,-75,146),(94,-11,6),33,152),
    ('15_架空连廊',(57,8,2.15),(83,-8,8.4),31,31),
    ('16_教室门前',at_e(3.2,-12.08,1.74),at_e(5.03,-13.94,1.72),32,2.5),
    ('17_廊下窗光',at_e(12.63,-10.4,1.02),at_e(12.98,3.26,1.29),31,7.4),
    ('18_临窗课桌',at_e(21.95,-11.97,1.62),at_e(16.03,-6.81,1.46),30,4.9),
]


def view_name(scene, index):
    if index == 12 and not scene.get('饰面版本'):
        return '12_梅江北桥'
    return VIEWS[index-1][0]


def check_track(scene):
    camera = bpy.data.objects[VIEWS[0][0]]
    center = Vector(P01_VIEW[1]).xy
    margin = COURT
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        relative = camera.matrix_world.translation.xy-center
        margin = min(margin, COURT-max(map(abs,relative)), relative.length-3.8)
    scene.frame_set(scene.frame_start)
    if margin < .65:
        raise ValueError(f'轨道到栏墙或花池仅余 {margin:.2f} 米')
    print(f'TRACK: {scene.frame_end-scene.frame_start+1} frames; clearance {margin:.2f} m',flush=True)


def build(scene):
    collection = group('10 电影摄影 | 全画幅')
    scene.frame_start,scene.frame_end = 1,120
    scene.render.fps = 24
    scene.render.motion_blur_shutter = .5
    scene.render.use_motion_blur = False
    scene.render.resolution_x,scene.render.resolution_y = 2560,1440
    for name,eye,aim,lens,focus in VIEWS:
        data = bpy.data.cameras.new(name)
        data.type = 'PERSP'
        data.lens = lens
        data.sensor_width = 36
        data.clip_start = 12 if eye[2] > 50 else .15
        data.clip_end = 30000
        data.dof.use_dof = True
        data.dof.aperture_fstop = 5.6
        data.dof.aperture_blades = 9
        data.dof.focus_distance = focus
        camera = bpy.data.objects.new(name,data)
        collection.objects.link(camera)
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    scene.camera = camera = bpy.data.objects[VIEWS[0][0]]
    for frame,offset in ((1,0),(120,1.55)):
        camera.location = Vector(VIEWS[0][1])+Vector((offset,-offset,0))
        direction = Vector(P01_VIEW[1])-camera.location
        camera.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert(data_path='location',frame=frame)
        camera.keyframe_insert(data_path='rotation_euler',frame=frame)
    check_track(scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_location = VIEWS[0][2]
                region.view_distance = 12
                region.view_rotation = scene.camera.rotation_euler.to_quaternion()
                region.view_perspective = 'CAMERA'
                region.view_camera_zoom = 8
