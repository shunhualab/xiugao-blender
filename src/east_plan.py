"""
[INPUT]: z20 正射图地面花坛，CX25、CX36 屋面，W03 角塔与柱廊。
[OUTPUT]: COURTS、EYE、at_e、east_roads 统一约束花坛、楼翼、道路和摄影机。
[POS]: 写实层米制平面。保留初版清单编号，不为中间院落捏造区号。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
WEST = (('T02','A',-114,-9),('T03','B',-62,-33))
PITCH_X = 37
PITCH_Y = 26.5
EAST = tuple((code,letter,60+index*PITCH_X,-41+index*PITCH_Y)
             for index,(code,letter) in enumerate((('T04','D'),('T06','M'),('T05','E'))))
COURTS = WEST + EAST
EYE = EAST[-1][2:]
SHARED_END = 23-PITCH_Y


def at_e(offset,depth,height):
    return EYE[0]+offset,EYE[1]+depth,height


def east_roads(roads):
    # --- 环路绕开东院东南角。内侧步道沿北立面转向滨河路。 ---
    detours = {
        (145,51): [(155,51)],
        (142,42): [(134,41),(150,41),(162,35)],
        (156,12): [(162,12)],
        (110,-39): [(111,-44)],
        (185,-31): [(185,-31),(167,29)],
    }
    for index,(width,points) in enumerate(roads):
        roads[index] = width,[item for point in points for item in detours.get(point,[point])]
