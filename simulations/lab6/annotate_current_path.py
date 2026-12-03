#!/usr/bin/env python3
"""Lab 6 的兩張電流分析圖（原圖不動，輸出加 -current）。

1. lab6-dc-tinkercad-current.png：直流檢查版（拔掉 C1）。兩條直流電流——
   集極迴路 I_C（+軌 → RC → 集極 → 射極 → RE → −軌）與基極分壓那一串
   （+軌 → RB → 基極節點 → 藍線 → 第 33 欄 → 黃線 → R31 → R32∥R33 → 下方 −軌）。
2. lab6-tinkercad-zoom-current.png：完整接線（放大版），集極電壓正在往上擺的那一瞬間，
   交流回授電流從集極經綠線進 C1，在三個節點各分一股經電阻到地，最後一股進基極。

座標是原圖 1 倍尺寸；欄距由欄號標籤量出（相距 30 欄的兩點）。
用法：cd simulations/lab6 && ../lab1/.venv/bin/python annotate_current_path.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from current_overlay import (BLUE, BLUE_TXT, GREEN, GREEN_DASH, GREEN_TXT, INK,  # noqa: E402
                             badge, compose, f, label, path)

IMG = os.path.normpath(os.path.join(HERE, '..', '..', 'public', 'note-images', 'ec-week13-tinkercad'))

# ── 1. 直流檢查版（截圖原點已扣掉工具列的 100 px）──────────────────────────
DC_PITCH = (977 - 561) / 30            # A30 → A60


def dx(n):
    return 561 + (n - 30) * DC_PITCH


DY = {k: v - 100 for k, v in dict(top_minus=522, top_plus=536, A=578, B=591.75, C=605.5, D=619.25,
                                     E=633, F=675, G=688.75, H=702.5, I=716.25, J=730,
                                     bot_minus=772).items()}
PS_P, PS_N = (901.5, 222), (915, 222)          # 電源供應器 + / − 端子
BLUE_LANE = 557 - 100                          # 藍色基極線的水平段
RIGHT_EDGE = 1067                              # 上下 −軌之間那條黑線的垂直段


def dc_painter(canvas, d, T):
    W = canvas.size[0]
    F26, F22, F20 = f(26), f(22), f(20)
    label(d, (W // 2, 22), 'Lab 6 直流檢查版（拔掉 C1）：兩條直流電流', f(30), INK, align='center')

    # 路徑 1：集極迴路 I_C
    p1 = [PS_P, (PS_P[0], 385), (894, 394), (894, DY['top_plus']), (dx(50), DY['top_plus']),
          (dx(50), DY['A']), (dx(50), DY['C']), (dx(46), DY['C']), (dx(46), DY['E']),
          (dx(46), DY['E'] + 22), (dx(44), DY['E'] + 22), (dx(44), DY['E']), (dx(44), DY['B']),
          (dx(40), DY['B']), (dx(40), DY['A']), (dx(40), DY['top_minus']), (950, DY['top_minus']),
          (950, 362), (PS_N[0], 345), PS_N]
    path(d, [T(p) for p in p1], w=11, arrow_min=60, arrow_size=20)

    # 路徑 2：基極分壓（RB → R31 → R32∥R33）
    p2 = [(dx(50), DY['top_plus']), (dx(41), DY['top_plus']), (dx(41), DY['A']), (dx(41), DY['C']),
          (dx(45), DY['C']), (dx(45), DY['A']), (dx(45), BLUE_LANE), (dx(33), BLUE_LANE),
          (dx(33), DY['A']), (dx(33), DY['E']), (dx(33), DY['F']), (dx(33), DY['I']),
          (dx(37), DY['I']), (dx(37), DY['G']), (dx(41), DY['G']), (dx(41), DY['J']),
          (dx(41), DY['bot_minus']), (dx(62), DY['bot_minus']), (RIGHT_EDGE, DY['bot_minus']),
          (RIGHT_EDGE, DY['top_minus']), (950, DY['top_minus'])]
    path(d, [T(p) for p in p2], w=8, arrow_min=60, arrow_size=17)

    # 基極電流（很小）：基極節點 → 基極腳
    path(d, [T((dx(45) + 3, DY['C'])), T((dx(45) + 3, DY['E']))], col=GREEN_DASH, w=5, dash=True,
         period=12, arrows=False)

    for xy, t in [((PS_P[0], 300), '1'), ((dx(48), DY['C'] - 2), '2'), ((dx(45), DY['E'] + 40), '3'),
                  ((dx(42), DY['B'] - 2), '4'), ((990, DY['top_minus']), '5'),
                  ((dx(41), (DY['top_plus'] + DY['A']) / 2), '6'), ((dx(39), BLUE_LANE), '7'), ((dx(33) - 16, DY['G']), '8'),
                  ((dx(35), DY['I'] + 2), '9'), ((dx(39), DY['G'] + 1), '10'), ((dx(55), DY['bot_minus']), '11')]:
        badge(d, T(xy), t, F22, r=17)

    # 電壓表：只量不分流，藍虛線標出探棒落點
    for (xm, tgt, nm, val) in [(257, (dx(44), DY['A']), 'V_E', '0.700 V'),
                                (477, (dx(45), DY['B']), 'V_B', '1.32 V'),
                                (697, (dx(46), DY['A']), 'V_C', '10.6 V')]:
        d.ellipse([T(tgt)[0] - 9, T(tgt)[1] - 9, T(tgt)[0] + 9, T(tgt)[1] + 9], outline=BLUE, width=4)
    label(d, T((150, 210)), 'V_E 射極對地 0.700 V\nV_B 基極對地 1.32 V\nV_C 集極對地 10.6 V\n'
          '三台都是電壓表：並聯、不分流\n（藍圈 = 紅探棒落點，黑探棒都夾上方 −軌）', F20, BLUE_TXT)
    label(d, T((40, 610)), '綠粗線 1→5：集極迴路 I_C ≈ 0.70 mA\n'
          '  +軌 → RC → 集極 → 射極 → RE → −軌\n'
          '綠細線 6→11：基極分壓 ≈ 0.107 mA\n'
          '  +軌 → RB → 基極節點 → 藍線 → 黃線\n'
          '  → R31 → R32∥R33 → 下方 −軌 → 右側黑線\n'
          '綠細虛線：真正流進基極的 I_B ≈ 3 µA\n'
          '電源顯示 805 µA ＝ 兩條相加', F20, GREEN_TXT)


compose(os.path.join(IMG, 'lab6-dc-tinkercad.png'), os.path.join(IMG, 'lab6-dc-tinkercad-current.png'),
        dc_painter, scale=1.6, pad=(0, 70, 0, 0))

# ── 2. 完整接線放大版：交流回授的一瞬間 ─────────────────────────────────────
Z_PITCH = 19.95


def zx(n):
    return 168 + (n - 30) * Z_PITCH


ZY = dict(A=160, B=180, C=200, D=220, E=240, F=300, G=320, H=340, I=360, J=380, bot_minus=440)
GREEN_TOP = 22       # 綠色回授線的水平段
BLUE_TOP = 130       # 藍色基極線的水平段


def ac_painter(canvas, d, T):
    W = canvas.size[0]
    F22 = f(22)
    label(d, (W // 2, 22), 'Lab 6 回授路徑：集極電壓正在往上擺的那一瞬間', f(30), INK, align='center')

    # ① 集極 → 綠線 → C1 → 節點 n1
    path(d, [T(p) for p in [(zx(46), ZY['E']), (zx(46), ZY['A']), (zx(46), GREEN_TOP), (zx(30), GREEN_TOP),
                            (zx(30), ZY['A']), (zx(30), ZY['D']), (zx(31), ZY['D'])]], w=10, arrow_min=60, arrow_size=18)
    # ② n1 分一股到地：黃線 → R11 → R12 → 下方 −軌
    path(d, [T(p) for p in [(zx(31), ZY['D']), (zx(31), ZY['E']), (zx(31), ZY['F']), (zx(31), ZY['G']),
                            (zx(27), ZY['G']), (zx(27), ZY['H']), (zx(23), ZY['H']), (zx(23), ZY['J']),
                            (zx(23), ZY['bot_minus'])]], w=7, arrow_min=45, arrow_size=14)
    # ③ n1 → C2 → n2
    path(d, [T(p) for p in [(zx(31), ZY['D']), (zx(31), ZY['C']), (zx(32), ZY['C'])]], w=7, arrow_min=15, arrow_size=12)
    # ④ n2 分一股到地：R21 → R22
    path(d, [T(p) for p in [(zx(32), ZY['C']), (zx(32), ZY['E']), (zx(32), ZY['F']), (zx(32), ZY['G']),
                            (zx(36), ZY['G']), (zx(36), ZY['H']), (zx(40), ZY['H']), (zx(40), ZY['J']),
                            (zx(40), ZY['bot_minus'])]], w=7, arrow_min=45, arrow_size=14)
    # ⑤ n2 → C3 → 第 33 欄（基極那一側）
    path(d, [T(p) for p in [(zx(32), ZY['C']), (zx(32), ZY['D']), (zx(33), ZY['D'])]], w=6, arrow_min=15, arrow_size=12)
    # ⑥ 第 33 欄分一股到地：黃線 → R31 → R32∥R33
    path(d, [T(p) for p in [(zx(33), ZY['D']), (zx(33), ZY['E']), (zx(33), ZY['F']), (zx(33), ZY['I']),
                            (zx(37), ZY['I']), (zx(37), ZY['G']), (zx(41), ZY['G']), (zx(41), ZY['J']),
                            (zx(41), ZY['bot_minus'])]], w=6, arrow_min=45, arrow_size=13)
    # ⑦ 剩下的一股經藍線進基極
    path(d, [T(p) for p in [(zx(33), ZY['D']), (zx(33), ZY['A']), (zx(33), BLUE_TOP), (zx(45), BLUE_TOP),
                            (zx(45), ZY['A']), (zx(45), ZY['E'])]], w=6, arrow_min=45, arrow_size=13)
    # 回程：三股都經下方 −軌 → 右側黑線 → 上方 −軌 → CE → 射極（原圖右邊，畫在留白裡示意）
    path(d, [T(p) for p in [(zx(41), ZY['bot_minus']), (zx(60), ZY['bot_minus']), (zx(60) + 26, ZY['bot_minus'])]],
         col=GREEN_DASH, w=6, dash=True, period=16, arrow_min=60, arrow_size=13)

    for xy, t in [((zx(38), GREEN_TOP), '1'), ((zx(25), ZY['H'] + 22), '2'), ((zx(31) - 24, ZY['C'] - 18), '3'),
                  ((zx(34), ZY['G'] - 20), '4'), ((zx(33) + 22, ZY['D'] + 22), '5'),
                  ((zx(35), ZY['I'] + 22), '6'), ((zx(39), BLUE_TOP), '7')]:
        badge(d, T(xy), t, F22, r=17)

    label(d, T((540, 300)), '綠線粗細 ≈ 那一段交流電流的大小\n'
          '每經過一級：分一股到地，\n剩下的往右走，振幅掉到約 1/3\n'
          '7 進基極的那一股被放大 −A 倍，\n從集極出來又回到 1，繞成一圈\n'
          '（下半週箭頭全部反向）', F22, GREEN_TXT)
    label(d, T((540, 420)), '虛線：三股都經下方 −軌 → 右側黑線\n→ 上方 −軌 → CE → 射極，迴路閉合', f(20), GREEN_TXT)


compose(os.path.join(IMG, 'lab6-tinkercad-zoom.png'), os.path.join(IMG, 'lab6-tinkercad-zoom-current.png'),
        ac_painter, scale=1.6, pad=(0, 70, 0, 40), bg=(243, 244, 246))
