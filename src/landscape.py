"""
[INPUT]: 读取正射图拟合的路网、建筑占地和 geometry 构件。
[OUTPUT]: build 生成地台、树阵、水系、校门和广场。
[POS]: 在米制平场上布置外景。地台保留滨江和西侧生活区，独立于原始红线。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import random
from math import pi, tau, sin, cos, hypot, atan2, radians
import bpy
from geometry import Part, site, group, arc, pairs, moved, sign
from architecture import COURTS, DORMS, BUTTERFLY
from sports import FIELD, HALF

EDGE = [(-437,-106),(-269,-199),(-35,-251),(246,-12),(160,141),
        (100,265),(113,385),(156,482),(-263,482),(-264,152),(-437,131)]
RIVER = [(225,-25),(197,30),(155,104),(118,172),(96,222),(82,273),
         (79,330),(84,385),(99,431),(123,482)]
ROADS = [
    (12,[(-245,476),(-246,242),(-246,150),(-226,65),(-174,-15),(-69,-163),(-33,-235)]),
    (10,[(-33,-235),(-6,-214),(54,-167),(130,-107),(185,-31),(145,51),(115,85),(91,133),(78,201),(73,320),(70,385),(96,470)]),
    (9,[(-242,366),(-169,366),(-92,385),(-29,367),(69,365)]),
    (8,[(-242,249),(-174,249)]),(7,[(-9,252),(74,252)]),
    (9,[(-234,106),(-143,106),(-78,109),(-20,107),(42,89),(82,68),(132,49),(145,51)]),
    (7,[(-174,-15),(-89,42),(-50,75),(-19,107)]),
    (7,[(-133,-71),(-72,-97),(-1,-98),(74,-91),(139,-65),(178,-24)]),
    (8,[(-75,-151),(0,-144),(67,-149)]),
    (14,[(-29,-226),(-14,-183),(0,-144),(0,-88)]),
    (7,[(-422,33),(-320,33),(-251,35),(-230,62)]),
    (7,[(-422,-12),(-303,-12),(-236,-14),(-175,-15)]),
    (7,[(-425,118),(-359,104),(-343,38),(-304,-12),(-303,-113),(-257,-122),(-119,-102)]),
    (7,[(-234,34),(-230,-88),(-246,-122)]),
    (6,[(-178,-16),(-178,-100),(-177,-128),(-125,-125)]),
    (5,[(-433,-99),(-423,19),(-415,101),(-355,125),(-246,132)]),
    (5,[(-310,34),(-347,69),(-348,122)]),
    (5,[(-238,69),(-333,69)]),(5,[(-303,-51),(-231,-51)]),(5,[(-302,-82),(-231,-82)]),
    (5,[(-302,-112),(-231,-112)]),(5,[(34,84),(25,117),(39,161),(70,169),(82,177)]),
    (5,[(0,-4),(-65,26),(-109,31),(-155,5),(-159,-32),(-133,-71)]),
    (5,[(0,-4),(61,25),(107,42),(142,42),(156,12),(150,-36),(74,-91)]),
    (5,[(-87,45),(-59,25),(0,2),(68,38),(80,68)]),
    (4,[(-40,7),(-38,-13),(-26,-18),(29,-18),(39,-8),(36,14)]),
    (4,[(-79,-99),(-91,-55),(-114,-41),(-150,-39)]),
    (4,[(70,-93),(91,-49),(110,-39),(149,-36)]),
    (4,[(-119,110),(-167,29),(-224,8)]),
    (6,[(-237,460),(-208,386),(-223,352),(-232,249)]),
    (6,[(-242,455),(-177,464),(-107,464),(-91,385)]),
]


def platform():
    col = group('00 校园沙盘')
    body = Part(col,'分层基座')
    body.prism(EDGE,-10,8,'地台')
    body.prism(EDGE,-2,1.1,'底板')
    body.prism(EDGE,-.9,.9,'草地')
    body.finish(.35)
    background = Part(col,'摄影背景')
    background.box(0,0,-14,8000,8000,3,'背景')
    background.finish().hide_set(True)
    river = Part(site('P06'),'沿江步道和梅江')
    river.strip([(east+19,north) for east,north in RIVER],RIVER,.07,'河水')
    for offset,width,key in [(0,.8,'路沿'),(-5,3.1,'砖带'),(-9,2.3,'石材')]:
        river.strip([(east+offset,north) for east,north in RIVER],[(east+offset-width,north) for east,north in RIVER],.08,key)
    river.finish()
    garden = Part(site('P05'),'生态池和栈桥',(-143,61))
    outline = [(24*cos(idx*pi/30)*(1+.2*cos(idx*pi/10)),14*sin(idx*pi/30)) for idx in range(60)]
    garden.prism(outline,0,.13,'石材')
    garden.prism([(east*.94,north*.92) for east,north in outline],.13,.04,'池水')
    garden.box(-6,0,.33,3.3,32,.28,'砂岩',-.3)
    for side in (-1,1):
        garden.box(-6+side*1.5,0,1.25,.12,32,.1,'铁',-.3)
        for idx in range(-7,8):
            garden.box(*moved((-6,0),-.3,side*1.5,idx*2),.58,.16,.16,.7,'铁')
    garden.finish()


def streets():
    col = group('00 校园沙盘')
    roads = Part(col,'路缘和行车道')
    details = Part(col,'交通标线及路灯')
    for road,(width,points) in enumerate(ROADS):
        level = .039+.0007*road
        for start,end in pairs(points):
            distance = hypot(end[0]-start[0],end[1]-start[1])
            angle = atan2(end[1]-start[1],end[0]-start[0])
            roads.line(start,end,.006,width+1.8,.017,'路沿')
            roads.line(start,end,.024,width,level-.024,'路面' if width>=5 else '石材')
            if width>=8:
                for idx in range(1,int(distance/6)):
                    details.box(*moved(start,angle,idx*6,0),.063,3,.19,.008,'标线',angle)
            if width>=7:
                for idx in range(1,int(distance/20)+1):
                    for side in (-1,1):
                        point = moved(start,angle,idx*20-8,side*(width/2+.4))
                        details.disk(*point,0,.105,5.3,'铁',8)
                        details.ball((*point,5.45),(.32,.32,.42),'瓷白',8)
        for point in points:
            roads.disk(*point,.005,width/2+.9,.017,'路沿',24)
            roads.disk(*point,.024,width/2,level-.023,'路面' if width>=5 else '石材',24)
    roads.finish()
    details.finish()


def plazas():
    col = site('P01')
    part = Part(col,'中心广场与主轴铺装')
    part.box(0,12,.061,18,76,.05,'石材')
    for offset in (-8.3,-3.9,3.9,8.3):
        part.box(offset,12,.111,.54,76,.018,'砖带')
    for row in range(-5,11):
        part.box(0,row*4.8,.13,17,.47,.01,'砖带')
    part.disk(0,0,.141,19.1,.03,'石材',96)
    for radius,width in [(18.7,.79),(13.55,.53),(12.8,.13),(4.6,.32)]:
        part.band(0,0,.18,radius,width,'砖带',count=96)
    for idx in range(16):
        angle = idx*pi/8
        part.box(8.65*cos(angle),8.65*sin(angle),.174,8.7,.17 if idx%4==0 else .07,.005,'砖带',angle)
        part.ball((11*cos(angle),11*sin(angle),.51),(.35,.35,.35),'花岗岩',12)
    for radius,level,key in [(4.3,.43,'花岗岩'),(4,.81,'绿篱'),(3.23,.94,'桂花'),(2.12,1.12,'花灌'),(1.45,1.62,'铁')]:
        part.disk(0,0,.18,radius,level,key)
    for side in (-1,1):
        for offset in (-19,19,26,33,40):
            part.box(10.5*side,offset,.09,1.15,4.6,.42,'砂岩')
            part.box(10.5*side,offset,.5,1.03,4.3,.37,'绿篱')
    part.finish(.032)
    steel = Part(col,'不锈钢飘带')
    for idx in range(3):
        ribbon = []
        for step in range(57):
            frac = step/56
            angle = idx*tau/3+frac*pi*1.38
            radius = .66+1.26*sin(frac*pi)
            width = .08+.38*sin(frac*pi)
            ribbon.append([((radius+side*width)*cos(angle),(radius+side*width)*sin(angle),1.56+frac*6.92+side*width*.34) for side in (-1,1)])
        for first,last in pairs(ribbon):
            steel.face(first+last[::-1],'银')
    obj = steel.finish(smooth=True)
    obj.modifiers.new('飘带厚度','SOLIDIFY').thickness = .082
    sphere = Part(col,'中心球')
    sphere.ball((0,0,6.08),(1.24,)*3,'银',32)
    sphere.finish(smooth=True)
    front = Part(site('P02'),'迎宾广场',(0,-144))
    for radius,height,key in [(25,.13,'石材'),(12.1,.16,'砖带'),(10.9,.21,'路沿'),(8.5,.56,'绿篱'),(6.5,.83,'桂花'),(3,1.2,'花灌')]:
        front.disk(0,0,.01,radius,height,key,80)
    front.band(0,0,.15,21,.48,'砖带')
    for idx in range(24):
        angle = idx*pi/12
        front.box(16.54*cos(angle),16.54*sin(angle),.143,8.8,.18,.006,'砂岩',angle)
    front.finish()


def gate():
    col = site('P03')
    center,angle = (-25,-214),radians(-18.6)
    part = Part(col,'双红柱和飞翼桁架',center,angle)
    part.box(0,0,.074,40,18,.035,'路面')
    part.box(0,0,7.22,24,1.2,1.62,'屏')
    for side in (-1,1):
        for offset in (-1.6,1.6):
            part.disk(side*11,offset,0,1.08,12,'门柱',24)
            for level in (0,1.51,10.33,11.3):
                part.disk(side*11,offset,level,1.22,.31,'金字' if level else '铁',24)
        for edge in (-3,3):
            part.beam((0,edge,10.23),(24*side,edge,16),.22,'瓷白')
            part.beam((0,edge,9.55),(24*side,edge,13.06),.18,'铝')
            for idx in range(12):
                part.beam((idx*2*side,edge,9.55+3.51*idx/12),((idx*2+2)*side,edge,10.23+5.77*(idx+1)/12),.105,'瓷白')
                part.beam((idx*2*side,edge,9.55+3.51*idx/12),(idx*2*side,edge,10.23+5.77*idx/12),.095,'铝')
        part.face([(0,-3,10.23),(24*side,-3,16),(24*side,3,16),(0,3,10.23)],'瓷白')
        part.beam((side*17,0,11.7),(side*17,0,9.27),.065,'铁')
        part.ball((side*17,0,8.46),(1.08,1.08,.94),'红字')
        part.box(15*side,0,.15,4,6,3.74,'骨白')
        part.box(15*side,0,1.03,4.2,6.14,1.9,'窗')
        part.box(15*side,0,3.8,5.1,7.3,.51,'银灰')
        words = '播春风爱岗敬业' if side==1 else '居秀林求知成材'
        for idx,word in enumerate(words):
            sign(col,word,(*moved(center,angle,side*11,-2.71),9.69-idx*1.14),1.17,1.04,'金字',angle)
    part.finish()
    sign(col,'办学理念：秀山秀水秀英才',(*moved(center,angle,0,-.68),8.04),18,1.18,'红字',angle)
    col = site('P04')
    wall = Part(col,'文化墙与展示橱窗')
    for idx in range(14):
        angle = radians(-55+idx*1.5)
        center = (-127+idx*3.6,-57-idx*4.56)
        wall.box(*center,0,6.45,.6,3.3,'瓷白',angle)
        wall.box(*center,0,6.55,.75,.52,'墙裙',angle)
        wall.box(*center,3.23,6.64,1.1,.34,'屋面',angle)
        wall.box(*center,3.56,6.52,.4,.23,'琉璃',angle)
        if idx in range(4,10):
            sign(col,'养大气成大器'[9-idx],(*moved(center,angle,0,.37),1.86),2.7,2.18,'砂岩',angle+pi)
        else:
            wall.box(*moved(center,angle,0,.33),1.06,4.24,.27,1.71,'天空窗',angle)
    wall.finish()


def saplings(col,rng):
    templates = []
    for idx,colors in enumerate([('香樟','松绿'),('松绿','春叶'),('春叶','桂花'),('香樟','春叶'),('银杏','浅黄'),('银杏','枫红')]):
        tree = Part(col,'乔木 '+str(idx+1))
        tree.disk(0,0,0,.21,4.3,'枝干',7)
        for step in range(9):
            angle = step*2.4
            radius = 1.51 if step<6 else .85
            tip = (radius*cos(angle),radius*sin(angle),4.6+step*.34)
            tree.beam((0,0,2.3+step*.2),tip,.092,'枝干',5)
            tree.ball(tip,(rng.uniform(1.37,2),rng.uniform(1.28,2),rng.uniform(1.55,2.3)),colors[step%2],8)
        crown = tree.finish()
        for vertex in crown.data.vertices:
            if vertex.co.z>3.9:
                for axis in range(3):
                    vertex.co[axis] += rng.uniform(-.29,.29)
        templates.append(crown.data)
        bpy.data.objects.remove(crown,do_unlink=True)
    return templates


def trees():
    rng = random.Random(189)
    col = group('06 林木 | 共享树冠')
    templates = saplings(col,rng)
    plots = [(east,north,26,26) for _,_,east,north in COURTS]
    plots += [(east,north,length/2+2,12) for _,east,north,length in DORMS]
    plots += [(east,north,25,25) for _,east,north in BUTTERFLY]
    plots += [(0,-54,41,34),(0,74,21,28),(-143,61,27,17),(40,210,37,31),
              (40,305,16,36),(-153,429,22,36),(-217,-154,43,25),(-172,-171,28,13),
              (-204,-56,24,36),(-214,163,25,53),(-25,-214,25,12),(82,114,33,32),
              (0,12,13,39),(-88,-15,7,7),(88,-15,7,7)]
    segments = [(first,last,width/2+2.8) for width,points in ROADS for first,last in pairs(points)]
    segments.append(((-127,-57),(-80,-116),3.4))
    grid = {}
    def can_plant(east,north):
        if north>476 or north<-236 or east<-431 or (north>129 and east<-258):
            return False
        if north<max(-.55*(east+437)-102,.85*(east-246)-6):
            return False
        if east>min(220-.54*north if north<250 else 106, 101 if north>130 else 240):
            return False
        if north>100 and east>63 and north<405:
            return False
        if hypot(east-FIELD[0],max(abs(north-FIELD[1])-HALF,0))<91:
            return False
        if hypot(east-6,north-430)<52 or hypot(east,north)<21 or hypot(east,north+144)<27:
            return False
        if 43<north<103 and 39<hypot(east,north-33)<69:
            return False
        if any(abs(east-center)<wide and abs(north-along)<deep for center,along,wide,deep in plots):
            return False
        for (left,bottom),(right,top),margin in segments:
            dx,dy = right-left,top-bottom
            frac = min(1,max(0,((east-left)*dx+(north-bottom)*dy)/(dx*dx+dy*dy)))
            if hypot(east-left-frac*dx,north-bottom-frac*dy)<margin:
                return False
        return True
    def plant(east,north,avenue=False):
        cell = int(east//6),int(north//6)
        for row in range(cell[0]-1,cell[0]+2):
            for col_idx in range(cell[1]-1,cell[1]+2):
                if any(hypot(east-old,north-past)<5.9 for old,past in grid.get((row,col_idx),())):
                    return
        if not can_plant(east,north):
            return
        grid.setdefault(cell,[]).append((east,north))
        index = rng.randrange(4) if rng.random()>(.24 if avenue else .09) else rng.randrange(4,6)
        obj = bpy.data.objects.new('行道树' if avenue else '园林乔木',templates[index])
        col.objects.link(obj)
        obj.location = (east,north,0)
        obj.rotation_euler.z = rng.random()*tau
        size = rng.uniform(.71,1.15) if avenue else rng.uniform(.62,1.43)
        obj.scale = (size,size,size*rng.uniform(.8,1.18))
    for start,end,margin in segments:
        angle = atan2(end[1]-start[1],end[0]-start[0])
        for idx in range(int(hypot(end[1]-start[1],end[0]-start[0])/8)):
            for side in (-1,1):
                plant(*moved(start,angle,idx*8+3,side*(margin+1.15)),True)
    for _ in range(4700):
        plant(rng.uniform(-431,181),rng.uniform(-230,474))


def build():
    platform()
    streets()
    plazas()
    gate()
    trees()
