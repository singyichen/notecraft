#!/usr/bin/env python3
"""電子學期末「公式總表」的唯一資料來源，同時寫到兩個地方：

1. A4 小抄第二面：docs/cheatsheets/ec-final-a4.html 的 <!-- FORMULAS:BEGIN --> … <!-- FORMULAS:END -->
2. 期末考講義練習題筆記：{/* FORMULAS:BEGIN */} … {/* FORMULAS:END */}
   （各章公式總表＋例題用到哪些公式）

公式取自各週講義筆記的「公式」一節（第 4 週 CH4、第 7 週 CH6、第 10 週 CH8、第 11 週 CH12），
再加上小抄原本就有的單級放大器（CH7）、Lab 5 加減法、Lab 6 相移振盪器。
每條寫中文名稱與英文名稱（題目是英文，看英文名稱對得上題幹），標籤是用到它的講義例題或 Lab。

用法：python3 docs/cheatsheets/build-ec-formulas.py，接著 npm run build-ec-pdfs 重印小抄。
數學式裡的 < > 一律寫 \\lt \\gt（HTML），絕對值寫 \\lvert \\rvert（Markdown 表格的 | 會斷欄）。
"""
import html
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
HTML = os.path.join(ROOT, 'docs', 'cheatsheets', 'ec-final-a4.html')
NOTE = os.path.join(ROOT, 'src', 'content', 'notes', '電子學實作系列-期末考講義練習題.mdx')

