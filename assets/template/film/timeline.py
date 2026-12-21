# -*- coding: utf-8 -*-
"""Shot list, captions and VO timing for the New York short (v7).

v7 narration: one continuous spoken story in 22 unique lines (no sentence is
repeated). Motifs return in new words: 街角见 -> ... -> 还是这个街角；
两条河 -> 两条河，还在奔流；脚下还是街 -> 整座城在脚下。
"""
from .scenes_a import s01, s02, s03, s04, s05, s06, s07, s08, s09
from .scenes_b import s10, s11, s12, s13, s14, s15, s16, s17, s18, s19
from .scenes_c import s20, s21, s22, s23, s24, s25, s26, s27, s28

DURATION = 60.0

SHOTS = [
    dict(fn=s01, t0=0.00, t1=1.80, en="Meet me at the corner.", cn="街角见。", c0=0.28, c1=1.45),
    dict(fn=s02, t0=1.80, t1=4.00, en="Which corner?", cn="哪个街角？", c0=1.98, c1=3.25),
    dict(fn=s03, t0=4.00, t1=6.70, en="New York's corner.", cn="纽约的街角。", c0=4.60, c1=6.35),
    dict(fn=s04, t0=6.70, t1=8.80, en="Wait for the sun to sink into the river",
         cn="等夕阳沉进河面。", c0=6.92, c1=8.60),
    dict(fn=s05, t0=8.80, t1=12.60, en="Look up, the skyline pushes the sky higher",
         cn="抬头看，楼群把天越推越高。", c0=9.00, c1=12.25),
    dict(fn=s06, t0=12.60, t1=14.90, en="Welcome to New York!", cn="欢迎来到纽约！", c0=12.80, c1=14.60),
    dict(fn=s07, t0=14.90, t1=17.20, en="Two rivers, guarding one sleepless heart",
         cn="两条河，守着一颗不睡的心。", c0=15.08, c1=17.10),
    dict(fn=s08, t0=17.20, t1=19.20, en=None, cn=None),
    dict(fn=s09, t0=19.20, t1=21.00, en=None, cn=None),
    dict(fn=s10, t0=21.00, t1=23.80, en="86 floors up, still on the street",
         cn="上了八十六楼，脚下还是街。", c0=21.12, c1=23.62),
    dict(fn=s11, t0=23.80, t1=25.90, en=None, cn=None),
    dict(fn=s12, t0=25.90, t1=27.90, en="Bass drills right down to my feet",
         cn="低音直往脚底钻。", c0=25.94, c1=27.60),
    dict(fn=s13, t0=27.90, t1=30.00, en="Cheese pulls into long strings",
         cn="芝士拉出长长的丝。", c0=27.98, c1=29.70),
    dict(fn=s14, t0=30.00, t1=32.10, en="Rain soaks my sleeve", cn="雨打湿了袖口。", c0=30.14, c1=31.90),
    dict(fn=s15, t0=32.10, t1=34.20, en="Said I'd stay a minute", cn="说好只待一会儿。", c0=32.22, c1=33.70),
    dict(fn=s16, t0=34.20, t1=36.50, en="Now I can't leave", cn="现在却舍不得走了。", c0=34.32, c1=36.20),
    dict(fn=s17, t0=36.50, t1=38.50, en=None, cn=None),
    dict(fn=s18, t0=38.50, t1=40.00, en="Then let's go!", cn="那就出发！", c0=38.55, c1=39.80),
    dict(fn=s19, t0=40.00, t1=42.20, en=None, cn=None),
    dict(fn=s20, t0=42.20, t1=44.90, en="Sea breeze in my face, the ferry docks",
         cn="海风迎面，船正靠岸。", c0=42.28, c1=44.55),
    dict(fn=s21, t0=44.90, t1=46.60, en="The sunset paints the sky red", cn="落日把天染红。", c0=45.10, c1=46.42),
    dict(fn=s22, t0=46.60, t1=48.40, en="The rooftops almost touch the clouds", cn="楼尖，快够到云了。", c0=46.64, c1=48.30),
    dict(fn=s23, t0=48.40, t1=50.50, en="One after another, growing upward", cn="一栋接一栋，往上长。", c0=48.46, c1=50.44),
    dict(fn=s24, t0=50.50, t1=52.00, en="The whole city under my feet", cn="整座城在脚下。", c0=50.58, c1=51.92),
    dict(fn=s25, t0=52.00, t1=53.80, en="Two rivers, still running", cn="两条河，还在奔流。", c0=52.10, c1=53.76),
    dict(fn=s26, t0=53.80, t1=55.60, en="Listen, it's still beating", cn="你听，它还在跳。", c0=54.14, c1=55.45),
    dict(fn=s27, t0=55.60, t1=58.00, en=None, cn=None),
    dict(fn=s28, t0=58.00, t1=60.00, en="Still this corner.", cn="还是这个街角。", c0=58.10, c1=59.55),
]
