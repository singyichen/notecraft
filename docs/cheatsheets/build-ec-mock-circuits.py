#!/usr/bin/env python3
"""電子學期末「計算題模擬卷」各題的電路圖，風格比照 Razavi 投影片（深藍、粗斜體變數、三橫線接地）。

輸出：public/note-images/ec-final-mock/<題號>.svg，由 電子學實作系列-期末考計算題模擬卷.mdx 以 Markdown 圖片引用，
列印用的空白作答卷（scripts/final-blank-pdf/build-blank.mjs）也用同一批圖。
用法：python3 docs/cheatsheets/build-ec-mock-circuits.py（只用標準函式庫）

- 數值一律照題幹；圖上不寫題目要求的答案（例：D3 不寫電路名稱、B2 只畫兩個量測點不畫曲線）。
- D1 的題目就是「畫出電路」，所以 d1-symbols／d1-circuit 只能放在詳解裡。
- 標籤語法：V_{in} 變成斜體 V 加下標，$X$ 是單獨的斜體，其餘照字面。
- 座標 y 往下；版面大小由內容的邊界自動算出，加元件不用自己改 viewBox。
"""
import os
import re

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'note-images', 'ec-final-mock')
INK = '#000080'
FS = 17


class Fig:
    def __init__(self):
        self.el = []
        self.xs, self.ys = [], []

    def see(self, *pts):
        for x, y in pts:
            self.xs.append(x)
            self.ys.append(y)

    def path(self, d, w=1.8, fill='none'):
        self.el.append(f'<path d="{d}" stroke-width="{w}" fill="{fill}"/>')

    # ---- 接線與文字 ----
    def wire(self, *pts, w=1.8):
        self.see(*pts)
        self.path('M' + 'L'.join(f'{x:g},{y:g}' for x, y in pts), w)

    def dot(self, x, y):
        self.el.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{INK}" stroke="none"/>')

    def text(self, x, y, s, anchor='start', size=FS):
        """y 是文字的垂直中線。"""
        out, width, pend = [], 0.0, ''
        for m in re.finditer(r'([A-Za-zμλω])_\{(.*?)\}|\$(.*?)\$|(.)', s):
            dy = f' dy="{pend}"' if pend else ''
            pend = ''
            if m[1]:
                out.append(f'<tspan font-style="italic"{dy}>{m[1]}</tspan>'
                           f'<tspan font-size="{size * .74:.1f}" dy="{size * .26:.1f}">{m[2]}</tspan>')
                pend = f'{-size * .26:.1f}'
                width += size * (.68 + .74 * .58 * len(m[2]))
            elif m[3]:
                out.append(f'<tspan font-style="italic"{dy}>{m[3]}</tspan>')
                width += size * .66 * len(m[3])
            else:
                c = {'&': '&amp;', '<': '&lt;', ' ': ' '}.get(m[4], m[4])
                out.append(f'<tspan{dy}>{c}</tspan>' if dy else c)
                width += size * (.3 if m[4] in ' .,()' else .6)
        x0 = {'start': x, 'middle': x - width / 2, 'end': x - width}[anchor]
        self.see((x0, y - size * .6), (x0 + width, y + size * .6))
        self.el.append(f'<text x="{x:g}" y="{y + size * .35:.1f}" font-size="{size}" text-anchor="{anchor}">{"".join(out)}</text>')

    def term(self, x, y, label='', side='r'):
        self.el.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#fff" stroke-width="1.8"/>')
        self.see((x - 5, y - 5), (x + 5, y + 5))
        if label:
            self.text(x + 10 if side == 'r' else x - 10, y, label, 'start' if side == 'r' else 'end')

    # ---- 兩端子元件：畫在 (x1,y1)→(x2,y2) 中央，兩邊自動補線 ----
    def _two(self, a, b, half):
        (x1, y1), (x2, y2) = a, b
        n = abs(x2 - x1) + abs(y2 - y1)
        ux, uy = (x2 - x1) / n, (y2 - y1) / n
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        self.wire(a, (cx - ux * half, cy - uy * half))
        self.wire((cx + ux * half, cy + uy * half), b)
        return lambda t, s: (cx + ux * t - uy * s, cy + uy * t + ux * s)

    def _label(self, a, b, label, side, gap=14):
        if not label:
            return
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if a[1] == b[1]:
            self.text(cx, cy + (gap + 5 if side == 'b' else -gap - 5), label, 'middle')
        else:
            self.text(cx + (-gap if side == 'l' else gap), cy, label, 'end' if side == 'l' else 'start')

    def res(self, a, b, label='', side=None, label2=''):
        p = self._two(a, b, 18)
        pts = [p(-18, 0)] + [p(-15 + 6 * i, 7 * (-1) ** i) for i in range(6)] + [p(18, 0)]
        self.wire(*pts)
        self._label(a, b, label, side or 't')
        self._label(a, b, label2, {'l': 'r', 'r': 'l'}.get(side, 'b'))

    def cap(self, a, b, label='', side=None, polar=False):
        p = self._two(a, b, 4)
        self.wire(p(-4, -12), p(-4, 12), w=3)
        if polar:
            q = [p(9, -12), p(0, 0), p(9, 12)]
            self.path('M{:g},{:g}Q{:g},{:g} {:g},{:g}'.format(*q[0], *q[1], *q[2]), 3)
            self.text(*p(-14, -11), '+', 'middle', 15)
        else:
            self.wire(p(4, -12), p(4, 12), w=3)
        self._label(a, b, label, side or 't', 18 if side else 22)

    def diode(self, a, b, label='', side=None, led=False):
        p = self._two(a, b, 9)
        tri = [p(-9, -10), p(-9, 10), p(9, 0)]
        self.path('M' + 'L'.join(f'{x:g},{y:g}' for x, y in tri) + 'Z', 1.8, INK)
        self.wire(p(9, -11), p(9, 11), w=3)
        if led:
            for t in (-6, 5):
                self.arrow(p(t, -15), p(t + 10, -27), 1.5, 6)
        self._label(a, b, label, side or 't', 18)

    def arrow(self, a, b, w=1.8, h=9):
        (x1, y1), (x2, y2) = a, b
        n = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5
        ux, uy = (x2 - x1) / n, (y2 - y1) / n
        bx, by = x2 - ux * h, y2 - uy * h
        self.wire(a, (bx, by), w=w)
        s = h * .5
        self.see(b)
        self.path(f'M{x2:g},{y2:g}L{bx - uy * s:.1f},{by + ux * s:.1f}L{bx + uy * s:.1f},{by - ux * s:.1f}Z', .5, INK)

    def current(self, x, y, label, side='l'):
        """接線上往下的電流箭頭。"""
        self.path(f'M{x},{y + 8}L{x - 6},{y - 8}L{x + 6},{y - 8}Z', .5, INK)
        self.text(x + (-13 if side == 'l' else 13), y, label, 'end' if side == 'l' else 'start')

    # ---- 電源與接地 ----
    def gnd(self, x, y):
        self.wire((x, y), (x, y + 8))
        for i, h in enumerate((13, 8, 4)):
            self.wire((x - h, y + 9 + i * 7), (x + h, y + 9 + i * 7), w=3.4)

    def rail(self, x, y, label, side='r'):
        self.wire((x - 15, y), (x + 15, y), w=3.4)
        self.text(x + (22 if side == 'r' else -22), y, label, 'start' if side == 'r' else 'end')

    def vsrc(self, x, y1, y2, label='', side='l', mark='pm'):
        cy = (y1 + y2) / 2
        self.wire((x, y1), (x, cy - 16))
        self.wire((x, cy + 16), (x, y2))
        self.el.append(f'<circle cx="{x}" cy="{cy}" r="16" fill="none" stroke-width="1.8"/>')
        self.see((x - 16, cy), (x + 16, cy))
        if mark == 'ac':
            self.path(f'M{x - 9},{cy}q4.5,-11 9,0t9,0', 1.8)
        elif mark == 'pm':
            self.text(x, cy - 7, '+', 'middle', 14)
            self.text(x, cy + 7, '−', 'middle', 14)
        else:
            self.text(x, cy, mark, 'middle', 16)
        self.text(x + (-23 if side == 'l' else 23), cy, label, 'end' if side == 'l' else 'start')

    def batt(self, x, y1, y2, label='', side='l', var=False):
        cy = (y1 + y2) / 2
        self.wire((x, y1), (x, cy - 4))
        self.wire((x, cy + 4), (x, y2))
        self.wire((x - 16, cy - 4), (x + 16, cy - 4), w=3)
        self.wire((x - 8, cy + 4), (x + 8, cy + 4), w=3)
        self.text(x + (-13 if var else 13), cy - 15, '+', 'middle', 15)
        self.text(x + 13, cy + 14, '−', 'middle', 15)
        if var:
            self.arrow((x - 18, cy + 17), (x + 20, cy - 19), 1.5)
        self.text(x + (-24 if side == 'l' else 26), cy, label, 'end' if side == 'l' else 'start')

    # ---- 主動元件 ----
    def opamp(self, x, y, plus_top=False, label='', power=False, pins=False):
        """左緣 x、中線 y；回傳 (上輸入, 下輸入, 輸出)。"""
        self.path(f'M{x},{y - 42}V{y + 42}L{x + 78},{y}Z', 3)
        self.see((x, y - 42), (x + 78, y + 42))
        top, bot = ('+', '−') if plus_top else ('−', '+')
        self.text(x + 13, y - 20, top, 'middle', 19)
        self.text(x + 13, y + 20, bot, 'middle', 19)
        if label:
            self.text(x + 37, y, label, 'middle', 16)
        if power:
            vp, vn = power
            e = 42 * (1 - 48 / 78)
            self.wire((x + 48, y - e), (x + 48, y - 46))
            self.wire((x + 48, y + e), (x + 48, y + 46))
            self.text(x + 48, y - 56, vp, 'middle', 15)
            self.text(x + 48, y + 57, vn, 'middle', 15)
        if pins:
            for px, py, n in ((x - 9, y - 30, '2'), (x - 9, y + 30, '3'), (x + 86, y - 11, '6'), (x + 57, y - 27, '7'), (x + 57, y + 28, '4')):
                self.text(px, py, n, 'middle', 13)
        return (x, y - 20), (x, y + 20), (x + 78, y)

    def mos(self, x, y, label='', p=False, flip=False):
        """閘極接點 (x,y)；回傳 (上端, 下端)。NMOS 上 D 下 S，PMOS 上 S 下 D；flip 把閘極放到右邊。"""
        k = -1 if flip else 1
        self.wire((x, y - 14), (x, y + 14), w=4)
        self.wire((x + 8 * k, y - 18), (x + 8 * k, y + 18), w=4)
        ex = x + 32 * k
        if p:
            self.arrow((ex, y - 13), (x + 10 * k, y - 13), 1.8, 11)
            self.wire((x + 8 * k, y + 13), (ex, y + 13), (ex, y + 34))
            self.wire((ex, y - 13), (ex, y - 34))
        else:
            self.wire((x + 8 * k, y - 13), (ex, y - 13), (ex, y - 34))
            self.arrow((x + 8 * k, y + 13), (ex, y + 13), 1.8, 11)
            self.wire((ex, y + 13), (ex, y + 34))
        self.text(ex + 8 * k, y, label, 'end' if flip else 'start')
        return (ex, y - 34), (ex, y + 34)

    def isrc(self, x, y1, y2, label='', side='l', up=False):
        cy = (y1 + y2) / 2
        self.wire((x, y1), (x, cy - 16))
        self.wire((x, cy + 16), (x, y2))
        self.el.append(f'<circle cx="{x}" cy="{cy}" r="16" fill="none" stroke-width="1.8"/>')
        self.see((x - 16, cy), (x + 16, cy))
        d = -9 if up else 9
        self.arrow((x, cy - d), (x, cy + d))
        self.text(x + (-23 if side == 'l' else 23), cy, label, 'end' if side == 'l' else 'start')

    def npn(self, x, y, label=''):
        self.wire((x, y - 20), (x, y + 20), w=4)
        self.wire((x, y - 8), (x + 28, y - 24), (x + 28, y - 38))
        self.arrow((x, y + 8), (x + 28, y + 24), 1.8, 12)
        self.wire((x + 28, y + 24), (x + 28, y + 38))
        self.text(x + 36, y, label)
        return (x + 28, y - 38), (x + 28, y + 38)

    def box(self, x, y, w, h, label):
        self.el.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke-width="3"/>')
        self.see((x, y), (x + w, y + h))
        self.text(x + w / 2, y + h / 2, label, 'middle')

    def summing(self, x, y, sign='−'):
        """相加點：左進 +、下進 sign（回授路徑的正負號）。"""
        self.el.append(f'<circle cx="{x}" cy="{y}" r="14" fill="none" stroke-width="1.8"/>')
        self.wire((x - 7, y), (x + 7, y))
        self.wire((x, y - 7), (x, y + 7))
        self.text(x - 23, y - 11, '+', 'middle', 15)
        self.text(x + 12, y + 24, sign, 'middle', 17)