# (章節代號, 章節標題, [(id, 中文, English, LaTeX, 標籤)])
CHAPTERS = [
    ('CH4', 'CH4 BJT（Lab 6 的放大器）', [
        ('bjt-ic', '集極電流', 'collector current', r'I_C=I_S\exp\!\left(\frac{V_{BE}}{V_T}\right)，I_S=\frac{A_EqD_nn_i^2}{N_BW_B}', '4-5、4-6、4-7、4-10'),
        ('bjt-terms', '三隻腳的電流', 'base / emitter current', r'I_B=\frac{I_C}{\beta}，I_E=\frac{\beta+1}{\beta}I_C，I_C=\alpha I_E，\alpha=\frac{\beta}{\beta+1}', '4-6、4-7'),
        ('bjt-dvbe', '$V_{BE}$ 差', '$V_{BE}$ difference', r'\Delta V_{BE}=V_T\ln10\approx60\text{ mV}（I_C\times10）；V_T\ln\frac{A_{E1}}{A_{E2}}（面積比）', ''),
        ('bjt-active', '主動區條件／$R_C$ 上限', 'active region; max $R_C$', r'V_X=V_{CC}-I_CR_C\ge V_{BE}，R_{C,max}=\frac{V_{CC}-V_{BE}}{I_C}', '4-5、4-7、4-11'),
        ('bjt-softsat', '軟飽和／深飽和', 'soft / deep saturation', r'V_{BC}\le0.4\text{ V}⇔V_{CC}\ge I_CR_C+V_{BE}-0.4；V_{CE,sat}\approx0.2\text{ V}', ''),
        ('bjt-forced', '飽和區的 $\\beta$', 'forced beta', r'\beta_{forced}=\frac{I_C}{I_B}\lt\beta', ''),
        ('bjt-gm', '轉導', 'transconductance', r'g_m=\frac{I_C}{V_T}（\text{S}）；i_c=g_mv_{be}', '4-10、4-11'),
        ('bjt-rpi', '基極輸入電阻／射極電阻', 'input resistance $r_\\pi$; $r_e$', r'r_\pi=\frac{\beta}{g_m}=\frac{V_T}{I_B}；r_e=\frac{1}{g_m}', '4-10、Lab 6'),
        ('bjt-early', '爾利效應', 'Early effect', r'I_C=I_Se^{V_{BE}/V_T}\left(1+\frac{V_{CE}}{V_A}\right)，r_o=\frac{V_A}{I_C}，g_mr_o=\frac{V_A}{V_T}', ''),
        ('bjt-av', '共射極電壓增益', 'CE voltage gain', r'A_V=-g_m(R_C\parallel r_o\parallel R_L)；忽略 r_o：-g_mR_C', '4-11、Lab 6'),
        ('bjt-pnp', 'PNP 電流', 'PNP current', r'I_C=I_S\exp\!\left(\frac{V_{EB}}{V_T}\right)\left(1+\frac{V_{EC}}{V_A}\right)', ''),
    ]),
    ('CH6', 'CH6 MOS 電晶體（Lab 3）', [
        ('mos-cox', '閘極氧化層電容', 'gate-oxide capacitance', r'C_{ox}=\frac{\varepsilon_{ox}}{t_{ox}}，\varepsilon_{ox}=3.45\times10^{-13}\text{ F/cm}', ''),
        ('mos-q', '通道電荷與電流', 'channel charge', r'Q=WC_{ox}(V_{GS}-V_{TH})，I=Q\cdot v，v=\mu_n\frac{dV}{dx}', ''),
        ('mos-triode', '三極管區電流', 'triode-region current', r'I_D=\frac12\mu_nC_{ox}\frac WL\left[2(V_{GS}-V_{TH})V_{DS}-V_{DS}^2\right]', 'Lab 3'),
        ('mos-sat', '飽和區電流（平方律）', 'saturation current, square law', r'I_D=\frac12\mu_nC_{ox}\frac WL(V_{GS}-V_{TH})^2(1+\lambda V_{DS})', '6-6、Lab 3'),
        ('mos-region', '工作區判準', 'region of operation', r'V_{GS}\gt V_{TH} 才導通；V_{DS}\ge V_{GS}-V_{TH}（V_{GD}\le V_{TH}）飽和，否則三極管', '6-6、Lab 3'),
        ('mos-ron', '導通電阻／開關衰減', 'on-resistance', r'R_{on}=\frac{1}{\mu_nC_{ox}\frac WL(V_{GS}-V_{TH})}；\frac{V_{out}}{V_{in}}=\frac{R_L}{R_L+R_{on}}', ''),
        ('mos-gm', 'MOS 轉導（三式）', 'MOS transconductance', r'g_m=\mu_nC_{ox}\frac WLV_{ov}=\sqrt{2\mu_nC_{ox}\frac WLI_D}=\frac{2I_D}{V_{ov}}', '6-6'),
        ('mos-ro', '輸出電阻／本質增益', 'output resistance; intrinsic gain', r'r_o\approx\frac{1}{\lambda I_D}，g_mr_o=\frac{2}{\lambda V_{ov}}', ''),
        ('mos-body', '體效應', 'body effect', r'V_{TH}=V_{TH0}+\gamma\left(\sqrt{2\phi_F+V_{SB}}-\sqrt{2\phi_F}\right)', ''),
        ('mos-pmos', 'PMOS 電流', 'PMOS current', r'I_D=\frac12\mu_pC_{ox}\frac WL(\lvert V_{GS}\rvert-\lvert V_{TH}\rvert)^2(1+\lambda\lvert V_{DS}\rvert)', ''),
        ('mos-vth2', '兩點求臨界電壓', '$V_{TH}$ from two points', r'\sqrt{\frac{I_{D2}}{I_{D1}}}=\frac{V_{GS2}-V_{TH}}{V_{GS1}-V_{TH}}', 'Lab 3'),
    ]),
    ('CH7', 'CH7 單級放大器（Lab 3 第二部分）', [
        ('cs', '共源級', 'common-source (CS)', r'A_v=-g_m(R_D\parallel r_o)，R_{in}=\infty，R_{out}=R_D\parallel r_o', '6-6、Lab 3'),
        ('cs-load', '共源級的主動負載', 'current-source / diode-connected load', r'-g_m(r_{o1}\parallel r_{o2})；-\frac{g_{m1}}{g_{m2}}=-\sqrt{\frac{(W/L)_1}{(W/L)_2}}', ''),
        ('diode', '二極體連接', 'diode-connected device', r'\frac{1}{g_m}\parallel r_o\approx\frac{1}{g_m}', ''),
        ('cg', '共閘級', 'common-gate (CG)', r'A_v=+g_mR_D，R_{in}=\frac{1}{g_m}，R_{out}=R_D', ''),
        ('sf', '源極隨耦器', 'source follower (SF)', r'A_v=\frac{R_L}{R_L+1/g_m}，R_{out}=\frac{1}{g_m}', ''),
    ]),
    ('CH8', 'CH8 運算放大器（Lab 4）', [
        ('oa-def', '運放定義', 'op-amp definition', r'V_{out}=A_0(V_{in1}-V_{in2})', 'Lab 4'),
        ('oa-vs', '虛短路', 'virtual short', r'V_{in1}-V_{in2}=\frac{V_{out}}{A_0}\to0', 'Lab 4、Lab 5'),
        ('oa-buf', '單位增益放大器', 'unity-gain buffer (voltage follower)', r'A_v=\frac{A_0}{1+A_0}\approx1', ''),
        ('oa-noninv', '非反相放大器', 'noninverting amplifier', r'A_v=1+\frac{R_1}{R_2}（R_2 接地）', '8-3、Lab 4'),
        ('oa-finite', '有限開路增益', 'finite open-loop gain', r'A_v=\frac{A_0}{1+\frac{R_2}{R_1+R_2}A_0}=\frac{G}{1+G/A_0}', '8-3'),
        ('oa-err', '增益誤差', 'gain error', r'\left(1+\frac{R_1}{R_2}\right)\frac{1}{A_0}=\frac{G}{A_0}，G=1+\frac{R_1}{R_2}（反相也用這個 G）', '8-3、8-4'),
        ('oa-inv', '反相放大器／輸入阻抗', 'inverting amplifier; input impedance', r'A_v=-\frac{R_1}{R_2}，R_{in}=R_2', '8-4、Lab 4'),
        ('oa-inv-f', '反相（有限 $A_0$）', 'inverting, finite $A_0$', r'A_v\approx-\frac{R_1}{R_2}\left[1-\left(1+\frac{R_1}{R_2}\right)\frac{1}{A_0}\right]', '8-4'),
        ('oa-rs', '訊號源內阻', 'source resistance', r'\lvert A_v\rvert=\frac{R_1}{R_s+R_2}（反相）', 'Lab 4'),
        ('oa-swing', '輸出擺幅', 'output swing / clipping', r'峰、谷超出題給 \pm V_{sat} 就削平；V_{in,pp,max}=\frac{2V_{sat}}{\lvert A_v\rvert}', 'Lab 4'),
    ]),
    ('Lab5', 'Lab 5 加法與減法', [
        ('sum-inv', '反相加法器', 'inverting summing amplifier', r'V_{out}=-\sum_k\frac{R_f}{R_k}V_k', 'Lab 5'),
        ('sum-non', '同相加法器', 'noninverting summing amplifier', r'V_+=\frac{V_1+V_2}{2}，V_{out}=\left(1+\frac{R_f}{R_g}\right)V_+', 'Lab 5'),
        ('diff', '減法器', 'difference amplifier', r'V_{out}=\frac{R_3}{R_1+R_3}\left(1+\frac{R_4}{R_2}\right)V_1-\frac{R_4}{R_2}V_2；四顆相等：V_1-V_2', 'Lab 5'),
        ('cmrr', '共模拒斥比', 'CMRR', r'\text{CMRR}=\frac{A_d}{A_{cm}}\approx\frac{2}{\varepsilon}（單顆失配 \varepsilon），\text{dB}=20\log', 'Lab 5'),
    ]),
    ('CH12', 'CH12 回授', [
        ('fb-h', '閉迴路增益', 'closed-loop gain', r'H=\frac{A_1}{1+KA_1}\approx\frac1K，K=\frac{X_F}{Y}', ''),
        ('fb-e', '比較誤差', 'error signal', r'E=\frac{X}{1+KA_1}', ''),
        ('fb-loop', '迴路增益的量法', 'loop gain measurement', r'KA_1=-\frac{V_N}{V_{test}}', ''),
        ('fb-sens', '增益靈敏度', 'gain desensitization', r'\frac{\Delta H}{H}=\frac{1}{1+KA_1}\cdot\frac{\Delta A_1}{A_1}', ''),
        ('fb-bw', '頻寬延展', 'bandwidth extension', r'\omega_{-3\text{dB}}=(1+KA_0)\omega_0；A_0f_0=A_{cl}f_{-3\text{dB}}（GBW 不變）；f_{GX}=K\cdot\text{GBW}', ''),
        ('fb-lin', '線性化', 'linearization', r'\frac{A_i}{1+KA_i}\to\frac1K', ''),
        ('fb-vv', '電壓–電壓回授', 'voltage-voltage (series-shunt)', r'\frac{A_0}{1+KA_0}，R_{in}\times(1+KA_0)，R_{out}\div(1+KA_0)', ''),
        ('fb-vc', '電壓–電流回授', 'voltage-current (shunt-shunt)', r'\frac{V_{out}}{I_{in}}=\frac{R_0}{1+KR_0}，R_{in}、R_{out}\div(1+KR_0)', ''),
        ('fb-osc', '不穩定（振盪）條件', 'instability / Barkhausen', r'KH(j\omega_1)=-1；\angle KH=-180° 處 \lvert KH\rvert\ge1 就振盪（\gt1 起振、=1 臨界）', '12-37、Lab 6'),
        ('fb-pole', '單一極點的響應', 'single pole response', r'-20\text{ dB/dec}，\omega_p 處 -45°，10\omega_p 約 -90°', '12-38'),
        ('fb-pm', '相位邊限', 'phase margin', r'\text{PM}=\angle H(\omega_{GX})+180°；穩定 ⇔ \omega_{GX}\lt\omega_{PX}，\text{PM}\gt60° 佳。\omega_{GX}：\lvert KH\rvert=0\text{ dB} 處讀相位；\omega_{PX}：\angle KH=-180° 處讀增益', ''),
        ('fb-3st', '三級相同共源的穩定條件', 'three-stage stability', r'\omega_{PX}=\sqrt3\,\omega_p，\lvert H(\omega_{PX})\rvert=\frac{(g_mR_D)^3}{8}\lt1⇒g_mR_D\lt2', '12-38'),
        ('fb-comp', '頻率補償', 'frequency compensation', r'\text{PM}=45°：\omega_p\prime=\frac{\omega_{p2}}{KA_0}', ''),
        ('fb-miller', '米勒等效電容', 'Miller compensation', r'C_{eq}=\left[1+g_{m5}(r_{O5}\parallel r_{O6})\right]C_c', ''),
    ]),
    ('Lab6', 'Lab 6 相移振盪器', [
        ('osc-cond', '正回授振盪條件', 'Barkhausen criterion', r'\lvert A\beta\rvert\ge1，\angle A\beta=360°', 'Lab 6'),
        ('osc-f0', '振盪頻率', 'oscillation frequency', r'f_0=\frac{1}{2\pi RC\sqrt6}（\sqrt6=2.449）', 'Lab 6'),
        ('osc-gain', '所需增益', 'required amplifier gain', r'\beta(j\omega_0)=-\frac{1}{29}⇒\lvert A\rvert\ge29', 'Lab 6'),
        ('osc-beta', '三級 RC 階梯（推導 1/29）', 'RC-ladder transfer function', r'\beta=\frac{1}{1+6a+5a^2+a^3}，a=\frac{1}{j\omega RC}；虛部 =0\Rightarrow(\omega RC)^2=\frac16，實部 =1-5\times6=-29', 'Lab 6'),
        ('osc-phase', '時間差換相位', 'phase from time delay', r'\Delta\phi=\frac{\Delta T}{T}\times360°', 'Lab 6'),
    ]),
]

