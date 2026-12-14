"""
[INPUT]: 接收 courtyards 的檐高、翼向和东院收边。T01 坡度与 architecture.library 一致。
[OUTPUT]: wing 构造双坡和檐沟。library_and_links 完成经世楼、书库、弧形阅览室及西廊阵列。
[POS]: 永久屋面保留在所属建筑。CX25、CX35 光伏单独成组，关闭后对应 P04、P05、D09。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
from math import ceil, cos, floor, pi, tan

from geometry import Part, group


SOLAR = '07A 实体光伏 | CX25 · CX35'
PITCH = 1.155
GUTTER = .044
LIFT = .229
THICKNESS = .046
FACES = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _deck(part, plan, elevation, top, thickness, key):
    part.add([(east, north, elevation(north)+height)
              for height in (top-thickness, top) for east, north in plan], FACES, key)


def _rectangle(left, right, near, far):
    return [(left, near), (right, near), (right, far), (left, far)]


def _module(part, left, right, near, far, height):
    outline = _rectangle(left, right, near, far)
    glass = _rectangle(left+.021, right-.021, near+.021, far-.021)
    points = [(east, north, height(north)+level) for plan, level in
              ((outline, LIFT-THICKNESS), (outline, LIFT), (glass, LIFT-.002))
              for east, north in plan]
    rim = [(4+idx, 4+(idx+1)%4, 8+(idx+1)%4, 8+idx) for idx in range(4)]
    part.add(points, FACES[:1]+FACES[2:]+rim+[(8, 9, 10, 11)], '铝')
    part.indices[-1] = part.slots.setdefault('光伏', len(part.slots))


def _rack(part, left, right, near, far, height, pitch=PITCH):
    """每排两根连续导轨。支脚落到瓦面，组件的承力框压在导轨上。"""
    count = floor((right-left)/pitch)
    if count <= 0:
        return 0
    left = (left+right-pitch*count)/2
    right = left+pitch*count
    seat = LIFT-THICKNESS
    for along in (.205, .795):
        radius = near+(far-near)*along
        beam = _rectangle(left+.045, right-.045, radius-.0325, radius+.0325)
        _deck(part, beam, height, seat, .075, '铁')
        intervals = max(1, ceil((right-left-.44)/2.4))
        for idx in range(intervals+1):
            position = left+.22+(right-left-.44)*idx/intervals
            foot = _rectangle(position-.046, position+.046, radius-.0645, radius+.0645)
            _deck(part, foot, height, seat-.075, seat-.06, '铝')
    for idx in range(count):
        _module(part, left+idx*pitch+.012, left+(idx+1)*pitch-.012, near, far, height)
    return count


def _bank(part, near, far, rows, spans, height, pitch=PITCH, margin=.115):
    length = (far-near)/rows
    count = 0
    for row in range(rows):
        start = near+row*length+GUTTER/2
        end = start+length-GUTTER
        left, right = spans(start)
        count += _rack(part, left+margin, right-margin, start, end, height, pitch)
    return count


def _solar(code, xy, angle=0):
    root = group(SOLAR)
    return Part(group('组件 '+code, root), code+' · 组件框及双导轨', xy, angle)


def _finish(part, count):
    obj = part.finish()
    obj['组件数_模型估算'] = count
    obj['参考影像'] = 'CX25 / CX35'
    return obj


def wing(col, xy, angle, index, direction, eave, short_end=False):
    shell = Part(col, '双坡瓦面和檐沟', xy, angle)
    panels = _solar(col.name[:3], xy, angle)
    middle = 17.36
    cutoff = direction if index == 0 else (-direction if index == (1 if direction == 1 else 3) else 0)
    if short_end:
        cutoff = 1

    def height(radius):
        return eave+1.47-abs(radius-middle)*.22

    def spans(radius, limit=14):
        return (-min(limit, radius) if cutoff < 0 else -radius,
                min(limit, radius) if cutoff > 0 else radius)

    def clear_spans(radius):
        left, right = spans(radius, 13.38)
        if col.name[:3] in ('T03', 'T04') and index in (1, 3) and cutoff and radius > 21:
            return (left, 6.15) if index == 1 else (-6.15, right)
        return left, right

    for lower, upper in ((11.97, 14), (14, middle), (middle, 23.25)):
        left, right = spans(lower)
        outer_left, outer_right = spans(upper)
        plan = [(left, lower), (right, lower), (outer_right, upper), (outer_left, upper)]
        _deck(shell, plan, height, 0, .109, '屋面')
        for idx in range(ceil(outer_left*2), floor(outer_right*2)+1):
            along = idx*.5
            start = max(lower, abs(along))
            if upper > start+.04:
                shell.beam((along, start, height(start)), (along, upper, height(upper)), .026, '屋面', 5)
        if lower < 14 or cutoff != 1:
            shell.beam((right, lower, height(lower)), (outer_right, upper, height(upper)),
                       .085, '屋面', 6)
        if cutoff and lower>=14:
            shell.beam((cutoff*14, lower, height(lower)), (cutoff*14, upper, height(upper)), .059, '银灰')
    left, right = spans(middle)
    shell.box((left+right)/2, middle, eave+1.41, right-left, .29, .149, '脊瓦')
    left, right = spans(23.25)
    shell.box((left+right)/2, 23.15, eave-.112, right-left, .3, .114, '银灰')
    shell.box((left+right)/2, 23.293, eave, right-left, .048, .215, '铝')
    for offset in (max(left+.5,-17.44), min(right-.5,17.44)):
        shell.disk(offset, 23.12, 0, .093, eave, '骨白', 10)
    shell.finish()
    count = _bank(panels, 12.045, middle-.163, 2, clear_spans, height)
    count += _bank(panels, middle+.163, 23.105, 3, clear_spans, height)
    _finish(panels, count)


def _hall(xy, angle, run, spans):
    part = _solar('T01', xy, angle)
    def height(across):
        return 14.4+1.24*(1-abs(across)/run)
    rows = round((run-.3)/2.12)
    length = (run-.37)/rows
    count = 0
    for side in (-1, 1):
        for row in range(rows):
            inner = .21+row*length+GUTTER/2
            outer = inner+length-GUTTER
            near, far = sorted((side*inner, side*outer))
            for left, right in spans(side*outer):
                count += _rack(part, left, right, near, far, height)
    _finish(part, count)


def _main_spans(across):
    if across < -9.5:
        return ((-25.25, -9.8), (9.8, 25.25))
    return ((-27.05, 27.05),)


def _stack_spans(across):
    # --- 书库南端退到弧顶与双坡相交处。取每排低侧边缘，给排水谷留净距。 ---
    clearance = (1-abs(across)/9.6)*1.24
    radius = 25.5+clearance*6.5/1.45-.31
    return ((17-(radius**2-across**2)**.5, 15.69),)


def _reading_room():
    # --- 与 36 段实体弧面共用弦平面。每段是直板，不把组件弯成扇面。 ---
    half = pi/72
    step = 2*half
    def spans(radius):
        width = radius*tan(half)
        if segment in (0, 35):
            edge = width-1.76/cos(half)
            return (-width, edge) if segment == 0 else (-edge, width)
        return -width, width
    def height(radius):
        return 15.85-abs(radius/cos(half)-32)*(1.45/6.5)
    for segment in range(36):
        if 13 <= segment < 23:
            continue
        angle = pi/2+(segment+.5)*step
        part = _solar('T01', (0, -45), angle)
        count = _bank(part, 25.64*cos(half), 31.8*cos(half), 3, spans, height, 1.025, .055)
        count += _bank(part, 32.2*cos(half), 38.36*cos(half), 3, spans, height, 1.025, .055)
        _finish(part, count)


def library_and_links(eave):
    _hall((0, -35), 0, 11.1, _main_spans)
    _hall((0, -62), pi/2, 9.6, _stack_spans)
    _reading_room()
    part = _solar('T02', (-88, -15))
    count = _bank(part, -2.37, 2.37, 2, lambda _: (-3, 3), lambda _: eave+.194)
    _finish(part, count)
