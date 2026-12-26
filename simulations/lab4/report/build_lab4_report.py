#!/usr/bin/env python3
"""Lab 4（運算放大器）結報：實驗一非反相、實驗二反相，加講義問題 1–3、Bonus 與 LTspice 對照。

數據只讀 measured/lab4-results.json，和上傳的「實驗數據結果」（build_lab4_data_results.py）同一份，
數字原樣不動；衍生量（增益、誤差）在這裡重算。照片同樣在 <notesDir>/_outputs/lab4/photos/。

補做當天的條件是 10 kHz、輸入約 1.07 V_pp（不是講義的 1 kHz、8 V_pp），正文照實際條件寫。
版面照助教的 Lab_結報形式參考.pdf，正文照 .claude/skills/lab-workflow/references/report-voice.md。

用法：cd simulations/lab4 && ../lab1/.venv/bin/python report/build_lab4_report.py --id 515661055 --name 陳欣怡 [--force]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(LAB, '..', '..'))
sys.path.insert(0, os.path.join(LAB, '..', 'tools'))

from lab_report import Report, REQ, OPT, GREY, add_runs                  # noqa: E402
from docx.shared import Pt                                               # noqa: E402

IMG = os.path.join(ROOT, 'public', 'note-images')
BUILD = os.path.join(HERE, 'build')
OUT_DIR = os.path.join(ROOT, 'src', 'content', 'notes', '_outputs', 'lab4')
PHOTO_DIR = os.path.join(OUT_DIR, 'photos')
DATA = os.path.join(LAB, 'measured', 'lab4-results.json')
PRED = os.path.join(LAB, 'ltspice-pred.json')


def small(name):
    from PIL import Image
    src = os.path.join(PHOTO_DIR, name)
    dst = os.path.join(BUILD, 'rpt-' + name.rsplit('.', 1)[0] + '.jpg')
    if not os.path.exists(src):
        return dst
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        im = Image.open(src).convert('RGB')
        if im.width > 1600:
            im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
        im.save(dst, quality=85)
    return dst


def pair(r, left, right, width_cm=7.4):
    """兩張圖並排（無框線表格）。left/right 是 (路徑, 圖說)；路徑不是絕對路徑就當作照片檔名。"""
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm
    t = r.doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, (path, cap) in zip(t.rows[0].cells, (left, right)):
        cell.width = Cm(width_cm + 0.5)
        path = path if os.path.isabs(path) else small(path)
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
        c.paragraph_format.space_after = Pt(4)
        add_runs(c, f'圖 {r._fig}　{cap}', size=8.5, color=GREY)
    r.doc.add_paragraph().paragraph_format.space_after = Pt(0)


def sg(x, fmt='%+.3f'):
    """數字前的負號改成數學減號（−），正文與表格一致。"""
    return (fmt % x).replace('-', '−')


def build(sid, name, out, force):
    os.makedirs(BUILD, exist_ok=True)
    d = json.load(open(DATA))
    p = json.load(open(PRED))
    R1, R2 = d['R1'], d['R2']
    G1, G2 = 1 + R2 / R1, R2 / R1                    # 實測電阻的理論 |A_v|
    m1, m2 = d['exp1']['main'], d['exp2']['main']
    vi1, vo1, vi2, vo2 = m1['vin_pp'], m1['vout_pp'], m2['vin_pp'], m2['vout_pp']
    A1, A2 = vo1 / vi1, vo2 / vi2
    e1, e2 = (A1 - G1) / G1 * 100, (A2 - G2) / G2 * 100
    fk = d['freq_hz'] / 1e3
    i10k = p['freq'].index(1e4)
    lt1, lt2 = p['exp1_av_f'][i10k], p['exp2_av_f'][i10k]
    ph1, ph2 = p['exp1_ph_f'][i10k], p['exp2_ph_f'][i10k]
    # Pk-Pk 多算一截雜訊 ε 的模型：兩通道同為 500 mV/格，假設多出來的量相同
    vtrue = (vo1 - vi1) / (G1 - 1)
    eps = vi1 - vtrue
    vo2_pred = G2 * vtrue + eps

    r = Report(4, 'Operational Amplifier（運算放大器）', name=name, student_id=sid, final=False)

    # ── 一、實驗目的 ────────────────────────────────────────────────────────
    r.h1('實驗目的', REQ)
    r.h2('基礎實驗 1 - 目的: 非反相放大器（Noninverting Amplifier）')
    r.para('用 uA741 加兩顆電阻（$R_1$ = 100 kΩ、$R_2$ = 200 kΩ）接成非反相放大器，訊號從腳 3 進去，'
           '看輸出是不是真的放大成 3 倍、而且跟輸入同相。')
    r.h2('基礎實驗 2 - 目的: 反相放大器（Inverting Amplifier）')
    r.para('同一塊板子只改兩條線：訊號改從 $R_1$ 進腳 2，腳 3 接地。理論上增益變成 −2，'
           '我想確認的是輸出會不會整個倒過來，以及「虛接地」這個說法在實際電路上站不站得住。')

    # ── 二、實驗原理 ────────────────────────────────────────────────────────
    r.h1('實驗原理', REQ)
    r.para('我自己是用兩條規則在推這兩個電路，課本叫它們虛短路和虛斷路：')
    r.bullets([
        '虛斷路：運放的輸入阻抗非常大（uA741 典型 2 MΩ），流進腳 2、腳 3 的電流可以當成 0，'
        '所以 $R_1$ 和 $R_2$ 上流的是同一個電流。',
        '虛短路：有負回授的時候，輸出會自己調到讓腳 2 和腳 3 的電壓幾乎相等。'
        'uA741 的開迴路增益大約 $2\\times10^5$，輸出就算有 3 V，兩腳之間也只差十幾 µV。',
    ])
    r.h2('基礎實驗 1 - 原理: 非反相放大器（Noninverting Amplifier）')
    r.para('腳 3 接訊號，所以腳 2 也被拉到 $V_{in}$；$R_1$ 接地、$R_2$ 接輸出，兩顆電流相同：')
    r.equation(r'\frac{V_{in}}{R_1} = \frac{V_{out}-V_{in}}{R_2}'
               r'\;\Rightarrow\; A_v = \frac{V_{out}}{V_{in}} = 1+\frac{R_2}{R_1}')
    r.para(f'標稱值代進去是 +3。我量到的電阻是 {R1 / 1e3:.1f} kΩ 和 {R2 / 1e3:.1f} kΩ，算出 {sg(G1, '%+.3f')}，'
           '跟 3 只差 0.2%。這次就算量到的增益差很多，也怪不到電阻頭上。')
    r.h2('基礎實驗 2 - 原理: 反相放大器（Inverting Amplifier）')
    r.para('腳 3 接地，腳 2 也跟著停在 0 V，這就是虛接地。$R_1$ 左端是 $V_{in}$、右端是 0 V：')
    r.equation(r'\frac{V_{in}-0}{R_1} = \frac{0-V_{out}}{R_2}'
               r'\;\Rightarrow\; A_v = -\frac{R_2}{R_1}')
    r.para(f'標稱值是 −2，實測電阻算出 {sg(-G2, '%+.3f')}。負號在示波器上會變成波形整個上下顛倒，'
           '這是我進實驗室最想親眼看到的。')
    r.para('開迴路增益 $A_0$ 不是無限大的時候，增益要再乘一個修正項（推導放在後面 Bonus）：')
    r.equation(r'A_{cl} = \frac{A_0}{1+A_0\beta},\qquad \beta = \frac{R_1}{R_1+R_2} = \frac{1}{3}')
    r.para('代 $A_0 = 2\\times10^5$，誤差只有 0.0015%。對這次實驗的意思是：示波器讀到的增益如果跟理論差了'
           '好幾 %，原因一定不在運放本身。')

    # ── 三、Tinkercad 模擬 ──────────────────────────────────────────────────
    r.h1('Tinkercad 模擬', REQ)
    r.para('進實驗室前先在 Tinkercad 把兩個電路搭過一次，主要是確認 741 的腳位和兩台電源怎麼串成 ±15 V。'
           '它的示波器一台只有一個通道，兩台各自觸發，所以看不出相位，只能從波形高度比：'
           '實驗一換算大約 7.9 V_{pp} 進、23.6 V_{pp} 出，比值 3.00；實驗二 7.7 進、15.3 出，比值 2.00。'
           '這是用講義的 1 kHz、8 V_{pp} 搭的，數字只拿來確認接的是哪一種組態。')
    pair(r, (os.path.join(IMG, 'ec-week10-tinkercad', 'lab4-exp1-tinkercad.png'),
             '實驗一：訊號進腳 3，100 kΩ 由腳 2 接地'),
         (os.path.join(IMG, 'ec-week10-tinkercad', 'lab4-exp2-tinkercad.png'),
          '實驗二：訊號改接 100 kΩ 左端，腳 3 接地'))

    # ── 四、實驗數據與結果 ──────────────────────────────────────────────────
    r.h1('實驗數據與結果', REQ)
    r.h2('麵包版電路', REQ)
    r.para('兩個實驗用同一塊板子，晶片和 $R_2$（200 kΩ，斜跨在晶片上，腳 6 接回腳 2）都不動，'
           '換實驗的時候只改 $R_1$ 左端和腳 3 這兩條線。')
    pair(r, ('exp1-board.jpg', '實驗一：灰線把 $R_1$ 左端接到地，訊號從腳 3 進'),
         ('exp2-board.jpg', '實驗二：訊號改從 $R_1$ 左端進，灰線改把腳 3 接地'))
    r.figure(small('power.jpg'), f'GPE-3323 切到串聯（SER），面板顯示 CH1 {d["Vpos"]:.2f} V、'
                                 f'CH2 {abs(d["Vneg"]):.2f} V', 7.5)

    r.h2('視波器結果照片/圖片', '（必要：若有使用到視波器）')
    pair(r, ('exp1-scope.jpg', f'實驗一：黃 CH1 {vi1:.2f} V_{{pp}}、綠 CH2 {vo1:.2f} V_{{pp}}，同相'),
         ('exp2-scope.jpg', f'實驗二：黃 CH1 {vi2:.2f} V_{{pp}}、綠 CH2 {vo2:.2f} V_{{pp}}，反相'))
    r.para(f'訊號源用示波器前面板的 Gen Out，{fk:g} kHz 正弦波；兩個通道都是 500 mV/格、時基 20 µs/格，'
           '讀值取 [Meas] 的峰對峰值。實驗一兩條線同時過零、同時到頂；實驗二綠線到頂的時候黃線剛好到底。')

    r.h2('實驗數據、表格', REQ)
    r.h3('基礎實驗', REQ)
    r.table(['項目', '$R_1$（標示 100 kΩ）', '$R_2$（標示 200 kΩ）', '$+V_{CC}$', '$-V_{CC}$'],
            [['實測', f'{R1 / 1e3:.2f} kΩ', f'{R2 / 1e3:.2f} kΩ', f'{d["Vpos"]:.2f} V', sg(d["Vneg"], '%.2f') + ' V'],
             ['與標稱差', sg((R1 - 1e5) / 1e3, '%+.1f') + ' %', sg((R2 - 2e5) / 2e3, '%+.1f') + ' %',
              f'{(d["Vpos"] - 15) / 15 * 100:+.1f} %', f'{(abs(d["Vneg"]) - 15) / 15 * 100:+.1f} %']],
            caption='元件與電源（電阻接上電路前用 GDM-532 量；電源是面板顯示值）')
    rows = [
        ['實驗一 非反相', f'{vi1:.2f}', f'{vo1:.2f}', f'{sg(G1, '%+.3f')}', f'{sg(A1, '%+.3f')}', f'{sg(e1, '%+.1f')} %', '同相'],
        ['實驗二 反相', f'{vi2:.2f}', f'{vo2:.2f}', f'{sg(-G2, '%+.3f')}', f'{sg(-A2, '%+.3f')}', f'{sg(e2, '%+.1f')} %', '反相'],
    ]
    r.table(['', '$V_{in}$ (V_{pp})', '$V_{out}$ (V_{pp})', '理論 $A_v$', '實測 $A_v$', '誤差', '相位'],
            rows, caption=f'兩個實驗的量測結果（{fk:g} kHz；理論 $A_v$ 用實測電阻算，與上傳的實驗數據結果相同）')
    r.h3('進階實驗 I', OPT)
    r.para('這次講義只有非反相、反相兩個實驗，兩個都做了；頻率掃描（講義問題 3）沒有另外量，放在第六節用 LTspice 回答。')
    r.h3('進階實驗 II', OPT)
    r.para('沒有。')

    # ── 五、實驗結果分析 ────────────────────────────────────────────────────
    r.h1('實驗結果分析', None)
    r.h2('基礎實驗 1：非反相放大器（Noninverting Amplifier）')
    r.para(f'輸出 {vo1:.2f} V_{{pp}}、輸入 {vi1:.2f} V_{{pp}}，算出來 {A1:.3f}，比理論的 {G1:.3f} 低了 '
           f'{abs(e1):.1f}%。波形是完整的正弦波、跟輸入同相，電路本身是對的，差的是那 4%。')
    r.para('我先一個一個排除：')
    r.table(['可能原因', '影響多大', '結論'],
            [['電阻誤差', '已經用實測值算理論，$R_1$、$R_2$ 本身只差 0.5%、0.2%', '排除'],
             ['開迴路增益有限', '$1/(A_0\\beta) = 0.0015\\%$', '排除'],
             [f'頻率 {fk:g} kHz', f'LTspice 在 {fk:g} kHz 的增益是 {lt1:.4f}，只掉 0.04%', '排除'],
             ['輸出削平', f'輸出峰值只有 ±{vo1 / 2:.2f} V，離 ±14 V 很遠', '排除'],
             ['峰對峰值的讀法', '見下面', '主要原因']],
            caption='實驗一增益偏低的可能原因', font_size=9)
    r.para('剩下的就是讀法。峰對峰值是「這段波形最高點減最低點」，雜訊的尖端也會被算進去，所以每一筆都會多一截。'
           '我拍到的統計欄也看得出來：CH1 的峰對峰值在 1.02 到 1.07～1.09 V 之間跳，同一個訊號讀數就差了 6%。'
           '兩個通道都是 500 mV/格，假設兩邊多出來的量 $\\varepsilon$ 一樣，用實驗一的兩個讀值反推：')
    r.equation(fr'V_{{in}}+\varepsilon = {vi1:.2f},\qquad {G1:.3f}\,V_{{in}}+\varepsilon = {vo1:.2f}')
    r.equation(fr'\Rightarrow\; V_{{in}} = {vtrue:.3f}\ \text{{V}},\qquad \varepsilon = {eps * 1000:.0f}\ \text{{mV}}')
    r.para(f'真正的輸入大約是 {vtrue:.2f} V_{{pp}}，多出來的 {eps * 1000:.0f} mV 大概是 4 個 ADC 刻度'
           f'（8 位元、滿格 4 V，一格 15.6 mV）。分子分母各加同一個 $\\varepsilon$，比值一定往 1 靠，'
           '增益只會被讀低、不會被讀高。')

    r.h2('基礎實驗 2：反相放大器（Inverting Amplifier）')
    r.para(f'輸出 {vo2:.2f} V_{{pp}}，增益 {sg(-A2, '%+.3f')}，比理論 {sg(-G2, '%+.3f')} 低 {abs(e2):.1f}%。'
           '示波器上綠線跟黃線完全反過來，負號是真的。')
    r.para(f'拿實驗一反推出來的 $V_{{in}} = {vtrue:.3f}$ V、$\\varepsilon = {eps * 1000:.0f}$ mV 直接套到這裡，'
           f'預測輸出應該讀到 ${G2:.3f}\\times{vtrue:.3f}+{eps:.3f} = {vo2_pred:.2f}$ V_{{pp}}，實際讀到 {vo2:.2f}，'
           '只差 0.01 V。同一個 $\\varepsilon$ 能同時解釋兩個實驗，我覺得這就是偏差的來源。'
           f'也因為增益是 2 不是 3，$\\varepsilon$ 被稀釋得比較少，所以誤差是 {abs(e2):.1f}% 而不是 {abs(e1):.1f}%。')
    r.para('虛接地我這次沒有用電表直接量腳 2，只能從增益和相位間接確認：如果腳 2 不是 0 V，'
           '增益就不會剛好落在 −2 附近。')

    r.h2('兩個實驗的對照')
    r.table(['', '輸入接哪', '腳 3', '理論 $A_v$', '實測 $A_v$', '相位'],
            [['非反相', '腳 3', '訊號', '+3', f'{sg(A1, '%+.2f')}', '同相'],
             ['反相', '$R_1$ → 腳 2', '接地', '−2', f'{sg(-A2, '%+.2f')}', '反相']],
            font_size=9.5)
    r.para('板子上真的只動了兩條線，增益從 3 變 2、波形整個翻過來。'
           '如果下次再做，我會把 [Meas] 改成振幅（Amplitude）或開平均模式，應該可以把這 3～4% 拿回來。')

    # ── 六、講義問題 ────────────────────────────────────────────────────────
    r.h1('問題與討論', None)
    r.h2('反相與非反相放大器在實務上有什麼差別？')
    r.para('我這次親眼看到的是相位：非反相同相、反相差 180°。實務上影響選哪一個的還有三件事：'
           '非反相的增益最少是 1，做不出衰減，反相可以；非反相的輸入阻抗很高，反相的就是 $R_1$；'
           '反相的兩個輸入端都停在 0 V，不吃共模電壓，非反相的兩腳會跟著訊號一起動。')
    r.h2('非反相的輸入阻抗比較高還是比較低？有什麼好處？')
    r.para('比較高，而且高很多。反相的輸入阻抗就是 $R_1$ = 100 kΩ，非反相看進去是運放本身，MΩ 等級。'
           '好處是不會把訊號源拉垮。這題我沒在實驗室量，是在 LTspice 的訊號源前面串一顆內阻 $R_s$ 看的：')
    r.table(['訊號源內阻 $R_s$', '0', '1 kΩ', '10 kΩ', '100 kΩ'],
            [['反相 $|A_v|$', '2.000', '1.980', '1.818', '1.000'],
             ['非反相 $|A_v|$', '3.000', '3.000', '3.000', '3.000']],
            caption='LTspice：訊號源內阻對兩種組態的影響', font_size=9.5)
    r.para('反相在 $R_s$ 等於 $R_1$ 的時候增益直接掉一半，因為 $A_v$ 變成 $-R_2/(R_s+R_1)$；非反相幾乎不動。'
           '感測器這種內阻高的訊號源，前面先接一級非反相就是這個原因。')
    r.h2('反相放大器的頻率從 1 kHz 拉到 1 MHz，還能正確放大嗎？')
    r.para(f'不行。我只量了 {fk:g} kHz，那時增益還是平的，所以這題是用 LTspice 回答。它會用兩種方式出錯：')
    r.bullets([
        '頻寬不夠：uA741 的增益頻寬積大約 1 MHz，這個電路的 −3 dB 頻寬算出來只有 374 kHz，'
        '到 1 MHz 增益從 2 掉到 0.60，還是正弦波，只是變小、相位也跟著轉。',
        '迴轉率不夠：如果輸入照講義用 8 V_{pp}，1 MHz 時輸出需要的斜率是 '
        '$2\\pi f V_{peak} = 50$ V/µs，uA741 只有 0.5 V/µs，輸出被鎖成只剩 0.19 V_{pp} 的三角波。',
    ])
    r.para('分辨的方法是把輸入振幅減半：輸出也剛好減半、波形還是正弦，就是頻寬；減得比一半多、波形從三角變回正弦，就是迴轉率。')
    r.h2('Bonus：設計增益為 1 的非反相放大器，並以開迴路增益 A₀ 表示增益')
    r.para('把 $R_2$ 短路、$R_1$ 拿掉，輸出直接接回腳 2，訊號從腳 3 進，連電阻都不用。不用虛短路，直接從運放的定義推：')
    r.equation(r'V_{out} = A_0\,(V_+-V_-) = A_0\,(V_{in}-V_{out})')
    r.equation(r'\Rightarrow\; A_{cl} = \frac{V_{out}}{V_{in}} = \frac{A_0}{1+A_0}')
    r.para('$A_0 = 2\\times10^5$ 時是 0.999995，比 1 小 5 ppm，示波器量不出來。'
           '這也讓我比較放心：前面把虛短路當等號用，代價小到可以忽略。')

    # ── 七、LTspice ────────────────────────────────────────────────────────
    r.h1('LTspice 電子電路模擬（非必要）', None)
    r.para('LTspice 內建的元件庫沒有 uA741，所以我用 TI 公開的 uA741 巨集模型，先確認它的開迴路增益（106 dB）、'
           '增益頻寬積（889 kHz）和迴轉率（0.52 V/µs）跟規格書對得上，再接成這兩個電路跑交流分析。')
    r.figure(os.path.join(IMG, 'ec-week10-ltspice', 'lab4-bode.png'),
             'LTspice 閉迴路增益對頻率：兩種組態的 −3 dB 頻寬都是 374 kHz', 14)
    r.table(['', '理論（實測電阻）', f'LTspice（{fk:g} kHz）', '實測', '實測與理論差'],
            [['實驗一 $A_v$', f'{sg(G1, '%+.3f')}', f'{sg(lt1, '%+.3f')}（{sg(ph1, '%.1f')}°）', f'{sg(A1, '%+.3f')}', f'{sg(e1, '%+.1f')} %'],
             ['實驗二 $A_v$', f'{sg(-G2, '%+.3f')}', f'{sg(-lt2, '%+.3f')}（{ph2:.1f}°）', f'{sg(-A2, '%+.3f')}', f'{sg(e2, '%+.1f')} %']],
            caption='理論、LTspice、實測對照（LTspice 用標稱電阻）', font_size=9.5)
    r.para('兩種組態的頻寬一樣，是因為反相的雜訊增益 $1/\\beta$ 也是 3。'
           f'{fk:g} kHz 離 374 kHz 還很遠，LTspice 的增益跟理論只差 0.04%，'
           '表 3 排除頻率那一列就是根據這張圖。')

    # ── 八、心得 ────────────────────────────────────────────────────────────
    r.h1('心得', None)
    r.para('最有感的是反相那張示波器照片，綠線跟黃線完全倒過來，課本上的負號第一次變成看得到的東西。'
           '另一個收穫是誤差分析：一開始看到 2.88 以為是電路哪裡不對，一個一個排除下來，'
           '最後發現是讀數的方法，而且同一個 $\\varepsilon$ 可以同時對上兩個實驗。'
           '下次量增益會記得開振幅或平均模式，不要只看峰對峰值。')

    out = out or os.path.join(OUT_DIR, f'{sid}_{name}_Lab 4 結報.docx')
    r.save(out, force=force)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('-o')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    build(args.id, args.name, args.o, args.force)
