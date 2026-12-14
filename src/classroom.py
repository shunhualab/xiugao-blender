"""
[INPUT]: geometry 提供局部米制件。hallway 提供教室坐标、饰面和排字接口。
[OUTPUT]: finishes 配置桌面和板面。room 装配桌椅、顶灯和板书。
[POS]: 桌椅沿楼翼负 X 看黑板。灯具和发光面共享坐标，不依赖相机。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, pi, sin, tau
from random import Random

import bpy

from geometry import COLORS, Part, material, moved


def finishes(surface):
    COLORS.update({'课·钢架':'586865','课·脚垫':'302e29','课·包边':'9e7447',
                   '课·粉笔':'d8ddca','课·暖粉':'ecc276','课·灯罩':'fff6df','课·书槽':'717d79'})
    surface('院·桌面',3.5,(13,.68,12),((.24,'a67a4b'),(.49,'c9a574'),(.78,'dfc393')),
            (.29,.43),.00029)
    surface('院·座椅',3.1,(15,.89,9),((.26,'724d38'),(.51,'976a48'),(.72,'aa825a')),
            (.27,.46),.00034)
    surface('院·黑板',2.5,(1,.58,3.2),((.18,'15312e'),(.55,'254642'),(.79,'415b52')),
            (.53,.85),.00025)
    for key in ('课·钢架','课·书槽'):
        shader = material(key).node_tree.nodes.get('Principled BSDF')
        shader.inputs['Metallic'].default_value = .43
        shader.inputs['Roughness'].default_value = .42
    diffuser = material('课·灯罩').node_tree.nodes.get('Principled BSDF')
    diffuser.inputs['Emission Color'].default_value = (1,.937,.815,1)
    diffuser.inputs['Emission Strength'].default_value = 2.7


def _desk(part):
    part.box(0,0,.743,.506,1.293,.029,'院·桌面')
    part.box(0,0,.731,.511,1.299,.014,'课·包边')
    part.box(-.047,0,.58,.374,1.194,.014,'课·书槽')
    part.box(-.228,0,.594,.012,1.195,.139,'课·书槽')
    for offset in (-.594,0,.594):
        part.box(-.044,offset,.594,.368,.013,.139,'课·书槽')
    for sign in (-1,1):
        edge = sign*.524
        part.box(.021,edge,.047,.039,.036,.537,'课·钢架')
        part.box(.021,edge,.32,.044,.042,.244,'课·钢架')
        part.box(0,edge,.02,.429,.047,.037,'课·钢架')
        for along in (-.196,.196):
            part.box(along,edge,.009,.061,.053,.053,'课·脚垫')
        part.box(.019,sign*.318,.726,.45,.004,.007,'课·包边')
    part.box(.012,0,.234,.029,1.046,.028,'课·钢架')


def _chair(part):
    part.box(0,0,.429,.374,.405,.027,'院·座椅')
    for sign in (-1,1):
        edge = sign*.154
        part.box(0,edge,.399,.34,.029,.03,'课·钢架')
        for side in (-1,1):
            foot = side*.175
            part.beam((foot,edge,.021),(side*.135,edge,.419),.015,'课·钢架',10)
            part.disk(foot,edge,.009,.019,.034,'课·脚垫',10)
        part.beam((.144,edge,.412),(.235,edge,.828),.014,'课·钢架',10)
        for level in (.688,.79):
            part.beam((.182,edge,level),(.221,edge,level),.007,'廊·锁',10)
    part.box(.199,0,.657,.026,.389,.165,'院·座椅')
    part.box(-.14,0,.22,.019,.32,.024,'课·钢架')


def _furniture(part, key, make, along, depth, base, yaw=0):
    mesh = bpy.data.meshes.get(key)
    if mesh is None:
        unit = Part(part.col,key)
        make(unit)
        obj = unit.finish()
        mesh = obj.data
        mesh.name = key
        bevel = obj.modifiers.new('圆边','BEVEL')
        bevel.width,bevel.segments = .003,2
        graph = bpy.context.evaluated_depsgraph_get()
        rounded = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        obj.modifiers.clear()
        obj.data = rounded
        bpy.data.meshes.remove(mesh)
        rounded.name = key
    else:
        obj = bpy.data.objects.new(key,mesh)
        part.col.objects.link(obj)
    obj.location = (*moved(part.xy,part.angle,along,depth),base)
    obj.rotation_euler.z = part.angle+yaw


def _luminaire(part, along, depth, base, energy):
    part.box(along,depth,base+3.287,.275,1.23,.094,'院·窗铝')
    part.box(along,depth,base+3.279,.244,1.19,.012,'课·灯罩' if energy else '瓷白')
    if not energy:
        return
    name = f'课·灯盘 {energy} W'
    light = bpy.data.lights.get(name)
    if light is None:
        light = bpy.data.lights.new(name,'AREA')
        light.shape = 'RECTANGLE'
        light.size, light.size_y = .244,1.19
        light.color = (1,.931,.843)
        light.energy = energy
    obj = bpy.data.objects.new(name,light)
    part.col.objects.link(obj)
    obj.location = (*moved(part.xy,part.angle,along,depth),base+3.274)
    obj.rotation_euler.z = part.angle


def _chalk(part, center, base, letters):
    # --- 以黑板朝向排字。横轴为楼翼局部正 Y。 ---
    along = center-4.337
    def line(start, end, color='课·粉笔', radius=.004):
        point = lambda pair:(along,18.26+pair[0],base+pair[1])
        part.beam(point(start),point(end),radius,color,5)

    def write(across, level, text, width, height, ink='课·粉笔'):
        anchor = moved(part.xy,part.angle,along,18.26+across)
        letters(part.col,text,(*anchor,base+level),part.angle+pi/2,width,height,ink)

    write(-1.31,2.296,'三角函数的图象',1.23,.148,'课·暖粉')
    write(-1.362,1.952,'y = sin x',.957,.132)
    write(-1.39,1.638,'振幅  1',.65,.121)
    write(-1.36,1.373,'周期  2π',.756,.125)
    line((-2,2.153),(-.623,2.158),'课·暖粉')
    line((-.25,1.772),(2.001,1.772))
    line((.071,1.26),(.071,2.368))
    for sign in (-1,1):
        line((2,1.772),(1.928,1.772+.027*sign))
        line((.071,2.368),(.071+.027*sign,2.296))
    for step in range(5):
        across = .071+step*.43
        line((across,1.772),(across,1.806))
    write(-.018,1.677,'O',.078,.08)
    write(.931,1.671,'π',.098,.083)
    write(1.791,1.671,'2π',.141,.083)
    write(2.079,1.751,'x',.072,.071)
    write(-.037,2.33,'y',.072,.083)
    def wave(index):
        return .071+1.72*index/72,1.772+.388*sin(tau*index/72)
    for step in range(-8,78):
        line(wave(step),wave(step+1),'课·暖粉',.006)
    for offset, ink in ((.131,'课·暖粉'),(.26,'课·粉笔'),(.41,'课·粉笔')):
        part.beam((center-4.287,18.26+offset,base+1.073),
                  (center-4.294,18.34+offset,base+1.073),.006,ink,10)
    axis = center-4.39
    for reach, radius, key in ((.058,.203,'课·钢架'),(.066,.179,'廊·纸')):
        part.beam((axis,18.26,base+2.969),(axis+reach,18.26,base+2.969),radius,key,48)
    for step in range(12):
        angle = tau*step/12
        def tick(length):
            return axis+.068,18.26+length*sin(angle),base+2.969+length*cos(angle)
        part.beam(tick(.141),tick(.168),.005,'廊·墨石',6)
        if step in (3,10):
            part.beam(tick(0),tick(.137 if step==3 else .093),.008,'廊·墨石',6)


def room(part, center, base, seed, occupied, letters):
    for along in (-2.62,0,2.62):
        for depth, watts in ((16.43,18),(20.41,10)):
            _luminaire(part,center+along,depth,base,watts if occupied else 0)
    if occupied:
        _chalk(part,center,base,letters)
    rng = Random(seed+827)
    for row in range(4):
        for column in range(3):
            along, depth = center-2.31+row*1.5,15.92+column*2.44
            if occupied:
                _furniture(part,'课·双人桌',_desk,along,depth,base)
                for sign in (-1,1):
                    _furniture(part,'课·单椅',_chair,along+rng.uniform(.442,.665),
                               depth+sign*.313+rng.uniform(-.055,.055),base,rng.uniform(-.19,.19))
            else:
                part.box(along,depth,base+.72,.51,1.3,.052,'院·桌面')
                part.box(along+.48,depth,base+.41,.36,1.13,.086,'院·座椅')
                part.box(along+.599,depth,base+.653,.045,1.103,.161,'院·座椅')
                for sign in (-1,1):
                    part.box(along,depth+sign*.57,base,.063,.052,.72,'铁')
                    part.box(along+.48,depth+sign*.49,base,.059,.056,.42,'铁')
                    part.box(along+.599,depth+sign*.49,base+.45,.032,.037,.338,'铁')
