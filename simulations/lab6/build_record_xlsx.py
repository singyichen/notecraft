#!/usr/bin/env python3
"""產生 Lab 6 當天用的資料記錄簿 src/content/notes/_references/電子學實作系列/第十三週/Lab6-數據記錄.xlsx。
（放 notesDir 的 _references/ 底下，正式站也能從筆記右側抽屜開。）

四張工作表，欄位對齊講義第 9、10 頁的兩張表，再各多一欄可以互相驗算的量：

  1. 直流偏壓   講義步驟 2「量 BJT 偏壓」。V_B、V_E、V_C 三個讀值，算出 V_BE、V_CE、I_C；
                I_C 用 V_E / R_E 與 (V_CC − V_C) / R_C 兩種算法互相驗證。
  2. 頻率與Vpp  講義第 9 頁的表：V_pp 與 f 的理論／實測／誤差。f 同時記示波器的
                Freq 讀值與「游標量週期 T 再取倒數」，兩個應該一致。
  3. 各級相位   講義第 10 頁的表：三級各自的 V_pp 與相移；相移 = ΔT / T × 360°（講義的換算式），
                理論值同時給講義的 60°、理想階梯的精確值與 LTspice 值三欄。
  4. 參數影響   講義步驟 4「分析參數對振盪的影響」：現場最容易改的 V_CC 與拔掉 R33 兩項。

黃底 = 當天要填；藍字 = LTspice 預報值（2N2222 NXP 參數、V_CC = 12 V，元件分配為推定，見 README）。

用法：cd simulations/lab6 && ../lab1/.venv/bin/python build_record_xlsx.py [--force]
"""
from __future__ import annotations

import json
import os
import sys

from openpyxl import Workbook

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import record_xlsx as rx  # noqa: E402

OUT = os.path.join(HERE, '..', '..', 'src', 'content', 'notes', '_references', '電子學實作系列', '第十三週', 'Lab6-數據記錄.xlsx')
with open(os.path.join(HERE, 'ltspice-pred.json'), encoding='utf-8') as fh:
    P = json.load(fh)

F3, F2, F1, PCT = '0.000', '0.00', '0.0', '0.0%'

# 12/5 實測（從示波器與電源供應器照片判讀）。f 與 T 沒有 Freq 讀值，是照片格線估讀（約 5.1 格 × 20 µs）。
# 相位是 CH1 固定夾集極、CH2 依序換點，用示波器「相位移動(1→2)」量的累計值；第 2 級的單級值 = 98.72 − 45.94。
# 基極那一點 CH2 停在 500 mV/div、DC 耦合，示波器顯示「低信號」，沒量到。
MEAS = {
    'vcc': 12.09,
    'vpp': 2.27, 'f': 9800, 'T': 102.0,
    'stage_lead': [45.94, 98.72 - 45.94, None],
    'stage_pre_pp': [2.27, None, None],
}
M, OP, ID = P['main'], P['op'], P['ideal']
BLUE = rx.BLUE