def save(name, rows):
    """rows：[[(Fig, 圖說), …], …]，同一列的小圖頂端對齊、圖說齊底。"""
    gap, pad, body, y, full = 44, 18, [], 18, 0
    sizes = [sum(max(f.xs) - min(f.xs) for f, _ in r) + gap * (len(r) - 1) for r in rows]
    full = max(sizes)
    for r, rw in zip(rows, sizes):
        x = pad + (full - rw) / 2
        h = max(max(f.ys) - min(f.ys) for f, _ in r)
        for f, capn in r:
            w = max(f.xs) - min(f.xs)
            body.append(f'<g transform="translate({x - min(f.xs):.1f} {y - min(f.ys):.1f})">{"".join(f.el)}</g>')
            if capn:
                body.append(f'<text x="{x + w / 2:.1f}" y="{y + h + 28:.1f}" font-size="18" text-anchor="middle" '
                            f'style="font-family:\'Times New Roman\',Times,serif;font-weight:400">{capn}</text>')
            x += w + gap
        y += h + (36 if any(c for _, c in r) else 0) + 26
    W, H = round(full + 2 * pad), round(y - 26 + 18)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           f'<rect width="{W}" height="{H}" fill="#fff"/>'
           f'<g stroke="{INK}" stroke-linecap="round" stroke-linejoin="round">'
           f'<style>text{{font-family:Arial,Helvetica,sans-serif;font-weight:700;fill:{INK};stroke:none}}</style>'
           + ''.join(body) + '</g></svg>\n')
    with open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8') as fh:
        fh.write(svg)
    print(f'{name}.svg {W}x{H}')


