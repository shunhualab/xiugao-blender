"""
[INPUT]: east_plan 提供院心与交线。geometry 提供构件。hallway 做内装。rooftops 提供屋面。
[OUTPUT]: build() 建教学楼、南北柱廊和接道。为公告提供网格字形。P01_VIEW 跟随 E 区院心。
[POS]: 按 P01、CX09 分配实体与饰面槽。瓷砖和净片玻璃由装配末段着色。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import cos, pi, sin, tau
from random import Random

import bpy

from east_plan import COURTS, SHARED_END, at_e
from geometry import COLORS, Part, font, material, moved, site
import hallway
import rooftops


P01_VIEW = (at_e(-9.72,-8.62,1.77), at_e(0,0,3.72), 24.5)
FLOOR = .32
LEVEL = 3.6
EAVE = FLOOR + LEVEL * 4
COURT = 11.7
CORRIDOR = 14.0
OUTER = 22.88
SOIL = .68
TILE = '院·外廊黄瓷'
WHITE_TILE = '院·檐口白瓷'
LOW_TILE = '院·滴水带黄瓷'
GLASS = '院·净片玻璃'
STONE = ('院·浅地砖', '院·暖地砖', '院·灰地砖', '院·旧地砖')
PALETTE = {
    TILE: 'e7d59e', WHITE_TILE: 'c9d1de', '院·暗红管': '65312b', '院·砂缝': '595550',
    '院·土层': '604633', '院·釉红': 'b43840', '院·亚光漆': 'ece6db',
    '院·座椅': '836650', '院·桌面': 'cba980', '院·班牌': '223453', '院·黑板': '20403b',
    '院·浅地砖': 'b4b1aa', '院·暖地砖': 'bdb9b1', '院·灰地砖': 'aba9a5', '院·旧地砖': 'a5a4a0',
    GLASS: '637576', LOW_TILE: 'cab98f', '院·窗铝': 'b6b8ae', '院·密封条': '474439',
    '院·栏顶石': 'cdcabe', '院·踏步墙根': '78746b', '院·窗栅': '626760',
    '院·花池条瓷': 'd9d4c5', '院·花池压顶': 'c6bfae',
}

# --- P01 可辨文字按所在楼层排列；背面仅采用 CX09 中可辨的文字。 ---
TEXT = (
    (None, '有了热爱，所有征服挑战、解决困难的过程都变得十分有趣。—— 谢军',
     '敦厚忠信，能攻吾过者，益友也；其谄媚轻薄，傲慢亵狎，导人为恶者，损友也。—— 朱熹',
     '不深思则不能造于道。不深思而得者，其得易失。—— 曾国藩'),
    ('读书无疑者，须教有疑。有疑者，却要无疑。到这里方是长进。—— 朱熹',
     '怎么过这一天，就会怎么过这一生。—— 松浦弥太郎',
     '夫千里之行，始于足下，苟自强不息，亦何远而不届哉？—— 白居易',
     '人须在事上磨，方能立得住，方能静亦定，动亦定。—— 王阳明'),
    (None, '不贪一时轻松过，要惜少年读书时。方法对路肯深耕，收获自会满行囊。', None,
     '教海声声传道义，同窗岁岁共求知。勤思善问寻方法，劳逸结合身心怡。'),
    (None, None, None, None),
)


def _letters(col, words, position, angle, width, height, key='瓷白'):
    name = f'院字·{width:.4f}·{height:.4f}·{key}·{words[:10]}'
    mesh = bpy.data.meshes.get(name)
    if mesh is None:
        curve = bpy.data.curves.new(name, 'FONT')
        curve.body, curve.font = words, font()
        curve.align_x = curve.align_y = 'CENTER'
        curve.resolution_u = 2
        curve.space_character = max(1, width*.86/(height*len(words))) if width > 8 else 1
        curve.extrude = 0 if height < .04 else .003
        holder = bpy.data.objects.new(name, curve)
        col.objects.link(holder)
        mesh = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.name = name
        bpy.data.objects.remove(holder, do_unlink=True)
        bpy.data.curves.remove(curve)
        mesh.materials.append(material(key))
        for axis, target in enumerate((width, height)):
            coords = [vert.co[axis] for vert in mesh.vertices]
            midpoint = (min(coords)+max(coords))/2
            scale = target/(max(coords)-min(coords))
            for vert in mesh.vertices:
                vert.co[axis] = (vert.co[axis]-midpoint)*scale
    obj = bpy.data.objects.new(col.name[:3] + ' · ' + words, mesh)
    col.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (pi/2, 0, angle)


def _pane(part, center, depth, bottom, width, height):
    left, right = center-width/2, center+width/2
    part.face([(left, depth, bottom), (right, depth, bottom),
               (right, depth, bottom+height), (left, depth, bottom+height)], GLASS)


def _frame(part, along, radius, floor, span, low, high, outside, open_window):
    side = 1 if outside else -1
    bottom = floor+low
    depth = radius+side*.04
    panes = 3 if outside else 2
    for offset in (-1, 1):
        part.box(along+offset*(span/2-.031), depth, bottom, .062, .107, high-low, '院·窗铝')
    for level in (bottom, floor+high-.052):
        part.box(along, depth, level, span, .112, .052, '院·窗铝')
    stride = (span-.094)/panes
    shift = stride*(.41+.42*abs(sin(along+floor))) if open_window else 0
    for idx in range(panes):
        left = along-span/2+.047+idx*stride+(shift if idx==0 else 0)
        track = depth+.022*(-1 if idx%2 else 1)
        _pane(part, left+stride/2, track, bottom+.042, stride, high-low-.084)
        for edge in (left, left+stride):
            part.box(edge, track, bottom+.043, .034, .038, high-low-.086, '院·窗铝')
        if idx == 0:
            part.box(left+stride-.039, track+side*.032, bottom+.34, .025, .036, .142, '院·密封条')
    if outside:
        part.box(along, depth, floor+high-.42, span, .124, .056, '院·窗铝')
    part.box(along, radius+side*.082, bottom-.055, span+.14, .35, .06, '银灰')


def _facade(part, radius, base, openings, outside=False, short_end=False):
    last = -22.76 if outside else -14.12
    trim_start = last
    bound = 14 if short_end else -last
    key = '米黄砖' if outside else '院·亚光漆'
    for center, width, style, open_sash in sorted(openings):
        left, right = center-width/2, center+width/2
        if left < last-.001 or right > bound+.001:
            raise ValueError(f'开口不在分段墙内: {center} {last} {width}')
        if left > last+.001:
            part.box((last+left)/2, radius, base, left-last, .24, 3.38, key)
            if not outside:
                trim_end = left-hallway.CASING if style == '门' else left
                hallway.skirt(part, trim_start, trim_end, radius, base)
        if style in ('窗', '栅窗'):
            sill = .89 if outside else 1.055
            part.box(center, radius, base, width, .24, sill, key)
            top = 2.76 if outside else 2.51
            if not outside:
                part.box(center, radius, base+top, width, .24, 2.76-top, key)
                hallway.skirt(part, left, right, radius, base)
            _frame(part, center, radius, base, width, sill, top, outside, open_sash)
            if style == '栅窗':
                for bar in range(-4, 5):
                    part.box(center+bar*.14, radius-.144, base+sill, .026, .039, top-sill, '院·窗栅')
        elif style == '门':
            hallway.door(part, center, radius, base, not open_sash)
        part.box(center, radius, base+2.76, width, .24, .62, key)
        last = right
        trim_start = right+hallway.CASING if style == '门' else right
    part.box((last+bound)/2, radius, base, bound-last, .24, 3.38, key)
    if not outside:
        hallway.skirt(part, trim_start, bound, radius, base)


def _passage(letter, wing):
    if wing == 0 and letter in ('D','M'):
        return 18.5
    if (letter, wing) in (('A', 1), ('B', 3)):
        return {'A': 6, 'B': 18}[letter]
    if (letter, wing) in (('B', 1), ('D', 3)):
        return 10 if letter == 'B' else -10
    return None


def _wall_set(col, xy, angle, wing, letter):
    walls = Part(col, '实墙与窗框', xy, angle)
    interior = Part(col, '分室及设备', xy, angle)
    opening = _passage(letter, wing)
    short_end = letter in ('M','E') and wing == 2
    sashes = Random(100*ord(letter)+wing)
    for floor in range(4):
        base = FLOOR+floor*LEVEL
        inner, outer = [], []
        path = 0 if wing == 2 and floor == 0 else opening
        landing = {'B': -1, 'D': 1, 'M': 1}.get(letter) if wing==0 else None
        for idx, center in enumerate((-9, 0, 9)):
            for sign in (-1, 1):
                inner.append((center+sign*3.39, 1.12, '门', sashes.random() < .39))
                if wing!=0:
                    inner.append((center+sign*1.38, 1.66, '窗', sashes.random() < .37))
                outer.append((center+sign*2.19, 3.16, '窗', sashes.random() < .43))
            if wing==0 and idx==2:
                inner.append((center, 1.34, '栅窗', False))
            if (path is not None and abs(path-center) < 5) or (landing and center*landing>0):
                continue
            interior.box(center-2.51, 13.851, base+1.96, .37, .058, .229, '院·班牌')
            number = str((floor+1)*100+wing*3+idx+1)
            _letters(col, number, (*moved(xy, angle, center-2.51, 13.818), base+2.073), angle, .233, .108)
            occupied = letter=='E' and number in ('102','104','106','107','109','205')
            hallway.furnish(interior, center, base, ord(letter)*1000+int(number), occupied, _letters)
            interior.box(center-4.38, 18.26, base+1.06, .082, 4.52, 1.51, '院·黑板')
        for sign in (-1, 1):
            if sign < 0 or not short_end:
                outer.append((sign*18, 2.64, '窗', False))
            if path is None or abs(path-sign*4.5) > 1.38:
                interior.box(sign*4.5, 18.44, base, .167, 8.65, 3.38, '骨白')
            if short_end and sign>0:
                interior.box(13.88,18.44,base,.24,8.88,3.38,'米黄砖')
            elif sign == landing:
                interior.box(sign*13.5, 21.07, base, .184, 3.38, 3.38, '骨白')
            else:
                interior.box(sign*13.5, 19.69, base, .184, 6.14, 3.38, '骨白')
        if landing:
            inner = [item for item in inner if abs(item[0]-landing*9)>item[1]/2+1.3]
            inner.append((9*landing, 2.56, '通行', True))
        if path is not None:
            for openings in ([inner, outer] if abs(path)<12 else [outer]):
                openings[:] = [item for item in openings if abs(item[0]-path) > item[1]/2+1.31]
                openings.append((path, 2.56, '通行', True))
            if abs(path)<12:
                for sign in (-1, 1):
                    interior.box(path+sign*1.36, 18.44, base, .16, 8.66, 3.38, '院·亚光漆')
        _facade(walls, CORRIDOR, base, inner)
        station = -4.5
        if all(abs(center-station) > width/2+.501+hallway.CASING for center,width,*_ in inner):
            hallway.cabinet(interior, station, base, ord(letter)*100+wing*4+floor, _letters)
        _facade(walls, OUTER, base, outer, True, short_end)
        end = 14 if short_end else 23
        walls.box((end-23)/2, 22.94, base+3.38, end+23, .32, .22, '檐线')
        for offset in (-22.885, end-.115):
            walls.box(offset, 22.88, base, .25, .24, 3.38, '檐线')
        for along in (-9, 0, 9):
            if path is not None and abs(path-along)<1.8:
                continue
            walls.box(along, 23.27, base+.21, .95, .51, .53, '银灰')
            for slot in range(5):
                walls.box(along, 23.534, base+.29+slot*.08, .72, .038, .028, '檐底')
    walls.finish()
    interior.finish()


def _gallery(col, xy, angle, wing, open_side=False):
    parapet = Part(col, '悬挑廊板和瓷砖栏墙', xy, angle)
    pipe = Part(col, '管线吊架和照明', xy, angle)
    for floor in range(5):
        base = FLOOR+LEVEL*floor
        outer = CORRIDOR if open_side else 23
        parapet.box(0, (COURT+outer)/2, base-.22, 2*COURT, outer-COURT, .22, '院·亚光漆')
        parapet.box(12.85, 12.85, base-.22, 2.3, 2.3, .22, '院·亚光漆')
        for side in (() if open_side else (-1, 1)):
            parapet.box(side*12.85, 18.5, base-.22, 2.3, 9, .22, '院·亚光漆')
        height = .83 if not floor else 1.04
        facing = WHITE_TILE if floor == 4 else TILE
        if open_side and floor==0:
            sections = [(-4.12, 15.16), (9.06, 5.28)]
        elif wing==2 and floor==0:
            sections = [(-6.48, 10.4), (6.48, 10.4)]
        else:
            sections = [(0, 23.4)]
        for center,width in sections:
            parapet.box(center, 11.742, base-.29, width, .278, height+.29, facing)
            if 0 < floor < 4:
                parapet.box(center, 11.591, base-.292, width, .027, .478, LOW_TILE)
                parapet.box(center, 11.604, base-.313, width, .076, .027, '院·踏步墙根')
            count = max(1, round(width/1.18))
            parapet.box(center, 11.74, base+height, width, .321, .042, '院·砂缝')
            for slab in range(count):
                along = center-width/2+(slab+.5)*width/count
                parapet.box(along, 11.74, base+height+.008, width/count-.006, .33, .058, '院·栏顶石')
            if floor == 0:
                parapet.box(center, 11.736, .16, width, .296, .18, '檐底')
        if floor == 4:
            break
        hallway.flooring(parapet, base)
        for offset in range(-10, 11, 4):
            parapet.box(offset, 12.89, base+3.107, .2, 2.25, .27, '院·亚光漆')
            pipe.disk(offset+.92, 12.71, base+3.316, .145, .075, '檐线', 12)
            pipe.disk(offset+.92, 12.71, base+3.30, .115, .032, '瓷白', 12)
            pipe.box(offset-.27, 13.55, base+2.964, .038, .039, .42, '铁')
            pipe.box(offset-.27, 13.58, base+2.964, .055, .5, .046, '铁')
        pipe.beam((-13.55, 13.55, base+3.043), (13.55, 13.55, base+3.043), .054, '院·暗红管')
        pipe.beam((-13.69, 13.7, base+3.015), (13.69, 13.7, base+3.015), .043, '银灰')
        pipe.disk(4.51, 13.717, base, .068, LEVEL, '院·暗红管', 10)
        pipe.disk(11.53, 11.53, base, .083, LEVEL, '骨白', 12)
        pipe.disk(11.53, 11.53, base+.84, .102, .066, '银灰', 12)
        words = TEXT[wing][floor]
        if words:
            level = base+(.56 if floor else .39)
            parapet.box(0, 11.57, level-.262, 19.8, .044, .524, '院·釉红')
            _letters(col, words, (*moved(xy, angle, 0, 11.54), level), angle, 18.63, .309)
    parapet.finish()
    pipe.finish()


def _stairs(col, xy, direction, letter):
    center = (xy[0]+18.5*direction, xy[1]+18.5)
    steps = Part(col, '转角双跑楼梯与扶手', center)
    steps.box(0, 0, FLOOR-.22, 9, 9, .22, '石材')
    for floor in range(4):
        base = FLOOR+floor*LEVEL
        for sign in (-1, 1):
            steps.box(sign*3.15, 0, base+LEVEL-.22, 2.7, 9, .22, '石材')
            steps.box(0, sign*3.075, base+LEVEL-.22, 3.6, 2.85, .22, '石材')
        steps.box(0, 2.4, base+1.58, 3.6, 1.5, .22, '石材')
        for run, sign in enumerate((1, -1)):
            start = base+run*1.8
            for idx in range(11):
                level = start+1.8*(idx+1)/11
                cross = sign*(-1.5+.3*idx)
                steps.box(-sign*.9, cross, level-.205, 1.8, .3, .205, '石材')
                steps.box(-sign*.9, cross-sign*.132, level-.002, 1.77, .025, .004, '银灰')
                if idx%2==0:
                    steps.disk(-sign*.08, cross, level, .027, .9, '铁', 6)
            steps.beam((-sign*.08, -sign*1.5, start+1.06),
                       (-sign*.08, sign*1.5, start+2.7), .042, '铝')
    steps.finish()
    tower = Part(col, '攒尖楼梯塔', center)
    tower.box(0, 0, EAVE, 9, 9, 1.96, '米黄砖')
    tower.box(0, 0, EAVE+1.93, 9.47, 9.47, .175, '檐线')
    peak = (0, 0, EAVE+4.55)
    for idx in range(4):
        turn = idx*pi/2
        left, right = [(*moved((0, 0), turn, sep, -4.87), EAVE+2.12) for sep in (-4.87, 4.87)]
        tower.face([left, right, peak], '琉璃')
        tower.beam(left, peak, .108, '琉璃')
        tower.beam(left, right, .11, '屋面')
        for rib in range(-15, 16):
            tower.beam((*moved((0, 0), turn, rib*.3, -4.87), EAVE+2.12), peak, .026, '琉璃', 5)
    tower.finish()
    if letter != 'M':
        _letters(col, letter+'区', (center[0], center[1]+4.53, EAVE+1), pi, 2.6, 1.32, '蓝字')


def _paving(col, xy, letter, seed):
    tile = Part(col, '方砖红分隔带与排水槽', xy)
    rng = Random(seed)
    tile.box(0, 0, 0, 23.4, 23.4, .176, '院·砂缝')
    for row in range(52):
        for index in range(52):
            east, north = .45*(index-25.5), .45*(row-25.5)
            if east**2+north**2 < 3.19**2:
                continue
            shade = rng.choices(STONE, weights=(55, 18, 20, 7))[0]
            top = .228+rng.uniform(-.001, .001)
            rim = [(east+dx, north+dy) for dx,dy in ((-.222,-.222),(.222,-.222),(.222,.222),(-.222,.222))]
            tile.add([(*point, level) for level in (.176, top) for point in rim],
                     [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], shade)
    for idx in range(4):
        angle = idx*pi/2
        tile.box(*moved((0, 0), angle, 0, 6.75), .229, 13.72 if idx%2 else 13.28, .22, .004, '砖带', angle)
        tile.box(*moved((0, 0), angle, 0, 11.24), .23, 22.63, .23, .012, '铁', angle)
        for grid in range(-93, 94):
            tile.box(*moved((0, 0), angle, grid*.12, 11.24), .241, .062, .221, .013, '银灰', angle)
    tile.box(0, -11.59, .227, 2.56, .32, .093, '石材')
    tile.box(0, -23.28, .13, 2.61, .57, .19, '石材')
    tile.box(0, -23.81, 0, 2.8, .5, .17, '石材')
    tile.finish()
    bed = Part(col, '圆形花池和区号牌', xy)
    bed.disk(0, 0, .198, 3.765, .453, '院·砂缝', 128)
    bed.disk(0, 0, .651, 3.6, SOIL-.651, '院·土层', 128)
    for idx in range(224):
        angle = idx*tau/224
        bed.box(3.751*cos(angle), 3.751*sin(angle), .262, .043, .098, .344, '院·花池条瓷', angle)
        bed.box(3.69*cos(angle), 3.69*sin(angle), .609, .215, .097, .069, '院·花池压顶', angle)
    bed.disk(1.64, 1.95, .68, .035, 1.37, '铝', 10)
    bed.box(1.64, 1.95, 1.85, .7, .081, .47, '铁', -.7)
    bed.box(*moved((1.64, 1.95), -.7, 0, -.045), 1.869, .65, .027, .426, '骨白', -.7)
    if letter != 'M':
        _letters(col, letter+'区', (*moved((xy[0]+1.64, xy[1]+1.95), -.7, 0, -.069), 2.08), -.7, .46, .239, '铁')
    bed.finish()


def _west_bridge():
    part = Part(site('T02'), '架空连廊及防护栏', (-88, -15))
    for floor in range(1, 5):
        base = FLOOR+floor*LEVEL
        part.box(0, 0, base-.23, 6.1, 4.85, .23, '瓷白')
        if floor == 4:
            break
        for edge in (-2.33, 2.33):
            part.box(0, edge, base, 6.05, .151, .85, TILE)
            part.box(0, edge, base+1.17, 6.05, .083, .069, '铝')
            for idx in range(-12, 13):
                part.box(idx*.24, edge, base+.84, .034, .056, .34, '铁')
            for idx in (-1, 1):
                part.box(2.8*idx, edge, base, .26, .22, LEVEL, '骨白')
    part.box(0, 0, EAVE, 6.1, 4.96, .194, '屋面')
    part.finish()


def _walkway(col,xy,start,end):
    paving = Part(col,'东翼 | 廊下铺地与引道',xy)
    rng = Random(int(xy[0]))
    paving.box(-16.88,(start+end)/2,0,5.76,end-start,.185,'院·砂缝')
    for row in range(28):
        along = start+(row+.5)*(end-start)/28
        for index in range(9):
            shade = '石材' if index in (0,8) else rng.choice(STONE)
            paving.box(-14.32-.64*index,along,.185,.634,(end-start)/28-.006,.039,shade)
    for side in (-1,1):
        paving.box(-16.88,4.92+side*1.5,.224,5.76,.097,.006,'砖带')
    paving.box(-12.85,4.92,.1,2.3,2.96,.22,'石材')
    paving.box(-11.6,4.92,.225,.28,2.96,.095,'石材')
    paving.box(-19.9,(start+end)/2,0,.28,end-start,.168,'院·砂缝')
    for index in range(140):
        paving.box(-19.9,start+(index+.5)*(end-start)/140,.168,.26,.078,.028,'铁')
    # --- 从柱廊下的开口向西接入树荫路。两段落差由石坡消化。 ---
    slope = [(-24.4,3.45,.102),(-20.04,3.45,.196),(-20.04,6.39,.196),(-24.4,6.39,.102)]
    paving.add([(east,north,0) for east,north,_ in slope]+slope,
               [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'石材')
    destination = (58,23) if xy[0]<110 else (98,38.6)
    target = destination[0]-xy[0],destination[1]-xy[1]
    bend = (-30,4.92)
    paving.line((-24.4,4.92),bend,.015,2.94,.087,'石材')
    paving.disk(*bend,.014,1.47,.087,'石材',32)
    paving.line(bend,target,.012,2.94,.088,'石材')
    for index in range(4):
        north = 8.15+index*1.13
        paving.box(-20.87,north,.03,.73,1.12,.28,'花岗岩')
        paving.box(-20.87,north,.31,.71,1.08,.04,'院·土层')
        for offset in (-.34,0,.34):
            for step in range(9):
                angle = tau*step/9+rng.uniform(-.16,.16)
                length = rng.uniform(.22,.4)
                root = (-20.87,north+offset,.35)
                tip = (-20.87+length*cos(angle),north+offset+length*sin(angle),rng.uniform(.49,.72))
                sides = [(-20.87+.16*cos(angle)+width*sin(angle),north+offset+.16*sin(angle)-width*cos(angle),.49) for width in (-.054,.054)]
                paving.face([root,sides[1],tip,sides[0]],'草地')
    paving.finish()


def _east_link(xy):
    # --- 西侧廊板接前一院东北角。两院共用一段楼板，不重复建西南角。 ---
    col = site('T06')
    part = Part(col,'东翼 | 南北向架空柱廊',xy)
    start,end = SHARED_END,14
    length,center = end-start,(end+start)/2
    _walkway(col,xy,start,end)
    for floor in range(5):
        base = FLOOR+LEVEL*floor
        if floor:
            part.box(-16.62,center,base-.22,5.24,length,.22,'院·亚光漆')
            part.box(-19.15,center,base-.38,.28,length,.39,'檐线')
        if floor == 4:
            part.box(-15.5,center,base,7.76,length,.14,'屋面')
            part.box(-19.24,center,base+.14,.24,length,.29,'檐线')
            break
        west = -OUTER
        for offset in (15.05,18.5,21.95):
            part.box(west,offset,base,.24,2.1,3.38,'米黄砖')
        for offset in (16.775,20.225):
            part.box(west,offset,base,.24,1.35,.89,'米黄砖')
            part.box(west,offset,base+2.76,.24,1.35,.62,'米黄砖')
            part.box(west,offset,base+.89,.07,1.35,1.87,GLASS)
            part.box(west,offset,base+.89,.13,.058,1.87,'院·窗铝')
        part.box(-22.88,18.5,base+3.38,.32,9,.22,'檐线')
        part.box(-21.12,14.12,base,3.76,.24,3.38,'米黄砖')
        part.box(-21.12,14.12,base+3.38,3.76,.32,.22,'檐线')
        for index in range(5):
            station = start+.18+(length-.36)*index/4
            for across in (-19.05,-14.16):
                part.box(across,station,base if floor else 0,.35,.35,LEVEL if floor else LEVEL+FLOOR,'檐线')
            part.box(-16.62,station,base+3.11,5.2,.28,.28,'骨白')
            part.disk(-16.62,station+.38,base+3.29,.17,.08,'瓷白',16)
        if floor:
            part.box(-19.12,center,base,.2,length,.87,TILE)
            part.box(-19.12,center,base+.87,.25,length,.065,'院·栏顶石')
            part.beam((-19.12,start,base+1.17),(-19.12,end,base+1.17),.037,'铝')
            for index in range(72):
                part.box(-19.12,start+(index+.5)*length/72,base+.93,.036,.039,.24,'铁')
    part.finish()


def build():
    COLORS.update(PALETTE)
    hallway.finishes()
    for seed, (code, letter, east, north) in enumerate(COURTS, 189):
        col, xy = site(code), (east, north)
        if letter == 'M':
            col['中院说明'] = 'CX25、CX36 和正射图可见。M 为内部定位符，不代表校方区号。'
        linked = letter in ('M','E')
        direction = -1 if east>0 else 1
        _paving(col, xy, letter, seed)
        _stairs(col, xy, direction, letter)
        infill = Part(col, '转角教室楼板', xy)
        for wing in range(4):
            angle = -wing*pi/2
            open_side = linked and wing==3
            _gallery(col, xy, angle, wing, open_side)
            if open_side:
                _east_link(xy)
                continue
            _wall_set(col, xy, angle, wing, letter)
            rooftops.wing(col, xy, angle, wing, direction, EAVE, linked and wing==2)
            corner = moved((0, 0), angle, 18.5, 18.5)
            if corner[0]*direction > 0 and (corner[1] > 0 or linked):
                continue
            for floor in range(5):
                infill.box(*corner, FLOOR+floor*LEVEL-.22, 9, 9, .22, '院·亚光漆')
        infill.finish()
    _west_bridge()
    rooftops.library_and_links(EAVE)
