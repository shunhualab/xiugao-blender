"""
[INPUT]: relief 的地面高程与双岸线，botany 的低密度共享树模，z19 屋顶位置。
[OUTPUT]: build 生成校外楼群、北桥、西侧街道和滨江林带。
[POS]: 只补正射图及 P04、P05、CX35 可见的环境。层数和外围轮廓按影像估计。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import atan2, ceil, hypot, radians, tau
from random import Random

import bpy

from geometry import COLORS, Part, group, moved, pairs


# === 东、北、屋面长宽、长边方位角（东为零）、层数。长条住宅按阴影与航拍估高。 ===
WEST = [
    (-464,108,52,19,80,17),(-397,107,52,20,80,18),
    (-489,169,49,18,80,17),(-421,168,49,20,80,18),(-350,169,49,19,80,17),
    (-485,234,48,18,80,17),(-416,232,49,20,80,18),(-345,233,49,20,80,18),
    (-483,302,69,19,85,16),(-534,214,115,14,90,6),(-534,316,73,14,90,6),
    (-535,116,62,14,90,6),(-474,8,107,21,90,6),
    (-434,44,30,20,90,5),(-398,44,31,19,90,5),
    (-397,334,66,56,0,5),(-315,328,55,21,90,6),
    (-409,408,58,35,4,5),(-338,408,54,37,4,5),
    (-410,462,62,34,4,5),(-338,463,57,35,4,5),
    (-617,129,54,32,0,2),(-604,176,43,23,0,2),(-608,245,54,34,0,2),
]
SOUTH = [
    (-137,-201,65,15,4,6),(-117,-234,64,15,4,6),(-94,-267,65,15,4,6),
    (-259,-250,53,22,0,4),(-176,-316,102,23,1,6),(-171,-283,49,17,1,5),
    (-316,-203,47,29,90,4),(-279,-142,32,18,0,4),
    (175,-89,44,29,-39,2),(203,-51,42,19,51,3),(234,-77,38,19,51,3),
    (227,-28,24,17,-39,3),(259,-53,25,17,-39,3),
]
NORTH = [
    (-179,663,32,24,3,14),(-118,649,65,22,4,5),(-40,656,56,20,4,6),
    (-156,733,96,22,5,6),(-65,731,61,23,4,6),(-264,701,60,19,93,5),
    (439,295,59,26,88,5),(434,366,57,27,88,5),(444,431,45,28,88,4),
]


def block(collection, grade, index, plot, palette):
    east,north,length,depth,degrees,levels = plot
    angle = radians(degrees)
    part = Part(collection,'街区 · 影像估算 %02d' % index,(east,north),angle)
    wall,trim,roof = palette
    high = levels >= 12
    step = 3.04 if high else 3.36
    top = levels*step
    lower = min(grade(*moved(part.xy,angle,side*length/2,end*depth/2))
                for side in (-1,1) for end in (-1,1)) - grade(east,north) - 1
    foot = min(-2,lower)
    part.box(0,0,foot,length,depth,top-foot,wall)
    part.box(0,0,foot,length+.22,depth+.22,step*1.05-foot,trim)
    part.box(0,0,top,length+.55,depth+.55,.38,roof)
    bays = max(3,round(length/(3.55 if high else 4.1)))
    stride = length/bays
    for side in (-1,1):
        edge = side*depth/2
        part.box(0,edge,top+.35,length+.4,.23,.63,wall)
        part.box(side*length/2,0,top+.35,.23,depth,.63,wall)
        if levels >= 4:
            part.box(side*length*.25,depth*.14,top+.38,5.5,6,2.9,trim)
            part.box(side*length*.25,depth*.14,top+3.28,6,6.5,.27,roof)
        for bay in range(bays):
            along = (bay+.5)*stride-length/2
            balcony = high and bay%4 in (1,2)
            if high and bay%4 == 0:
                part.box(along,edge,step,stride*.87,1.03,top-step,trim)
            setback = .55 if high and bay%4 == 0 else .155
            for floor in range(levels):
                base = floor*step
                key = ('街·灰窗','街·蓝窗','街·深窗')[(bay*13+index*29+floor*7+bay*floor)%3]
                part.box(along,edge+side*setback,base+.89,stride*.64,.135,1.66,key)
                if balcony:
                    part.box(along,edge+side*.66,base+.11,stride,1.32,.19,wall)
                    part.box(along,edge+side*1.22,base+.29,stride,.19,.83,trim)
        for floor in range(1,levels):
            for offset in (-.26,.26):
                part.box(side*(length/2+.06),depth*offset,floor*step+1,.19,1.46,1.56,'街·深窗')
    building = part.finish()
    building.location.z = grade(east,north)
    building['依据'] = '影像估算，非测绘'


def roads(grade,collection):
    surface = Part(collection,'校外道路与北桥')
    for width,path in [(26,[(-680,505),(-540,507),(-269,523),(130,540),(289,548),(461,552)]),
                       (19,[(-579,-389),(-565,-76),(-557,177),(-545,508)]),
                       (13,[(-558,-11),(-381,-109),(-240,-186),(-103,-274),(-39,-311)]),
                       (10,[(-271,287),(-274,428),(-279,519)])]:
        for start,end in pairs(path):
            theta = atan2(end[1]-start[1],end[0]-start[0])
            length = hypot(end[0]-start[0],end[1]-start[1])
            bridge = start == (130,540)
            def point(distance,side,raise_by):
                east,north = moved(start,theta,distance,side)
                if bridge:
                    level = grade(*start)+(grade(*end)-grade(*start))*distance/length
                else:
                    level = grade(east,north)
                return (east,north,level+raise_by)
            count = ceil(length/3)
            for idx in range(count):
                back,front = idx*length/count,(idx+1)*length/count
                for left,right,level,key in [(-width/2,width/2,.19,'路面'),(-width/2-2,-width/2,.29,'路沿'),
                                             (width/2,width/2+2,.29,'路沿'),(-.14,.14,.22,'标线')]:
                    surface.face([point(back,left,level),point(front,left,level),
                                  point(front,right,level),point(back,right,level)],key)
            if bridge:
                for side in (-1,1):
                    for offset in (34,66,98,130):
                        east,north,level = point(offset,side*8,0)
                        surface.disk(east,north,-8,1.4,level+8,'花岗岩',12)
                    surface.beam(point(0,side*13.5,1.25),point(length,side*13.5,1.25),.16,'骨白')
                    surface.beam(point(0,side*13.5,-.25),point(length,side*13.5,-.25),.7,'花岗岩')
                    for station in range(0,int(length),4):
                        surface.beam(point(station,side*13.5,.16),point(station,side*13.5,1.25),.11,'骨白')
    surface.finish()


def forest(grade,banks,collection):
    rng = Random(5943)
    masters = [bpy.data.collections['植·'+name+'·1'] for name in ('香樟','桂木','朴树','女贞')]
    def plant(east,north,scale):
        obj = bpy.data.objects.new('滨岸乔木',None)
        obj.instance_type = 'COLLECTION'
        obj.instance_collection = rng.choice(masters)
        obj.location = east,north,grade(east,north)-.18
        obj.rotation_euler.z = rng.random()*tau
        obj.scale = (scale,scale,scale*rng.uniform(.81,1.13))
        obj.empty_display_size = .07
        collection.objects.link(obj)
    for station in range(25,514,5):
        for row in range(14):
            north = station+rng.uniform(-2.2,2.2)
            left,right = banks(north)
            if row >= 6 and rng.random() < .6:
                continue
            plant(right+11+row*5.3+rng.uniform(-2,2),north,rng.uniform(.82,1.57))
        if station > 68:
            for offset in (22,29):
                plant(left-offset+rng.uniform(-1,1),station,rng.uniform(.75,1.18))
    for east in range(-520,103,6):
        plant(east,488+(east+520)*.044,rng.uniform(.79,1.22))
    for north in range(84,474,6):
        plant(-289+rng.uniform(-1,1) if north>281 else -357+(north-84)*.35,
              north,rng.uniform(.78,1.28))


def build(grade,banks):
    COLORS.update({'街·灰窗':'657073','街·蓝窗':'4d606d','街·深窗':'394448',
                   '街·红墙':'b05849','街·基座':'585455','街·瓦顶':'49494d'})
    collection = group('11 周边街区 | 影像估算')
    for index,plot in enumerate(WEST+SOUTH+NORTH):
        if plot[-1] >= 12:
            palette = ('瓷白','街·基座','骨白')
        elif plot[1] > 600 or (plot[1] < -240 and plot[0] < 0):
            palette = ('街·红墙','砂岩','街·瓦顶')
        else:
            palette = ('骨白','花岗岩','青蓝' if plot[-1] == 2 else '街·瓦顶')
        block(collection,grade,index,plot,palette)
    roads(grade,collection)
    forest(grade,banks,collection)