# ---------- 重複出現的電路 ----------
PWR = ('+15 V', '−15 V')


def noninv(r1, r2, vin='V_{in}', label='', power=False, rs='', feedback=True):
    """非反相放大器：訊號接 + 端，R1 由輸出接回 − 端，R2 由 − 端接地。"""
    f = Fig()
    ip, im, o = f.opamp(130, 80, plus_top=True, label=label, power=power)
    if rs:
        f.res((20, 60), (120, 60), rs)
        f.wire((120, 60), ip)
    else:
        f.wire((20, 60), ip)
    f.vsrc(20, 60, 125, vin, mark='ac')
    f.gnd(20, 125)
    f.wire(o, (268, 80))
    f.term(272, 80, 'V_{out}')
    if feedback:
        f.dot(236, 80)
        f.res((236, 80), (236, 165), r1, 'r')
        f.dot(236, 165)
        f.wire((236, 165), (104, 165), (104, 100), im)
        f.res((236, 165), (236, 235), r2, 'r')
        f.gnd(236, 235)
    else:
        f.wire(im, (104, 100), (104, 130))
        f.res((104, 130), (104, 195), r2, 'r')
        f.gnd(104, 195)
    return f


def inv(r1, r2, vin='V_{in}', label='', power=False, rs='', swapped=False, feedback=True, pins=False, x_node=False):
    """反相放大器：訊號經 R2 進 − 端，R1 由輸出接回 − 端，+ 端接地；swapped 把兩隻輸入腳對調。"""
    f = Fig()
    s = 110 if rs else 0
    a, b, o = f.opamp(170 + s, 120, plus_top=swapped, label=label, power=power, pins=pins)
    n = 135 + s
    if rs:
        f.res((20, 100), (130, 100), rs)
    f.res((20 + s, 100), (n, 100), r2)
    f.wire((n, 100), a)
    f.vsrc(20, 100, 170, vin, mark='ac')
    f.gnd(20, 170)
    f.wire(b, (150 + s, 140), (150 + s, 165))
    f.gnd(150 + s, 165)
    f.wire(o, (314 + s, 120))
    f.term(318 + s, 120, 'V_{out}')
    if feedback:
        top = 36 if power else 52
        f.dot(n, 100)
        f.wire((n, 100), (n, top))
        f.res((n, top), (278 + s, top), r1)
        f.wire((278 + s, top), (278 + s, 120))
        f.dot(278 + s, 120)
    if x_node:
        f.text(n - 12, 84, '$X$', 'middle')
    return f


