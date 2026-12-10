"""畫出 Lab 4 兩個實驗在**實體麵包板**上的接線圖。

幾何與配色沿用 Lab 2 的 `draw_real_breadboard.py`（同一塊 60 欄全尺寸板），
運放專用的原語（DIP-8、電源／產生器／示波器面板、跨溝槽跳線）在
`simulations/tools/opamp_board.py`。

版面（2026-12-10 改版）：照同學 A（11/14 當天）的麵包板照片還原。照片是倒過來拍的，
轉正後逐欄判讀，欄號誤差約 ±1：
  - 晶片第 32–35 欄、缺口朝左；腳 6 用紅線跨溝槽拉到下半部第 22 欄
  - R2 在下半部第 22 欄 ↔ 第 33 欄（腳 2）；實驗一 R1 從腳 2 斜插進下方 −軌，
    實驗二 R1 橫插到第 40 欄、訊號從那裡進
  - ±15 V 不走電源軌，電源夾直接夾在腳 7／腳 4 拉出來的線上；下方靠內的 −軌當共地
  - 兩張圖的晶片、紅線、R2 完全一樣，只有 R1 與腳 3 那條線不同

輸出到 public/note-images/ec-week10-breadboard/：
  lab4-exp1-breadboard.png   實驗一：非反相放大器
  lab4-exp2-breadboard.png   實驗二：反相放大器

用法：simulations/lab1/.venv/bin/python simulations/lab4/draw_breadboard.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import opamp_board as ob  # noqa: E402
from opamp_board import bb  # noqa: E402

OUT_DIR = os.path.join(HERE, "..", "..", "public", "note-images", "ec-week10-breadboard")

# ── 版面：照同學 A 當天的麵包板照片還原（照片是倒過來拍的，轉正後判讀，欄號誤差約 ±1）──
C_CHIP = 32                 # DIP-8 最左欄（腳 1／8）：腳 2 = 第 33 欄、腳 3／腳 6 = 第 34 欄、腳 4 = 第 35 欄
C_OUT = 22                  # 腳 6 用紅色跳線拉到下半部的這一欄；R2 的另一端與示波器 CH2 都在這裡
C_R1 = 40                   # 實驗二：R1 的遠端（訊號從這一欄進）
C_IN1 = 38                  # 實驗一：腳 3 用黃色跳線拉到這一欄再接訊號
C_GND = 4                   # 下方「−」軌（共地）上，電源 COM 進線的欄
C_GEN_G, C_SC_G = 9, 13     # 產生器地線、示波器地夾在下方「−」軌的欄

BANDS_100K = ["棕", "黑", "黑", "橙", "棕"]
BANDS_200K = ["紅", "黑", "黑", "橙", "棕"]

X_LEFT = (40, 62, 84)           # 板子左側三條垂直走廊（電源 COM、產生器地、示波器地）
X_RIGHT = 1736                  # 板子右側垂直走廊（−15 V）
Y_UNDER = 948                   # 板子下緣再往下的水平走廊
LANE = dict(ch1m=360, ch2m=382, gen_gnd=338, sc_gnd=316)


def path(d, pts, color, width=6):
    bb.wire(d, pts, color, width=width)


def to_rail_left(d, post, col, rail, color, lane, x_side):
    """儀器端子 → 往左繞過板子 → 插進下方某條軌。"""
    px, py = post
    rx, ry = bb.hole(col, rail)
    path(d, [(px, py), (px, lane), (x_side, lane), (x_side, ry), (rx, ry)], color)
    bb.plug(d, (rx, ry))


def resistor_any(d, p1, p2, bands):
    """兩個任意孔之間的電阻（本體沿兩點連線擺，用在斜插進電源軌的那一顆）。"""
    import math
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    half, thick = 38, 11
    a = (mx - ux * half, my - uy * half)
    b = (mx + ux * half, my + uy * half)
    d.line([(x1, y1), a], fill=bb.LEAD, width=4)
    d.line([(x2, y2), b], fill=bb.LEAD, width=4)
    body = [(a[0] + nx * thick, a[1] + ny * thick), (b[0] + nx * thick, b[1] + ny * thick),
            (b[0] - nx * thick, b[1] - ny * thick), (a[0] - nx * thick, a[1] - ny * thick)]
    d.polygon(body, fill=bb.RES_BODY)
    n = len(bands)
    for i, nm in enumerate(bands):
        t = -half + 11 + (2 * half - 22) / (n - 1) * i
        cx_, cy_ = mx + ux * t, my + uy * t
        band = [(cx_ + ux * 3 + nx * (thick - 2), cy_ + uy * 3 + ny * (thick - 2)),
                (cx_ - ux * 3 + nx * (thick - 2), cy_ - uy * 3 + ny * (thick - 2)),
                (cx_ - ux * 3 - nx * (thick - 2), cy_ - uy * 3 - ny * (thick - 2)),
                (cx_ + ux * 3 - nx * (thick - 2), cy_ + uy * 3 - ny * (thick - 2))]
        d.polygon(band, fill=bb.BAND[nm])
    bb.plug(d, (x1, y1))
    bb.plug(d, (x2, y2))
    return mx, my


def neg_supply(d, post):
    """−15 V：同學 A 沒有走電源軌，是電源的黑夾直接夾住從腳 4 那一欄拉出來的紅線。
    這裡畫成：紅線從第 35 欄 a 列往下拉出板外，鱷魚夾夾住，再沿右側走廊接到 CH2−。"""
    hx, hy = bb.hole(C_CHIP + 3, "a")
    tip = (hx + 60, Y_UNDER)
    bb.wire(d, [(hx, hy), (hx + 8, bb.Y_BOARD_BOT + 6), tip], bb.WIRE_RED, width=6)
    bb.plug(d, (hx, hy))
    bb.clip(d, tip, angle_right=True, color=(70, 70, 74))
    sx = tip[0] + 34
    px, py = post
    path(d, [(sx, Y_UNDER), (X_RIGHT, Y_UNDER), (X_RIGHT, LANE["ch2m"]), (px, LANE["ch2m"]), (px, py)],
         bb.WIRE_ORANGE)


def power(d, posts):
    # +15 V：同學 A 是電源的紅夾直接夾住從腳 7 那一欄往上拉的黃線（不經過上方電源軌）
    ob.lead(d, C_CHIP + 1, "j", posts["ch1+"], bb.WIRE_RED, 404, free_dx=-60)
    neg_supply(d, posts["ch2-"])
    # 0 V：電源 COM（CH1− 與 CH2+ 串聯那一點）接下方「−」軌
    to_rail_left(d, posts["ch1-"], C_GND, "-b", bb.WIRE_BLACK, LANE["ch1m"], X_LEFT[0])


def chip_and_shared(d):
    """兩張圖共用的板上接線：晶片、腳 6 → 第 22 欄的紅線、R2。"""
    ob.dip8(d, C_CHIP)
    ob.dip8_labels(d, C_CHIP)
    # 腳 6 → 第 22 欄：紅線沿 h 列往左拉，再垂直跨溝槽下到 d 列（不壓過晶片本體）
    (x1, y1), (x2, y2) = bb.hole(C_CHIP + 2, "h"), bb.hole(C_OUT, "d")
    bb.wire(d, [(x1, y1), (x1, y1 - 13), (x2, y1 - 13), (x2, y2)], bb.WIRE_RED)
    bb.plug(d, (x1, y1))
    bb.plug(d, (x2, y2))
    m = bb.resistor(d, C_OUT, C_CHIP + 1, "b", BANDS_200K)               # R2：第 22 欄 ←→ 腳 2
    bb.badge(d, (m[0], m[1] + 44), "R2 200 kΩ", size=14, anchor="mm")


def legend(d, x, y):
    bb.text(d, (x, y), "線的顏色", size=16, fill=bb.INK)
    for i, (col, s) in enumerate([
        (bb.WIRE_RED, "紅線：+15 V 與腳 6 → 第 22 欄"), (bb.WIRE_ORANGE, "−15 V（電源 CH2−）"),
        (bb.WIRE_BLACK, "0 V 共地（下方 −軌）"), (bb.WIRE_YELLOW, "板上跳線"),
        (bb.MEAS_RED, "訊號產生器蕊線"), ((250, 214, 90), "示波器 CH1 = V_in"),
        ((110, 212, 250), "示波器 CH2 = V_out"),
    ]):
        yy = y + 32 + i * 28
        d.line([(x, yy), (x + 34, yy)], fill=col, width=7)
        bb.text(d, (x + 46, yy), s, size=14, fill=bb.INK2, anchor="lm")


def fig(exp: int):
    img, d = bb.new_canvas()
    if exp == 1:
        bb.title(
            d, "Lab 4 實驗一：非反相放大器（uA741，R1 = 100 kΩ、R2 = 200 kΩ，A_v = +3）",
            "照同學 A 當天的麵包板還原：晶片在第 32–35 欄，腳 6 用紅線拉到第 22 欄，R2 從第 22 欄跨回腳 2；\n"
            "R1 從腳 2 斜插進下方「−」軌（共地），腳 3 用黃線拉到第 38 欄再接訊號。±15 V 不走電源軌，直接夾在晶片的線上。")
    else:
        bb.title(
            d, "Lab 4 實驗二：反相放大器（uA741，R1 = 100 kΩ、R2 = 200 kΩ，A_v = −2）",
            "和實驗一同一塊板，晶片、紅線、R2 都不動；R1 改成從腳 2 橫插到第 40 欄、訊號從第 40 欄進，\n"
            "腳 3 改用黃線接下方「−」軌（共地）。示波器 CH1 跟著移到第 40 欄。")

    sup = ob.psu_bipolar(d, 56, 128)
    fg = ob.fgen(d, 500, 128, [("CH1", "1.000 kHz", "正弦波，Ampl 8.00 Vpp（＝4 V 峰值）")],
                 two_ch=False)
    sc = ob.scope(d, 960, 128, "示波器 Keysight EDUX1052G",
                  "CH1 = V_in（2 V/格）", "CH2 = V_out（5 V/格）")

    bb.draw_board(d)
    power(d, sup)
    chip_and_shared(d)

    if exp == 1:
        m = resistor_any(d, bb.hole(C_CHIP + 1, "a"), bb.hole(C_CHIP + 5, "-b"), BANDS_100K)
        bb.badge(d, (m[0] + 54, m[1] - 4), "R1 100 kΩ → 地", size=14, anchor="lm")
        ob.jump(d, C_CHIP + 2, "c", C_IN1, "c", bow=-14)      # 腳 3 → 第 38 欄
        c_in, r_sig, r_ch1 = C_IN1, "b", "d"
    else:
        m = bb.resistor(d, C_CHIP + 1, C_R1, "c", BANDS_100K)  # R1：腳 2 ←→ 第 40 欄
        bb.badge(d, (m[0] + 6, m[1] + 44), "R1 100 kΩ", size=14, anchor="mm")
        ob.jumper_b(d, C_CHIP + 2, "a", "-b", lane_dx=-10)     # 腳 3 → 共地
        c_in, r_sig, r_ch1 = C_R1, "a", "b"

    # 訊號產生器：蕊線插進輸入那一欄、地線接下方 −軌
    ob.lead(d, c_in, r_sig, fg[("ch1", "+")], bb.MEAS_RED, 404, free_dx=62)
    to_rail_left(d, fg[("ch1", "-")], C_GEN_G, "-b", bb.WIRE_BLACK, LANE["gen_gnd"], X_LEFT[1])
    # 示波器：CH1 夾輸入、CH2 夾第 22 欄（腳 6 拉過來的那一欄）
    ob.lead(d, c_in, r_ch1, sc["ch1"], (250, 214, 90), 380, free_dx=90)
    ob.lead(d, C_OUT, "a", sc["ch2"], (110, 212, 250), 404, free_dx=-56)
    to_rail_left(d, sc["gnd"], C_SC_G, "-b", bb.WIRE_BLACK, LANE["sc_gnd"], X_LEFT[2])

    legend(d, 1430, 128)

    rows = [
        ("uA741", "第 32–35 欄，缺口朝左、橫跨溝槽", "下排 e 列左到右＝腳 1/2/3/4；上排 f 列＝腳 8/7/6/5"),
        ("+15 V", "紅夾夾住第 33 欄（腳 7）往上拉的線", "同學 A 沒用上方電源軌；用軌也一樣，只要腳 7 吃到 +15 V"),
        ("−15 V", "黑夾夾住第 35 欄（腳 4）往下拉的紅線", "接電源 CH2−"),
        ("0 V 共地", "下方靠內的「−」軌", "電源 COM、產生器地線、示波器地夾都夾這條"),
        ("腳 6 → 第 22 欄", "紅線：第 34 欄 h 列 → 第 22 欄 d 列（跨溝槽）", "把輸出拉到晶片左邊，探棒才好夾"),
        ("R2 200 kΩ", "下半部 b 列，第 22 欄 → 第 33 欄（腳 2）", "紅黑黑橙棕；回授：輸出 ←→ 反相端"),
        ("示波器 CH2", "第 22 欄 a 列", "同學 A 的探棒勾在這一欄的線頭上"),
    ]
    rows += ([("R1 100 kΩ", "第 33 欄 a 列（腳 2）斜插進下方 −軌", "實驗一：R1 的另一端是地"),
              ("腳 3 → 第 38 欄", "黃線：第 34 欄 c 列 → 第 38 欄 c 列", "把非反相端拉離晶片"),
              ("訊號蕊線／CH1", "第 38 欄 b 列／d 列", "非反相端直接吃訊號；CH1 量的就是腳 3")]
             if exp == 1 else
             [("R1 100 kΩ", "下半部 c 列，第 33 欄（腳 2）→ 第 40 欄", "實驗二：反相端的輸入阻抗就是這顆 R1"),
              ("腳 3 → 共地", "黃線：第 34 欄 a 列 → 下方 −軌", "非反相端務必接地，不可懸空"),
              ("訊號蕊線／CH1", "第 40 欄 a 列／b 列", "CH1 量的是 R1 左端，不是腳 2")])
    y = 1000
    bb.text(d, (60, y - 34), "接線清單（照這個順序插，插完一條打一個勾）", size=17, fill=bb.INK)
    bb.table(d, 60, y, ["元件／線", "插在哪", "備註"], [300, 480, 700], rows)

    bb.callout(d, (60, 1352),
               "通電前先確認：① 電源輸出先關掉再接線；② uA741 缺口朝左，別插反；③ 訊號產生器的地、電源的 0 V、\n"
               "示波器的地夾全部夾在下方「−」軌；④ 開電源後先用電表量腳 7 與腳 4 對地，應該是 +15 V 與 −15 V，再接訊號。",
               size=15)
    return img


def main() -> int:
    bb.H = 1450
    os.makedirs(OUT_DIR, exist_ok=True)
    for n in (1, 2):
        p = os.path.normpath(os.path.join(OUT_DIR, f"lab4-exp{n}-breadboard.png"))
        fig(n).save(p)
        print("寫出", p)
    missing = bb.check_glyphs()
    if missing:
        print("字型缺字（會變成空心方框）：", " ".join(missing), file=sys.stderr)
        return 1
    print("字型檢查：全部可畫")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
