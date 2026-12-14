"""
[INPUT]: 读取 geometry 的网格构件及 architecture 的拱壳和楼体。
[OUTPUT]: build 生成运动场、穹顶、风雨球馆和室外球场。
[POS]: 以第一道测量线定跑道长度。跑道、看台和环路共享直道端点。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import pi, tau, sin, cos, radians
from geometry import Part, site, arc, pairs, sign
from architecture import barrel, block

FIELD = (-91,255)
HALF = (400-tau*36.8)/4


def stadium(radius):
    return (arc(radius,0,pi,64,(0,HALF))+arc(radius,pi,tau,64,(0,-HALF))+[(radius,HALF)])


def track():
    col = site('S01')
    part = Part(col,'八道跑道与检录区',FIELD)
    part.prism(stadium(80)[:-1],-.02,.09,'石材')
    part.strip(stadium(87),stadium(79),.09,'路面')
    for radius in (79.6,86.4):
        part.strip(stadium(radius+.12),stadium(radius-.12),.1,'标线')
    part.prism(stadium(55.5)[:-1],.07,.04,'深绿')
    part.prism(stadium(46.26)[:-1],.11,.025,'胶面')
    for idx in range(9):
        radius = 36.50+1.22*idx
        part.strip(stadium(radius+.063),stadium(radius-.063),.154,'标线')
    for side in (-1,1):
        part.box(side*41.38,side*HALF,.15,9.75,.15,.01,'标线')
        for idx in range(8):
            part.box(side*(37.11+idx*1.22),side*(HALF-3-idx*2.5),.15,1.2,.19,.01,'标线')
    part.finish()
    pitch = Part(col,'足球场标线和球门',FIELD)
    for idx in range(16):
        pitch.box(0,(idx-7.5)*6.65,.14,66.6,6.65,.042,'草纹' if idx%2 else '绿茵')
    pitch.band(0,0,.2,9.15,.19,'标线')
    pitch.disk(0,0,.186,.26,.02,'标线')
    pitch.box(0,0,.19,65,.18,.02,'标线')
    for side in (-1,1):
        pitch.box(0,52*side,.19,65,.18,.02,'标线')
        pitch.box(32.5*side,0,.19,.18,104,.02,'标线')
        for depth,width in ((16.5,40.32),(5.5,18.32)):
            pitch.box(0,(52-depth)*side,.19,width,.18,.02,'标线')
            for flank in (-1,1):
                pitch.box(flank*width/2,(52-depth/2)*side,.19,.18,depth,.02,'标线')
        pitch.disk(0,side*41,.19,.21,.025,'标线')
        pitch.band(0,side*41,.21,9.15,.18,'标线',side*radians(-143),side*radians(-37),28)
        pitch.box(0,side*52,2.58,7.46,.16,.16,'标线')
        for flank in (-1,1):
            pitch.box(3.66*flank,side*52,.19,.16,.16,2.52,'标线')
            pitch.beam((3.66*flank,side*52,2.65),(3.66*flank,side*54,.2),.07,'标线')
        for idx in range(20):
            pitch.beam((idx*.375-3.56,side*52,2.6),(idx*.375-3.56,side*54,.2),.018,'标线',4)
    pitch.finish()


def stands():
    col = site('S01')
    part = Part(col,'环形分色看台',FIELD)
    colors = ['座蓝','座黄','座绿','座黄','座蓝','座绿']
    for sector in range(32):
        def point(radius,frac):
            if sector<20:
                angle = (sector+frac)*pi/10
                return (cos(angle)*radius,sin(angle)*radius+(HALF if sector<10 else -HALF))
            side = 1 if sector<26 else -1
            return (side*radius,side*HALF*(((sector-20)%6+frac)/3-1))
        key = colors[sector%6]
        for row in range(19):
            radius,level = 56+row*.95,1.25+row*.49
            part.prism([point(radius+.95,0),point(radius+.95,1),point(radius,1),point(radius,0)],0,level,'银灰')
            if row!=9 and not (sector in (4,5,14,15) and row>11):
                part.prism([point(radius+.78,.058),point(radius+.78,.942),point(radius+.17,.942),point(radius+.17,.058)],level,.36,key)
                part.line(point(radius+.76,.058),point(radius+.76,.942),level+.33,.12,.32,key)
        part.line(point(74.3,0),point(74.3,1),9.85,1.7,1.1,'瓷白',.1)
        part.line(point(74.7,0),point(74.7,1),1,1.12,7.9,'幕墙')
        for frac in (.06,.37,.69):
            part.box(*point(75,frac),0,1.18,1.18,10.85,'檐线')
    part.finish()
    lights = Part(col,'四角高杆灯及大屏',FIELD)
    for side in (-1,1):
        for flank in (-1,1):
            east,north = side*64,flank*83
            lights.disk(east,north,0,.52,34,'银灰',12)
            lights.box(east,north,33,1,8,4.6,'铁')
            for row in range(3):
                for idx in range(6):
                    lights.box(east-side*.6,north+1.27*(idx-2.5),33.3+row*1.42,.39,1.04,1.09,'标线')
        lights.box(72,side*8,6,.92,.92,8,'铁')
    lights.box(72,0,12,1.08,23,9.6,'银灰')
    lights.box(71.42,0,12.4,.22,22.2,8.8,'屏')
    for idx in range(3):
        lights.disk(53,idx*4-4,.1,.13,15-abs(idx-1),'铝',8)
    lights.finish()
    sign(col,'秀山高级中学',(-19.8,255,16.9),18,2.3,'金字',-pi/2)
    canopy = Part(site('S01b'),'西看台悬挑钢构',(-158,255))
    for idx in range(17):
        along = (idx-8)*7.2
        canopy.beam((-11,along,0),(-9,along,17),.43,'瓷白')
        canopy.beam((-12,along,18.5),(14,along,20),.2,'银灰')
        canopy.beam((-12,along,15.2),(14,along,19.7),.22,'瓷白')
        for step in range(8):
            across = -12+step*3.25
            canopy.beam((across,along,15.2+step*.5625),(across+3.25,along,18.5+(step+1)*.1875),.11,'瓷白')
    for idx in range(26):
        canopy.box(idx-11.5,0,18.55+idx*1.5/26,1.02,116.5,.24,'瓷白')
    canopy.finish()


def dome():
    col = site('S02')
    center = (6,430)
    base = Part(col,'环廊和玻璃鼓座',center)
    base.disk(0,0,0,49,.11,'石材',96)
    base.disk(0,0,.11,42,6.9,'幕墙',96)
    for idx in range(96):
        angle = idx*tau/96
        base.box(42*cos(angle),42*sin(angle),.1,.45,.64,7,'瓷白',angle)
    for idx in range(5):
        base.disk(0,0,idx*1.6+.45,42.46,.24,'檐线',96)
    base.finish()
    shell = Part(col,'放射纹网壳',center)
    def point(sector,row):
        angle = sector*tau/96
        radius = 42.55*cos(row*pi/40)
        return (radius*cos(angle),radius*sin(angle),7.05+19*sin(row*pi/40))
    for sector in range(96):
        for row in range(19):
            key = '屋面' if 4<=row<=15 and abs(sector%12-5.5)<(row-3)*.425 else '瓷白'
            left, right = point(sector,row), point(sector+1,row)
            shell.face([left,right,point(sector+1,row+1),point(sector,row+1)],key)
            if sector%2==0:
                shell.beam(left,point(sector,row+1),.075,'银灰',5)
            if row%4==0:
                shell.beam(left,right,.075,'铝',5)
    shell.disk(0,0,25.93,3.51,.22,'幕墙')
    shell.finish()


def court(part,east,north):
    part.box(east,north,.13,16,29,.03,'球场')
    part.band(east,north,.19,1.8,.12,'标线')
    part.box(east,north,.16,15,.1,.02,'标线')
    for side in (-1,1):
        part.box(east+side*7.5,north,.16,.11,28,.02,'标线')
        part.box(east,north+side*14,.16,15,.11,.02,'标线')
        part.box(east,north+side*11,.16,4.9,5.8,.015,'橡胶')
        part.band(east,north+side*8.2,.18,1.8,.11,'标线')
        part.band(east,north+side*12.5,.185,6.75,.1,'标线',-side*pi,0,40)
        part.box(east,north+side*14.6,.14,.18,.18,3.28,'深绿')
        part.box(east,north+side*13.7,3.26,.16,2,.16,'深绿')
        part.box(east,north+side*12.74,2.95,1.8,.12,1.08,'标线')
        part.band(east,north+side*12.4,3.07,.26,.065,'红字',count=14)


def gyms():
    col = site('S03')
    center = (40,210)
    part = Part(col,'风雨球馆和防风格栅',center)
    part.box(0,0,0,68,56,.13,'胶面')
    for idx in (-1,0,1):
        barrel(col,(40+idx*22.7,210),0,22.7,57,9,3.4,'黑拱')
        court(part,idx*22.7,0)
    for side in (-1,1):
        for idx in range(35):
            part.box(idx*2-34,28*side,0,.22,.31,9.1,'铁')
        for idx in range(29):
            part.box(side*34,idx*2-28,0,.31,.22,9.1,'铁')
        for idx in range(27):
            part.box(side*34,0,1.1+idx*.29,.18,56,.22,'深绿')
            part.box(0,side*28,1.1+idx*.29,68,.18,.22,'深绿')
    part.finish()
    block(site('S04'),(40,305),pi/2,62,23,2,4.6,'辅助体育馆')
    for code,center,columns,rows in [('S06',(-204,-56),2,2),('S07',(-214,163),2,3)]:
        part = Part(site(code),'室外球场群',center)
        part.box(0,0,0,columns*19+2,rows*32+2,.13,'橡胶')
        for idx in range(columns):
            for row in range(rows):
                court(part,(idx-(columns-1)/2)*19,(row-(rows-1)/2)*32)
        for side in (-1,1):
            for idx in range(rows*8+1):
                part.box(side*(columns*9.5+1),idx*4-rows*16,0,.13,.13,4,'铁')
            for level in range(10):
                part.box(side*(columns*9.5+1),0,level*.4, .1,rows*32,.045,'深绿')
        part.finish()
    pool = Part(site('S05'),'景观水庭',(-153,429))
    pool.box(0,0,0,36,64,.51,'路沿')
    pool.box(0,0,.5,30,56,.11,'池水')
    for offset in (-14,14):
        pool.disk(0,offset,.6,5,.27,'石材')
        pool.disk(0,offset,.85,4.6,.24,'绿篱')
    pool.finish(.13)


def build():
    track()
    stands()
    dome()
    gyms()
