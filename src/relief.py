"""
[INPUT]: 本地 z15 DEM 和远山 z11 高程。
[OUTPUT]: build 构建校园地面和简化山脊。向校门提供落地高程。
[POS]: 仅替换沙盘底座。P06 留在原始参照层，不生成校外实体。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import bpy
import numpy as np
from geometry import ROOT, group, COLORS, material
import entrance


def ease(value):
    bounded = np.clip(value,0,1)
    return bounded**2*(3-2*bounded)


def sample_grid(east, north, data, grid_x, grid_y):
    pos_x = np.clip((east-grid_x[0])/(grid_x[1]-grid_x[0]),0,len(grid_x)-1.0001)
    pos_y = np.clip((north-grid_y[0])/(grid_y[1]-grid_y[0]),0,len(grid_y)-1.0001)
    left = pos_x.astype(int)
    bottom = pos_y.astype(int)
    across, rise = pos_x-left, pos_y-bottom
    lower = data[bottom,left]*(1-across)+data[bottom,left+1]*across
    upper = data[bottom+1,left]*(1-across)+data[bottom+1,left+1]*across
    return lower*(1-rise)+upper*rise


def terrain():
    edges = np.r_[np.arange(0, 504, 18), np.arange(504, 900, 45), np.arange(900, 15800, 270)]
    coords = np.r_[-edges[:0:-1], edges]
    east,north = np.meshgrid(coords,coords)
    distance = np.hypot(east,north)
    obj = ROOT/'survey/terrain.xyz'
    with obj.open(encoding='utf8') as stream:
        samples = np.array([line.split() for line in stream],float).reshape(97,121,3)[::-1]
    base = sample_grid(east,north,samples[:,:,2],samples[0,:,0],samples[:,0,1])
    outer = ROOT/'survey/hills.npz'
    if outer.exists():
        with np.load(outer) as data:
            distant = sample_grid(east,north,data['elevation'],data['east'],data['north'])
        blend = ease(np.maximum.reduce([(east-420)/100,(-east-620)/100,(north-510)/100,(-north-330)/100]))
        base = base*(1-blend)+distant*blend
    else:
        print('无校外高程，保留 z15 区域，外部以平场过渡。')
        base *= 1-ease((distance-510)/240)
    margin = np.maximum.reduce([east-216,-east-468,north-504,-north-288])
    height = base*ease(margin/90)
    count = len(coords)
    lower = np.arange(count**2,dtype=np.int32).reshape(count,count)[:-1,:-1].ravel()
    mesh = bpy.data.meshes.new('秀山高程 | z15 + 外围地形')
    mesh.from_pydata(np.stack([east,north,height],axis=-1).reshape(-1,3).tolist(),[],
                     np.stack([lower,lower+1,lower+count+1,lower+count],axis=1).tolist())
    for key in ('草地','山林'):
        mesh.materials.append(material(key))
    shading = (distance>990).astype(np.int32)
    mesh.polygons.foreach_set('material_index',shading[:-1,:-1].ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.update()
    ground = bpy.data.objects.new('秀山 · 连续实测地形与校内整平',mesh)
    group('09 实景环境').objects.link(ground)

    def ground_level(east,north):
        column = np.clip(np.searchsorted(coords,east)-1,0,count-2)
        row = np.clip(np.searchsorted(coords,north)-1,0,count-2)
        across = (east-coords[column])/(coords[column+1]-coords[column])
        along = (north-coords[row])/(coords[row+1]-coords[row])
        low = height[row,column]*(1-across)+height[row,column+1]*across
        high = height[row+1,column]*(1-across)+height[row+1,column+1]*across
        return float(low*(1-along)+high*along)

    return ground_level


def build():
    COLORS['山林'] = '405d41'
    for obj in list(bpy.data.objects):
        if obj.name.endswith(('分层基座','摄影背景','沿江步道和梅江')):
            bpy.data.objects.remove(obj,do_unlink=True)
    for collection in list(bpy.data.collections):
        if collection.get('清单编号') == 'P06' and not collection.objects:
            bpy.data.collections.remove(collection)
    grade = terrain()
    entrance.build(grade)
