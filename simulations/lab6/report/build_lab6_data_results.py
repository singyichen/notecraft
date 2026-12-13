#!/usr/bin/env python3
"""Lab 6 實驗數據結果（當天上傳用）：照講義第 9、10 頁的兩張表排版，附示波器畫面，輸出 .docx 再轉 PDF。

12/5 的讀值全部來自照片（public/note-images/ec-week13-measured/）：
  V_pp    示波器 Pk-Pk(1) 的「當前」2.27 V（CH1 夾集極端）
  f       當天沒有加 Freq 量測；三張相位照片的 CH1 週期約 5.1 格 × 20 µs/div → T ≈ 102 µs、f ≈ 9.8 kHz
  相位     CH1 固定集極、CH2 換點，示波器「相位移動(1→2)」：第 1 級 −45.94°、到第 2 級累計 −98.72°；
           基極那一點 CH2 停在 500 mV/div、DC 耦合，顯示「低信號」，沒有讀數
  各級 V_pp 沒有用 Meas 量，從畫面上綠色波形相對黃色波形的高度估讀
數值會和 _references/電子學實作系列/第十三週/Lab6-數據記錄.xlsx 核對，對不上就中止。

用法：cd simulations/lab6 && ../lab1/.venv/bin/python report/build_lab6_data_results.py \\
          --id 515661055 --name 陳欣怡
"""
import argparse
import json
import os
import subprocess
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(LAB, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'simulations', 'lab5', 'report'))
from build_lab5_data_results import set_borders, fix_layout, no_split, set_grid, set_w, cell_text  # noqa: E402

XLSX = os.path.join(ROOT, 'src', 'content', 'notes', '_references', '電子學實作系列', '第十三週', 'Lab6-數據記錄.xlsx')
IMG_DIR = os.path.join(ROOT, 'public', 'note-images', 'ec-week13-measured')
OUT_DIR = os.path.join(ROOT, 'src', 'content', 'notes', '_outputs', 'lab6')
with open(os.path.join(LAB, 'ltspice-pred.json'), encoding='utf-8') as fh:
    P = json.load(fh)

VPP = 2.27
F_EST = 9800
LEAD1, LEAD12 = 45.94, 98.72
F_TH = P['f0_theory']
VPP_TH = P['main']['c_pp']


def pct(meas, th):
    return f'{(meas - th) / th * 100:+.1f}'.replace('+', '+').replace('-', '−')


def ea(run):
    run.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '微軟正黑體')
    return run


def para(doc, text, *, size=9, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=2):
    p = doc.add_paragraph(); p.alignment = align
    p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
    r = ea(p.add_run(text)); r.font.size = Pt(size); r.bold = bold
    return p


def grid_table(doc, rows, widths, header_rows=(0,), header_cols=(0,), size=10):
    t = doc.add_table(rows=len(rows), cols=len(widths))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_borders(t); fix_layout(t); set_grid(t, widths); no_split(t)
    for i, row in enumerate(rows):
        for j, txt in enumerate(row):
            set_w(t.cell(i, j), widths[j])
            cell_text(t.cell(i, j), txt, bold=(i in header_rows or j in header_cols) and txt != '', size=size)
    return t