# 右欄放不下的幾列改放其他欄（鍵是 CONCEPTS 的英文名）
CONCEPT_AFTER = {'output offset': 'CH7', 'saturation': 'CH7', 'amplitude limiting': 'Lab6',
                 'negative / positive feedback': 'mid', 'biasing': 'mid', 'coupling / bypass capacitor': 'mid'}
# 基本概念（教授提示「記得抄基本概念」）：小抄第二面右欄與筆記同一份。(中文, English, 內容)
CONCEPTS = [
    ('理想運放', 'ideal op amp', r'$A_0=\infty$ → 負回授且輸出沒飽和時 $v_+\approx v_-$；$R_{in}=\infty$ → $i_\pm=0$，KCL 不計流入運放的電流；$R_{out}=0$ → 輸出不受負載影響；頻寬 $=\infty$；共模增益 $=0$'),
    ('訊號進哪一端', 'noninverting / inverting input', r'進 ＋ → 同相（in phase）；進 − → 反相 $180°$'),
    ('虛接地', 'virtual ground', r'負回授且 ＋ 端接地 → $v_-\approx0$，但沒有真的接到地'),
    ('增益看位置、不看編號', 'feedback / input resistor', r'反相 $=-\frac{R_{回授}}{R_{輸入}}$，非反相 $=1+\frac{R_{回授}}{R_{接地}}$；Lab 4 講義的 $R_1$、$R_2$ 和 Razavi 相反'),
    ('輸入阻抗比較', 'input impedance', r'非反相：極高，不拉低訊號源；反相：＝輸入電阻'),
    ('混音用反相加法器', 'audio mixing', r'− 端是虛接地，各路互不干擾，權重 $\frac{R_f}{R_k}$ 各自調'),
    ('$V_1=V_2$ 時減法器輸出不為 0', 'output offset', r'電阻不匹配、運放輸入偏移電壓與偏壓電流'),
    ('振幅不會無限變大', 'amplitude limiting', r'$\lvert A\beta\rvert\gt1$ 起振；振幅變大後電晶體進入非線性，增益下降到 $\lvert A\beta\rvert=1$ 就穩住'),
    ('負回授與正回授', 'negative / positive feedback', r'負：增益變小，換來穩定、失真小、頻寬大（放大器）；正：同相、加強輸入（振盪器、遲滯比較器）'),
    ('偏壓的目的', 'biasing', r'直流把工作點定在放大區；偏錯 → 削平、不起振'),
    ('耦合電容與旁路電容', 'coupling / bypass capacitor', r'耦合：隔直流、通交流，不動到偏壓；旁路：並在 $R_E$ 上，交流視為短路 → 增益變大'),
    ('「飽和」意思相反', 'saturation', r'放大時 MOS 用飽和區，BJT 用主動區'),
]

