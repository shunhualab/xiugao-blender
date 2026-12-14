"""
[INPUT]: W01 正视与 W02 背视、P03 门轴、relief 地面高程和共享风动树模。
[OUTPUT]: build 生成进校路、实体路基、门楼、伸缩门、岗亭和树列。
[POS]: 只保留南门镜头所需的接道。不延伸至校外路网。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, pi, radians, sin, tau
from random import Random

import bmesh
import bpy

from geometry import COLORS, Part, material, moved, sign, site


ORIGIN = (-25, -214)
ANGLE = radians(-18.6)
ROAD = '门·沥青'
STEEL = '门·镀锌'
TRIM = '门·深灰'
GOLD = '门·黄线'
RED = '门·漆红'
WHITE = '门·旧标线'
BLUE = '门·蓝牌'
BASE = .153
APPROACH = -61


def local(point):
    east, north = point[0]-ORIGIN[0], point[1]-ORIGIN[1]
    return east*cos(ANGLE)+north*sin(ANGLE), -east*sin(ANGLE)+north*cos(ANGLE)


def clear_approach(collection):
    # --- 初版灯杆、灯头、标线各自为连通网格。按构件中心清除车道内冲突。 ---
    for obj in list(collection.objects):
        if obj.type in {'MESH','FONT'}:
            bpy.data.objects.remove(obj,do_unlink=True)
    for obj in list(bpy.context.scene.objects):
        if obj.instance_type == 'COLLECTION':
            across,along = local(obj.location)
            if APPROACH < along < 36 and abs(across) < 15.8:
                bpy.data.objects.remove(obj,do_unlink=True)
        elif obj.name.endswith('交通标线及路灯'):
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            pending = set(mesh.verts)
            discard = []
            while pending:
                group = [pending.pop()]
                for vertex in group:
                    for edge in vertex.link_edges:
                        other = edge.other_vert(vertex)
                        if other in pending:
                            pending.remove(other)
                            group.append(other)
                across,along = local(obj.matrix_world @ group[0].co)
                if APPROACH < along < 36 and abs(across)<15.8:
                    discard.extend(group)
            bmesh.ops.delete(mesh,geom=discard,context='VERTS')
            mesh.to_mesh(obj.data)
            mesh.free()


def finishes():
    COLORS.update({ROAD:'777774',STEEL:'a6acaa',TRIM:'474e53',GOLD:'e5ba5b',
                   RED:'a61e21',WHITE:'dedbd0',BLUE:'175289','门·砖':'a68578'})
    for key,metal,rough in ((STEEL,.76,.32),(TRIM,.47,.39),(RED,.12,.34),
                            (GOLD,0,.6),(WHITE,0,.67),(BLUE,.07,.49),(ROAD,0,.86)):
        mat = material(key)
        shader = mat.node_tree.nodes.get('Principled BSDF')
        mat.metallic = shader.inputs['Metallic'].default_value = metal
        mat.roughness = shader.inputs['Roughness'].default_value = rough
    tree = material(ROAD).node_tree
    coord = tree.nodes.new('ShaderNodeNewGeometry')
    coord.location = (-1250,120)
    tone = tree.nodes.new('ShaderNodeMixRGB')
    tone.location = (-260,220)
    tone.inputs[1].default_value = (.025,.029,.032,1)
    tone.inputs[2].default_value = (.224,.218,.206,1)
    bump = tree.nodes.new('ShaderNodeBump')
    bump.location = (-250,-180)
    bump.inputs['Strength'].default_value = .57
    bump.inputs['Distance'].default_value = .0035
    def aggregate(scale,level):
        texture = tree.nodes.new('ShaderNodeTexNoise')
        texture.location = (-960,level)
        texture.inputs['Scale'].default_value = scale
        texture.inputs['Detail'].default_value = 3
        tree.links.new(coord.outputs['Position'],texture.inputs['Vector'])
        return texture.outputs['Fac']

    grit = aggregate(92,-220)
    grain = tree.nodes.new('ShaderNodeMath')
    grain.operation = 'MULTIPLY_ADD'
    grain.location = (-710,-180)
    grain.inputs[1].default_value = 2.7
    grain.inputs[2].default_value = -.85
    grain.use_clamp = True
    tree.links.new(grit,grain.inputs[0])
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.location = (-490,210)
    mix.inputs[0].default_value = .74
    tree.links.new(aggregate(4.1,340),mix.inputs[1])
    tree.links.new(grain.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tone.inputs[0])
    tree.links.new(grit,bump.inputs['Height'])
    tree.links.new(tone.outputs[0],shader.inputs['Base Color'])
    tree.links.new(bump.outputs[0],shader.inputs['Normal'])


def road(collection,grade):
    paving = Part(collection,'南门接道与排水路缘',ORIGIN,ANGLE)
    def width(station):
        return 9.65 - 2.65*min(1,max(0,(station-2)/30))

    def point(offset,station,rise):
        ground = grade(*moved(ORIGIN,ANGLE,offset,station))
        level = BASE - max(0,station-20)*.0059
        return offset,station,ground+level+rise

    def strip(left,right,start,end,rise,key,edge=0):
        shift = edge*width(start)
        follow = edge*width(end)
        paving.face([point(left+shift,start,rise),point(right+shift,start,rise),
                     point(right+follow,end,rise),point(left+follow,end,rise)],key)

    def sidewalk(side,start,end):
        # --- 整体路基托住砖缝。交叉口与校内收口处封闭端面。 ---
        base = []
        for station in (start,end):
            base.extend(sorted((side*width(station),side*(width(station)+3.12))))
        outline = [(base[0],start),(base[1],start),(base[3],end),(base[2],end)]
        vertices = [point(across,along,rise) for rise in (-.36,.126) for across,along in outline]
        faces = [(3,2,1,0),(4,5,6,7),(1,2,6,5),(3,0,4,7)]
        if start in (APPROACH,-15):
            faces.append((0,1,5,4))
        if end in (-27,38):
            faces.append((2,3,7,6))
        paving.add(vertices,faces,'花岗岩')

    for station in range(APPROACH,38):
        start,end = station,station+1
        paving.face([point(-width(start),start,0),point(width(start),start,0),
                     point(width(end),end,0),point(-width(end),end,0)],ROAD)
        for side in (-1,1):
            if -27 <= station < -15:
                strip(*sorted((0,side*3.12)),start,end,0,ROAD,side)
                continue
            if station < -5 or station >= 5:
                strip(.135*side-.058,.135*side+.058,start,end,.005,GOLD)
                if station%8<3:
                    strip(-.085,.085,start,end,.006,WHITE,side*.5)
            sidewalk(side,start,end)
            inner,outer = sorted((0,side*.24))
            strip(inner,outer,start+.006,end-.006,.139,'路沿',side)
            for row in range(6):
                left,right = sorted((side*(.24+.48*row),side*(.71+.48*row)))
                strip(left,right,start+.004,end-.004,.134,'门·砖' if row in (0,5) else '石材',side)
            if station%9==0:
                for step in range(9):
                    left,right = sorted((side*-.32,side*-.02))
                    strip(left,right,start+.06*step,start+.06*step+.033,.008,'铁',side)
    paving.finish()


def roof(collection):
    frame = Part(collection,'V 形门楼 | 弦杆与横向支撑',ORIGIN,ANGLE)
    for side in (-1,1):
        for along in (-1.55,1.55):
            across = side*11
            frame.disk(across,along,0,.895,12.89,'银灰',48)
            frame.disk(across,along,.18,1.01,.36,TRIM,48)
            for height in range(1,13):
                frame.disk(across,along,height,.903,.026,STEEL,48)
            frame.box(across,along-.91,1.57,1.52,.14,10.46,RED)
            for trim in (-.74,.74):
                frame.box(across+trim,along-1,1.59,.025,.034,10.4,'金字')
        for index in range(13):
            across = side*index*2
            high = 10.9+min(index,10)*.49
            low = high-1.53
            frame.beam((across,-3,high),(across,3,high),.087,TRIM)
            frame.beam((across,-3,low),(across,3,low),.064,STEEL)
            if index==12:
                for edge in (-3,0,3):
                    frame.beam((across,edge,high),(across,edge,low),.054,STEEL)
                break
            after = side*(index+1)*2
            rise = .49 if index<10 else 0
            for edge in (-3,0,3):
                frame.beam((across,edge,high),(after,edge,high+rise),.112,STEEL)
                frame.beam((across,edge,low),(after,edge,low+rise),.08,TRIM)
                frame.beam((across,edge,high),(across,edge,low),.054,STEEL)
                frame.beam((across,edge,low),(after,edge,high+rise),.054,STEEL)
            frame.beam((across,-3,low),(after,3,low+rise),.044,STEEL)
            frame.beam((across,3,low),(after,-3,low+rise),.044,STEEL)
            plan = [(across,-3.2,high),(after,-3.2,high+rise),
                    (after,3.2,high+rise),(across,3.2,high)]
            if side<0:
                plan.reverse()
            frame.add([(east,north,level+delta) for delta in (.02,.24) for east,north,level in plan],
                      [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'银灰')
        across = side*15.9
        frame.beam((across,0,13.24),(across,0,11.42),.047,TRIM)
        frame.ball((across,0,10.59),(1.22,1.22,.92),RED,32)
        for height in (9.71,11.4):
            frame.disk(across,0,height,.4,.11,'金字',24)
        for step in range(24):
            azimuth = step*tau/24
            def surface(angle):
                radius = 1.227*cos(angle)
                return across+radius*cos(azimuth),radius*sin(azimuth),10.59+.925*sin(angle)
            for rib in range(-6,6):
                frame.beam(surface(rib*.2),surface((rib+1)*.2),.012,TRIM,6)
            length = .56+.09*cos(azimuth*4)
            frame.disk(across+.215*cos(azimuth),.215*sin(azimuth),9.73-length,.034,length,RED,6)
        frame.disk(across,0,9.61,.28,.09,'金字',24)
        words = '播春风爱岗敬业' if side>0 else '居秀林求知成材'
        for index,word in enumerate(words):
            sign(collection,word,(*moved(ORIGIN,ANGLE,side*11,-2.59),11.08-index*1.39),1.24,1.07,'金字',ANGLE,.028)
    frame.box(0,0,7.23,22,.79,1.71,'屏')
    for side in (-1,1):
        frame.box(0,0,8.05+side*.84,22,.87,.068,STEEL)
    frame.finish()
    sign(collection,'办学理念：秀山秀水秀英才',(*moved(ORIGIN,ANGLE,0,-.42),8.06),13.1,.89,'红字',ANGLE,.018)


def forecourt(collection):
    rails = Part(collection,'伸缩门 | 交叉铰链与脚轮',ORIGIN,ANGLE)
    for index in range(29):
        across = -5.9+index*.56
        for along in (-.29,.29):
            rails.disk(across,along,.31,.033,1.29,STEEL,10)
            rails.ball((across,along,1.61),(.06,.06,.088),TRIM,10)
            if index<28:
                for low,high in ((.43,1.43),(1.43,.43)):
                    rails.beam((across,along,low),(across+.56,along,high),.025,STEEL)
            if index%2==0:
                rails.beam((across,along-.042,.257),(across,along+.042,.257),.104,'橡胶',14)
        rails.beam((across,-.29,1.51),(across,.29,1.51),.033,STEEL)
    rails.box(-6.08,0,.19,.51,.75,1.45,TRIM)
    rails.box(-6.08,-.395,.81,.39,.04,.64,RED)
    rails.finish()
    booth = Part(collection,'岗亭 | 玻璃分格与檐口',ORIGIN,ANGLE)
    for side in (-1,1):
        across = side*16.1
        booth.box(across,.2,0,3.75,4.8,1.09,'花岗岩')
        booth.box(across,.2,1.08,3.54,4.57,2.06,'窗')
        for edge in (-1,1):
            for count in range(5):
                booth.box(across+.91*(count-2),.2+edge*2.31,1.08,.077,.119,2.07,'窗框')
                booth.box(across+edge*1.82,.2+1.15*(count-2),1.08,.12,.07,2.07,'窗框')
            for height in (1.08,2.59,3.12):
                booth.box(across,.2+edge*2.31,height,3.7,.15,.084,STEEL)
                booth.box(across+edge*1.82,.2,height,.13,4.7,.084,STEEL)
        booth.box(across,.2,3.18,4.57,5.55,.19,'骨白')
        booth.box(across,.2,3.36,4.63,5.64,.16,TRIM)
        booth.box(across,.2,3.5,4.49,5.49,.06,STEEL)
        booth.disk(side*13.23,-4.1,0,.057,3.15,STEEL,12)
        booth.box(side*13.23,-4.19,2.46,1.34,.078,.84,BLUE)
        booth.disk(side*13.61,-6.65,.18,.31,1.01,TRIM,24)
        booth.disk(side*13.61,-6.65,1.18,.34,.09,STEEL,24)
    booth.finish(.009)


def avenue(collection,grade):
    rng = Random(202208)
    for side in (-1,1):
        for station in (-55,-47,-39,-31,-12,-7,8,15,22,29,36):
            near = abs(station)<16
            offset = 16.4 if near else (14.35 if station<0 else 12.4)
            east,north = moved(ORIGIN,ANGLE,side*(offset+rng.uniform(-.28,.28)),station)
            tree = bpy.data.objects.new('校门行道树',None)
            tree.instance_type = 'COLLECTION'
            species = rng.choice(('桂木','女贞') if near else ('香樟','桂木','女贞'))
            name = '植·'+species+'·'
            tree.instance_collection = next(bpy.data.collections[name+level] for level in '321'
                                            if name+level in bpy.data.collections)
            tree.location = east,north,grade(east,north)-.08
            tree.rotation_euler.z = rng.random()*tau
            width = rng.uniform(.90,1.06) if near else rng.uniform(1.08,1.35)
            height = rng.uniform(.81,.95) if near else rng.uniform(1,1.18)
            tree.scale = (width,width,height)
            tree.empty_display_size = .08
            collection.objects.link(tree)


def build(grade):
    collection = site('P03')
    clear_approach(collection)
    finishes()
    road(collection,grade)
    roof(collection)
    forecourt(collection)
    avenue(collection,grade)
