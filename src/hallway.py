"""
[INPUT]: geometry 提供米制构件。classroom 装配课桌与灯。courtyards 传入墙段、标高和排字接口。
[OUTPUT]: finishes 登记色卡和课桌材质。外廊、门窗及地坪交给装配末段着色。
[POS]: 沿楼翼局部 X 排布。门的局部原点在铰链轴。外廊和教室共用楼板标高。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, sin, tau
from random import Random

import bpy
import classroom

from geometry import COLORS, Part, material, moved, rgba


PALETTE = {
    '廊·水磨石':'bcb9ad', '廊·墨石':'4b4e4d', '廊·铜条':'998568', '廊·釉面':'dfded5',
    '廊·榉木':'906143', '廊·门边':'654333', '廊·锁':'adafa8', '廊·拉丝钢':'969d9d',
    '廊·米帘':'d8c7a6', '廊·青帘':'a7b5b0', '廊·软木':'96704c', '廊·纸':'ede9d8',
    '廊·靛蓝':'37536b', '廊·青绿':'527d76', '廊·朱砂':'ae493e', '廊·姜黄':'d5a357',
}
BOOKS = ('廊·靛蓝','廊·朱砂','廊·青绿','廊·姜黄')
CASING = .546+.089/2-.56


def _surface(key, scale, axes, colors, gloss, relief):
    mat = material(key)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    coord = nodes.new('ShaderNodeTexCoord')
    coord.location = (-1180, 150)
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.location = (-970, 180)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = axes
    links.new(coord.outputs['Object'],stretch.inputs[0])
    fleck = nodes.new('ShaderNodeTexNoise')
    fleck.location = (-760, 200)
    fleck.inputs['Scale'].default_value = scale
    fleck.inputs['Detail'].default_value = 2.2
    fleck.inputs['Distortion'].default_value = .22
    links.new(stretch.outputs[0],fleck.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-470, 290)
    stops = ramp.color_ramp.elements
    for index, (at, swatch) in enumerate(colors):
        stop = stops[index] if index < 2 else stops.new(at)
        stop.position, stop.color = at, rgba(swatch)
    links.new(fleck.outputs['Fac'], ramp.inputs[0])
    links.new(ramp.outputs[0],shader.inputs['Base Color'])
    bumps = nodes.new('ShaderNodeBump')
    bumps.location = (-235,-280)
    bumps.inputs['Distance'].default_value = relief
    bumps.inputs['Strength'].default_value = .28
    links.new(fleck.outputs['Fac'],bumps.inputs['Height'])
    links.new(bumps.outputs[0],shader.inputs['Normal'])
    buff = nodes.new('ShaderNodeTexNoise')
    buff.location = (-760,-220)
    buff.inputs['Scale'].default_value = 2.2
    buff.inputs['Detail'].default_value = 4
    links.new(coord.outputs['Object'],buff.inputs['Vector'])
    wear = nodes.new('ShaderNodeMapRange')
    wear.location = (-475,-105)
    wear.inputs['From Min'].default_value = .25
    wear.inputs['From Max'].default_value = .75
    wear.inputs['To Min'].default_value, wear.inputs['To Max'].default_value = gloss
    links.new(buff.outputs['Fac'],wear.inputs['Value'])
    links.new(wear.outputs[0],shader.inputs['Roughness'])


def finishes():
    COLORS.update(PALETTE)
    classroom.finishes(_surface)
    for key, gloss, metal in (('廊·墨石',.27,0),('廊·铜条',.38,.76)):
        shader = material(key).node_tree.nodes.get('Principled BSDF')
        shader.inputs['Roughness'].default_value = gloss
        shader.inputs['Metallic'].default_value = metal


def flooring(part, base):
    # --- 相邻翼各自铺一个转角。墨石在转角内侧收口。 ---
    part.box(1.15,12.85,base,25.7,2.30,.009,'廊·水磨石')
    for across in (12.005,13.735):
        part.box(0,across,base+.009,23.4,.085,.001,'廊·墨石')
        part.box(0,across+(.084 if across<13 else -.084),base+.009,23.4,.012,.001,'廊·墨石')
    for index in range(21):
        part.box((index-10)*1.17,12.85,base+.009, .005,2.3,.0007,'廊·铜条')
    part.box(12.85,12.85,base+.009,2.3,.005,.0007,'廊·铜条')
    part.box(12.85,12.85,base+.009,.005,2.3,.0006,'廊·铜条')


def skirt(part, left, right, radius, base):
    span, center = right-left, (right+left)/2
    if span <= .002:
        raise ValueError(f'墙裙在门套间无净距：{left} 至 {right}')
    part.box(center,radius-.133,base+.009,span,.029,.101,'廊·墨石')
    part.box(center,radius-.123,base+.11,span,.012,.821,'院·踏步墙根')
    part.box(center,radius-.134,base+.93,span,.029,.018,'院·栏顶石')
    count = max(1,round(span/.6))
    width = span/count
    for index in range(count):
        for row in range(2):
            part.box(left+(index+.5)*width,radius-.132,base+.111+.41*row,width-.002,.013,.408,'廊·釉面')


def _leaf(part):
    # --- 观察窗四周的门芯与双面压条包住同一张净片。 ---
    for center, bottom, width, height in ((.495,.023,.99,1.316),(.495,1.762,.99,.398),
                                           (.115,1.339,.23,.423),(.875,1.339,.23,.423)):
        part.box(center,0,bottom,width,.052,height,'廊·榉木')
    part.face([(.23,0,1.339),(.76,0,1.339),(.76,0,1.762),(.23,0,1.762)],'院·净片玻璃')
    for side in (-1,1):
        front = side*.028
        for offset in (.229,.761):
            part.box(offset,front,1.32,.036,.018,.461,'廊·门边')
        for level in (1.322,1.745):
            part.box(.495,front,level,.497,.018,.034,'廊·门边')
        part.box(.495,side*.027,.035,.969,.003,.146,'廊·拉丝钢')
        part.box(.9,side*.029,.915,.047,.009,.144,'廊·锁')
        part.beam((.9,front,1.022),(.9,.083*side,1.022),.021,'廊·锁',12)
        part.beam((.9,.083*side,1.022),(.769,.083*side,1.022),.011,'廊·锁',12)
        part.beam((.9,front,.948),(.9,.038*side,.948),.012,'廊·门边',10)
    for height in (.22,1.06,1.83):
        part.disk(0,0,height,.011,.102,'廊·锁',12)


def door(part, center, radius, base, shut):
    for sign in (-1,1):
        part.box(center+sign*.529,radius,base,.062,.24,2.74,'廊·门边')
        part.box(center+sign*.546,radius-.128,base,.089,.028,2.755,'廊·榉木')
        part.box(center+sign*.49,radius+.084,base,.024,.024,2.17,'廊·门边')
    for height in (2.17,2.69):
        part.box(center,radius,base+height,1.12,.24,.067,'廊·门边')
        part.box(center,radius-.128,base+height,1.18,.026,.067,'廊·榉木')
    part.box(center,radius,base+2.23,.041,.093,.46,'廊·门边')
    part.box(center,radius,base,1.01,.272,.012,'廊·墨石')
    part.face([(center+along,radius,base+level) for along,level in
               ((-.5,2.23),(.5,2.23),(.5,2.69),(-.5,2.69))],'院·净片玻璃')
    name = '廊·玻璃门扇与五金'
    mesh = bpy.data.meshes.get(name)
    if mesh is None:
        leaf = Part(part.col,name)
        _leaf(leaf)
        obj = leaf.finish()
        obj.data.name = name
    else:
        obj = bpy.data.objects.new(name,mesh)
        part.col.objects.link(obj)
    obj.location = (*moved(part.xy,part.angle,center-.494,radius+.122),base)
    obj.rotation_euler.z = part.angle+(0 if shut else 1.24+.21*sin(center*5+base))


def _curtain(part, edge, side, base, length, color, phase):
    strips = max(12,round(length*24))
    folds = round(length*4.5)+2
    points, faces = [], []
    for row in range(4):
        ratio = row/3
        for step in range(strips+1):
            across = step/strips
            wave = tau*folds*across+.31*ratio+phase
            along = edge+side*across*length*(1+.06*ratio)
            depth = 22.57+(.055+.017*ratio)*sin(wave)-.05*ratio**2
            level = base+2.845-2.135*ratio+.018*ratio*cos(wave)
            points.append((along,depth,level))
            if row and step:
                last = len(points)-1
                faces.append((last-strips-2,last-strips-1,last,last-1))
    part.add(points,faces,color)


def furnish(part, center, base, seed, occupied, letters):
    rng = Random(seed)
    classroom.room(part,center,base,seed,occupied,letters)
    part.box(center,18.44,base,8.84,8.64,.009,'廊·水磨石')
    for sign in (-1,1):
        part.box(center+sign*4.39,18.44,base+.009,.042,8.64,.096,'廊·墨石')
        part.box(center-4.32,18.26+sign*2.278,base+1.035,.083,.045,1.56,'廊·锁')
    part.box(center-4.32,18.26,base+2.57,.083,4.6,.038,'廊·锁')
    part.box(center-4.289,17.73,base+1.066,.054,.146,.042,'院·座椅')
    for offset in (-.36,0,.35):
        part.box(center-3.54,18.26+offset,base+.009,.55,.026,1.014,'院·座椅')
    part.box(center-3.54,18.26,base+1.023,.649,.863,.049,'院·桌面')
    part.box(center-3.805,18.26,base+.16,.037,.708,.877,'院·座椅')
    curtain = rng.choice(('廊·米帘','廊·青帘'))
    for side in (-1,1):
        window = center+side*2.19
        part.box(window,22.57,base+2.846,3.61,.049,.044,'院·窗铝')
        for sign in (-1,1):
            length = rng.uniform(.28,1.48) if rng.random()<.53 else rng.uniform(.17,.38)
            _curtain(part,window-sign*1.675,sign,base,length,curtain,rng.random()*tau)
    part.box(center-4.313,18.26,base+1.032,.127,4.63,.034,'廊·拉丝钢')
    for row in range(4):
        for column in range(3):
            along, depth = center-2.31+row*1.5,15.92+column*2.44
            if rng.random()>.54:
                continue
            offset = depth+rng.uniform(-.44,.44)
            level = base+.772
            for _ in range(rng.randint(1,4)):
                yaw = rng.uniform(-.22,.22)
                thickness = rng.uniform(.011,.031)
                part.box(along,offset,level,.253,.18,thickness,'廊·纸',yaw)
                part.box(along,offset,level+thickness,.259,.185,.002,rng.choice(BOOKS),yaw)
                level += thickness+.002
            if rng.random()<.36:
                across = depth+(.51 if offset<depth else -.51)
                part.disk(along-.13,across,base+.772,.037,.187,'廊·青绿',10)
                part.disk(along-.13,across,base+.959,.038,.031,'廊·锁',10)


NOTICES = (
    ('午间读书会','廊·靛蓝',('每周三  十二点半','图书馆  阅览室','带上你喜欢的书','一起读一段故事')),
    ('本周值日','廊·朱砂',('周一  第一组','周二  第二组','周三  第三组','周四  第四组','周五  第五组')),
    ('校园写生','廊·青绿',('周五放学后','在花坛边集合','自备铅笔和画本')),
)


def _notice(part, center, height, design, letters):
    title, ink, lines = design
    def print_line(text, level, scale, color):
        point = moved(part.xy,part.angle,center,13.7915)
        letters(part.col,text,(*point,height+level),part.angle,len(text)*scale*1.08,scale,color)

    part.box(center,13.796,height,.246,.004,.364,'廊·纸')
    part.box(center,13.793,height+.26,.212,.002,.057,ink)
    print_line(title,.289,.029,'瓷白')
    for row, words in enumerate(lines):
        level = .221-.039*row
        print_line(words,level,.0165,ink)
        if len(lines)==5:
            part.box(center,13.793,height+level-.019,.191,.001,.0017,ink)
    if len(lines)==3:
        for offset, rise, shade in ((-.049,.111,'廊·青绿'),(.043,.089,'廊·靛蓝')):
            part.face([(center+offset+delta,13.792+offset*.004,height+level) for delta,level in
                       ((-.059,.028),(.059,.028),(0,rise))],shade)
        part.beam((center+.058,13.792,height+.104),(center+.058,13.794,height+.104),.017,'廊·姜黄',24)
    if len(lines)==4:
        for offset, shade in enumerate(BOOKS):
            part.box(center-.043+.026*offset,13.793,height+.027,.021,.001,.032+.009*(offset%3),shade)
    part.beam((center,13.781,height+.343),(center,13.796,height+.343),.008,'院·釉红',12)


def cabinet(part, center, base, index, letters):
    part.box(center,13.737,base+.01,.64,.241,.754,'廊·拉丝钢')
    part.box(center,13.607,base+.06,.574,.022,.667,'廊·门边')
    for side in (-1,1):
        part.box(center+.142*side,13.59,base+.066,.277,.021,.655,'院·釉红')
        part.box(center+.052*side,13.571,base+.355,.017,.028,.118,'廊·锁')
    part.box(center,13.846,base+1.285,1.002,.065,.726,'院·窗铝')
    part.box(center,13.808,base+1.313,.949,.019,.67,'廊·软木')
    rng = Random(index)
    for slot, offset in enumerate((+.31,0,-.31)):
        height = base+rng.uniform(1.39,1.477)
        _notice(part,center+offset,height,NOTICES[(slot+index)%3],letters)