# 小抄第一面的例題電路卡：圖（相對於 docs/cheatsheets/）＋該題的核心公式（EXAMPLES 的 id）
IMG = '../../public/note-images/'
CIRCUITS = [  # (欄, 標題, 圖, 公式 id, 題目英文關鍵句：判斷考哪個領域)
    (0, '6-6 CS 偏壓與小訊號', IMG + 'ec-week7-ch6/20-example-6-6-circuit.png', ['mos-sat', 'mos-region', 'mos-gm', 'cs'], r'Calculate the <b>bias current</b>…gate voltage increases by 10 mV, <b>change in the drain voltage</b>?'),
    (0, '4-5 簡單偏壓級', IMG + 'ec-week4-ch4/09-example-4-5-simple-stage.png', ['bjt-ic', 'bjt-active'], r'Simple stage with <b>biasing</b>: determine the <b>output voltage</b> (given $I_S$)'),
    (0, '4-7 主動區與集極電阻上限（4-6 同電路、β 變動）', IMG + 'ec-week4-ch4/13-example-4-7-circuit-and-vx-vs-rc.png', ['bjt-ic', 'bjt-terms', 'bjt-active'], r'Determine <b>terminal currents</b>, verify <b>active mode</b>; <b>max $R_C$</b>｜4-6: <b>β varies</b> 50–200'),
    (0, '4-10 小訊號參數', IMG + 'ec-week4-ch4/23-example-4-10-circuit-and-model.png', ['bjt-gm', 'bjt-rpi'], r'$v_1$ from a <b>microphone</b>…determine the <b>small-signal parameters</b>'),
    (0, '4-11 CE 電壓增益', IMG + 'ec-week4-ch4/24-example-4-11-circuit.png', ['bjt-active', 'bjt-av'], r'$R_C$ converts collector current to a voltage…<b>output signal</b> for 1 mV?'),
    (1, '8-3 非反相放大器', IMG + 'ec-week10-ch8/03-virtual-short.png', ['oa-noninv', 'oa-finite', 'oa-err'], r'<b>noninverting</b> amplifier, op amp gain 1000…<b>gain error</b> for gain 5 / 50'),
    (1, '8-4 反相放大器', 'img/ex8-4-inverting.png', ['oa-inv', 'oa-err', 'oa-inv-f'], r'<b>Design</b> the <b>inverting</b> amplifier: gain 4, gain error 0.1%, <b>input impedance</b> ≥ 10 kΩ'),
    (1, '12-37 會不會振盪', IMG + 'ec-week11-ch12/41-example-oscillation.png', ['fb-osc'], r'A <b>three-pole feedback system</b>…Does this system <b>oscillate</b>?'),
    (1, '12-38 三級 CS、K = 1', IMG + 'ec-week11-ch12/45-three-stage-amp.png', ['fb-pole', 'fb-3st'], r'Negative feedback <b>K = 1</b> around a <b>three-stage amplifier</b>…<b>condition for stability</b>'),
]

# 卡片最後的綠底提醒：公式以外、考場上會卡住的步驟（鍵是 CIRCUITS 標題開頭的題號）
CARD_NOTES = {
    '6-6': r"閘極變動：$V_{GS}'=V_{GS}+\Delta V_G$ → 重算 $I_D'$、再驗飽和 → $\Delta V_D=-R_D(I_D'-I_D)$；$-g_mR_D\Delta V_G$ 當檢查",
    '4-7': r'4-6：$V_{BE}$ 固定 → $I_C$ 固定；$\beta$ 越大，$I_B$、$I_E$ 越小',
    '8-4': r'增益 4 → $G=1+4=5$，誤差用 5 算、不是 4',
    '12-38': r'畫 Bode：$\omega_p=\frac{1}{R_DC_1}$；低頻增益 $(g_mR_D)^3$，過 $\omega_p$ 後 $-60$ dB/dec；相位 $0°$ → $\omega_p$ 處 $-135°$ → 高頻 $-270°$',
}


def _res(x, y, vertical=False):
    """20 單位長的電阻鋸齒。"""
    pts = [(0, 0), (2, -3), (5, 3), (8, -3), (11, 3), (14, -3), (17, 3), (20, 0)]
    return 'M' + ' L'.join(f'{x + b} {y + a}' if vertical else f'{x + a} {y + b}' for a, b in pts)