def invsum(v1, v2, r1, r2, rf, out='V_{out}'):
    """反相加法器。"""
    f = Fig()
    im, ip, o = f.opamp(190, 120)
    f.term(26, 100, v1, 'l')
    f.term(26, 165, v2, 'l')
    f.res((30, 100), (145, 100), r1)
    f.res((30, 165), (145, 165), r2)
    f.wire((145, 165), (145, 46))
    f.dot(145, 100)
    f.wire((145, 100), im)
    f.res((145, 46), (298, 46), rf)
    f.wire((298, 46), (298, 120))
    f.dot(298, 120)
    f.wire(ip, (170, 140), (170, 180))
    f.gnd(170, 180)
    f.wire(o, (330, 120))
    f.term(334, 120, out)
    return f


def diffamp(v1, v2, r, common='', out='V_{out}'):
    """減法器：V1 走 + 那一路、V2 走 − 那一路，四顆電阻都是 r；common 時兩路接同一個訊號。"""
    f = Fig()
    im, ip, o = f.opamp(190, 120)
    f.res((30, 100), (145, 100), r)
    f.res((30, 170), (145, 170), r)
    if common:
        f.wire((30, 100), (30, 170))
        f.dot(30, 135)
        f.wire((30, 135), (4, 135))
        f.term(0, 135, common, 'l')
    else:
        f.term(26, 100, v2, 'l')
        f.term(26, 170, v1, 'l')
    f.dot(145, 100)
    f.wire(im, (145, 100), (145, 46))
    f.res((145, 46), (298, 46), r)
    f.wire((298, 46), (298, 120))
    f.dot(298, 120)
    f.dot(145, 170)
    f.wire((145, 170), (168, 170), (168, 140), ip)
    f.res((145, 170), (145, 240), r, 'r')
    f.gnd(145, 240)
    f.wire(o, (330, 120))
    f.term(334, 120, out)
    return f


def biased_mos(vgs, vds, lines=(), idl='I_{D}'):
    """單顆 NMOS：閘極與汲極各接一個電壓源。"""
    f = Fig()
    d, s = f.mos(110, 110, 'M_{1}')
    f.wire((30, 110), (110, 110))
    f.batt(30, 110, 190, vgs)
    f.gnd(30, 190)
    f.wire(s, (142, 190))
    f.gnd(142, 190)
    f.wire(d, (142, 30), (235, 30), (235, 80))
    f.batt(235, 80, 190, vds, 'r')
    f.gnd(235, 190)
    f.current(142, 54, idl)
    for i, t in enumerate(lines):
        f.text(320, 60 + i * 28, t)
    return f


def cs(vdd, rd, rdv, idl='I_{D}'):
    """共源級的汲極側；回傳 Fig，閘極接點在 (120,170)。"""
    f = Fig()
    d, s = f.mos(120, 170, 'M_{1}')
    f.rail(152, 20, vdd)
    f.res((152, 20), (152, 90), rd, 'l', rdv)
    f.wire((152, 90), d)
    f.wire(s, (152, 250))
    f.gnd(152, 250)
    if idl:
        f.current(152, 103, idl)
    return f


# ---------- 模擬卷 A ----------
def a1():
    save('a1', [[(biased_mos('V_{GS} = 1.0 V', 'V_{DS}', [
        'V_{DS} = 1.2 V  in (a)', 'V_{DS} = 0.2 V  in (b)', '$W$/$L$ = 10', 'V_{TH} = 0.4 V']), '')]])


def a2():
    f = cs('V_{DD} = 2.5 V', 'R_{D}', '4 kΩ')
    f.dot(152, 136 - 8)
    f.text(163, 128, '$X$')
    f.text(200, 170, '$W$/$L$ = 20')
    f.wire((40, 170), (120, 170))
    f.batt(40, 170, 250, '1.1 V')
    f.gnd(40, 250)
    save('a2', [[(f, '')]])


def a3():
    save('a3', [[(noninv('R_{1} = 200 kΩ', 'R_{2} = 100 kΩ', label='A_{0}'), '')]])


def a4():
    save('a4', [[(invsum('V_{in1}', 'V_{in2}', 'R_{1} = 10 kΩ', 'R_{2} = 10 kΩ', 'R_{f} = 10 kΩ'), '')]])


