#!/usr/bin/env python3
"""Lab 4 實驗數據結果（補做後上傳用）：把 measured/lab4-results.json 的實測值、現場照片與
LTspice 預報排成一份 .docx，版面照 Lab 3 的「實驗數據結果」。

- 實測值只從 lab4-results.json 讀（看示波器截圖填進去），衍生量（增益、誤差）在這裡算。
- 照片放 <notesDir>/_outputs/lab4/photos/（不進版控），檔名見 PHOTOS，副檔名不限。
- 預設是草稿：缺的照片畫灰框、缺的數據留空、選做小節照樣列出，文首註明還缺什麼。
  加 --final 才是交件版：必做項目缺任何一筆就中止，選做小節沒數據就整段拿掉。
- 主工作點是講義的 Ampl 4 ＝ 4 V 峰值 ＝ 8 V_pp（見筆記「講義要點破的地方」第三點）。

用法：cd simulations/lab4 && ../lab1/.venv/bin/python report/build_lab4_data_results.py --id 515661055 --name 陳欣怡 [--final] [--pdf]
"""
import argparse
import glob
import json
import math
import os
import subprocess
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from lab_report import add_runs   # $LaTeX$ → Word 原生方程式

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(LAB, '..', '..'))
DATA = os.path.join(LAB, 'measured', 'lab4-results.json')
PRED = os.path.join(LAB, 'ltspice-pred.json')
OUT_DIR = os.path.join(ROOT, 'src', 'content', 'notes', '_outputs', 'lab4')

plt.rcParams.update({'font.family': ['Heiti TC', 'Hiragino Sans', 'Arial Unicode MS', 'Arial', 'sans-serif'],
                     'font.size': 10, 'axes.unicode_minus': False})
INK, LT, C1, C2 = '#1F2937', '#BE4B48', '#2E86DE', '#E67E22'

R1_NOM, R2_NOM = 100e3, 200e3
MAIN_VPP = 8            # 主工作點：產生器 8 V_pp（Ampl 4 V 峰值）

# (鍵, 檔名不含副檔名, 說明, 必做?)
PHOTOS = {
    'power': ('power', '直流電源 GPE-3323 切到串聯追蹤（SER），兩路各 15 V 合成 ±15 V', True),
    'exp1_board': ('exp1-board', '實驗一接線：訊號進腳 3，$R_1 = 100\\ \\text{k}\\Omega$ 由腳 2 接地，'
                                 '$R_2 = 200\\ \\text{k}\\Omega$ 由腳 6 接回腳 2', True),
    'exp1_scope': ('exp1-scope', '實驗一示波器畫面：CH1（黃）為 $V_{in}$、CH2（綠）為 $V_{out}$，{cond}；兩者同相', True),
    'exp1_clip': ('exp1-clip', '實驗一把輸入拉到削平時的畫面', False),
    'exp2_board': ('exp2-board', '實驗二接線：訊號經 $R_1$ 進腳 2，腳 3 接地，$R_2$ 由腳 6 接回腳 2', True),
    'exp2_scope': ('exp2-scope', '實驗二示波器畫面：CH1（黃）為 $V_{in}$、CH2（綠）為 $V_{out}$，{cond}；兩者反相', True),
    'fra': ('fra', '示波器 FRA 頻率響應掃描（藍線增益、紅線相位）', False),
    'exp2_1mhz': ('exp2-1mhz', '實驗二 1 MHz 時的輸出波形', False),
    'slew': ('slew', '方波輸入下輸出的斜邊（量迴轉率）', False),
}


# ── 小工具 ──────────────────────────────────────────────────────────────────
def f(v):
    try:
        return None if v is None else float(v)
    except (TypeError, ValueError):
        return None


def s(v, fmt='%.3g'):
    v = f(v)
    return '' if v is None else fmt % v


def pct(meas, ref):
    if meas is None or ref in (None, 0):
        return ''
    return '%+.1f %%' % ((meas - ref) / abs(ref) * 100)


def find_photo(dirpath, stem):
    hits = sorted(glob.glob(os.path.join(dirpath, stem + '.*')))
    return hits[0] if hits else None


def set_cell_bg(cell_, hex_color):
    tcPr = cell_._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)