def _svg(paths, dots, texts):
    amp = 'M62 22V58L92 40ZM92 40H108M54 31H62M54 31V8H62M82 8H98V40M65 31H69M65 49H69M67 47V51'
    return ('<svg viewBox="0 0 110 86"><path d="' + amp + _res(62, 8) + paths + '"/>'
            + ''.join(f'<circle class="f" cx="{x}" cy="{y}" r="1.7"/>' for x, y in dots + [(54, 31), (98, 40)])
            + ''.join(f'<text x="{x}" y="{y}">{t}</text>' for x, y, t in texts + [(90, 53, 'Vout')]) + '</svg>')


def lab5_card():
    gnd = 'M{0} {1}h10M{2} {3}h6M{4} {5}h2'
    g = lambda x, y: gnd.format(x - 5, y, x - 3, y + 3, x - 1, y + 6)
    add = _svg('M12 17H18' + _res(18, 17) + 'M38 17H46V45M46 31H54M12 45H18' + _res(18, 45) + 'M38 45H46M62 49H56V62' + g(56, 62),
               [(46, 31)], [(0, 20, 'V1'), (0, 48, 'V2'), (23, 12, 'R1'), (23, 40, 'R2'), (67, 18, 'Rf')])
    sub = _svg('M12 31H22' + _res(22, 31) + 'M42 31H54M12 49H22' + _res(22, 49) + 'M42 49H62M54 49V53' + _res(54, 53, True) + 'M54 73V76' + g(54, 76),
               [(54, 49)], [(0, 34, 'V2'), (0, 52, 'V1'), (27, 26, 'R2'), (27, 61, 'R1'), (60, 67, 'R3'), (67, 18, 'R4')])
    return ('    <figure class="cc"><figcaption>Lab 5 反相加法器／減法器</figcaption>'
            '<p class="en"><b>inverting summer</b>｜<b>difference amplifier</b></p>'
            f'<div class="two"><div>{add}$V_{{out}}=-\\left(\\frac{{R_f}}{{R_1}}V_1+\\frac{{R_f}}{{R_2}}V_2\\right)$<br>用途：多路加權相加</div>'
            f'<div>{sub}四顆相等：$V_{{out}}=V_1-V_2$<br>（進 ＋ 的減進 − 的）<br>用途：取兩路差、去共模</div></div>'
            '<p class="nt">一路 AC、一路 DC → 代 AC 的兩個極值，各自檢查有沒有超出擺幅</p></figure>')


def opamp_card():
    tri = '<svg viewBox="0 0 110 58"><path d="M62 16V52L92 34ZM92 34H108M65 25H69M65 43H69M67 41V45'
    end = '<text x="92" y="47">Vout</text></svg>'
    buf = tri + 'M62 25H52V7H98V34M62 43H26"/><circle class="f" cx="98" cy="34" r="1.7"/><text x="4" y="46">Vin</text>' + end
    cmp_ = tri + 'M62 25H30M62 43H30"/><text x="4" y="28">Vref</text><text x="4" y="46">Vin</text>' + end
    return ('    <figure class="cc opa"><figcaption>電壓隨耦器／比較器</figcaption>'
            '<p class="en"><b>voltage follower (buffer)</b>｜<b>comparator</b></p>'
            f'<div class="two"><div>{buf}輸出接回 −：$V_{{out}}\\approx V_{{in}}$<br>用途：隔開訊號源與負載</div>'
            f'<div>{cmp_}$V_{{in}}\\gt V_{{ref}}$ → $+V_{{sat}}$<br>用途：判斷有沒有過門檻</div></div></figure>')


# 解題模板：四類題的步驟（中文動作＋要寫的式子）與可以直接抄的英文句型；小抄第一面 §B 與筆記「解題模板」同一份
TEMPLATES = [
    ('① BJT 偏壓／小訊號', '4-5、4-7、4-10、4-11、Lab 6', [
        ('假設主動區', [r'Assume $Q_1$ operates in the active region.']),
        (r'$I_C=I_Se^{V_{BE}/V_T}$、$I_B=\frac{I_C}{\beta}$', [r'The collector current is $I_C=I_S\exp(V_{BE}/V_T)=\dots$']),
        (r'$V_X=V_{CC}-I_CR_C$，驗 $V_X\ge V_{BE}$；不成立 → 飽和', [r'Since $V_{BC}\le0$, the assumption is valid.', r'$Q_1$ is in saturation.']),
        (r'$g_m=\frac{I_C}{V_T}$、$r_\pi=\frac{\beta}{g_m}$、$A_V=-g_mR_C$', [r'The small-signal gain is $A_V=-g_mR_C=\dots$']),
    ]),
    ('② MOS', '6-6、Lab 3', [
        ('假設飽和', [r'Assume $M_1$ operates in saturation.']),
        (r'平方律求 $I_D$', [r'$I_D=\frac12\mu_nC_{ox}\frac WL(V_{GS}-V_{TH})^2=\dots$']),
        (r'$V_{DS}=V_{DD}-I_DR_D$，驗 $V_{DS}\ge V_{GS}-V_{TH}$；不成立 → 三極管區重算', [r'Since $V_{GD}\lt V_{TH}$, $M_1$ is indeed in saturation.', r'$M_1$ is in the triode region; recompute $I_D$.']),
        (r'$g_m=\frac{2I_D}{V_{ov}}$', [r'The drain voltage changes by $\Delta V_D\approx-g_mR_D\,\Delta V_G=\dots$']),
    ]),
    ('③ 運放', '8-3、8-4、Lab 4、Lab 5', [
        (r'先看回授接哪端：<br />**接 −（負回授）**：沒飽和 → $v_+\approx v_-$，寫 KCL<br />**沒回授（比較器）**：$v_+\gt v_-$ → $+V_{sat}$，反之 $-V_{sat}$<br />**接 ＋（正回授）**：$V_{out}$ 分別代 $\pm V_{sat}$，用 $v_+=v_-$ 各解一個翻轉門檻；輸入沒超過門檻就不翻',
         [r'With negative feedback, $v_-\approx v_+$ (virtual short).', r'Open loop: the output saturates at $\pm V_{sat}$.', r'With positive feedback, the output switches when $v_+=v_-$.']),
        ('在 − 端寫 KCL', [r'Applying KCL at node $X$: $\frac{V_{in}-V_X}{R_2}=\frac{V_X-V_{out}}{R_1}$.']),
        ('解出增益', [r'Hence $A_v=-\frac{R_1}{R_2}$ (or $1+\frac{R_1}{R_2}$).']),
        (r'檢查擺幅／有限 $A_0$', [r'Since $\lvert V_{out}\rvert\gt V_{sat}$, the output is clipped.', r'The gain error is $\left(1+\frac{R_1}{R_2}\right)\frac{1}{A_0}$.']),
    ]),
    ('④ 回授與振盪', '12-37、12-38、Lab 6', [
        (r'找 $A_1$、$K$', [r'The feedback factor is $K=\dots$, so the loop gain is $KA_1=\dots$']),
        ('閉迴路', [r'The closed-loop gain is $H=\frac{A_1}{1+KA_1}\approx\frac1K$.']),
        (r'找 $\omega_{PX}$（$\angle KH=-180°$）看 $\lvert KH\rvert$', [r'At $\omega_{PX}$, $\lvert KH\rvert\gt1$, so the system oscillates.', r'$\lvert KH\rvert\lt1$, so it is stable.']),
        ('振盪器', [r'The circuit satisfies the Barkhausen criterion, $\lvert A\beta\rvert\ge1$ and $\angle A\beta=360°$, and oscillates at $f_0=\frac{1}{2\pi RC\sqrt6}$.']),
    ]),
]
TEMPLATE_END = (r'Therefore, … = (數值＋單位).', r'assuming $\lambda=0$ / $A_0\to\infty$.')