def sheet_bias(wb):
    ws = wb.active
    ws.title = '直流偏壓'
    rx.title_block(ws, 'Lab 6 直流偏壓（講義第 9 頁步驟 2）',
                   '振盪中直接用 GDM-532 直流電壓檔量即可（電表取平均）；黑棒夾地。'
                   '要更乾淨的直流值就先拔掉 C1 讓它停振再量。', 7)
    r = rx.head(ws, 4, ['量', '實測 (V)', 'LTspice (V)', 'Tinkercad\n拔 C1 版 (V)', '偏差\n(實測 vs LTspice)',
                        '怎麼量／怎麼算', '備註'], widths=[16, 12, 12, 13, 14, 44, 30], height=40)
    rows = [
        ('V_CC', None, 12.0, 12.0, '電源供應器 CH1 設 12 V；用電表再量一次板上的 + 軌', ''),
        ('V_B', None, OP['b'], 1.32, '紅棒：基極那一欄（RB 下端）', '比 V_E 高約 0.65 V 才算導通'),
        ('V_E', None, OP['e'], 0.700, '紅棒：射極那一欄（RE 上端）', ''),
        ('V_C', None, OP['c'], 10.6, '紅棒：集極那一欄（RC 下端）', '要落在 V_E 與 V_CC 中間，留擺幅'),
    ]
    first = r
    for lab, _, pred, tk, how, why in rows:
        rx.put(ws, r, 1, lab, font=rx.BOLD)
        rx.put(ws, r, 2, MEAS['vcc'] if lab == 'V_CC' else None, fill=rx.FILL_IN, fmt=F3)
        rx.put(ws, r, 3, pred, font=BLUE, fmt=F3)
        rx.put(ws, r, 4, tk, fmt=F3)
        rx.put(ws, r, 5, rx.dev(f'B{r}', f'C{r}'), fmt=PCT)
        rx.put(ws, r, 6, how, font=rx.NOTE)
        rx.put(ws, r, 7, why, font=rx.NOTE)
        r += 1
    vcc, vb, ve, vc = (f'B{first + i}' for i in range(4))
    calc = [
        ('V_BE', f'=IF(OR({vb}="",{ve}=""),"",{vb}-{ve})', OP['b'] - OP['e'], 'V_B − V_E', '0.6–0.7 V＝順偏、在主動區'),
        ('V_CE', f'=IF(OR({vc}="",{ve}=""),"",{vc}-{ve})', OP['c'] - OP['e'], 'V_C − V_E', '> 0.3 V 才不是飽和'),
        ('I_C ≈ I_E (mA)', f'=IF({ve}="","",{ve}/1)', OP['Ic_mA'], 'V_E / R_E（R_E = 1 kΩ，所以 V 直接等於 mA）', ''),
        ('I_C 另一算法 (mA)', f'=IF(OR({vcc}="",{vc}=""),"",({vcc}-{vc})/2)', OP['Ic_mA'],
         '(V_CC − V_C) / R_C（R_C = 2 kΩ）', '和上一列差 > 5% 就去量 RC、RE 實際阻值'),
    ]
    for lab, fml, pred, how, why in calc:
        rx.put(ws, r, 1, lab, font=rx.BOLD)
        rx.put(ws, r, 2, fml, fmt=F3)
        rx.put(ws, r, 3, pred, font=BLUE, fmt=F3)
        rx.put(ws, r, 4, None)
        rx.put(ws, r, 5, rx.dev(f'B{r}', f'C{r}'), fmt=PCT)
        rx.put(ws, r, 6, how, font=rx.NOTE)
        rx.put(ws, r, 7, why, font=rx.NOTE)
        r += 1
    r += 1
    rx.note(ws, r, '偏壓是振盪的前提：V_BE 不到 0.6 V（截止）或 V_CE 小於 0.3 V（飽和），增益就不夠、一定不會振——先修偏壓再看示波器。')
    rx.note(ws, r + 1, '元件實測（接上電路前用電阻檔量；推定的元件分配以助教當天說明為準）', font=rx.BOLD)
    r += 2
    r = rx.head(ws, r, ['元件', '標稱', '實測', '位置', '', '', ''], height=22)
    for nm, nom, where in [('RB', '100 kΩ', 'V_CC → 基極'), ('RC', '2 kΩ', 'V_CC → 集極'), ('RE', '1 kΩ', '射極 → 地'),
                           ('R11 + R12', '6.34 k + 160 Ω', '第 1 級對地'), ('R21 + R22', '6.34 k + 160 Ω', '第 2 級對地'),
                           ('R31', '12 kΩ', '第 3 級對地（基極側）'), ('R32 ∥ R33', '1 k ∥ 2 k = 667 Ω', '接在 R31 下面')]:
        rx.put(ws, r, 1, nm)
        rx.put(ws, r, 2, nom)
        rx.put(ws, r, 3, None, fill=rx.FILL_IN)
        rx.put(ws, r, 4, where, font=rx.NOTE)
        r += 1
    rx.printable(ws, 7, r)


