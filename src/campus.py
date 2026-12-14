"""
[INPUT]: 从 survey 读取精简清单和地形。使用各分区构件和 materials 扫描图。
[OUTPUT]: 保存 Xiushan.blend，复核实体、材质和镜头。输出透视校样或两幅 8K 经纬图。
[POS]: Blender 后台入口。tools/build.py 隔离装配与复开进程，所有输出写到 output。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import atan2, pi
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))
OUTPUT = SOURCE.parent/'output'

import activity, airframes, architecture, botany, canopy, ceramics, courtyards
import daylight, east_plan, footfall, geometry, groundskin, horizon, joinery
import landscape, patina, plaza, relief, rig, roofskin, skylight, sports, trim, weathering


def studio(scene):
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.render.engine = 'CYCLES'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_compositing = scene.render.use_sequencer = False
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('漫射天光')
    scene.world.use_nodes = True
    sun = bpy.data.objects.new('斜阳', bpy.data.lights.new('日光', 'SUN'))
    scene.collection.objects.link(sun)
    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 3
    scene.cycles.use_denoising = True
    scene.cycles.samples = 96
    scene.cycles.adaptive_threshold = .018


def campus():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.view.use_translate_new_dataname = False
    scene = bpy.context.scene
    studio(scene)
    courtyards.build()
    architecture.library()
    architecture.administration()
    architecture.auxiliary()
    previous = bpy.data.collections.get('07 光伏阵列 | CX25')
    if previous:
        previous.hide_viewport = previous.hide_render = True
    sports.build()
    landscape.COURTS = east_plan.COURTS
    east_plan.east_roads(landscape.ROADS)
    landscape.build()
    plaza.build()
    botany.build()
    relief.build()
    daylight.build(scene)
    ceramics.build()
    footfall.build()
    joinery.build()
    trim.build()
    rig.build(scene)
    grade = horizon.build(scene)
    canopy.build(scene)
    roofskin.build(scene)
    activity.build(scene, grade)
    if any(obj.type == 'FONT' for obj in scene.objects):
        raise RuntimeError('场景中存在未转为网格的文字')
    for curve in list(bpy.data.curves):
        if isinstance(curve, bpy.types.TextCurve):
            bpy.data.curves.remove(curve, do_unlink=True)
    geometry.font.cache_clear()
    for font in list(bpy.data.fonts):
        if font.filepath and font.filepath != '<builtin>':
            bpy.data.fonts.remove(font, do_unlink=True)
    skylight.set_light(scene, skylight.MAIN)
    airframes.stills()
    airframes.flights(scene)
    scene.name = '秀山高级中学 | Xiushan Through the Lens'
    scene['饰面版本'] = '3.1'
    scene.render.resolution_x, scene.render.resolution_y = 2048, 1152
    scene.render.use_motion_blur = False
    scene.render.filepath = '//flight/F'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.clip_end = 30000
                space.camera = scene.camera
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = 'CAMERA'
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    patina.verify_maps()
    target = OUTPUT/'Xiushan.blend'
    bpy.context.preferences.filepaths.save_version = 0
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True):
        raise RuntimeError('未能保存工程')


def check(scene):
    sites = {group.get('清单编号') for group in bpy.data.collections if group.objects}
    if len(geometry.CATALOG) != 34 or set(geometry.CATALOG)-sites:
        raise ValueError('场地清单不完整')
    if scene.get('航拍日光') != skylight.MAIN or scene.frame_current != 1:
        raise ValueError('日光或起始帧不符')
    patina.verify_maps()
    expected = {f'{asset}_{channel}_1k.jpg' for asset in patina.MAPS for channel in patina.CHANNELS}
    expected.update([groundskin.ATLAS, weathering.ATLAS])
    files = {image.name for image in bpy.data.images if image.source == 'FILE' and image.users}
    if files != expected or bpy.data.libraries or not all(bpy.data.images[name].packed_file for name in expected):
        raise ValueError(f'贴图或库不符 {files ^ expected}')
    if any(camera.background_images for camera in bpy.data.cameras):
        raise ValueError('公开工程不包含相机背景')
    if any(font.packed_file for font in bpy.data.fonts):
        raise ValueError('不打包本机字体')
    airframes.check_stills()
    airframes.check_flights(scene)
    airframes.check_clearance()
    print('XIUSHAN OK', len(geometry.CATALOG), 'sites', len(files), 'packed maps', scene.frame_end, 'frames')


def sphere(scene, index):
    source = bpy.data.objects[rig.view_name(scene, index)]
    camera = bpy.data.objects.new('环视', source.data.copy())
    scene.collection.objects.link(camera)
    camera.location = source.matrix_world.translation
    front = source.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    camera.rotation_euler = (pi/2, 0, atan2(-front.x, front.y))
    camera.data.type = 'PANO'
    camera.data.panorama_type = 'EQUIRECTANGULAR'
    camera.data.dof.use_dof = False
    camera.data.clip_start = .05
    return camera


def shoot(scene, task, view):
    scene.timeline_markers.clear()
    scene.frame_set(1)
    if '--gpu' in sys.argv:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == 'OPTIX'
        if not any(device.use for device in prefs.devices):
            raise RuntimeError('未发现 OptiX 设备。移除 --gpu 后可使用 CPU。')
        scene.cycles.device = 'GPU'
        scene.cycles.denoiser = 'OPTIX'
    if task == 'preview':
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        scene.cycles.samples = 12
        jobs = [(f'A{view:02d}', airframes.stills()[view])]
    else:
        scene.render.resolution_x, scene.render.resolution_y = 8192, 4096
        scene.cycles.samples = 96
        scene.cycles.use_auto_tile = True
        scene.cycles.tile_size = 2048
        scene.cycles.adaptive_threshold = .035
        scene.cycles.filter_width = 1.2
        jobs = [('court', sphere(scene, 1)), ('square', sphere(scene, 2))]
    for name, camera in jobs:
        scene.camera = camera
        scene.render.filepath = str(OUTPUT/(name+'.png'))
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'{name} 未渲染完成')


if __name__ == '__main__':
    command, number, *_ = sys.argv[sys.argv.index('--')+1:]
    if command == 'build':
        if not Path(os.getenv('XIUSHAN_FONT', 'C:/Windows/Fonts/simhei.ttf')).is_file():
            raise FileNotFoundError('请用 XIUSHAN_FONT 指定本机中文字体文件')
        campus()
    elif command == 'check':
        check(bpy.context.scene)
    elif command in ('preview', 'panorama'):
        shoot(bpy.context.scene, command, int(number))