# 講義練習題的每一題用到哪些公式
EXAMPLES = [
    ('6-6', '偏壓電流與小訊號放大', ['mos-sat', 'mos-region', 'mos-gm', 'cs']),
    ('8-3', '增益誤差隨閉迴路增益變大', ['oa-noninv', 'oa-finite', 'oa-err']),
    ('8-4', '反設計一個反相放大器', ['oa-inv', 'oa-err', 'oa-inv-f']),
    ('4-5', '簡單偏壓級的輸出電壓', ['bjt-ic', 'bjt-active']),
    ('4-6', '$\\beta$ 變動時三隻腳的電流範圍', ['bjt-ic', 'bjt-terms']),
    ('4-7', '驗證主動區與集極電阻上限', ['bjt-ic', 'bjt-terms', 'bjt-active']),
    ('4-10', '麥克風訊號的小訊號參數', ['bjt-ic', 'bjt-gm', 'bjt-rpi']),
    ('4-11', '加上集極電阻後的電壓增益', ['bjt-active', 'bjt-gm', 'bjt-av']),
    ('12-37', '三極點系統會不會振盪', ['fb-osc']),
    ('12-38', '三級放大器要穩定的條件', ['fb-pole', 'fb-3st']),
    ('12-1', '用回授觀點分析非反相放大器', ['fb-h', 'oa-noninv']),
    ('12-3', '換一個切點量迴路增益', ['fb-loop']),
    ('12-4', '開路增益掉一半，閉迴路增益變多少', ['fb-h', 'fb-sens']),
    ('12-5', '回授越強，頻寬越寬', ['fb-h', 'fb-bw']),
    ('12-7', '共閘級回授電路的增益與輸入輸出阻抗', ['cg', 'fb-h', 'fb-vv']),
    ('12-8', '接上負載後增益掉多少', ['cg', 'fb-h', 'fb-sens']),
    ('12-9', '電流增益為 1 的共閘級有什麼用', ['cg']),
    ('12-10', '判斷感測與回送的是電壓還是電流', ['fb-vv']),
    ('12-11', '一顆電晶體當回授網路', ['fb-vc']),
    ('12-15', '電壓–電壓回授的閉迴路增益', ['fb-h', 'fb-vv']),
    ('12-16', '電壓–電壓回授的輸入阻抗', ['cg', 'fb-vv']),
    ('12-17', '電壓–電壓回授的輸出阻抗', ['fb-vv']),
    ('12-18', '兩級電壓–電流回授的極性與增益', ['cg', 'cs', 'fb-vc']),
    ('12-19', '電壓–電流回授的輸入阻抗', ['cg', 'fb-vc']),
    ('12-20', '電壓–電流回授的輸出阻抗', ['cs', 'fb-vc']),
    ('12-34', '由振幅響應畫相位響應', ['fb-pole']),
    ('12-35', '一、二、三個極點的頻率響應', ['fb-pole']),
    ('12-36', '兩極點系統為什麼不會振盪', ['fb-osc', 'fb-pole']),
    ('12-42', '在主極點節點加補償電容', ['fb-comp', 'fb-pm', 'fb-miller']),
    ('12-43', '補償到 45° 相位邊限', ['fb-comp', 'fb-pm']),
]