def sheet_freq(wb):
    ws = wb.create_sheet('頻率與Vpp')
    rx.title_block(ws, 'Lab 6 振盪頻率與輸出 V_pp（講義第 9 頁的表）',
                   '示波器 CH1 夾 Vout（Co 後面）或集極；探棒切 ×10；Auto Scale 後時基約 20–50 µs/div。', 7)
    r = rx.head(ws, 4, ['量', '理論值', 'LTspice', '實測值', '誤差 %\n(實測 vs 理論)', '誤差 %\n(實測 vs LTspice)', '說明'],
                widths=[20, 12, 12, 12, 14, 14, 50], height=40)
    f0 = P['f0_theory']
    items = [
        ('V_pp (V)', M['c_pp'], M['c_pp'], '講義沒有 V_pp 的公式，「理論值」欄沿用 LTspice 值。量 Vout 要等 Co 的直流漂移穩下來'),
        ('f_measured (Hz)', f0, M['f'], '理論 = 1/(2πRC√6)，R = 6.34 k + 160 = 6.5 kΩ、C = 1 nF → 10.0 kHz'),
        ('週期 T (µs)', 1e6 / f0, 1e6 / M['f'], '用游標量一個完整週期；1/T 要和上一列的 Freq 讀值一致'),
        ('V_pp 集極 (V)', M['c_pp'], M['c_pp'], '驗算用：CH 切 AC 耦合夾集極（Co 前面），應和 Vout 差不到 2%（Co 1 nF 對 ×10 探棒約 15 pF 的分壓）'),
    ]
    meas = [MEAS['vpp'], MEAS['f'], MEAS['T'], None]
    for (lab, th, lt, why), mv in zip(items, meas):
        rx.put(ws, r, 1, lab, font=rx.BOLD)
        rx.put(ws, r, 2, th, fmt='0' if th and th > 100 else F2)
        rx.put(ws, r, 3, lt, font=BLUE, fmt='0' if lt > 100 else F2)
        rx.put(ws, r, 4, mv, fill=rx.FILL_IN, fmt='0' if mv and mv > 1000 else F2)
        rx.put(ws, r, 5, rx.dev(f'D{r}', f'B{r}') if th else '', fmt=PCT)
        rx.put(ws, r, 6, rx.dev(f'D{r}', f'C{r}'), fmt=PCT)
        rx.put(ws, r, 7, why, font=rx.NOTE)
        r += 1
    rx.put(ws, r, 1, '1 / T (Hz)', font=rx.BOLD)
    rx.put(ws, r, 4, f'=IF(D{r - 2}="","",1E6/D{r - 2})', fmt='0')
    rx.put(ws, r, 5, rx.dev(f'D{r}', f'B{r - 3}'), fmt=PCT)
    rx.put(ws, r, 6, rx.dev(f'D{r}', f'D{r - 3}'), fmt=PCT)
    rx.put(ws, r, 7, '由週期換算的頻率；F 欄是它和 Freq 讀值的差，超過 1% 表示游標沒對準同方向過零', font=rx.NOTE)
    r += 1
    rx.put(ws, r, 1, '示波器設定', font=rx.BOLD)
    rx.put(ws, r, 4, '500 mV/div、20 µs/div、N2142A 10:1、DC', fill=rx.FILL_IN)
    rx.put(ws, r, 7, '抄下 V/div、時基、探棒倍率、耦合（例：500 mV/div、20 µs/div、×10、AC），結報要寫', font=rx.NOTE)
    r += 2
    rx.note(ws, r - 1, '12/5 實測：V_pp 是示波器 Pk-Pk(1) 讀值 2.27 V；當天沒有加 Freq 量測，f 與 T 是從照片格線估讀'
            '（一個週期約 5.1 格 × 20 µs/div），誤差約 ±3%。')
    rx.note(ws, r, f'集極波形上下不對稱是正常的：LTspice 頂端到 {M["c_max"]:.2f} V（快碰到 V_CC，電晶體接近截止），'
            f'底端 {M["c_min"]:.2f} V；總諧波失真約 {P["thd"] * 100:.0f}%。')
    rx.note(ws, r + 1, '頻率比理論低幾 % 是預期內：R_C = 2 kΩ 對第一級的負載、基極輸入電阻並在第三級上，都讓實際電路偏離理想階梯。')
    rx.printable(ws, 7, r + 2)


