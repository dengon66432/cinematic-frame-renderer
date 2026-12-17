# -*- coding: utf-8 -*-
"""Shot list, captions and VO timing for the New York short."""
from .scenes_a import s01, s02, s03, s04, s05, s06, s07, s08, s09
from .scenes_b import s10, s11, s12, s13, s14, s15, s16, s17, s18, s19
from .scenes_c import s20, s21, s22, s23, s24, s25, s26, s27, s28

DURATION = 60.0

SHOTS = [
    dict(fn=s01, t0=0.00, t1=1.80, en="Meet me at the corner.", cn="我们街角见。", c0=0.15, c1=1.70),
    dict(fn=s02, t0=1.80, t1=4.00, en="Which corner?", cn="哪个街角？", c0=1.95, c1=3.85),
    dict(fn=s03, t0=4.00, t1=6.70, en=None, cn=None),
    dict(fn=s04, t0=6.70, t1=8.80, en="When the sun goes down", cn="太阳落下", c0=6.95, c1=8.60),
    dict(fn=s05, t0=8.80, t1=12.60, en="Up, up, this city goes up", cn="向上，向上，这座城市往上升", c0=9.05, c1=12.40),
    dict(fn=s06, t0=12.60, t1=14.90, en="Welcome to New York!", cn="欢迎来到纽约！", c0=12.85, c1=14.75),
    dict(fn=s07, t0=14.90, t1=17.20, en="Two rivers and a heartbeat", cn="两河之间，同一个心跳", c0=15.15, c1=17.05),
    dict(fn=s08, t0=17.20, t1=19.20, en=None, cn=None),
    dict(fn=s09, t0=19.20, t1=21.00, en=None, cn=None),
    dict(fn=s10, t0=21.00, t1=23.80, en="86 floors up, still on the street",
         cn="上了八十六楼，脚下还是街", c0=21.15, c1=23.65),
    dict(fn=s11, t0=23.80, t1=25.90, en=None, cn=None),
    dict(fn=s12, t0=25.90, t1=27.90, en="Bass through my feet", cn="低音震得脚底发麻", c0=26.05, c1=27.80),
    dict(fn=s13, t0=27.90, t1=30.00, en="Cheese on my lips", cn="唇边还沾着芝士", c0=28.05, c1=29.90),
    dict(fn=s14, t0=30.00, t1=32.10, en="Rain on my sleeve", cn="雨打湿了衣袖", c0=30.20, c1=32.00),
    dict(fn=s15, t0=32.10, t1=34.20, en="Said I'd stay a minute", cn="说好只待一会儿", c0=32.30, c1=34.10),
    dict(fn=s16, t0=34.20, t1=36.50, en="Now I can't leave", cn="现在却舍不得走了", c0=34.40, c1=36.40),
    dict(fn=s17, t0=36.50, t1=38.50, en=None, cn=None),
    dict(fn=s18, t0=38.50, t1=40.00, en=None, cn=None),
    dict(fn=s19, t0=40.00, t1=42.20, en=None, cn=None),
    dict(fn=s20, t0=42.20, t1=44.90, en="Welcome to New York!", cn="欢迎来到纽约！", c0=42.40, c1=44.80),
    dict(fn=s21, t0=44.90, t1=46.60, en="When the sun goes down", cn="太阳落下", c0=45.10, c1=46.50),
    dict(fn=s22, t0=46.60, t1=48.40, en="This city goes up", cn="整座城往上升", c0=46.80, c1=48.30),
    dict(fn=s23, t0=48.40, t1=50.50, en="Up, up, this city goes up", cn="向上，向上，整座城往上升", c0=48.60, c1=50.40),
    dict(fn=s24, t0=50.50, t1=52.00, en="Welcome to New York!", cn="欢迎来到纽约！", c0=50.65, c1=51.90),
    dict(fn=s25, t0=52.00, t1=53.80, en="Two rivers and a heartbeat", cn="两河之间，同一个心跳", c0=52.15, c1=53.70),
    dict(fn=s26, t0=53.80, t1=55.60, en="Ba-dum, ba-dum", cn="扑通，扑通", c0=54.00, c1=55.50),
    dict(fn=s27, t0=55.60, t1=58.00, en=None, cn=None),
    dict(fn=s28, t0=58.00, t1=60.00, en="Meet me at the corner.", cn="我们街角见。", c0=58.20, c1=59.80),
]

# VO placement: id -> (start time, chosen speech rate)
VO = [
    ("01", 0.35, 0), ("02", 2.10, 0), ("03", 4.55, 0), ("04", 6.95, 0), ("05", 8.95, 1),
    ("06", 12.80, 0), ("07", 15.20, 3), ("08", 21.10, 2), ("09", 25.95, 1), ("10", 27.95, 0),
    ("11", 30.15, 0), ("12", 32.20, 0), ("13", 34.30, 0), ("14", 38.55, 0), ("15", 42.25, 0),
    ("16", 45.10, 0), ("17", 46.70, 0), ("18", 48.50, 6), ("19", 50.55, 0), ("20", 52.00, 4),
    ("21", 53.95, 1), ("22", 58.10, 0),
]