def a5():
    f = Fig()
    f.text(14, 60, '$X$', 'end')
    f.arrow((22, 60), (76, 60))
    f.summing(90, 60)
    f.arrow((104, 60), (170, 60))
    f.box(170, 36, 130, 48, 'A_{1} = 1000')
    f.arrow((300, 60), (410, 60))
    f.text(418, 60, '$Y$')
    f.dot(355, 60)
    f.wire((355, 60), (355, 140), (300, 140))
    f.arrow((355, 140), (290, 140))
    f.box(180, 116, 110, 48, '$K$ = 0.1')
    f.wire((180, 140), (90, 140))
    f.arrow((90, 140), (90, 74))
    f.text(235, 18, 'open-loop BW = 1 kHz', 'middle', 15)
    save('a5', [[(f, '')]])


# ---------- 模擬卷 B ----------
def b1():
    save('b1', [[(biased_mos('V_{GS}', 'V_{DS}', [
        'V_{GS} − V_{TH} = 0.25 V', 'λ = 0.05 V⁻¹', 'saturation region'], 'I_{D} = 0.5 mA'), '')]])


def b2():
    f = Fig()
    d, s = f.mos(110, 130, 'M_{1}')
    f.wire((30, 130), (110, 130))
    f.batt(30, 130, 210, 'V_{GS}', var=True)
    f.gnd(30, 210)
    f.wire(s, (142, 210))
    f.gnd(142, 210)
    f.vsrc(142, 30, 96, 'I_{D}', mark='A')
    f.wire((142, 30), (240, 30), (240, 100))
    f.batt(240, 100, 210, 'V_{DS}', 'r')
    f.gnd(240, 210)
    g = Fig()
    g.arrow((0, 210), (230, 210))
    g.arrow((0, 210), (0, 10))
    g.text(236, 210, 'V_{GS} (V)')
    g.text(10, 12, 'I_{D} (mA)')
    for v, i in ((1.0, .10), (1.5, .40)):
        x, y = v * 125, 210 - i * 370
        g.el.append(f'<path d="M0,{y}H{x}V210" stroke-width="1.2" stroke-dasharray="4 4" fill="none"/>')
        g.el.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{INK}" stroke="none"/>')
        g.text(x, 225, f'{v:.1f}', 'middle', 15)
        g.text(-8, y, f'{i:.2f}', 'end', 15)
    save('b2', [[(f, 'measurement setup'), (g, 'recorded points')]])


def b3():
    save('b3', [[(inv('R_{1} = 40 kΩ', 'R_{2} = 10 kΩ', rs='R_{S} = 2 kΩ'), '(b)')],
                [(noninv('R_{1}', 'R_{2}', rs='R_{S} = 2 kΩ'), '(c)')]])


def b4():
    save('b4', [[(diffamp('V_{in1}', 'V_{in2}', '10 kΩ'), '(a)'),
                 (diffamp('', '', '10 kΩ', common='V_{CM}'), '(b)')]])


def b5():
    f = noninv('R_{1}', 'R_{2}', label='A_{0}')
    for i, t in enumerate(('A_{0} = 10⁵', 'pole at 10 Hz', '$K$ = R_{2}/(R_{1} + R_{2}) = 0.01')):
        f.text(350, 66 + i * 28, t)
    save('b5', [[(f, '')]])


# ---------- 模擬卷 C ----------
def c1():
    f = cs('V_{DD} = 3 V', 'R_{D}', '10 kΩ', 'I_{D} = 200 μA')
    f.wire((152, 128), (236, 128))
    f.dot(152, 128)
    f.term(240, 128, 'V_{out}')
    f.wire((40, 170), (120, 170))
    f.vsrc(40, 170, 230, 'v_{in}', mark='ac')
    f.batt(40, 230, 290, 'V_{GS}')
    f.gnd(40, 290)
    f.text(200, 172, 'λ = 0.1 V⁻¹')
    f.text(200, 200, 'V_{GS} − V_{TH} = 0.4 V')
    save('c1', [[(f, '')]])


def c2():
    f = Fig()
    d, s = f.mos(120, 230, 'M_{1}')
    f.rail(152, 20, '5 V')
    f.res((152, 20), (152, 95), '220 Ω', 'l')
    f.diode((152, 95), (152, 160), '2 V', 'l', led=True)
    f.text(190, 127, 'LED')
    f.wire((152, 160), d)
    f.current(152, 177, 'I_{LED}')
    f.wire(s, (152, 280))
    f.gnd(152, 280)
    f.wire((46, 230), (120, 230))
    f.term(42, 230, '5 V', 'l')
    save('c2', [[(f, '')]])


def c3():
    save('c3', [[(noninv('R_{1} = 200 kΩ', 'R_{2} = 100 kΩ', power=PWR), '(a)'),
                 (inv('R_{1} = 200 kΩ', 'R_{2} = 100 kΩ', power=PWR), '(b)')]])


def c4():
    f = Fig()
    ip, im, o = f.opamp(190, 100, plus_top=True)
    f.term(26, 80, 'V_{in1}', 'l')
    f.term(26, 145, 'V_{in2}', 'l')
    f.res((30, 80), (145, 80), 'R_{1} = 10 kΩ')
    f.res((30, 145), (145, 145), 'R_{2} = 10 kΩ')
    f.wire((145, 145), (145, 80), ip)
    f.dot(145, 80)
    f.wire(o, (330, 100))
    f.term(334, 100, 'V_{out}')
    f.dot(298, 100)
    f.res((298, 100), (298, 185), 'R_{3} = 10 kΩ', 'r')
    f.dot(298, 185)
    f.wire((298, 185), (168, 185), (168, 120), im)
    f.res((298, 185), (298, 255), 'R_{4} = 10 kΩ', 'r')
    f.gnd(298, 255)
    save('c4', [[(f, '')]])