# 常數表：(中文, English, 值或常數公式, 用在哪裡)
CONSTS = [
    ('熱電壓', 'thermal voltage', r'V_T=\frac{kT}{q}\approx26\text{ mV}，T=300\text{ K}', r'I_C、g_m、r_\pi'),
    ('波茲曼常數', 'Boltzmann constant', r'k=1.38\times10^{-23}\text{ J/K}', r'V_T'),
    ('電子電荷', 'electron charge', r'q=1.6\times10^{-19}\text{ C}', r'V_T'),
    ('電流十倍的 $V_{BE}$ 差', 'per decade', r'V_T\ln10=60\text{ mV}', r'\Delta V_{BE}'),
    ('氧化層介電常數', 'oxide permittivity', r'\varepsilon_{ox}=3.45\times10^{-13}\text{ F/cm}', r'C_{ox}'),
    ('軟飽和邊界', 'soft-saturation limit', r'V_{BC}\le400\text{ mV}', '主動區判斷'),
    ('uA741 開路增益', 'open-loop gain', r'A_0=2\times10^5', '增益誤差'),
    ('uA741 增益頻寬積', 'GBW', r'\approx1\text{ MHz}', r'f_{-3\text{dB}}'),
    ('uA741 迴轉率', 'slew rate', r'0.5\text{ V/}\mu\text{s}', '大訊號失真'),
    ('uA741 輸出擺幅', 'output swing', r'\pm15\text{ V} 供電 \approx\pm14\text{ V}', '削平'),
    ('相移振盪器常數', 'phase-shift constants', r'\sqrt6=2.449，\beta=-\frac{1}{29}', 'Lab 6'),
]

BY_ID = {fid: (zh, en) for _, _, rows in CHAPTERS for fid, zh, en, _, _ in rows}
TEX = {fid: tex for _, _, rows in CHAPTERS for fid, _, _, tex, _ in rows}


BOLD = re.compile(r'\*\*(.+?)\*\*')
CJK = re.compile(r'([\u3000-\u9fff\uff00-\uffef]+)')


def mix(tex):
    """把式子裡的中文與全形標點切到數學式外面：KaTeX 的數學模式放不了中文。"""
    tex = tex.replace('⇔', r'\Leftrightarrow ').replace('⇒', r'\Rightarrow ').replace(r'\prime', "'")
    out = []
    for part in CJK.split(tex):
        if not part:
            continue
        if CJK.fullmatch(part) or not part.strip():
            out.append(part)
        else:
            out.append(f'${part.strip()}$' if part.strip() else part)
    return ''.join(out)


def cell(t):
    """常數表的格子：已經寫好 $…$ 或純文字就原樣，含 LaTeX 指令或上下標才交給 mix。"""
    return t if ('$' in t or not re.search(r'[\\_^]', t)) else mix(t)


def cjk_sub(t):
    """數學式下標裡的中文要包 \\text，KaTeX 才排得出來。"""
    return re.sub(r'_\{([\u4e00-\u9fff]+)\}', r'_{\\text{\1}}', t)


def concept_rows(after):
    return ''.join(f'<tr><td><b>{zh}</b> <i>{esc(en)}</i><br>{cjk_sub(t)}</td></tr>'
                   for zh, en, t in CONCEPTS if CONCEPT_AFTER.get(en) == after)


def esc(s):
    return html.escape(s, quote=False)


def html_block():
    out = ['<!-- FORMULAS:BEGIN（由 build-ec-formulas.py 產生，不要手改） -->']
    cols = [['CH4', 'CH6', 'CH7'], ['CH8', 'Lab5', 'Lab6'], ['CH12']]
    chap = {c[0]: c for c in CHAPTERS}
    for keys in cols:
        out.append('  <div class="col">')
        for k in keys:
            _, title, rows = chap[k]
            out.append(f'  <section>\n    <h2>{esc(title)}</h2>\n    <table class="fx">')
            for _, zh, en, tex, tag in rows:
                t = f'<span class="ex">{esc(tag)}</span>' if tag else ''
                out.append(f'      <tr><td><b>{esc(zh)}</b> <i>{esc(en)}</i>{t}<br>{mix(tex)}</td></tr>')
            out.append('    </table>')
            extra = concept_rows(k)
            if extra:
                out.append(f'    <table class="fx">{extra}</table>')
            if k == 'Lab6':  # 電路圖放第二面：第一面放不下，這裡也能印大一點
                out.append(f'    <figure class="cc lab6"><figcaption>Lab 6 電路：CE（180°）＋三級 RC（180°）</figcaption>'
                           f'<img src="{IMG}ec-week13-handout/lab6-schematic.png" alt="Lab 6 相移振盪器"></figure>')
            out.append('  </section>')
        if 'Lab6' in keys:
            out.append(f'  <section>\n    <h2>基本概念（回授、偏壓、電容）</h2>\n    <table class="fx">{concept_rows("mid")}</table>\n  </section>')
        if keys == ['CH12']:
            rows = ''.join(f'<tr><td><b>{zh}</b> <i>{esc(en)}</i></td><td>{mix(v)}</td><td>{cell(u)}</td></tr>'
                           for zh, en, v, u in CONSTS)
            out.append(f'  <section>\n    <h2>常數</h2>\n    <table class="fx ct"><tr><th>常數</th><th>值／公式</th><th>用在</th></tr>{rows}</table>\n  </section>')
            rows = concept_rows(None)
            out.append(f'  <section>\n    <h2>基本概念（運放、振盪、工作區）</h2>\n    <table class="fx">{rows}</table>\n  </section>')
        out.append('  </div>')
    out.append('<!-- FORMULAS:END -->')
    return '\n'.join(out)