def pictures(doc, items, width_cm):
    """items: [(檔名, 圖說)]，兩張一列。"""
    n = len(items)
    cols = 2
    t = doc.add_table(rows=(n + 1) // 2 * 2, cols=cols)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, (img, cap) in enumerate(items):
        r, c = (k // cols) * 2, k % cols
        p = t.cell(r, c).paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(os.path.join(IMG_DIR, img), width=Cm(width_cm))
        cell_text(t.cell(r + 1, c), cap, size=8.5)
    no_split(t)
    return t


def check_xlsx():
    wb = load_workbook(XLSX)
    ws = wb['頻率與Vpp']
    got = {ws.cell(row=r, column=1).value: ws.cell(row=r, column=4).value for r in range(5, 9)}
    if got.get('V_pp (V)') != VPP or got.get('f_measured (Hz)') != F_EST:
        sys.exit(f'xlsx「頻率與Vpp」對不上：{got}')
    ws = wb['各級相位']
    h = [ws.cell(row=r, column=8).value for r in (5, 6)]
    if abs(h[0] - LEAD1) > 0.01 or abs(h[1] - (LEAD12 - LEAD1)) > 0.01:
        sys.exit(f'xlsx「各級相位」對不上：{h}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--date', default='2026-12-05')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()

    check_xlsx()
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f'{args.id}_{args.name}_Lab 6 實驗數據結果.docx')
    if os.path.exists(out) and not args.force:
        sys.exit(f'{out} 已存在，加 --force 覆寫。')

    doc = Document()
    st = doc.styles['Normal']
    st.font.name = 'Times New Roman'; st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), '微軟正黑體')
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.0)
        s.top_margin = s.bottom_margin = Cm(1.6)

    para(doc, 'Lab 6 BJT Phase-shift Oscillator：實驗數據結果', size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, f'學號 {args.id}　姓名 {args.name}　量測日期 {args.date}', size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    para(doc, '儀器：GW Instek GPE-3323 直流電源供應器（CH1 = 12.09 V）、Keysight EDUX1052G 數位示波器'
              '（N2142A 10:1 探棒，兩通道 500 mV/div、20 µs/div、直流耦合）、麵包板；元件：2N2222、'
              '三級 RC 階梯（C = 1 nF）、RB 100 kΩ、RC 2 kΩ、RE 1 kΩ、CE、Co。'
              'CH1 固定夾在集極端，CH2 依序換到第 1 級、第 2 級節點與基極。')

    para(doc, '一、麵包版電路', size=11, bold=True, before=6)
    pictures(doc, [('lab6-breadboard-probe-a.jpg', '量測中的麵包版（兩支探棒夾在集極端與第 1 級節點）'),
                   ('lab6-breadboard-probe-b.jpg', '換點量測（CH2 移到下一級節點）'),
                   ('lab6-breadboard-side.jpg', '側面：電晶體、三顆 1 nF 與下半部的對地電阻、CE'),
                   ('lab6-breadboard.jpg', '整塊麵包版（右側黑色鱷魚夾接地、紅色接 +12 V）')], 7.4)

    doc.add_page_break()
    # 表一：講義第 9 頁
    para(doc, '二、振盪頻率與輸出峰對峰值（講義第 9 頁）', size=11, bold=True)
    grid_table(doc, [
        ['', 'Theoretical value', 'Practical value', 'Error (%)'],
        ['Vpp (V)', f'{VPP_TH:.2f}', f'{VPP:.2f}', pct(VPP, VPP_TH)],
        ['f measured (Hz)', f'{F_TH:.0f}', f'≈ {F_EST}', '≈ ' + pct(F_EST, F_TH)],
    ], [3.6, 3.9, 3.9, 3.9])
    para(doc, f'理論頻率 f₀ = 1 / (2πRC√6)，R = 6.5 kΩ、C = 1 nF，得 {F_TH:.0f} Hz。Vpp 沒有公式可算，'
              f'理論值取 LTspice 模擬（2N2222、VCC = 12 V）的集極峰對峰值 {VPP_TH:.2f} V。'
              'Vpp 實測是示波器 Pk-Pk(1) 的讀值（統計 247 次，最小 2.27 V、最大 2.31 V）。'
              '當天沒有把 Freq 加進量測列，頻率是從波形量的：一個週期約 5.1 格 × 20 µs/div ≈ 102 µs，'
              '換算約 9.8 kHz，照片判讀的誤差大約 ±3%。', size=8.5, before=3)
    pictures(doc, [('lab6-vpp-collector.jpg', '峰-峰值(1)：2.27 V（黃：集極端，綠：第 1 級節點）'),
                   ('lab6-power-supply.jpg', '電源供應器 CH1：12.09 V')], 7.4)

    doc.add_page_break()
    # 表二：講義第 10 頁
    para(doc, '三、各級的峰對峰值與相移（講義第 10 頁）', size=11, bold=True)
    grid_table(doc, [
        ['', 'R1-C1', 'R2-C2', 'R3-C3'],
        ['Vpp (V)', '≈ 0.7', '≈ 0.2', '未量得'],
        ['', 'Theoretical value', 'Practical value', 'Error (%)'],
        ['Phase Shift\n(degrees)', '180\n（每級 60）',
         f'R1-C1：{LEAD1:.1f}\nR1-C1＋R2-C2：{LEAD12:.1f}\nR3-C3：未量得',
         f'R1-C1：{pct(LEAD1, 60)}\n前兩級：{pct(LEAD12, 120)}'],
    ], [3.0, 4.1, 4.1, 4.1], header_rows=(0, 2))
    para(doc, '相位是用示波器的「相位移動 (1→2)」直接讀的，讀到的是從集極算起的累計值：集極 → 第 1 級節點 −45.94°、'
              '集極 → 第 2 級節點 −98.72°，負號表示 CH2 超前 CH1。第 2 級自己的相移是兩者相減，約 52.8°（對 60° 為 −12.0%）。'
              '換到基極時 CH2 還停在 500 mV/div、直流耦合，基極的交流只有約 0.09 V，示波器顯示「低信號」，'
              '所以 R3-C3 的相位與 Vpp 沒有讀數；應該先切交流耦合、20–50 mV/div 再量。'
              '各級 Vpp 沒有用 Meas 量，是看畫面上 CH2 波形高度估的（500 mV/div 下約 1.4 格與 0.4 格），只能當參考。',
         size=8.5, before=3)
    para(doc, '對照：LTspice 模擬的三級相移是 51.5°、56.0°、81.2°（前兩級合計 107.4°），各級 Vpp 為 0.78、0.23、0.094 V。'
              '講義的「每級 60°」是假設三級互不影響；實際上後一級會拉低前一級，所以實測的兩級都比 60° 小。',
         size=8.5)
    pictures(doc, [('lab6-phase-stage1.jpg', '集極 → 第 1 級：相位移動 −45.94°'),
                   ('lab6-phase-stage2.jpg', '集極 → 第 2 級：相位移動 −98.72°'),
                   ('lab6-phase-base-lowsignal.jpg', '集極 → 基極：低信號（CH2 為 500 mV/div、直流耦合）')], 7.4)

    doc.save(out)
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', OUT_DIR, out],
                   check=True, capture_output=True)
    print('已輸出', os.path.splitext(out)[0] + '.pdf')


if __name__ == '__main__':
    main()
