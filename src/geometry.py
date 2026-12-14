"""
[INPUT]: 读取建筑清单、实拍色卡和本机黑体字形。
[OUTPUT]: 提供 Part、site、group 和材质库。
[POS]: 各分区共用的米制构件层。分区决定位置，构件层只生成局部网格。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import json
import os
from functools import lru_cache
from math import pi, sin, cos, atan2, hypot, tau
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8-sig'))


CATALOG = {entry['id']: entry for entry in read('survey/sites.json')['buildings']}
PALETTE = {entry['id']: entry for entry in read('survey/palette.json')}
ZONES = dict(T='01 教学与图书馆', A='02 行政与礼堂', S='03 体育中心', D='04 生活区', P='05 广场与园林')
MATERIALS = {}
COLORS = {
    '瓷白':'f3f1df','骨白':'dedfd5','米黄砖':'e7cd96','香槟':'d5b986','砂岩':'c09872',
    '檐线':'f5edda','屋面':'933e34','琉璃':'e86b27','脊瓦':'66cadb','青蓝':'66ccd6',
    '幕墙':'417489','窗':'315467','天空窗':'73a4b2','窗框':'d3dfe0','檐底':'535863',
    '红字':'df2020','蓝字':'17518a','金字':'ffce63','门柱':'bb1e21','深绿':'195451',
    '铝':'a2b1b6','银':'c8d5dd','铁':'394952','光伏':'24344e','黑拱':'344351',
    '草地':'81a35a','树池':'58753b','绿篱':'48803f','绿茵':'489052','草纹':'61a65d',
    '胶面':'c74e39','塑胶':'a54134','球场':'4ca987','池水':'438e97','河水':'4f9baa',
    '标线':'fffdf2','座黄':'f7b124','座蓝':'3387c6','座绿':'1caa8e','路面':'626970',
    '石材':'d2ccba','路沿':'ece2cc','花岗岩':'949697','砖带':'b55245','银灰':'bcc1ba',
    '枝干':'6a4b32','香樟':'2a613f','春叶':'5b8b39','桂花':'8aa73e','松绿':'386e48',
    '银杏':'e8ad2f','浅黄':'e7ca54','枫红':'bb562e','地台':'f4efdF','底板':'baa981',
    '背景':'dbe2e3','墙裙':'2d4949','屏':'192535','橡胶':'ae674f','花灌':'9f3831',
}


def rgba(value):
    return tuple((channel / 255) ** 2.2 for channel in bytes.fromhex(value.strip('#'))) + (1,)


def material(key):
    if key in MATERIALS:
        return MATERIALS[key]
    sample = PALETTE.get({'瓷白':'admin_white_wall','屋面':'teaching_red_roof',
                          '琉璃':'tower_orange_roof','石材':'plaza_stone_paver',
                          '胶面':'track_red_rubber','黑拱':'covered_court_dark',
                          '青蓝':'library_cyan_roof','米黄砖':'teaching_yellow_tile',
                          '座黄':'bleacher_yellow'}.get(key), {})
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.diffuse_color = color = rgba(COLORS[key])
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = color
    gloss = key in ('窗','天空窗','幕墙','光伏','池水','河水','银','铝')
    shader.inputs['Roughness'].default_value = .23 if gloss else sample.get('blender_roughness',.72)
    shader.inputs['Metallic'].default_value = (.84 if key in ('银','铝') else .29) if gloss else sample.get('blender_metallic',0)
    if sample:
        mat['实拍底色'] = sample['hex']
    if key in ('草地','路面','河水','屋面','胶面','米黄砖','石材','绿茵','草纹'):
        coords = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new('ShaderNodeTexNoise')
        ramp = nodes.new('ShaderNodeValToRGB')
        coords.location, noise.location, ramp.location = (-960,260),(-740,260),(-460,260)
        noise.inputs['Scale'].default_value = {'草地':.25,'河水':.6,'路面':2}.get(key,4)
        noise.inputs['Detail'].default_value = 4
        for element, factor in zip(ramp.color_ramp.elements, (.54,1.32) if key in ('草地','河水') else (.78,1.2)):
            element.color = tuple(val*factor for val in color[:3])+(1,)
        links.new(coords.outputs['Object'],noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],ramp.inputs[0])
        links.new(ramp.outputs[0],shader.inputs['Base Color'])
    MATERIALS[key] = mat
    return mat


def group(name, parent=None):
    if existing := bpy.data.collections.get(name):
        return existing
    collection = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(collection)
    return collection


def site(code):
    record = CATALOG[code]
    col = group(code+' '+record['name_zh'],group(ZONES[code[0]]))
    col['清单编号'] = code
    col['原中心'] = record['center_blender_xy']
    return col


def arc(radius, start=0, end=tau, steps=64, xy=(0,0)):
    return [(xy[0]+radius*cos(angle),xy[1]+radius*sin(angle))
            for angle in (start+(end-start)*idx/steps for idx in range(steps+1))]


def pairs(points):
    return zip(points,points[1:])


def moved(center, angle, along, side):
    return (center[0]+along*cos(angle)-side*sin(angle),center[1]+along*sin(angle)+side*cos(angle))


class Part:
    def __init__(self, collection, name, xy=(0,0), angle=0):
        self.col, self.name, self.xy, self.angle = collection, name, xy, angle
        self.verts, self.faces, self.slots, self.indices = [], [], {}, []

    def add(self, points, faces, key):
        offset = len(self.verts)
        self.verts.extend(points)
        slot = self.slots.setdefault(key,len(self.slots))
        for face in faces:
            self.faces.append(tuple(idx+offset for idx in face))
            self.indices.append(slot)

    def face(self, points, key):
        self.add(points,[range(len(points))],key)

    def prism(self, outline, base, height, key):
        count = len(outline)
        faces = [tuple(reversed(range(count))), tuple(range(count,2*count))]
        faces.extend((idx,(idx+1)%count,(idx+1)%count+count,idx+count) for idx in range(count))
        self.add([(*point,level) for level in (base,base+height) for point in outline],faces,key)

    def box(self, east, north, base, width, depth, height, key, angle=0):
        half, side = width/2, depth/2
        outline = [moved((east,north),angle,dx,dy) for dx,dy in ((-half,-side),(half,-side),(half,side),(-half,side))]
        self.prism(outline,base,height,key)

    def disk(self, east, north, base, radius, height, key, count=48):
        self.prism(arc(radius,steps=count,xy=(east,north))[:-1],base,height,key)

    def band(self, east, north, level, radius, width, key, start=0, end=tau, count=72):
        inner, outer = [arc(rad,start,end,count,(east,north)) for rad in (radius-width/2,radius+width/2)]
        self.strip(outer,inner,level,key)

    def strip(self, first, second, level, key):
        for (left,right),(back,front) in zip(pairs(first),pairs(second)):
            self.face([(*pt,level) for pt in (left,right,front,back)],key)

    def line(self, first, second, base, width, height, key, extra=0):
        dx,dy = second[0]-first[0],second[1]-first[1]
        self.box(first[0]+dx/2,first[1]+dy/2,base,hypot(dx,dy)+extra,width,height,key,atan2(dy,dx))

    def beam(self, start, end, radius, key, sides=8):
        axis = (Vector(end)-Vector(start)).normalized()
        across = axis.orthogonal().normalized()*radius
        up = axis.cross(across)
        points = [tuple(Vector(point)+across*cos(idx*tau/sides)+up*sin(idx*tau/sides))
                  for point in (start,end) for idx in range(sides)]
        self.add(points,[tuple(reversed(range(sides))),tuple(range(sides,sides*2))]+
                 [(idx,(idx+1)%sides,(idx+1)%sides+sides,idx+sides) for idx in range(sides)],key)

    def ball(self, center, radii, key, steps=16):
        rings = steps//2
        points = [(center[0],center[1],center[2]-radii[2])]
        for row in range(1,rings):
            lat = pi*(row/rings-.5)
            for col in range(steps):
                lon = tau*col/steps
                points.append((center[0]+radii[0]*cos(lat)*cos(lon),center[1]+radii[1]*cos(lat)*sin(lon),center[2]+radii[2]*sin(lat)))
        top = len(points)
        points.append((center[0],center[1],center[2]+radii[2]))
        faces = []
        for col in range(steps):
            left,right = 1+col,1+(col+1)%steps
            faces.append((0,right,left))
            for row in range(rings-2):
                faces.append((left,right,right+steps,left+steps))
                left,right = left+steps,right+steps
            faces.append((left,right,top))
        self.add(points,faces,key)

    def finish(self, bevel=0, smooth=False):
        if not self.faces:
            return None
        name = self.col.name.split(' ')[0]+' · '+self.name
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        for key in self.slots:
            mesh.materials.append(material(key))
        mesh.polygons.foreach_set('material_index',self.indices)
        if smooth:
            mesh.polygons.foreach_set('use_smooth',[True]*len(self.indices))
        mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        self.col.objects.link(obj)
        obj.location = (*self.xy,0)
        obj.rotation_euler.z = self.angle
        if bevel:
            mod = obj.modifiers.new('边缘收光','BEVEL')
            mod.width, mod.segments, mod.harden_normals = bevel,2,True
        return obj


@lru_cache(None)
def font():
    return bpy.data.fonts.load(os.environ.get('XIUSHAN_FONT',r'C:\Windows\Fonts\simhei.ttf'))


def sign(col, words, pos, width, height, key='红字', angle=0, depth=.05):
    curve = bpy.data.curves.new(words,'FONT')
    curve.body, curve.font = words,font()
    curve.align_x = curve.align_y = 'CENTER'
    curve.resolution_u = 4
    holder = bpy.data.objects.new(words,curve)
    col.objects.link(holder)
    mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    wide = [vert.co.x for vert in mesh.vertices]
    high = [vert.co.y for vert in mesh.vertices]
    scale = min(width/(max(wide)-min(wide)),height/(max(high)-min(high)))
    bpy.data.meshes.remove(mesh)
    curve.extrude = depth/scale
    mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(holder,do_unlink=True)
    bpy.data.curves.remove(curve)
    obj = bpy.data.objects.new(col.name.split()[0]+' · '+words,mesh)
    col.objects.link(obj)
    obj.scale = (scale,)*3
    obj.location = pos
    obj.rotation_euler = (pi/2,0,angle)
    mesh.materials.append(material(key))