def table(doc, header, rows, widths_cm, font_pt=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ''
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(p, h, size=font_pt, bold=True)
        set_cell_bg(c, 'D9E2F3')
    for row in rows:
        cs = t.add_row().cells
        for i, v in enumerate(row):
            cs[i].text = ''
            p = cs[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, v, size=font_pt)
    for row in t.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
    return t


def caption(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(p, text, size=9, color=RGBColor(0x59, 0x59, 0x59))
    p.paragraph_format.space_after = Pt(8)


def heading(doc, text, level):
    h = doc.add_heading('', level=level)
    add_runs(h, text, size=15 if level == 1 else 12.5, bold=True, color=RGBColor(0x1F, 0x2E, 0x4D))


def para(doc, text, size=10, color=None):
    return add_runs(doc.add_paragraph(), text, size=size, **({'color': color} if color else {}))


def todo(doc, text):
    """草稿才出現的紅字提示；交件版不會呼叫。"""
    para(doc, '【待補】' + text, size=9.5, color=RGBColor(0xC0, 0x39, 0x2B))


class Builder:
    def __init__(self, args, data, pred):
        self.a, self.d, self.p = args, data, pred
        self.final = args.final
        self.missing = []          # 必做項目缺什麼
        self.build = os.path.join(HERE, 'build'); os.makedirs(self.build, exist_ok=True)
        self.fig_n = self.tab_n = 0

    def need(self, value, label):
        if f(value) is None and not isinstance(value, str):
            self.missing.append(label)
        return value

    def tab(self):
        self.tab_n += 1; return self.tab_n

    def fig(self):
        self.fig_n += 1; return self.fig_n

    def photo(self, doc, key, width_cm=14.0):
        stem, cap, required = PHOTOS[key]
        path = find_photo(self.a.photos, stem)
        n = self.fig()
        if path is None:
            if required:
                self.missing.append(f'照片 {stem}')
            if self.final:
                return
            t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = t.rows[0].cells[0]; c.width = Cm(width_cm); set_cell_bg(c, 'EEEEEE')
            c.text = ''
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for _ in range(3):
                p.add_run('\n')
            add_runs(p, f'照片待補：{stem}.jpg／.png' + ('' if required else '（選做）'),
                     size=10, color=RGBColor(0x88, 0x88, 0x88))
            for _ in range(3):
                p.add_run('\n')
        else:
            im = Image.open(path).convert('RGB')
            if im.width > 1600:
                im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
            small = os.path.join(self.build, stem + '-small.jpg')
            im.save(small, quality=85)
            doc.add_picture(small, width=Cm(width_cm))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption(doc, f'圖 {n}　' + cap.replace('{cond}', self.cond(key)))

    # ── 理論值 ────────────────────────────────────────────────────────────
    def r(self):
        return f(self.d.get('R1')), f(self.d.get('R2'))

    def av_theory(self, exp, measured_r=True):
        r1, r2 = self.r() if measured_r else (R1_NOM, R2_NOM)
        if r1 is None or r2 is None:
            return None
        return 1 + r2 / r1 if exp == 1 else -r2 / r1

    def main_freq(self):
        return f(self.d.get('freq_hz')) or 1000.0

    def freq_text(self):
        fr = self.main_freq()
        return '%g kHz' % (fr / 1e3) if fr >= 1e3 else '%g Hz' % fr

    def cond(self, key):
        exp = 1 if key.startswith('exp1') else 2
        vin = f(self.d[f'exp{exp}']['main'].get('vin_pp'))
        return f'{self.freq_text()}、輸入 ' + ('%.2f V_{pp}' % vin if vin else '＿ V_{pp}')

    def lt_main(self, exp, vin):
        """LTspice 在實際頻率下的閉迴路增益（.ac 在掃描點間做對數內插）乘上實際輸入。"""
        fs, avs, phs = self.p['freq'], self.p[f'exp{exp}_av_f'], self.p[f'exp{exp}_ph_f']
        fr = self.main_freq()
        lf = math.log10(fr)
        for i in range(len(fs) - 1):
            a, b = math.log10(fs[i]), math.log10(fs[i + 1])
            if a <= lf <= b:
                w = (lf - a) / (b - a)
                av = avs[i] + w * (avs[i + 1] - avs[i]); ph = phs[i] + w * (phs[i + 1] - phs[i])
                break
        else:
            av, ph = avs[1], phs[1]
        return av * vin, ph

    # ── 各節 ──────────────────────────────────────────────────────────────
    def header(self, doc):
        d = self.d
        t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = t.add_run('Lab 4 運算放大器：實驗數據結果'); r.bold = True; r.font.size = Pt(18)
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(f'學號 {self.a.id}　姓名 {self.a.name}　量測日期 {d.get("date") or "＿＿＿＿"}').font.size = Pt(11)
        self.need(d.get('date'), '量測日期')
        para(doc, '儀器：直流電源供應器 GW Instek GPE-3323（串聯追蹤模式輸出 ±15 V）、'
                  '示波器 Keysight EDUX1052G、三用電表 GW Instek GDM-532、麵包板。'
                  '元件：運算放大器 uA741（DIP-8）、$R_1 = 100\\ \\text{k}\\Omega$、$R_2 = 200\\ \\text{k}\\Omega$。'
                  f'訊號源用示波器前面板的 Gen Out，{self.freq_text()} 正弦波；$V_{{in}}$、$V_{{out}}$ 取示波器 [Meas] 的峰對峰值讀數。')

        heading(doc, '元件與電源實測值', 2)
        r1, r2 = self.r()
        vp, vn = f(d.get('Vpos')), f(d.get('Vneg'))
        for v, lab in ((r1, 'R1 實測'), (r2, 'R2 實測'), (vp, '+15 V 實測'), (vn, '−15 V 實測')):
            self.need(v, lab)
        table(doc, ['項目', '$R_1$（標示 100 kΩ）', '$R_2$（標示 200 kΩ）', '$+V_{CC}$', '$-V_{CC}$'],
              [['實測值', s(r1 / 1e3 if r1 else None, '%.2f kΩ'), s(r2 / 1e3 if r2 else None, '%.2f kΩ'),
                s(vp, '%.2f V'), s(vn, '%.2f V')],
               ['與標稱差', pct(r1, R1_NOM), pct(r2, R2_NOM), pct(vp, 15), pct(-vn if vn else None, 15)]],
              [2.4, 3.2, 3.2, 3.2, 3.2])
        caption(doc, f'表 {self.tab()}　元件與電源實測值（電阻在接上電路前以 GDM-532 電阻檔量測；'
                     + (d.get('supply_note') or '電源以電表量腳 7、腳 4 對地') + '）')
        chip = d.get('chip_marking')
        if chip:
            para(doc, f'晶片印字：{chip}')
        elif not self.final:
            todo(doc, '晶片上的印字（確認是不是標準 uA741）')
        self.photo(doc, 'power', width_cm=11)

    def main_table(self, doc, exp):
        m = self.d[f'exp{exp}']['main']
        vin, vout = f(m.get('vin_pp')), f(m.get('vout_pp'))
        ain, aout = f(m.get('vin_amp')), f(m.get('vout_amp'))
        self.need(vin, f'實驗{exp} V_in'); self.need(vout, f'實驗{exp} V_out')
        sign = 1 if exp == 1 else -1
        av_nom = self.av_theory(exp, False)
        av_r = self.av_theory(exp)
        vin_r = vin if vin else MAIN_VPP     # 還沒量就先用 8 V_pp
        lt_vo, lt_ph = self.lt_main(exp, vin_r)
        av_pp = sign * vout / vin if vin and vout else None
        av_amp = sign * aout / ain if ain and aout else None
        ph_theory = '0°（同相）' if exp == 1 else '180°（反相）'
        ph = m.get('phase_deg')
        ph = ph if isinstance(ph, str) else s(ph, '%.1f°')
        fdb, fdeg = f(m.get('fra_db')), f(m.get('fra_deg'))
        av_fra = sign * 10 ** (fdb / 20) if fdb is not None else None
        av_lt = sign * lt_vo / vin_r
        ref = abs(av_r) if av_r else None

        def with_err(av):
            """增益後面括號附上對實測電阻理論值的誤差。"""
            if av is None:
                return ''
            e = pct(abs(av), ref)
            return '%+.3f' % av + (f'（{e}）' if e else '')

        rows = [
            ['$V_{in}$ (V_{pp})', '%.2f' % vin_r, '%.2f' % vin_r, '%.2f' % vin_r, s(vin, '%.2f')],
            ['$V_{out}$ (V_{pp})', '%.2f' % (abs(av_nom) * vin_r), s(abs(av_r) * vin_r if av_r else None, '%.2f'),
             '%.2f' % lt_vo, s(vout, '%.2f')],
            ['$A_v$（Pk-Pk 算）', '%+.3f' % av_nom, s(av_r, '%+.3f'), with_err(av_lt), with_err(av_pp)],
            ['$A_v$（Amplitude 算）', '', '', '', with_err(av_amp)],
            ['$A_v$（FRA 基頻）', '', '', '', with_err(av_fra)],
            ['相位差', ph_theory, ph_theory, '%.1f°' % lt_ph, ph],
            ['相位差（FRA）', '', '', '', s(fdeg, '%.2f°')],
        ]
        if self.final:                        # 交件版拿掉沒量的選填列
            rows = [r for r in rows if r[4] or not r[0].startswith(('$A_v$（A', '$A_v$（F', '相位差（'))]
        table(doc, ['項目', '理論（標稱值）', '理論（實測電阻）', 'LTspice', '實測'], rows, [3.8, 2.7, 3.0, 3.3, 3.6])
        cap = (f'表 {self.tab()}　實驗{"一" if exp == 1 else "二"}主工作點（{self.cond(f"exp{exp}")}）。理論與 LTspice 欄以同一個輸入振幅計算，'
               '括號內是對實測電阻理論值的 $|A_v|$ 誤差'
               + ('' if self.final and av_amp is None and av_fra is None else
                  '；Amplitude 取波形頂部與底部的統計值，FRA 只看基頻，兩者都比 Pk-Pk 不受雜訊尖峰影響'))
        caption(doc, cap)
        if not self.final:
            todo(doc, '示波器 [Meas] 同時開 Pk-Pk 與 Amplitude（兩通道各兩項），截圖裡讀得到四個數字；'
                      '有開 FRA 就在 1 kHz 附近放一個標記，讀 dB 與相位')
        return av_pp, av_r

    def amp_sweep(self, doc, exp):
        rows_in = self.d[f'exp{exp}']['amp_sweep']
        if not rows_in and self.final:
            return
        heading(doc, '振幅掃描（選做）', 2)
        av_r = self.av_theory(exp) or self.av_theory(exp, False)
        lt = dict(zip(self.p['amp_Vpp'], self.p[f'exp{exp}_vo_pp']))
        got = {int(r['set']): r for r in rows_in}
        rows = []
        for vset in self.p['amp_Vpp']:
            r = got.get(vset, {})
            vin, vout = f(r.get('vin')), f(r.get('vout'))
            av = vout / vin if vin and vout else None
            rows.append([str(vset), s(vin, '%.2f'), s(vout, '%.2f'), s(av, '%.3f'), '%.2f' % lt[vset],
                         pct(vout, lt[vset]), r.get('shape', '')])
        if self.final:
            rows = [row for row in rows if row[1]]
        table(doc, ['產生器設定 (V_{pp})', '實測 $V_{in}$ (V_{pp})', '實測 $V_{out}$ (V_{pp})', '實測 $\\lvert A_v \\rvert$',
                    'LTspice $V_{out}$', '與預報差', '波形'], rows, [2.5, 2.4, 2.4, 2.1, 2.2, 2.0, 2.0])
        caption(doc, f'表 {self.tab()}　1 kHz 固定、只改振幅；理論 $\\lvert A_v \\rvert$ = {abs(av_r):.3f}，'
                     '削平之前每一列都應該是這個值')
        if not self.final:
            todo(doc, '有時間才做；最少補 4 與 8 V_{pp} 兩列（兩位同學分別用了這兩個振幅），'
                      '實驗一再補 9、10 V_{pp} 看削平門檻')
        if exp == 1:
            self.photo(doc, 'exp1_clip', width_cm=11)

    def experiment(self, doc, exp):
        if exp == 1:
            heading(doc, '實驗一：非反相放大器（Noninverting Amplifier）', 1)
            para(doc, '電路：訊號接 uA741 腳 3（非反相輸入），$R_1$ 由腳 2 接地、$R_2$ 由腳 6（輸出）接回腳 2。'
                      '理論 $A_v = 1 + R_2/R_1 = +3$。')
        else:
            heading(doc, '實驗二：反相放大器（Inverting Amplifier）', 1)
            para(doc, '電路：訊號經 $R_1$ 接腳 2（反相輸入），腳 3 接地，$R_2$ 由腳 6 接回腳 2。'
                      '理論 $A_v = -R_2/R_1 = -2$。')
        self.photo(doc, f'exp{exp}_board')
        self.photo(doc, f'exp{exp}_scope')
        heading(doc, '量測數據', 2)
        av_pp, av_r = self.main_table(doc, exp)
        if av_pp is not None and av_r:
            para(doc, f'以 Pk-Pk 計算 $A_v = {av_pp:+.3f}$，與實測電阻算出的理論值 ${av_r:+.3f}$ 相差 '
                      f'{(abs(av_pp) - abs(av_r)) / abs(av_r) * 100:+.1f} %。')
        if exp == 2:
            v2 = f(self.d['exp2'].get('v_pin2_mV'))
            if v2 is not None:
                para(doc, f'腳 2 對地電位（電表 AC 檔）：{v2:.1f} mV，接近 0，是虛接地的直接讀值。')
            elif not self.final:
                todo(doc, '（選做）電表 AC 電壓檔量腳 2 對地，應該只有幾 mV——虛接地的直接證據')
        self.amp_sweep(doc, exp)

    def freq(self, doc):
        e1, e2 = self.d['exp1']['freq_sweep'], self.d['exp2']['freq_sweep']
        if not (e1 or e2) and self.final:
            return
        heading(doc, '頻率響應（選做，講義問題 3）', 1)
        para(doc, '輸入固定小訊號、只改頻率；每換一個頻率都重讀一次 $V_{in}$，增益用實際輸入算。')
        lt1 = dict(zip(self.p['freq'], self.p['exp1_av_f']))
        lt2 = dict(zip(self.p['freq'], self.p['exp2_av_f']))
        g1 = {float(r['f']): r for r in e1}; g2 = {float(r['f']): r for r in e2}
        rows = []
        for fr in self.p['freq']:
            row = ['%g Hz' % fr if fr < 1e3 else '%g kHz' % (fr / 1e3) if fr < 1e6 else '1 MHz']
            for g, lt in ((g1, lt1), (g2, lt2)):
                r = g.get(fr, {})
                vin, vout = f(r.get('vin')), f(r.get('vout'))
                row += [s(vin, '%.3g'), s(vout, '%.3g'), s(vout / vin if vin and vout else None, '%.2f'), '%.2f' % lt[fr]]
            rows.append(row)
        if self.final:
            rows = [row for row in rows if row[1] or row[5]]
        table(doc, ['頻率', '非反相 $V_{in}$', '非反相 $V_{out}$', '非反相 $\\lvert A_v \\rvert$', '非反相 LTspice',
                    '反相 $V_{in}$', '反相 $V_{out}$', '反相 $\\lvert A_v \\rvert$', '反相 LTspice'],
              rows, [1.9] + [1.85] * 8, font_pt=8.5)
        caption(doc, f'表 {self.tab()}　兩種組態的頻率響應（V_{{pp}}）。LTspice 為 uA741 巨集模型、2 V_{{pp}} 輸入的 .ac 結果')
        out = os.path.join(self.build, 'freq.png')
        fig, ax = plt.subplots(figsize=(7.2, 3.4))
        fs = self.p['freq']
        ax.semilogx(fs, self.p['exp1_av_f'], color=C1, lw=1.2, ls='--', label='實驗一 LTspice')
        ax.semilogx(fs, self.p['exp2_av_f'], color=C2, lw=1.2, ls='--', label='實驗二 LTspice')
        for g, c, lab in ((g1, C1, '實驗一 實測'), (g2, C2, '實驗二 實測')):
            pts = [(fr, f(r.get('vout')) / f(r.get('vin'))) for fr, r in sorted(g.items())
                   if f(r.get('vin')) and f(r.get('vout'))]
            if pts:
                ax.scatter(*zip(*pts), s=26, color=c, zorder=3, label=lab)
        ax.set_xlabel('頻率 (Hz)'); ax.set_ylabel('$|A_v|$'); ax.grid(alpha=.3, which='both')
        ax.legend(fontsize=8, framealpha=.92); fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)
        doc.add_picture(out, width=Cm(14)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption(doc, f'圖 {self.fig()}　$|A_v|$ 對頻率：虛線為 LTspice，點為實測')
        if not self.final:
            todo(doc, '兩位同學都只掃了反相；非反相也掃一次，理論上兩者頻寬相同（雜訊增益都是 3）')
        self.photo(doc, 'fra', width_cm=12)
        self.photo(doc, 'exp2_1mhz', width_cm=11)

    def slew(self, doc):
        sl = self.d.get('slew', {})
        dv, dt = f(sl.get('dv')), f(sl.get('dt_us'))
        if (dv is None or dt is None) and self.final:
            return
        heading(doc, '迴轉率（選做）', 1)
        para(doc, '輸入改 1 kHz 方波，量輸出斜邊的 $\\Delta V / \\Delta t$，與 uA741 規格的 0.5 V/µs 比較。')
        if dv is not None and dt:
            para(doc, f'$SR = \\Delta V / \\Delta t = {dv:.2f}\\ \\text{{V}} / {dt:.2f}\\ \\mu\\text{{s}} = '
                      f'{dv / dt:.2f}\\ \\text{{V}}/\\mu\\text{{s}}$')
        else:
            todo(doc, '用游標（Cursors）量輸出斜邊從 10% 到 90% 的電壓差與時間差')
        self.photo(doc, 'slew', width_cm=11)

    # ── 組起來 ────────────────────────────────────────────────────────────
    def run(self):
        doc = Document()
        z = doc.settings.element.find(qn('w:zoom'))
        if z is not None and z.get(qn('w:percent')) is None:
            z.set(qn('w:percent'), '100')
        st = doc.styles['Normal']; st.font.name = 'Arial'; st.font.size = Pt(10.5)
        st.element.rPr.rFonts.set(qn('w:eastAsia'), '微軟正黑體')
        for name in ('Heading 1', 'Heading 2'):
            hs = doc.styles[name]; hs.font.name = 'Arial'
            hs.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '微軟正黑體')
        for sec in doc.sections:
            sec.left_margin = sec.right_margin = Cm(1.8); sec.top_margin = sec.bottom_margin = Cm(2)

        self.header(doc)
        self.experiment(doc, 1)
        self.experiment(doc, 2)
        self.freq(doc)
        self.slew(doc)

        if self.final and self.missing:
            sys.exit('交件版缺必做項目：\n  ' + '\n  '.join(self.missing))
        if not self.final:
            # 草稿提示插在標題下方
            body = doc.element.body
            p = doc.add_paragraph()
            add_runs(p, f'草稿：必做項目還缺 {len(self.missing)} 筆（{"、".join(self.missing) or "無"}）。'
                        '紅字與灰框在交件版（--final）會拿掉，選做小節沒數據也會整段拿掉。',
                     size=9.5, color=RGBColor(0xC0, 0x39, 0x2B))
            body.remove(p._p); body.insert(2, p._p)
        return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--data', default=DATA)
    ap.add_argument('--photos', default=os.path.join(OUT_DIR, 'photos'))
    ap.add_argument('--final', action='store_true')
    ap.add_argument('--pdf', action='store_true', help='另用 LibreOffice 轉一份 PDF')
    ap.add_argument('-o', '--out')
    args = ap.parse_args()

    with open(args.data) as fh:
        data = json.load(fh)
    with open(PRED) as fh:
        pred = json.load(fh)
    b = Builder(args, data, pred)
    doc = b.run()
    suffix = '' if args.final else '（草稿）'
    out = args.out or os.path.join(OUT_DIR, f'{args.id}_{args.name}_Lab 4 實驗數據結果{suffix}.docx')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.save(out)
    print('wrote', out, f'{os.path.getsize(out) / 1e6:.1f} MB')
    if b.missing:
        print(f'必做項目還缺 {len(b.missing)} 筆：' + '、'.join(b.missing))
    if args.pdf:
        subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', os.path.dirname(out), out],
                       check=True, stdout=subprocess.DEVNULL)
        print('wrote', out[:-5] + '.pdf')


if __name__ == '__main__':
    main()
