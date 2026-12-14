"""
[INPUT]: valley.npz 土地分类、relief 提供的米制地面高程和 geometry 构件。
[OUTPUT]: build 按地块生成低层街坊、高层组团和沿坡林冠。避开双岸水域。
[POS]: district 负责近景。这里的楼高和轮廓是统计估计，不是单栋测绘。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, sin, tau, hypot
from pathlib import Path
from random import Random

import numpy as np
import district
from geometry import COLORS, Part, group, moved


def plots():
    with np.load(Path(__file__).resolve().parents[1]/'survey/valley.npz') as data:
        east, north, cover = data['east'], data['north'], data['cover']
    rng = np.random.default_rng(202107)
    dx, dy = east[1]-east[0], north[1]-north[0]
    for code, spacing, radius in ((50, 43, 5900), (10, 25, 3100)):
        grid = np.arange(-radius, radius, spacing)
        across, along = np.meshgrid(grid, grid)
        across = across + rng.uniform(-.34,.34,across.shape)*spacing
        along = along + rng.uniform(-.34,.34,along.shape)*spacing
        distance = np.hypot(across,along)
        outer = ((across < -670) | (across > 500) | (along > 785) | (along < -373))
        if code == 10:
            outer |= (along > 584) & (across < 145)
        keep = outer & (distance < radius) & (rng.random(distance.shape) < 1.19-distance/radius*.75)
        across, along = across[keep], along[keep]
        column = np.rint((across-east[0])/dx).astype(int)
        row = np.rint((along-north[0])/dy).astype(int)
        neighbors = np.array([cover[row+rise,column+run] for rise in range(-2,3) for run in range(-2,3)])
        density = (neighbors == code).mean(axis=0)
        valid = (cover[row,column] == code) & (density >= (.52 if code == 50 else .36)) & ~(neighbors == 80).any(axis=0)
        for values in zip(across[valid],along[valid],density[valid]):
            yield code, *map(float,values)


def building(part, rng, center, angle, level, density, radius, block):
    tall = density >= .76 and block > .947 and radius > 11 and level < 32
    floors = rng.randint(12,18) if tall else rng.randint(2, 5 if density > .7 else 3)
    length = radius * 1.64
    depth = radius * rng.uniform(.72,1.1)
    height = floors * 3.12
    wall = rng.choice(('谷·石灰','谷·石灰','谷·水泥','谷·米灰'))
    roof = rng.choice(('谷·瓦灰','谷·红瓦','谷·水泥','谷·蓝灰'))
    part.box(*center,level-6,length,depth,height+6,wall,angle)
    part.box(*center,level+height,length+.56,depth+.56,.57,roof,angle)
    if radius > 10:
        part.box(*moved(center,angle,-length*.21,0),level+height+.57,5,4,2.65,wall,angle)
    for side in (-1,1):
        outline = moved(center,angle,0,side*(depth/2+.06))
        for floor in range(floors):
            bottom = level+floor*3.12+.89
            left = moved(outline,angle,-side*length*.42,0)
            right = moved(outline,angle,side*length*.42,0)
            part.face([(*right,bottom),(*left,bottom),(*left,bottom+1.48),(*right,bottom+1.48)],'谷·窗')
        if tall or abs(center[0])+abs(center[1]) < 2300:
            for offset in (-.3,-.1,.1,.3):
                part.box(*moved(outline,angle,length*offset,0),level,.95,.52,height,wall,angle)
    return tall


def crown_mesh(part, rng, center, level, radius):
    count = 9
    points = []
    for index in range(count):
        azimuth = tau*(index+rng.uniform(-.21,.21))/count
        extent = radius*rng.uniform(.74,1.16)
        points.append((center[0]+extent*cos(azimuth),center[1]+extent*sin(azimuth)))
    lower = [(*point,level-5) for point in points]
    crown = [(*point,level+rng.uniform(1.2,5.8)) for point in points]
    peak = (center[0]+rng.uniform(-2,2),center[1]+rng.uniform(-2,2),level+rng.uniform(6,10))
    faces = [tuple(reversed(range(count)))]
    for index in range(count):
        after = (index+1)%count
        faces.extend([(index,after,after+count,index+count),(index+count,after+count,2*count)])
    part.add(lower+crown+[peak],faces,rng.choice(('山林','谷·林荫','谷·阔叶')))


def grove(part, rng, center, grade, radius):
    for index in range(6 if hypot(*center)<1600 else 3):
        angle = index*tau/5 + rng.uniform(-.4,.4)
        position = moved(center,angle,radius*rng.uniform(.33,.66),0) if index else center
        crown_mesh(part,rng,position,grade(*position),radius*rng.uniform(.32,.62))


def build(grade,banks):
    COLORS.update({'谷·石灰':'b5b8b3','谷·水泥':'8b9398','谷·米灰':'b1a99b',
                   '谷·红瓦':'825554','谷·瓦灰':'626e79','谷·蓝灰':'5f778a',
                   '谷·窗':'475563','谷·林荫':'263f31','谷·阔叶':'374f2e'})
    collection = group('12 谷地 | 地类估算')
    collection['数据'] = 'ESA WorldCover 2021 v200，地类仅用于分区，楼体非实测'
    rng = Random(3461)
    town = Part(collection,'统计街坊')
    trees = Part(collection,'林缘冠层')
    occupied = {}
    totals = {50:0,10:0}
    towers = 0
    for code,east,north,density in plots():
        center = (east,north)
        radius = rng.uniform(9,18) if code == 50 else rng.uniform(12,22)
        if -385 <= north <= 780:
            west,other = banks(north)
            if west-18-radius < east < other+radius+8:
                continue
        if 580 < north < 790 and -670 < east < 500:
            if any(hypot(east-left,north-back) < radius+hypot(length,depth)/2
                   for left,back,length,depth,*_ in district.NORTH):
                continue
        key = int(east//50),int(north//50)
        neighbors = (item for across in range(key[0]-1,key[0]+2) for along in range(key[1]-1,key[1]+2)
                     for item in occupied.get((across,along),()))
        if any(hypot(east-left,north-back) < (radius+other)*(.55 if code==other_code==10 else 1)+1
               for left,back,other,other_code in neighbors):
            continue
        level = grade(east,north)
        if code == 50:
            if level > 80 or abs(grade(east+radius,north)-level) > 4 or abs(grade(east,north+radius)-level) > 4:
                continue
            block = Random(71813*int(east//194)+int(north//169))
            angle = .25*sin(east/372+north/284)+rng.uniform(-.035,.035)+block.choice((0,0,tau/4))
            towers += building(town,rng,center,angle,level,density,radius,block.random())
        else:
            grove(trees,rng,center,grade,radius)
        occupied.setdefault(key,[]).append((east,north,radius,code))
        totals[code] += 1
    for part,code in ((town,50),(trees,10)):
        obj = part.finish(smooth=code==10)
        obj['估算组数'] = totals[code]
    print('VALLEY:',totals,'towers:',towers,flush=True)
