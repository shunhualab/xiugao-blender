"""
[INPUT]: 从 geometry 取局部构件和清单编号。按 D08、D09、CX25 和正射图定形。
[OUTPUT]: build 生成教学区、行政区和生活区。barrel 提供公用拱顶。
[POS]: 建筑外观层。独立生成屋面和可选光伏，不改动白模参照。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import pi, sin, cos, radians, atan2, hypot
from geometry import Part, group, site, arc, moved, pairs, sign

COURTS = [('T02','A',-114,-9),('T03','B',-62,-33),('T04','D',62,-33),('T05','E',114,-9)]
DORMS = [('D01',-298,84,61),('D02',-298,52,61),('D03',-267,-34,65),
         ('D04',-267,-66,65),('D05',-267,-98,65),('D11',-291,114,54)]
BUTTERFLY = [('D07',-381,16),('D08',-330,16),('D09',-381,-40),('D10',-330,-40)]


def roof(col, xy, angle, size, base, color='屋面', rise=1.28, solar=False):
    width,depth = size
    span,run = width/2+.47,depth/2+.6
    part = Part(col,'双坡屋面',xy,angle)
    part.box(0,0,base-.22,2*span,2*run,.24,'檐线')
    for side in (-1,1):
        part.face([(-span*side,0,base+rise),(span*side,0,base+rise),(span*side,run*side,base),(-span*side,run*side,base)],color)
        part.face([(span*side,-run*side,base),(span*side,run*side,base),(span*side,0,base+rise)],'骨白')
        part.box(0,run*side,base-.18,span*2,.18,.23,color)
        for idx in range(1,int(width)):
            along = idx-width/2
            part.beam((along,0,base+rise),(along,side*run,base),.045,color,4)
    part.box(0,0,base+rise-.08,2*span,.38,.21,'脊瓦')
    part.finish()
    if solar:
        panels = Part(group('07 光伏阵列 | CX25'),col.name[:3]+' 分片屋面',xy,angle)
        for side in (-1,1):
            for idx in range(int(width/2)):
                start = -width/2+idx*2+.09
                for row in range(int(run/1.5)):
                    near = .32+row*1.5
                    far = min(near+1.41,run-.3)
                    panels.face([(along*side,across*side,base+.16+rise*(1-across/run))
                                 for along,across in [(start,near),(start+1.92,near),(start+1.92,far),(start,far)]],'光伏')
        panels.finish()


def tower(col, xy, size=7.4, height=16.5, label=None):
    part = Part(col,'楼梯塔',xy)
    part.box(0,0,0,size,size,height,'米黄砖')
    for side in (-1,1):
        for level in range(4):
            for offset in (-.75,.75):
                part.box(side*(size/2+.04),offset,1+level*3.6,.11,1.15,1.9,'窗')
        part.box(side*(size/2-.38),0,0,.42,size+.16,height,'檐线')
        if not label:
            part.box(0,side*(size/2+.03),1.4,size*.32,.12,height-3.3,'幕墙')
    part.box(0,0,height-.47,size+.5,size+.5,.52,'瓷白')
    half = size/2+.67
    part.box(0,0,height,2*half,2*half,.19,'屋面')
    tip = (0,0,height+size*.34)
    corners = [(-half,-half),(half,-half),(half,half),(-half,half),(-half,-half)]
    for left,right in pairs(corners):
        part.face([(*left,height+.18),(*right,height+.18),tip],'琉璃')
        part.beam((*left,height+.2),tip,.115,'琉璃')
    part.finish(.045)
    if label:
        for side in (-1,1):
            sign(col,label+'区',(xy[0],xy[1]+side*(size/2+.11),height-2.8),size*.74,2.6,'蓝字',pi if side==1 else 0)


def block(col,xy,angle,length,depth,levels=4,storey=3.6,style='教学',cover='屋面',solar=False):
    height = levels*storey
    dorm,school = style=='宿舍',style=='教学'
    wall = Part(col,style+' · 楼体',xy,angle)
    front = Part(col,style+' · 窗扇和外廊',xy,angle)
    wall.box(0,0,0,length,depth,height,'骨白' if dorm else '米黄砖')
    wall.box(0,0,0,length+.26,depth+.26,.64,'花岗岩')
    bays = max(2,round(length/(3.75 if dorm else 4)))
    pitch = length/bays
    for side in (-1,1):
        edge = side*depth/2
        balcony = side==1 and school or dorm and side==-1
        for floor in range(levels):
            base = floor*storey
            wall.box(0,edge,base+storey-.28,length+.08,.42,.29,'檐线')
            if balcony:
                width = 1.22 if dorm else 1.95
                wall.box(0,edge+side*width/2,base+.05,length,width+.13,.18,'瓷白')
                if floor:
                    wall.box(0,edge+side*width,base+.23,length,.18,.86 if school else .42,'米黄砖' if school else '瓷白')
                    front.box(0,edge+side*width,base+1.18,length,.1,.11,'铁')
                    for idx in range(bays*3):
                        front.box(-length/2+idx*pitch/3,edge+side*width,base+.56,.065,.07,.66,'铁')
                    if school:
                        front.box(0,edge+side*(width+.13),base+.32,length*.73,.08,.66,'门柱')
                        words = ['养大气  成大器','千教万教教人求真','千学万学学做真人'][floor-1]
                        pos = moved(xy,angle,0,edge+width+.2)
                        sign(col,words,(*pos,base+.64),length*.61,.47,'瓷白',angle+pi,.012)
            for idx in range(bays):
                along = pitch*(idx+.5)-length/2
                door = balcony and idx%2==0 or floor==0 and idx in (bays//2-1,bays//2)
                sill = .2 if door else .94
                tall = storey-.66-sill
                glass = ['窗','幕墙','窗','天空窗'][(idx*3+floor)%4]
                front.box(along,edge+side*.06,base+sill,pitch*.73,.14,tall,glass)
                front.box(along,edge+side*.15,base+sill,.08,.08,tall,'窗框')
                front.box(along,edge+side*.12,base+sill-.08,pitch*.8,.28,.11,'檐线')
                front.box(along,edge+side*.16,base+sill+tall*.73,pitch*.74,.06,.07,'窗框')
                if idx%2 and not balcony and length>=22:
                    front.box(along+pitch*.35,edge+side*.31,base+.34,.95,.55,.53,'银灰')
                    front.box(along+pitch*.35,edge+side*.6,base+.44,.61,.06,.32,'檐底')
        if balcony:
            for idx in range(bays+1):
                wall.box(-length/2+idx*pitch,edge+side*width,0,.31,.32,height,'瓷白')
        for floor in range(levels):
            for offset in (-depth*.22,depth*.22):
                front.box(side*(length/2+.035),offset,1+floor*storey,.1,2.1,1.68,'幕墙')
    wall.finish()
    front.finish()
    if cover:
        roof(col,xy,angle,(length,depth),height,cover,.92 if dorm else 1.24,solar)


def courtyards():
    for code,letter,east,north in COURTS:
        col = site(code)
        for idx in range(4):
            angle = idx*pi/2
            xy = moved((east,north),angle,0,-18.25)
            block(col,xy,angle,46 if idx%2==0 else 26,9.5,solar=True)
        side = 1 if east<0 else -1
        tower(col,(east+side*20,north+20),label=letter)
        terrace = Part(col,'庭院和拼色花池',(east,north))
        terrace.box(0,0,0,27,27,.13,'石材')
        for offset in (-9,9):
            terrace.box(offset,0,.13,.14,18,.02,'砖带')
            terrace.box(0,offset,.13,18,.14,.02,'砖带')
        for radius,level,key in [(4,.56,'花岗岩'),(3.74,.84,'绿篱'),(2.3,1.1,'花灌'),(1.4,1.28,'春叶')]:
            terrace.disk(0,0,.15,radius,level,key)
        terrace.finish(.06)
    for side in (-1,1):
        col = site('T06' if side==1 else 'T02')
        bridge = Part(col,'架空连廊',(88*side,-15))
        for floor in range(1,5):
            level = floor*3.6
            bridge.box(0,0,level,7.5,6.8,.25,'骨白')
            if floor<4:
                for edge in (-3.25,3.25):
                    bridge.box(0,edge,level+.25,7,.16,1.04,'米黄砖')
                    bridge.box(0,edge,level+1.3,7,.12,.12,'铁')
        bridge.finish()
        roof(col,(88*side,-15),0,(7,6.8),14.65,'屋面',.6)


def library():
    col = site('T01')
    block(col,(0,-35),0,57,21,style='经世楼',cover='青蓝',solar=True)
    for side in (-1,1):
        tower(col,(side*32,-34),8)
        tower(col,(side*8.6,-79),7.6)
        block(col,(side*35.5,-43),0,8,6,style='连廊')
    block(col,(0,-62),pi/2,34,18,style='书库',solar=True)
    part = Part(col,'弧形阅览室和内天井',(0,-45))
    for left,right in pairs(arc(1,pi,2*pi,36)):
        corners = [(point[0]*radius,point[1]*radius) for radius,point in [(38,left),(38,right),(26,right),(26,left)]]
        part.prism(corners,0,14.4,'米黄砖')
        for inner,outer,low,high in [(25.5,32,14.4,15.85),(32,38.5,15.85,14.4)]:
            part.face([(point[0]*radius,point[1]*radius,zpos) for radius,point,zpos in
                       [(outer,left,high),(outer,right,high),(inner,right,low),(inner,left,low)]],'屋面')
        for radius in (26,38):
            start,end = [(point[0]*radius,point[1]*radius) for point in (left,right)]
            for floor in range(4):
                part.line(start,end,floor*3.6+1,.21,1.86,'窗',-.61)
                part.line(start,end,floor*3.6+3.32,.6,.28,'瓷白',.08)
                part.box((start[0]+end[0])/2,(start[1]+end[1])/2,floor*3.6+1,.2,.2,1.88,'窗框')
        part.line(tuple(val*32 for val in left),tuple(val*32 for val in right),15.78,.32,.18,'脊瓦')
    part.box(0,-38.45,0,10,.46,12.9,'幕墙')
    part.box(0,-40,7.1,13,5.6,.6,'琉璃')
    for offset in (-5,-3,3,5):
        part.disk(offset,-42,0,.34,7.1,'檐线',16)
    for idx in range(6):
        part.box(0,-43+idx*.58,.02,17,.6,.16*(idx+1),'石材')
    part.box(0,20.8,0,14,.7,13.8,'幕墙')
    part.box(0,22,4,17,4,.46,'瓷白')
    part.finish()
    sign(col,'图 书 馆',(0,-83.78,10.75),9,1.72,'金字')
    sign(col,'经 世 楼',(0,-23.75,11.4),10,2.04,'金字',pi)


def administration():
    col = site('A01')
    for direction in (-1,1):
        part = Part(col,'西翼' if direction<0 else '东翼',(0,33))
        start = radians(22 if direction==1 else 106)
        points = arc(1,start,start+radians(52),13)
        for idx,(first,last) in enumerate(pairs(points)):
            def sector(inner,outer):
                return [(point[0]*rad,point[1]*rad) for rad,point in [(outer,first),(outer,last),(inner,last),(inner,first)]]
            part.prism(sector(43,64),0,20.5,'瓷白')
            part.prism(sector(43.5,63.5),20.52,.18,'银灰')
            for radius in (43,64):
                left,right = sector(radius,radius)[:2]
                for floor in range(5):
                    level = floor*4.1
                    part.line(left,right,level+.62,.42,2.87,'幕墙' if idx%3 else '天空窗',-.27)
                    part.line(left,right,level+3.57,1.1,.49,'檐线',.09)
                    part.line(left,right,level+2.88,.53,.084,'窗框')
                    for frac in (.33,.66):
                        part.box(left[0]*(1-frac)+right[0]*frac,left[1]*(1-frac)+right[1]*frac,level+.58,.41,.41,2.94,'窗框')
                part.box(*left,0,1.23 if idx%3==0 else .64,1.15,21.5,'瓷白',atan2(*first[::-1]))
                part.line(left,right,20.45,.48,1,'瓷白',.1)
        for point in (points[0],points[-1]):
            ends = [(val*point[0],val*point[1]) for val in (43,64)]
            for floor in range(5):
                part.line(*ends,.75+4.1*floor,.3,2.62,'窗',-3)
                part.line(*ends,3.59+4.1*floor,.84,.42,'瓷白')
            for idx in range(6):
                part.box(point[0]*(44+idx*3.7),point[1]*(44+idx*3.7),0,.75,.75,20.9,'瓷白')
        part.finish()
    atrium = site('A02')
    part = Part(atrium,'玻璃中庭及雨棚',(0,75))
    part.box(0,0,0,33,38,17.46,'幕墙')
    for side in (-1,1):
        for idx in range(-8,9):
            part.box(idx*2,side*19.15,0,.22,.56,17.8,'铝')
        for floor in range(1,6):
            part.box(0,side*19.1,floor*3.45,33,.5,.24,'窗框')
        part.box(side*16.2,0,0,1.35,39,18,'檐线')
        part.box(side*12,-21,0,.74,.74,6.2,'铝')
    for idx in range(10):
        part.box(0,-25+idx*.46,.08,30,.47,idx*.13+.14,'石材')
    part.box(0,-21,6.12,32,6.4,.68,'瓷白')
    part.box(0,0,17.45,34,39,.4,'瓷白')
    for idx in range(-6,7):
        part.box(idx*2.3,1,17.86,2.1,31,.26,'天空窗')
    part.finish(.05)
    sign(atrium,'卓 越 楼',(0,55.44,10.2),12,2.2,'金字')
    letters = '重庆市秀山高级中学校'
    frame = Part(col,'校名支架')
    for idx,word in enumerate(letters):
        east = (idx-4.5)*4.96
        north = 93-(east/13)**2
        level = 21.7
        frame.box(east,north,17.9,.23,.38,7.46,'铁')
        frame.beam((east,north,24.6),(east,north-4,18.1),.1,'铝')
        frame.box(east,north,22,5.2,.23,.18,'铁',-east/85)
        frame.box(east,north,21.72,5.02,.48,4.88,'瓷白',-east/85)
        sign(col,word,(east,north-.43,24.16),4.52,4.46,'红字',-east/85,.14)
        sign(col,letters[9-idx],(east,north+.43,24.16),4.52,4.46,'红字',pi-east/85,.14)
    frame.finish()


def barrel(col,xy,angle,width,length,base,rise,key):
    part = Part(col,'拱壳及压条',xy,angle)
    profile = [(width*(idx/24-.5),base+rise*(1-(idx/12-1)**2)) for idx in range(25)]
    for (left,low),(right,high) in pairs(profile):
        part.face([(left,-length/2,low),(right,-length/2,high),(right,length/2,high),(left,length/2,low)],key)
        for idx in range(10):
            offset = length*(idx/9-.5)
            part.beam((left,offset,low),(right,offset,high),.08,'铝',5)
    for side in (-1,1):
        wall = [(across,side*length/2,height) for across,height in profile]
        part.face(wall if side==1 else wall[::-1],key)
    part.finish()


def auxiliary():
    col = site('A03')
    xy,angle = (78,118),radians(-35)
    block(col,xy,angle,48,34,3,3.55,'报告厅',None)
    barrel(col,xy,angle,49.4,36,10.6,4.25,'瓷白')
    tower(col,moved(xy,angle,-19,15),7,12.9)
    col = site('D06')
    block(col,(-217,-153),radians(-5),74,34,3,4,'师生食堂','脊瓦')
    block(col,(-159,-168),0,38,20,2,4,'后厨','屋面')
    for code,east,north,length in DORMS:
        col = site(code)
        block(col,(east,north),0,length,14,6,3.1,'宿舍')
        part = Part(col,'门厅和楼梯间',(east,north))
        for side in (-1,1):
            part.box(side*(length/2-5),7,0,5,5,19.6,'砂岩')
            part.box(side*(length/2-5),9.6,1.4,2.86,.24,17,'幕墙')
        part.box(0,-8,3,9,4,.33,'瓷白')
        part.finish()
        if code=='D01':
            sign(col,'气 正 居',(east,north-8.5,17.2),8,1.3,'红字')
    for code,east,north in BUTTERFLY:
        col = site(code)
        for side in (-1,1):
            block(col,moved((east,north),pi/4,0,side*11),pi/4,35,11.2,6,3.1,'宿舍','银灰')
        block(col,(east,north),-pi/4,11,10,6,3.1,'梯厅','屋面')


def build():
    courtyards()
    library()
    administration()
    auxiliary()
    panels = group('07 光伏阵列 | CX25')
    panels.hide_viewport = panels.hide_render = True