def c5():
    f = Fig()
    f.text(-58, 140, 'V_{in}', 'end')
    f.arrow((-52, 140), (-14, 140))
    # 三級 CS 反相三次，開路增益本身是負的；回授要用 + 才是負回授
    f.summing(0, 140, '+')
    f.wire((14, 140), (50, 140))
    f.wire((62, 20), (520, 20), w=3.4)
    f.text(530, 20, 'V_{DD}')
    for i in range(3):
        x = 50 + i * 170
        d, s = f.mos(x, 140, f'M_{{{i + 1}}}')
        dx = x + 32
        f.res((dx, 20), (dx, 85), 'R_{D}', 'r')
        f.wire((dx, 85), d)
        f.dot(dx, 95)
        f.gnd(dx, 174)
        cx = dx + 78
        f.wire((dx, 95), (cx, 95))
        f.dot(cx, 95)
        f.cap((cx, 95), (cx, 174), 'C_{1}', 'r')
        f.gnd(cx, 174)
        if i < 2:
            f.wire((cx, 95), (cx + 46, 95), (cx + 46, 140), (cx + 60, 140))
    f.wire((500, 95), (580, 95))
    f.term(584, 95, 'V_{out}')
    f.dot(555, 95)
    f.wire((555, 95), (555, 235), (330, 235))
    f.arrow((555, 235), (320, 235))
    f.box(230, 213, 90, 44, '$K$ = 1')
    f.wire((230, 235), (0, 235))
    f.arrow((0, 235), (0, 154))
    g = noninv('R_{1}', 'R_{2}', label='')
    g.text(350, 80 - 14, 'GBW = 1 MHz')
    g.text(350, 80 + 14, 'closed-loop gain = 10, 100')
    save('c5', [[(g, '(a), (b)')], [(f, '(c)')]])


# ---------- 模擬卷 D ----------
def d1():
    def card(draw):
        f = Fig()
        draw(f)
        return f

    def mos(p):
        def go(f):
            f.wire((0, 60), (40, 60))
            f.mos(40, 60, p=p)
            f.text(-6, 60, 'G', 'end')
            f.text(72, 14, 'S' if p else 'D', 'middle')
            f.text(72, 106, 'D' if p else 'S', 'middle')
        return go

    def npn(f):
        f.wire((0, 60), (40, 60))
        f.npn(40, 60)
        f.text(-6, 60, 'B', 'end')
        f.text(68, 11, 'C', 'middle')
        f.text(68, 109, 'E', 'middle')

    def op(f):
        a, b, o = f.opamp(40, 60, power=('$V$+', '$V$−'))
        f.wire((10, 40), a)
        f.wire((10, 80), b)
        f.wire(o, (146, 60))
        f.text(4, 40, 'V_{in−}', 'end')
        f.text(4, 80, 'V_{in+}', 'end')
        f.text(152, 60, 'V_{out}')

    def dio(f):
        f.diode((0, 30), (90, 30))
        f.text(0, 56, 'anode', 'middle', 15)
        f.text(90, 56, 'cathode', 'middle', 15)

    save('d1-symbols', [
        [(card(mos(False)), 'NMOS'), (card(mos(True)), 'PMOS'), (card(npn), 'NPN'), (card(op), 'op amp')],
        [(card(dio), 'diode'), (card(lambda f: f.cap((0, 30), (80, 30))), 'capacitor'),
         (card(lambda f: f.cap((0, 30), (80, 30), polar=True)), 'electrolytic'), (card(lambda f: f.gnd(0, 18)), 'ground')]])
    f = inv('R_{1} = 200 kΩ', 'R_{2} = 100 kΩ', power=PWR, pins=True, label='')
    f.text(20, 218, '4 V peak, 1 kHz', 'middle', 15)
    save('d1-circuit', [[(f, '')]])


def d2():
    r1, r2 = 'R_{1} = 200 kΩ', 'R_{2} = 100 kΩ'
    save('d2', [[(noninv(r1, r2), '(a)'), (inv(r1, r2), '(b)')],
                [(noninv('', r2, feedback=False), '(c) from (a), feedback removed'), (inv('', r2, feedback=False), '(c) from (b), feedback removed')],
                [(inv(r1, r2, swapped=True), '(d)')]])


def d3():
    t = '10 kΩ'
    fol = Fig()
    ip, im, o = fol.opamp(80, 80, plus_top=True)
    fol.term(26, 60, 'v_{in}', 'l')
    fol.wire((30, 60), ip)
    fol.wire(im, (58, 100), (58, 145), (184, 145), (184, 80))
    fol.dot(184, 80)
    fol.wire(o, (212, 80))
    fol.term(216, 80, 'v_{out}')
    cmpr = Fig()
    ip, im, o = cmpr.opamp(130, 80, plus_top=True)
    cmpr.term(46, 60, 'v_{in}', 'l')
    cmpr.wire((50, 60), ip)
    cmpr.wire(im, (100, 100), (100, 215), (60, 215))
    cmpr.dot(60, 215)
    cmpr.rail(60, 130, '+15 V', 'l')
    cmpr.res((60, 130), (60, 215), '20 kΩ', 'l')
    cmpr.res((60, 215), (60, 285), t, 'l')
    cmpr.gnd(60, 285)
    cmpr.wire(o, (236, 80))
    cmpr.term(240, 80, 'v_{out}')
    amp = Fig()
    d, s = amp.mos(150, 170)
    amp.wire((70, 20), (200, 20), w=3.4)
    amp.text(208, 20, 'V_{DD}')
    amp.res((182, 20), (182, 100), 'R_{D}', 'r')
    amp.wire((182, 100), d)
    amp.dot(182, 120)
    amp.wire((182, 120), (228, 120))
    amp.term(232, 120, 'v_{out}')
    amp.wire(s, (182, 255))
    amp.gnd(182, 255)
    amp.res((96, 20), (96, 170), 'R_{1}', 'l')
    amp.res((96, 170), (96, 255), 'R_{2}', 'r')
    amp.gnd(96, 255)
    amp.dot(96, 170)
    amp.wire((96, 170), (150, 170))
    amp.cap((20, 170), (96, 170), 'C_{1}')
    amp.term(16, 170, 'v_{in}', 'l')
    save('d3', [[(invsum('v_{1}', 'v_{2}', t, t, t, 'v_{out}'), '(i)'), (diffamp('v_{1}', 'v_{2}', t, out='v_{out}'), '(ii)')],
                [(fol, '(iii)'), (cmpr, '(iv)'), (amp, '(v)')]])