def circuits_block():
    out = ['<!-- CIRCUITS:BEGIN（由 build-ec-formulas.py 產生，不要手改） -->']
    for col in (0, 1):
        out.append('  <div class="col">')
        if col == 0:
            out.append('  <section>\n    <h2><span class="n">C</span>講義例題電路 → 核心公式</h2>')
        else:
            out.append('  <section>')
        for c, title, img, ids, en in CIRCUITS:
            if c != col:
                continue
            lis = ''.join(f'<li><b>{esc(BY_ID[i][0])}</b> {mix(TEX[i])}</li>' for i in ids)
            note = CARD_NOTES.get(title.split()[0])
            nt = f'<p class="nt">{note}</p>' if note else ''
            out.append(f'    <figure class="cc"><figcaption>{esc(title)}</figcaption><p class="en">{en}</p>'
                       f'<img src="{img}" alt="{esc(title)}"><ul>{lis}</ul>{nt}</figure>')
        if col == 1:
            out.append(lab5_card())
            out.append(opamp_card())
        out.append('  </section>\n  </div>')
    out.append('<!-- CIRCUITS:END -->')
    return '\n'.join(out)


def templates_html():
    out = ['<!-- TEMPLATES:BEGIN（由 build-ec-formulas.py 產生，不要手改） -->',
           '  <section>\n    <h2><span class="n">B</span>解題模板：步驟＋英文句型（部分給分，每步都寫）</h2>']
    for title, ex, steps in TEMPLATES:
        out.append(f'    <h3>{title}（{ex}）</h3>\n    <ol class="tp">')
        for zh, ens in steps:
            out.append(f'      <li>{BOLD.sub(r"<b>\1</b>", zh)} ' + ' '.join(f'<i>{e}</i>' for e in ens) + '</li>')
        out.append('    </ol>')
    a, b = TEMPLATE_END
    out.append(f'    <p class="muted">收尾一律 <i>{a}</i>　近似要說 <i>{b}</i></p>\n  </section>')
    out.append('<!-- TEMPLATES:END -->')
    return '\n'.join(out)


def templates_mdx():
    o = ['## 解題模板', '',
         '助教是部分給分，所以每一步都寫出來。四類題各四步：先寫中文的動作與式子，'
         '後面是可以直接抄到考卷上的英文句子。同一份內容印在 [A4 小抄](#a4-小抄)第一面的 §B。', '']
    for title, ex, steps in TEMPLATES:
        o += [f'### {title}', '', f'對應：{ex}', '', '| 步驟 | 要寫的式子／判斷 | 英文句型 |', '| --- | --- | --- |']
        for i, (zh, ens) in enumerate(steps, 1):
            o.append(f'| {i} | {zh} | ' + '<br />'.join(f'*{e}*' for e in ens) + ' |')
        o.append('')
    a, b = TEMPLATE_END
    o += [f'收尾一律寫 *{a}*；用了近似要說 *{b}*', '']
    return o


def mdx_block():
    o = ['{/* FORMULAS:BEGIN（由 docs/cheatsheets/build-ec-formulas.py 產生，不要手改） */}', '']
    o += templates_mdx()
    o += ['## 公式總表', '',
         '期末範圍各章講義筆記「公式」一節的全部公式（[第 4 週](/notes/電子學實作系列第4週-bjt雙極性電晶體) CH4、'
         '[第 7 週](/notes/電子學實作系列第7週-mos電晶體與cs放大器) CH6、'
         '[第 10 週](/notes/電子學實作系列第10週-mos放大器組態與運放電路) CH7／CH8、'
         '[第 11 週](/notes/電子學實作系列第11週-回授) CH12），加上 Lab 5、Lab 6 的實驗公式。'
         '每條附英文名稱，對照英文題幹就能判斷要用哪一條；助教是部分給分，公式寫出來就有分數。'
         '同一份內容印在 [A4 小抄](#a4-小抄)的第二面。', '']
    for _, title, rows in CHAPTERS:
        o += [f'### {title}', '', '| 公式名稱 | 式子 | 例題／實驗 |', '| --- | --- | --- |']
        for _, zh, en, tex, tag in rows:
            o.append(f'| {zh}（{en}） | {mix(tex)} | {tag or "—"} |')
        o.append('')
    o += ['### 常數', '', '| 常數 | 值／公式 | 用在 |', '| --- | --- | --- |']
    o += [f'| {zh}（{en}） | {mix(v)} | {cell(u)} |' for zh, en, v, u in CONSTS]
    o += ['', '### 基本概念', '', '| 概念 | 重點 |', '| --- | --- |']
    o += [f'| {zh}（{en}） | {cjk_sub(t)} |' for zh, en, t in CONCEPTS]
    o += ['', '## 例題用到的公式', '',
          f'上面 {len(EXAMPLES)} 題各自要寫出的公式。答題時先把這幾條寫上去，再代數字。', '',
          '| 例題 | 用到的公式 |', '| --- | --- |']
    for ex, name, ids in EXAMPLES:
        names = '、'.join(f'{BY_ID[i][0]}（{BY_ID[i][1]}）' for i in ids)
        o.append(f'| Example {ex}：{name} | {names} |')
    o += ['', '{/* FORMULAS:END */}']
    return '\n'.join(o)


def splice(path, begin_pat, end_pat, block):
    s = open(path, encoding='utf-8').read()
    m = re.search(begin_pat + r'.*?' + end_pat, s, flags=re.S)
    if not m:
        raise SystemExit(f'{path} 找不到 FORMULAS 標記')
    s = s[:m.start()] + block + s[m.end():]
    open(path, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    splice(HTML, r'<!-- FORMULAS:BEGIN', r'<!-- FORMULAS:END -->', html_block())
    splice(HTML, r'<!-- TEMPLATES:BEGIN', r'<!-- TEMPLATES:END -->', templates_html())
    splice(HTML, r'<!-- CIRCUITS:BEGIN', r'<!-- CIRCUITS:END -->', circuits_block())
    splice(NOTE, r'\{/\* FORMULAS:BEGIN', r'\{/\* FORMULAS:END \*/\}', mdx_block())
    n = sum(len(r) for _, _, r in CHAPTERS)
    print(f'公式 {n} 條、例題 {len(EXAMPLES)} 題，已寫入小抄與筆記')