def sheet_phase(wb):
    ws = wb.create_sheet('各級相位')
    rx.title_block(ws, 'Lab 6 各級的 V_pp 與相移（講義第 10 頁的表）',
                   'CH1 夾前一級、CH2 夾後一級（地夾都夾地）；量 ΔT = 兩條波形同方向過零的時間差，T = 週期。'
                   '後一級「超前」前一級（波形往左移）。', 11)
    hdr = ['RC 級', '量測點\n(CH1 → CH2)', 'V_pp 前一級\n實測 (V)', 'V_pp 後一級\n實測 (V)', 'V_pp 後一級\nLTspice (V)',
           'ΔT (µs)', 'T (µs)', '相移實測\nΔT/T×360°', '講義理論\n(60°)', '理想階梯\n精確值', 'LTspice']
    r = rx.head(ws, 4, hdr, widths=[10, 22, 13, 13, 13, 10, 10, 13, 11, 11, 10], height=46)
    rows = [('R1-C1', '集極 → 第 1 級節點', M['n1_pp'], ID['lead'][0], M['lead1']),
            ('R2-C2', '第 1 級 → 第 2 級節點', M['n2_pp'], ID['lead'][1], M['lead2']),
            ('R3-C3', '第 2 級 → 基極', M['b_pp'], ID['lead'][2], M['lead3'])]
    first = r
    for i, (st, where, pp, ideal, lt) in enumerate(rows):
        rx.put(ws, r, 1, st, font=rx.BOLD)
        rx.put(ws, r, 2, where, font=rx.NOTE)
        rx.put(ws, r, 3, MEAS['stage_pre_pp'][i], fill=rx.FILL_IN, fmt=F3)
        rx.put(ws, r, 4, None, fill=rx.FILL_IN, fmt=F3)
        rx.put(ws, r, 5, pp, font=BLUE, fmt=F3)
        rx.put(ws, r, 6, None, fill=rx.FILL_IN, fmt=F2)
        rx.put(ws, r, 7, None, fill=rx.FILL_IN, fmt=F2)
        lead = MEAS['stage_lead'][i]
        rx.put(ws, r, 8, lead if lead is not None else f'=IF(OR(F{r}="",G{r}=""),"",F{r}/G{r}*360)', fmt=F1)
        rx.put(ws, r, 9, 60, fmt=F1)
        rx.put(ws, r, 10, ideal, fmt=F1)
        rx.put(ws, r, 11, lt, font=BLUE, fmt=F1)
        r += 1
    rx.put(ws, r, 1, '三級合計', font=rx.BOLD)
    rx.put(ws, r, 8, f'=IF(COUNT(H{first}:H{r - 1})<3,"",SUM(H{first}:H{r - 1}))', fmt=F1)
    rx.put(ws, r, 9, 180, fmt=F1)
    rx.put(ws, r, 10, sum(ID['lead']), fmt=F1)
    rx.put(ws, r, 11, M['lead1'] + M['lead2'] + M['lead3'], font=BLUE, fmt=F1)
    r += 1
    rx.put(ws, r, 1, '放大器', font=rx.BOLD)
    rx.put(ws, r, 2, '基極 → 集極', font=rx.NOTE)
    rx.put(ws, r, 6, None, fill=rx.FILL_IN, fmt=F2)
    rx.put(ws, r, 7, None, fill=rx.FILL_IN, fmt=F2)
    rx.put(ws, r, 8, f'=IF(OR(F{r}="",G{r}=""),"",F{r}/G{r}*360)', fmt=F1)
    rx.put(ws, r, 9, 180, fmt=F1)
    rx.put(ws, r, 10, 180, fmt=F1)
    rx.put(ws, r, 11, M['amp_shift'], font=BLUE, fmt=F1)
    r += 1
    rx.put(ws, r, 1, '整圈', font=rx.BOLD)
    rx.put(ws, r, 8, f'=IF(OR(H{r - 2}="",H{r - 1}=""),"",H{r - 2}+H{r - 1})', fmt=F1)
    rx.put(ws, r, 9, 360, fmt=F1)
    rx.put(ws, r, 10, 360, fmt=F1)
    rx.put(ws, r, 11, 360, font=BLUE, fmt=F1)
    r += 2
    rx.put(ws, r, 1, '每級衰減', font=rx.BOLD, fill=rx.FILL_HD)
    rx.put(ws, r, 2, '實測 後/前', font=rx.BOLD, fill=rx.FILL_HD)
    rx.put(ws, r, 3, '理想階梯', font=rx.BOLD, fill=rx.FILL_HD)
    rx.put(ws, r, 4, 'LTspice', font=rx.BOLD, fill=rx.FILL_HD)
    lt_pp = [M['c_pp'], M['n1_pp'], M['n2_pp'], M['b_pp']]
    for i in range(3):
        rr = r + 1 + i
        rx.put(ws, rr, 1, rows[i][0])
        rx.put(ws, rr, 2, f'=IF(OR(C{first + i}="",D{first + i}=""),"",D{first + i}/C{first + i})', fmt=F3)
        rx.put(ws, rr, 3, ID['gain'][i], fmt=F3)
        rx.put(ws, rr, 4, lt_pp[i + 1] / lt_pp[i], font=BLUE, fmt=F3)
    rr = r + 4
    rx.put(ws, rr, 1, '整串 β', font=rx.BOLD)
    rx.put(ws, rr, 3, ID['beta'], fmt='0.0000')
    rx.put(ws, rr, 4, M['b_pp'] / M['c_pp'], font=BLUE, fmt='0.0000')
    rx.note(ws, rr, '理想值 1/29 = 0.0345；放大器增益至少要 29 倍才補得回來', col=5)
    r = rr + 2
    rx.note(ws, r, '講義說每級 60°，但三級階梯互相負載，理想狀況下就是 55.8° / 56.4° / 67.8°（合計 180°）；'
            '實際電路第三級還並著電晶體的輸入電阻，LTspice 變成約 51° / 56° / 81°。實測照抄，不要硬湊 60°。')
    rx.note(ws, r + 2, '12/5 實測：CH1 固定夾集極、CH2 依序換點，用示波器「相位移動(1→2)」直接讀（不是 ΔT/T），讀到的是累計值：'
            '集極→第 1 級 −45.94°、集極→第 2 級 −98.72°（負號＝CH2 超前）；H 欄第 2 級填的是相減後的 52.78°。'
            '基極那一點 CH2 停在 500 mV/div、DC 耦合，顯示「低信號」，第 3 級沒量到。')
    rx.note(ws, r + 1, '基極那一點只有約 0.1 V_pp，示波器 CH2 要切到 20–50 mV/div 才看得清楚；×1 探棒夾在基極會讓振幅掉 7%。')
    rx.printable(ws, 11, r + 2)