def d4():
    save('d4', [[(invsum('v_{in1}', 'V_{in2} = +5 V', 'R_{1} = 10 kΩ', 'R_{2} = 10 kΩ', 'R_{3} = 10 kΩ'), '(a)'),
                 (diffamp('v_{in1}', 'V_{in2} = +5 V', '10 kΩ'), '(c)')]])


def d5():
    f = Fig()
    # 階梯：集極 → C → C → C → 基極，各節點經 R 接地
    f.wire((0, 130), (0, 200))
    xs = [0, 90, 180, 270]
    for a, b in zip(xs, xs[1:]):
        f.cap((a, 200), (b, 200), '$C$')
        f.dot(b, 200)
        f.res((b, 200), (b, 290), '$R$', 'l')
        f.gnd(b, 290)
    f.wire((270, 200), (330, 200))
    c, e = f.npn(330, 200, 'Q_{1}')
    f.wire((255, 20), (385, 20), w=3.4)
    f.text(393, 20, 'V_{CC} = 12 V')
    f.res((358, 20), (358, 110), 'R_{C}', 'l', '2 kΩ')
    f.wire((358, 110), c)
    f.dot(358, 130)
    # R_B 的接線在 y=130 跨過回授線：畫半圓跳線，不相接
    f.res((270, 20), (270, 110), 'R_{B}', 'l')
    f.wire((270, 110), (270, 123))
    f.path('M270,123A7,7 0 0 1 270,137')
    f.wire((270, 137), (270, 200))
    f.wire((0, 130), (430, 130))
    f.term(434, 130, 'V_{out}')
    f.wire(e, (358, 250))
    f.dot(358, 250)
    f.res((358, 250), (358, 325), 'R_{E}', 'l', '1 kΩ')
    f.gnd(358, 325)
    f.wire((358, 250), (440, 250))
    f.cap((440, 250), (440, 325), 'C_{E} = 1 μF', 'r')
    f.gnd(440, 325)
    f.text(135, 345, '$C$ = 1 nF,  $R$ = 6.34 kΩ + 160 Ω', 'middle', 16)
    save('d5', [[(f, '')]])


# ---------- 講義例題的列印版用圖（投影片原圖標了 virtual short／virtual ground，會提示解法） ----------
def ex8():
    save('ex8-3', [[(noninv('R_{1}', 'R_{2}', label='A_{0}'), '')]])
    save('ex8-4', [[(inv('R_{1}', 'R_{2}'), '')]])


