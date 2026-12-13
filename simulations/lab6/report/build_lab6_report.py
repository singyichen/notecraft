#!/usr/bin/env python3
"""Lab 6（BJT 相移振盪器）結報：對應助教範本的基礎實驗（頻率與 V_pp）、進階實驗 I（各級相移）、
進階實驗 II（參數影響，當天沒做）。

數據全部來自 12/5 當天的照片（public/note-images/ec-week13-measured/），和當天上傳 E3 的
「515661055_陳欣怡_Lab 6 實驗數據結果」同一份，數字原樣不動：
  V_pp    Pk-Pk(1) 的「當前」2.27 V
  f       沒有加 Freq，從三張相位照片的格線估讀 ≈ 9.8 kHz（±3%）
  相位     CH1 固定集極、CH2 換點：−45.94°、−98.72°；基極低信號
預報值來自 ../ltspice-pred.json。

版面照助教的 Lab_結報形式參考.pdf（章節標題連「（必要）」「（選繳）」都照抄），
正文照 .claude/skills/lab-workflow/references/report-voice.md 的學生口吻契約，
長度目標 12 頁以內。

用法：cd simulations/lab6 && ../lab1/.venv/bin/python report/build_lab6_report.py --id 515661055 --name 陳欣怡
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(LAB, '..', '..'))
sys.path.insert(0, os.path.join(LAB, '..', 'tools'))
sys.path.insert(0, HERE)

from lab_report import Report, REQ, OPT, GREY, add_runs                  # noqa: E402
from build_lab6_data_results import check_xlsx, VPP, F_EST, LEAD1, LEAD12  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT                           # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH                            # noqa: E402
from docx.shared import Cm, Pt                                           # noqa: E402

IMG = os.path.join(ROOT, 'public', 'note-images')
MEAS = os.path.join(IMG, 'ec-week13-measured')
TINK = os.path.join(IMG, 'ec-week13-tinkercad')
LTS = os.path.join(IMG, 'ec-week13-ltspice')
OUT_DIR = os.path.join(ROOT, 'src', 'content', 'notes', '_outputs', 'lab6')

with open(os.path.join(LAB, 'ltspice-pred.json'), encoding='utf-8') as fh:
    P = json.load(fh)
M = P['main']
F_TH = P['f0_theory']
LEAD2 = LEAD12 - LEAD1


def pct(meas, ref):
    return f'{(meas - ref) / ref * 100:+.1f}'.replace('-', '−')


def photo_row(r, items, width_cm=7.4):
    """一列並排放照片（無框線表格），items 是 (完整路徑, 圖說)。"""
    t = r.doc.add_table(rows=1, cols=len(items))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, (path, cap) in zip(t.rows[0].cells, items):
        cell.width = Cm(width_cm + 0.4)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        if os.path.exists(path):
            p.add_run().add_picture(path, width=Cm(width_cm))
        else:
            add_runs(p, f'[找不到 {os.path.basename(path)}]', size=9)
        r._fig += 1
        c = cell.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_after = Pt(6)
        add_runs(c, f'圖 {r._fig}　{cap}', size=8.5, color=GREY)


def build(sid, name, out, force):
    check_xlsx()
    r = Report(6, 'BJT 相移振盪器', name=name, student_id=sid, final=False)

    # ── 一、實驗目的 ────────────────────────────────────────────────────────
    r.h1('實驗目的', REQ)
    r.para('這是第一個不用餵訊號進去的實驗。電路只接一顆 12 V 的直流電源，2N2222 接成共射極放大器，'
           '集極的訊號經過三級 RC（三顆 1 nF）再繞回基極，自己振出一個大約 10 kHz 的正弦波。'
           '講義沒寫 $V_{CC}$，也沒寫每顆電阻放在哪個位置。我照前幾次 BJT 實驗用 12 V，'
           '再用元件表的數值把前兩級的對地電阻湊成 6.34 kΩ＋160 Ω＝6.5 kΩ，'
           '這樣算出來的理論頻率剛好是 9.996 kHz，我才比較放心這樣配是對的。')

    r.h2('基礎實驗 - 目的: 振盪頻率與輸出峰對峰值')
    r.bullets([
        '接好上電，先確定它真的會振，再量集極輸出的峰對峰值 $V_{pp}$ 和頻率，拿頻率去跟 '
        '$f_0=1/(2\\pi RC\\sqrt{6})$ 比。',
        '講義步驟 2 還要用電表量偏壓 $V_B$、$V_E$、$V_C$。這一項我當天漏掉了，後面會說怎麼補。',
    ])
    r.h2('進階實驗 I - 目的: 各級相移（Phase Shift of Each RC Stage）')
    r.bullets([
        '用示波器兩個通道看每一級 RC 讓波形往前移了多少，三級加起來應該要湊到 $180°$。',
        '講義第 8 頁在第一級旁邊寫了 $60°$，我想知道實際上是不是真的三級平均分。',
    ])
    r.h2('進階實驗 II - 目的: 參數對振盪的影響')
    r.para('講義步驟 4 要改一個參數，看頻率和振幅怎麼變。我原本打算改 $V_{CC}$，當天沒有做到，'
           '只有 LTspice 的掃描，放在第七節。')

    # ── 二、實驗原理 ────────────────────────────────────────────────────────
    r.h1('實驗原理', REQ)

    r.h2('基礎實驗 - 原理: Barkhausen 判據與振盪頻率')
    r.para('我自己是把這個電路想成一個繞圈的迴路：集極的訊號經過 RC 回到基極，再被電晶體放大送回集極。'
           '沒有外加輸入，迴路裡只有雜訊，所以問題變成「哪一個頻率的雜訊繞一圈回來不會變小」。'
           'Barkhausen 判據（Barkhausen criterion）說兩件事要同時成立：')
    r.equation(r'\left|A\beta\right|\ge 1\,,\qquad \angle A\beta = 0^\circ + n\cdot 360^\circ')
    r.para('共射極放大器自己就反相 $180°$，另外的 $180°$ 要由三級 RC 負責。'
           '對三個節點寫克希荷夫電流定律、從基極那端往回代，可以得到整串階梯的轉移函數（$a=1/(j\\omega RC)$）：')
    r.equation(r'\beta(j\omega)=\frac{V_3}{V_c}=\frac{1}{1+6a+5a^2+a^3}')
    r.para('要它剛好轉 $180°$，分母的虛部必須是 0，解出來就是講義那個公式，再代回實部得到 $-29$：')
    r.equation(r'f_0=\frac{1}{2\pi RC\sqrt{6}}\,,\qquad \beta(j\omega_0)=-\frac{1}{29}')
    r.para('這次 $R=6.5$ kΩ、$C=1$ nF，所以進實驗室前我就預期週期大約 100 µs，在 20 µs/div 下剛好五格。'
           '另一個數字是 29：電晶體至少要補回 29 倍，不然振不起來。'
           '我最擔心的就是這裡，如果手上那顆 2N2222 的 β 偏低，12 V 可能不夠。')

    r.h2('進階實驗 I - 原理: 每一級的相移不是平均 60°')
    r.para('同一組方程式也可以拆開算每一級。理想的階梯（集極那端沒有內阻、基極那端沒有負載）是 '
           '$55.8°$、$56.4°$、$67.8°$，並不是三個 $60°$；第三級後面沒有別的級分它的電流，所以轉得最多。'
           '實際電路又更偏一些：集極是經過 2 kΩ 的 $R_C$ 去推階梯，基極那端還並著 $R_B$ 和電晶體的輸入電阻。'
           f'LTspice 給的是 ${M["lead1"]:.1f}°$、${M["lead2"]:.1f}°$、${M["lead3"]:.1f}°$。'
           '量相位的時候，我心裡的標準是 LTspice 這一組，不是 $60°$。')
    r.para('講義用 $\\Delta T/T\\times 360°$ 換算相位，$\\Delta T$ 是兩條波形同方向過零的時間差。'
           '示波器的「相位」量測做的是同一件事，我當天直接讀它。')

    # ── 三、Tinkercad 模擬 ─────────────────────────────────────────────────
    r.h1('Tinkercad 模擬', REQ)
    r.para('進實驗室前先在 Tinkercad 搭了一次，主要是想確認這麼多顆電阻在麵包板上要怎麼排。'
           '結果一按開始模擬，電源顯示 0.00 V、2.00 A，一開始還以為哪裡短路了。'
           '一顆一顆拔掉試，發現只要回授迴路接起來（C1 在）而且 CE 也在，求解器就發散；'
           '拔掉任何一顆，電源馬上回到 12.0 V、805 µA。看起來是 Tinkercad 遇到真的會振的電路就算不下去，不是我接錯。')
    photo_row(r, [
        (os.path.join(TINK, 'lab6-tinkercad.png'),
         '完整接線：上半部是電晶體與三顆 1 nF，下半部是三組對地電阻，黃線把三個節點帶過溝槽'),
    ], width_cm=11.0)
    r.para('這次 Tinkercad 我就只拿來做兩件事：預演插板位置，以及把 C1 拔掉看直流偏壓。'
           '拔掉 C1 之後電路就只是普通的共射極放大器，三台電表讀到 $V_E=0.700$ V、$V_B=1.32$ V、'
           '$V_C=10.6$ V，和我手算的 0.66、1.35、10.68 V 差不多，電晶體在主動區。')
    photo_row(r, [
        (os.path.join(TINK, 'lab6-dc-tinkercad.png'),
         '拔掉 C1 的直流檢查版，確認偏壓在主動區'),
        (os.path.join(TINK, 'lab6-schematic.png'),
         '線路圖檢視，確認拓撲和講義第 9 頁一致'),
    ])

    # ── 四、實驗數據與結果 ──────────────────────────────────────────────────
    r.page_break()
    r.h1('實驗數據與結果', REQ)
    r.para('儀器：GW Instek GPE-3323 直流電源供應器（CH1 設 12 V，面板讀到 12.09 V）、'
           'Keysight EDUX1052G 數位示波器（N2142A 10:1 探棒，兩個通道都是 500 mV/div、20 µs/div、直流耦合）。'
           '元件：2N2222；$R_B$ 100 kΩ、$R_C$ 2 kΩ、$R_E$ 1 kΩ、$C_E$ 1 µF、$C_o$ 1 nF；'
           '三級 RC 的電容都是 1 nF，對地電阻是 6.34 kΩ＋160 Ω、6.34 kΩ＋160 Ω、12 kΩ＋(1 kΩ∥2 kΩ)。'
           '量法：CH1 一直夾在集極，CH2 依序換到第 1 級節點、第 2 級節點和基極。')

    r.h2('麵包版電路', REQ)
    photo_row(r, [
        (os.path.join(MEAS, 'lab6-breadboard-probe-a.jpg'), '兩支探棒夾在集極和第 1 級節點'),
        (os.path.join(MEAS, 'lab6-breadboard-probe-b.jpg'), 'CH2 換到下一級節點'),
    ])
    photo_row(r, [
        (os.path.join(MEAS, 'lab6-breadboard-side.jpg'), '側面：電晶體、三顆 1 nF、下半部的對地電阻和 CE'),
        (os.path.join(MEAS, 'lab6-breadboard.jpg'), '整塊板子，右邊黑色鱷魚夾接地、紅色接 +12 V'),
    ])

    r.h2('視波器結果照片／圖片', '（必要：若有使用到視波器）')
    r.para('黃色 CH1 都是集極，綠色 CH2 是當時夾的那一點。')
    photo_row(r, [
        (os.path.join(MEAS, 'lab6-vpp-collector.jpg'), '峰-峰值(1) 2.27 V，統計 247 次'),
        (os.path.join(MEAS, 'lab6-power-supply.jpg'), '電源供應器 CH1：12.09 V、0.002 A'),
    ])
    photo_row(r, [
        (os.path.join(MEAS, 'lab6-phase-stage1.jpg'), '集極 → 第 1 級：相位移動 −45.94°'),
        (os.path.join(MEAS, 'lab6-phase-stage2.jpg'), '集極 → 第 2 級：相位移動 −98.72°'),
    ])
    photo_row(r, [
        (os.path.join(MEAS, 'lab6-phase-base-lowsignal.jpg'),
         '集極 → 基極：CH2 還停在 500 mV/div、直流耦合，顯示低信號'),
    ])

    r.h2('實驗數據、表格', REQ)
    r.h3('基礎實驗', REQ)
    r.table(['', '理論值', '實測值', '誤差 (%)'],
            [['$V_{pp}$ (V)', f'{M["c_pp"]:.2f}', f'{VPP:.2f}', pct(VPP, M['c_pp'])],
             ['$f_{measured}$ (Hz)', f'{F_TH:.0f}', f'≈ {F_EST}', '≈ ' + pct(F_EST, F_TH)]],
            caption='講義第 9 頁的表（$V_{pp}$ 的理論值取自 LTspice；$f$ 是從照片格線估讀）',
            col_widths=[3.6, 3.6, 3.6, 3.6])
    r.para('$V_{pp}$ 沒有公式可以算，理論那一格填的是 LTspice 的集極峰對峰值。'
           '頻率我當天沒有加 Freq 量測，是回來從照片數格子：一個週期約 5.1 格 × 20 µs/div ≈ 102 µs。'
           '偏壓 $V_B$、$V_E$、$V_C$ 這次沒有用電表量，沒有數據。')

    r.h3('進階實驗 I', OPT)
    r.table(['', 'R1-C1', 'R2-C2', 'R3-C3', '前兩級合計'],
            [['$V_{pp}$ (V)（估讀）', '≈ 0.7', '≈ 0.2', '未量得', ''],
             ['示波器讀數', f'−{LEAD1:.2f}°', f'−{LEAD12:.2f}°', '低信號', ''],
             ['每一級相移', f'{LEAD1:.1f}°', f'{LEAD2:.1f}°', '未量得', f'{LEAD12:.1f}°'],
             ['講義理論值', '60°', '60°', '60°', '120°'],
             ['誤差 (%)', pct(LEAD1, 60), pct(LEAD2, 60), '—', pct(LEAD12, 120)]],
            caption='講義第 10 頁的表（示波器讀數是從集極累計，第 2 級是兩筆相減）',
            col_widths=[4.4, 2.6, 2.6, 2.4, 2.6], todo_blank=False)
    r.para('各級的 $V_{pp}$ 沒有用 Meas 量，是看 CH2 在 500 mV/div 下大約 1.4 格和 0.4 格估的，只能當參考。')

    r.h3('進階實驗 II', OPT)
    r.para('沒有做。')

    # ── 五、實驗結果分析 ────────────────────────────────────────────────────
    r.h1('實驗結果分析', None)

    r.h2('它真的振起來了，頻率在 9.8 kHz 左右')
    r.para('上電之後集極就有一條穩定的正弦波，什麼都不用調。量完 Pk-Pk 我才發現量測列裡沒有加 Freq，'
           '頻率只好回來從照片數：三張相位照片裡 CH1 一個週期分別是 5.08、5.14、5.08 格，'
           '平均 5.1 格，乘 20 µs/div 是 102 µs，換算約 9.8 kHz。照片是斜著拍的，格線左寬右窄，'
           '我估這樣讀有 ±3% 的誤差，也就是 9.5 到 10.1 kHz。')
    r.para(f'理論的 {F_TH:.0f} Hz 和 LTspice 的 {M["f"]:.0f} Hz 都落在這個範圍裡。'
           '我只能說頻率對得上、可能偏低一點，再細就說不出來了。')

    r.h2('振幅比 LTspice 小 7%')
    r.para(f'Pk-Pk 讀到 {VPP:.2f} V，示波器統計 247 次，最小 2.27、最大 2.31 V，標準差只有 6.19 mV，'
           f'振幅非常穩。比 LTspice 的 {M["c_pp"]:.2f} V 小 7.3%。一開始我以為是麵包板接觸不好，'
           '可是接觸不好的話振幅應該會跳，不會這麼穩。後來在 LTspice 把 2N2222 的 β 從 200 改成 150，'
           f'集極就從 {M["c_pp"]:.2f} V 掉到 {P["beta"][1]["c_pp"]:.2f} V。'
           '這個電路在 12 V 的迴路增益只比 1 多一點，振幅停在哪裡要看電晶體被推進非線性多深，對 β 很敏感。'
           '我沒量手上那顆的 β，所以只能說 2.27 V 在合理範圍，不能斷定就是 β 造成的。')

    r.h2('相位是一路累加上去的')
    r.para('我量相位的方式和講義的表不太一樣。講義是每一級各自量，CH1 夾這一級的輸入、CH2 夾輸出；'
           f'我當天是 CH1 一直夾集極，只移動 CH2，所以讀到的是從集極累計的相移：第 1 級節點 −{LEAD1:.2f}°、'
           f'第 2 級節點 −{LEAD12:.2f}°。負號代表 CH2 比 CH1 早過零，也就是超前，'
           f'和每一級 RC 都讓輸出往前移的方向一致。第 2 級自己的相移要相減，{LEAD12:.2f} − {LEAD1:.2f} = {LEAD2:.1f}°。')
    r.para(f'兩級都比講義的 60° 小，第 1 級差了 23%。看到 {LEAD1:.1f}° 的時候我有點慌，以為量錯了，'
           '回去算過才想通 60° 只是 180° 除以 3。拿 LTspice 當標準，'
           f'第 1 級 {LEAD1:.1f}° 對 {M["lead1"]:.1f}° 是 {pct(LEAD1, M["lead1"])}%，'
           f'第 2 級 {LEAD2:.1f}° 對 {M["lead2"]:.1f}° 是 {pct(LEAD2, M["lead2"])}%，'
           f'前兩級合計 {LEAD12:.1f}° 對 {M["lead1"] + M["lead2"]:.1f}° 是 '
           f'{pct(LEAD12, M["lead1"] + M["lead2"])}%。')
    r.para('第 1 級還是比 LTspice 少了 5.5°，我想到兩個可能。一個是集極的波形不是純正弦，'
           '頂端快碰到 $V_{CC}$、上下不對稱（LTspice 算的總諧波失真約 8%），示波器靠過零點算相位，'
           '波形一歪過零點就偏，而且兩筆讀數都拿集極當參考，會一起受影響。'
           '另一個是我只能用「目前」那一格：統計欄是換點的時候一路累積下來的，第 1 級的最小值甚至是 −347.9°，'
           '完全不能用。說穿了每個相位都只是一個瞬間的讀數。')

    r.h2('基極那一點量不到')
    r.para('CH2 換到基極時畫面上只剩一條 +1.3 V 左右的平線，量測列顯示「低信號」。'
           f'原因是我沒改 CH2 的設定，還是 500 mV/div、直流耦合，可是基極的交流只有大約 {M["b_pp"]:.2f} V，'
           '連 0.2 格都不到。預報時我自己寫過第 3 級要切交流耦合、20 到 50 mV/div，'
           '到現場換點換得太順手就忘了，R3-C3 的 $V_{pp}$ 和相位都沒有數據。')
    r.para(f'第 3 級可以反推，但不能當實測。一圈是 360°，放大器如果剛好 180°，第 3 級是 180 − {LEAD12:.1f} = '
           f'{180 - LEAD12:.1f}°；如果用 LTspice 算的放大器 {M["amp_shift"]:.1f}°，第 3 級是 '
           f'{360 - M["amp_shift"] - LEAD12:.1f}°。大概就在 81° 到 90° 之間，'
           f'和 LTspice 的 {M["lead3"]:.1f}° 在同一個範圍。')
    r.para(f'那條平線倒是有個用處。它的高度就是基極的直流電位，大約 1.3 V，和 LTspice 的 $V_B={P["op"]["b"]:.3f}$ V '
           '差不多。偏壓我沒用電表量，這是唯一一個和偏壓有關的數字，只讀得到 ±0.1 V。')

    r.h2('電源的 0.002 A')
    r.para(f'預報的總電流大約 0.78 mA（$I_C$ {P["op"]["Ic_mA"]:.2f} mA 加上 $R_B$ 那一路 0.11 mA）。'
           'GPE-3323 的電流只顯示到 1 mA，所以 0.002 A 只能證明沒有短路，拿來驗證 $I_C$ 不夠細。')

    # ── 六、講義問題 ────────────────────────────────────────────────────────
    r.h1('講義問題', None)

    r.h2('問題 1：Barkhausen 的兩個條件，放大器和 RC 網路怎麼分工')
    r.para('兩個條件是迴路增益 $|A\\beta|\\ge 1$，以及繞一圈的相移是 360° 的整數倍。'
           '相位這邊，共射極放大器自己反相 180°，三級 RC 只在 $f_0$ 剛好再轉 180°，'
           '所以只有這個頻率繞一圈是同相的，頻率由 RC 決定。'
           '振幅這邊，三級 RC 在 $f_0$ 會把訊號衰減成 1/29，要靠放大器補回來；$C_E$ 把 $R_E$ 旁路掉，增益才夠大。')
    r.para(f'我的實測可以看到一半：前兩級已經轉了 {LEAD12:.1f}°，剩下的要靠第 3 級補。'
           f'LTspice 算出放大器其實是 {M["amp_shift"]:.1f}°、增益 26 倍，RC 那邊是 '
           f'{360 - M["amp_shift"]:.1f}°、1/26.2，兩邊都不是理想值，乘起來還是剛好 1。')

    r.h2('問題 2：振盪頻率公式，電阻全部加倍會怎樣')
    r.para('$f_0=1/(2\\pi RC\\sqrt{6})$，頻率和 $R$ 成反比，照公式電阻全部加倍頻率會減半，'
           f'{F_TH / 1000:.3f} kHz 變成 {F_TH / 2000:.2f} kHz。')
    r.para(f'我在 LTspice 試了一下，結果是 {P["q2"][2]["f"] / 1000:.2f} kHz，不是剛好一半。'
           '後來發現第三級的對地電阻同時也是偏壓分壓器的下半部，加倍之後 $V_B$ 被拉高、$I_C$ 變大，'
           '電晶體的輸入電阻變小，第三級的等效電阻就沒有跟著加倍。反過來把電阻減半，電路直接不振。'
           '所以我覺得公式的比例關係只在放大器不去拉階梯的時候才準。')

    r.h2('問題 3：輸出振幅會不會無限長大')
    r.para(f'不會。我量到的 {VPP:.2f} V 統計 247 次只差 40 mV，就是一個停下來的振幅。')
    r.para('起振的時候 $|A\\beta|$ 要大於 1，雜訊才會長大。但增益 $g_m=I_C/V_T$ 是小訊號的說法，'
           f'振幅一大，集極電流在一個週期裡從 {P["ic_range_mA"][0]:.2f} mA 擺到 {P["ic_range_mA"][1]:.2f} mA（LTspice），'
           '電流小的那半週增益掉很多，平均下來的增益就變小。另外集極電壓往上最多到 $V_{CC}$，'
           f'這個電路靜態 $V_C={P["op"]["c"]:.2f}$ V，往上只剩 1.3 V，頂端會先被擋住。'
           '振幅長到等效的 $|A\\beta|$ 剛好掉回 1 就停了，代價是波形不再是純正弦。')

    r.h2('問題 4：為什麼偏壓很重要')
    r.para('偏壓同時決定增益和擺動的空間。$I_C$ 太小，$g_m$ 不夠，增益補不到 29 倍就不振：'
           'LTspice 把 $R_B$ 換成 150 kΩ 或 220 kΩ 就停了。$I_C$ 太大則 $V_C$ 被拉低、靠近飽和，'
           f'$R_B$ 換 33 kΩ 時集極擺到 {P["q4"][0]["c_pp"]:.2f} V，但波形已經被削平。'
           '偏壓還會改頻率，因為電晶體的輸入電阻就並在第三級上，這跟問題 2 頻率沒剛好減半是同一件事。'
           '這次我沒用電表量偏壓，只從示波器那條平線知道 $V_B$ 大約 1.3 V，至少電晶體是導通的。')

    # ── 七、程式模擬分析（加分項）──────────────────────────────────────────
    r.h1('程式模擬分析', OPT)
    r.para('進實驗室前我先用 LTspice 跑過整個電路（2N2222 的模型參數寫在網表裡，$V_{CC}=12$ V），'
           '基礎實驗表裡 $V_{pp}$ 的理論值就是從這裡來的，量相位時也拿它當標準。')
    r.figure(os.path.join(LTS, 'lab6-waveforms.png'),
             'LTspice 的穩態波形：左邊集極在 9.42 到 11.87 V 之間擺，頂端快碰到 12 V；'
             '右邊四個節點各自正規化，越往基極越早過零',
             width_cm=15.5)
    r.table(['量', '理論', 'LTspice', '實測'],
            [['$f$', f'{F_TH:.0f} Hz', f'{M["f"]:.0f} Hz', f'≈ {F_EST} Hz'],
             ['集極 $V_{pp}$', '無公式', f'{M["c_pp"]:.2f} V', f'{VPP:.2f} V'],
             ['第 1 級相移', '55.8°（理想階梯）', f'{M["lead1"]:.1f}°', f'{LEAD1:.1f}°'],
             ['第 2 級相移', '56.4°', f'{M["lead2"]:.1f}°', f'{LEAD2:.1f}°'],
             ['第 3 級相移', '67.8°', f'{M["lead3"]:.1f}°', '未量得（反推 81–90°）'],
             ['第 1／2 級 $V_{pp}$', '0.75／0.22 V', f'{M["n1_pp"]:.2f}／{M["n2_pp"]:.2f} V', '≈ 0.7／0.2 V'],
             ['$V_B$', '1.35 V', f'{P["op"]["b"]:.3f} V', '≈ 1.3 V（照片）']],
            caption='理論、LTspice 與實測的對照',
            col_widths=[3.4, 3.8, 3.2, 4.4])
    vc = {d['Vcc']: d for d in P['vcc']}
    r.para('頻率三邊對得很好，差最多的是振幅和第 1 級相移，前面分析過了。'
           '進階實驗 II 當天沒做，LTspice 的 $V_{CC}$ 掃描可以先看趨勢：'
           f'9 V 不起振，10 V 只有 {vc[10]["c_pp"]:.2f} V、{vc[10]["f"] / 1000:.2f} kHz，'
           f'15 V 變成 {vc[15]["c_pp"]:.2f} V、{vc[15]["f"] / 1000:.2f} kHz。'
           '電壓越高振幅越大、頻率略降，12 V 離不振的邊緣其實不遠。')

    # ── 八、心得 ────────────────────────────────────────────────────────────
    r.h1('心得', None)
    r.para('之前的實驗都是送一個訊號進去看出來什麼，這次什麼都沒接，上電它就自己振了，第一次看到還滿神奇的。'
           '第 11 週回授那章把迴路增益等於 −1 當成要避開的毛病，這次反過來刻意把它做出來，'
           '我才比較有感覺那兩個條件是在講什麼。')
    r.para('比較可惜的是兩個小疏忽：量測列沒加 Freq，頻率只能從照片數格子；換到基極時沒把 CH2 切到交流耦合、'
           '小檔位，第 3 級整個沒數據。兩件事其實預報裡都寫了，是到現場沒回去對。'
           '下次換量測點之前，我會先把預報的操作要點看一遍再動手。')

    out = out or os.path.join(OUT_DIR, f'{sid}_{name}_Lab 6 結報.docx')
    os.makedirs(OUT_DIR, exist_ok=True)
    r.save(out, force=force)
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', OUT_DIR, out],
                   check=True, capture_output=True)
    print('wrote', os.path.splitext(out)[0] + '.pdf')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('-o')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    build(a.id, a.name, a.o, a.force)