def sheet_param(wb):
    ws = wb.create_sheet('參數影響')
    rx.title_block(ws, 'Lab 6 參數對振盪的影響（講義第 9 頁步驟 4）',
                   '只動一個量、其他不變。每改一次就記 f 與集極 V_pp；不起振時 V_pp 填 0。', 8)
    r = rx.head(ws, 4, ['改了什麼', '設定', 'f 實測 (Hz)', 'V_pp 實測 (V)', 'f LTspice (Hz)', 'V_pp LTspice (V)',
                        'f 偏差', '觀察'], widths=[16, 16, 13, 13, 14, 14, 10, 40], height=40)
    rows = []
    for v in P['vcc']:
        rows.append(('V_CC', f'{v["Vcc"]} V', v.get('f'), v.get('c_pp'),
                     '不起振（增益不夠）' if not v.get('f') else ''))
    rr33 = P['r33_removed']
    rows.append(('拔掉 R33', 'R31 + R32 = 13 kΩ', rr33['f'], rr33['c_pp'], '第三級對地電阻變大一點，頻率幾乎不動'))
    for what, setv, f, pp, obs in rows:
        rx.put(ws, r, 1, what, font=rx.BOLD)
        rx.put(ws, r, 2, setv)
        rx.put(ws, r, 3, None, fill=rx.FILL_IN, fmt='0')
        rx.put(ws, r, 4, None, fill=rx.FILL_IN, fmt=F2)
        rx.put(ws, r, 5, f if f else '不起振', font=BLUE, fmt='0')
        rx.put(ws, r, 6, pp if f else 0, font=BLUE, fmt=F2)
        rx.put(ws, r, 7, rx.dev(f'C{r}', f'E{r}') if f else '', fmt=PCT)
        rx.put(ws, r, 8, obs, font=rx.NOTE)
        r += 1
    r += 1
    rx.note(ws, r, 'V_CC 是最安全的旋鈕：12 V 時迴路增益只比 1 多一點（LTspice 9 V 就不振），'
            '現場若一直不起振，先把 V_CC 調到 15 V 確認接線沒錯，再回 12 V 記數據。')
    rx.note(ws, r + 1, '換電晶體也會變：β = 100 的 2N2222 只振出 0.8 V_pp、11.1 kHz；β = 300 是 2.6 V_pp、9.4 kHz（LTspice）。')
    rx.printable(ws, 8, r + 2)


def main() -> int:
    if os.path.exists(OUT) and '--force' not in sys.argv:
        print(f'已存在，不覆蓋：{OUT}（要重建加 --force）')
        return 0
    wb = Workbook()
    sheet_bias(wb)
    sheet_freq(wb)
    sheet_phase(wb)
    sheet_param(wb)
    bad = rx.check_formulas(wb)
    if bad:
        for b in bad:
            print('公式有問題：', b)
        return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print('寫出', os.path.relpath(OUT, os.path.join(HERE, '..', '..')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