# ---------- 講義 CH12 例題（第 11 題之後）：原圖有框線提示、C_comp 或補償後的極點，這裡只留題目 ----------
def ex12():
    def cg(feedback):
        f = Fig()
        f.rail(60, 20, 'V_{DD}')
        f.res((60, 20), (60, 90), 'R_{D}', 'l')
        d, s = f.mos(92, 170, 'M_{1}', flip=True)
        f.wire((60, 90), d)
        f.wire(s, (60, 225), (24, 225))
        f.term(20, 225, 'V_{in}', 'l')
        f.dot(60, 105)
        rl = 250 if feedback else 190
        f.wire((60, 105), (rl + 60, 105))
        f.term(rl + 64, 105, 'V_{out}')
        if feedback:
            f.dot(165, 105)
            f.res((165, 105), (165, 170), 'R_{1}', 'r')
            f.dot(165, 170)
            f.wire((92, 170), (165, 170))
            f.res((165, 170), (165, 235), 'R_{2}', 'r')
            f.gnd(165, 235)
        else:
            f.wire((92, 170), (122, 170))
            f.term(126, 170, 'V_{b}')
        f.dot(rl, 105)
        f.res((rl, 105), (rl, 215), 'R_{L} = R_{D}/2', 'r')
        f.gnd(rl, 215)
        return f
    save('ex12-8', [[(cg(False), '(a) without feedback'), (cg(True), '(b) with feedback')]])

    f = Fig()
    f.wire((96, 20), (264, 20), w=3.4)
    f.text(274, 20, 'V_{DD}')
    u3, d3_ = f.mos(150, 80, 'M_{3}', p=True, flip=True)
    u4, d4_ = f.mos(210, 80, 'M_{4}', p=True)
    f.wire((118, 20), u3)
    f.wire((242, 20), u4)
    f.wire((150, 80), (210, 80))
    f.dot(180, 80)
    f.wire((180, 80), (180, 130), (118, 130))
    f.dot(118, 130)
    u1, s1 = f.mos(86, 220, 'M_{1}')
    u2, s2 = f.mos(274, 220, 'M_{2}', flip=True)
    f.wire(d3_, u1)
    f.wire(d4_, u2)
    f.wire((46, 220), (86, 220))
    f.term(42, 220, 'V_{in}', 'l')
    f.dot(242, 145)
    f.wire((242, 145), (396, 145))
    f.term(400, 145, 'V_{out}')
    f.dot(350, 145)
    f.res((350, 145), (350, 220), 'R_{1}', 'r')
    f.dot(350, 220)
    f.wire((274, 220), (350, 220))
    f.res((350, 220), (350, 295), 'R_{2}', 'r')
    f.gnd(350, 295)
    f.text(362, 220, 'V_{F}')
    f.wire(s1, (118, 264), (242, 264), s2)
    f.dot(180, 264)
    f.isrc(180, 264, 330, 'I_{SS}', 'r')
    f.gnd(180, 330)
    save('ex12-10', [[(f, '')]])

    f = Fig()
    f.wire((160, 20), (345, 20), w=3.4)
    f.text(355, 20, 'V_{DD}')
    f.res((182, 20), (182, 110), 'R_{D1}', 'l')
    u, s = f.mos(150, 160, 'M_{1}')
    f.wire((182, 110), u)
    f.gnd(*s)
    f.dot(182, 110)
    f.wire((182, 110), (290, 110))
    u, s = f.mos(290, 110, 'M_{2}')
    f.res((322, 20), (322, 76), 'R_{D2}', 'l')
    f.gnd(*s)
    f.dot(322, 76)
    f.wire((322, 76), (446, 76))
    f.term(450, 76, 'V_{out}')
    f.dot(410, 76)
    f.wire((410, 76), (410, 270), (142, 270))
    u, s = f.mos(142, 270, 'M_{F}', flip=True)
    f.gnd(*s)
    f.wire((110, 160), u)
    f.dot(110, 160)
    f.current(110, 205, 'i_{F}', 'r')
    f.wire((20, 160), (150, 160))
    f.isrc(20, 160, 240, 'I_{in}', up=True)
    f.gnd(20, 240)
    save('ex12-11', [[(f, '')]])

    f = Fig()
    f.wire((66, 20), (298, 20), w=3.4)
    f.text(308, 20, 'V_{DD}')
    prev = (92, 20)
    for y, n, p, g in ((80, 4, True, 'V_{b3}'), (160, 3, True, 'V_{b2}'), (250, 2, False, 'V_{b1}'), (330, 1, False, 'V_{in}')):
        u, s = f.mos(60, y, f'M_{{{n}}}', p=p)
        f.wire(prev, u)
        prev = s
        f.wire((34, y), (60, y))
        f.term(30, y, g, 'l')
    f.gnd(*prev)
    f.dot(92, 205)
    f.text(80, 205, '$B$', 'end')
    f.text(80, 290, '$A$', 'end')
    f.wire((92, 205), (180, 205), (180, 80), (240, 80))
    u, s = f.mos(240, 80, 'M_{5}', p=True)
    f.wire((272, 20), u)
    u6, s6 = f.mos(240, 270, 'M_{6}')
    f.wire(s, u6)
    f.gnd(*s6)
    f.wire((214, 270), (240, 270))
    f.term(210, 270, 'V_{b4}', 'l')
    f.dot(272, 175)
    f.text(260, 175, '$X$', 'end')
    f.wire((272, 175), (326, 175))
    f.term(330, 175, 'V_{out}')
    save('ex12-42', [[(f, '')]])

    f = Fig()
    p1, p2, p3, dec = 150, 270, 345, 60
    f.arrow((60, 210), (60, 10))
    f.arrow((50, 170), (450, 170))
    f.text(54, 20, '20log|$H$|', 'end')
    f.text(44, 170, '0', 'end')
    f.text(458, 170, 'ω (log scale)')
    f.wire((60, 50), (p1, 50), (p2, 106), (p3, 176), (p3 + 16, 198), w=2.6)
    f.arrow((60, 250), (60, 450))
    f.arrow((50, 270), (450, 270))
    f.text(44, 270, '0', 'end')
    f.text(458, 270, 'ω (log scale)')
    f.text(50, 440, '∠$H$', 'end')
    import math
    ph = lambda x: -sum(math.degrees(math.atan(10 ** ((x - p) / dec))) for p in (p1, p2, p3))
    f.wire(*[(x, 270 - ph(x) * .55) for x in range(60, 441, 4)], w=2.6)
    for deg in (90, 180, 270):
        f.wire((55, 270 + deg * .55), (65, 270 + deg * .55))
        f.text(50, 270 + deg * .55 - (8 if deg == 270 else 0), f'−{deg}°', 'end', 15)
    for x, y, n in ((p1, 50, 1), (p2, 106, 2), (p3, 176, 3)):
        f.el.append(f'<path d="M{x},{y}V{270 - ph(x) * .55:.0f}" stroke-width="1.4" stroke-dasharray="4 4" fill="none"/>')
        f.text(x + 4, 188 if n < 3 else 158, f'ω_{{p{n}}}')
    save('ex12-43', [[(f, '')]])


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for fn in (a1, a2, a3, a4, a5, b1, b2, b3, b4, b5, c1, c2, c3, c4, c5, d1, d2, d3, d4, d5, ex8, ex12):
        fn()
