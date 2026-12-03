"""Lab 6 LTspice 結果出圖，輸出到 public/note-images/ec-week13-ltspice/，並寫出 ltspice-pred.json。

用法（在 simulations/lab6 目錄）：
    ./build-cir.sh && ../tools/run-lt.sh lab6-*.cir && ../lab1/.venv/bin/python plot.py
"""
import json
import os
import sys

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from ltraw import read_raw  # noqa: E402

OUT = os.path.join(HERE, '..', '..', 'public', 'note-images', 'ec-week13-ltspice')
os.makedirs(OUT, exist_ok=True)

SURF, INK, INK2, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#e6e5e1'
S1, S2, S3, S4 = '#2a78d6', '#eb6834', '#1baf7a', '#8b5cf6'
plt.rcParams.update({
    'font.family': ['PingFang TC', 'Heiti TC', 'Helvetica Neue', 'Arial', 'sans-serif'], 'font.size': 11,
    'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.titlecolor': INK,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 1, 'axes.spines.top': False, 'axes.spines.right': False,
    'figure.facecolor': SURF, 'axes.facecolor': SURF, 'legend.frameon': False, 'lines.linewidth': 2,
    'axes.unicode_minus': False, 'axes.axisbelow': True,
})

# 理想三級 RC 階梯：R = 6.34 k + 160 = 6.5 kΩ、C = 1 nF
R, C = 6.5e3, 1e-9
F0 = 1 / (2 * np.pi * R * C * np.sqrt(6))


def ideal_ladder(f=F0):
    zc = 1 / (1j * 2 * np.pi * f * C)
    Z3 = zc + R
    Zn2 = R * Z3 / (R + Z3)
    Z2 = zc + Zn2
    Zn1 = R * Z2 / (R + Z2)
    Z1 = zc + Zn1
    v1 = Zn1 / Z1
    v2 = v1 * Zn2 / Z2
    v3 = v2 * R / Z3
    return v1, v2, v3


def steps(name):
    return read_raw(os.path.join(HERE, name))[1]


def zc(t, v):
    v = v - np.mean(v)
    i = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    return np.array([t[k] - v[k] * (t[k + 1] - t[k]) / (v[k + 1] - v[k]) for k in i])


def analyze(s, win=2e-3):
    """最後 win 秒：頻率、各節點 Vpp、各級超前角（後一點相對前一點，度）。"""
    t = s['time']
    m = t >= t[-1] - win
    tt = t[m]
    z = zc(tt, s['V(c)'][m])
    if len(z) < 4 or np.ptp(s['V(c)'][m]) < 0.01:
        return None
    T = float(np.mean(np.diff(z)))
    o = {'f': 1 / T}
    for nd in ['c', 'n1', 'n2', 'b', 'e']:
        o[nd + '_pp'] = float(np.ptp(s[f'V({nd})'][m]))
    o['c_max'] = float(s['V(c)'][m].max())
    o['c_min'] = float(s['V(c)'][m].min())

    def lead(a, b):  # b 相對 a 超前幾度
        za, zb = zc(tt, s[f'V({a})'][m]), zc(tt, s[f'V({b})'][m])
        d = [zb[zb > x][0] - x for x in za[:-2] if (zb > x).any()]
        return 360 - (float(np.median(d)) / T * 360) % 360

    o['lead1'] = lead('c', 'n1')
    o['lead2'] = lead('n1', 'n2')
    o['lead3'] = lead('n2', 'b')
    o['amp_shift'] = 360 - (o['lead1'] + o['lead2'] + o['lead3'])
    return o


pred = {'f0_theory': F0}
v1, v2, v3 = ideal_ladder()
pred['ideal'] = {
    'gain': [abs(v1), abs(v2 / v1), abs(v3 / v2)],
    'lead': [float(np.degrees(np.angle(x))) for x in (v1, v2 / v1, v3 / v2)],
    'beta': abs(v3),
}

# ── 主模擬 ──────────────────────────────────────────────────────────────
s = steps('lab6-osc-tran.raw')[0]
main = analyze(s)
pred['main'] = main
op = steps('lab6-op.raw')[0]
pred['op'] = {k: float(op[f'V({k})'][0]) for k in ('b', 'c', 'e')}
pred['op']['Ic_mA'] = float(op['Ic(Q1)'][0]) * 1e3
pred['op']['Ib_uA'] = float(op['Ib(Q1)'][0]) * 1e6

f, axs = plt.subplots(1, 2, figsize=(11, 4.2), dpi=160)
t = s['time']
m = t >= t[-1] - 0.3e-3
tu = (t[m] - t[m][0]) * 1e6
ax = axs[0]
ax.plot(tu, s['V(c)'][m], color=S1, label='$V_C$（集極，直流＋交流）')
ax.axhline(12, color=INK2, lw=1, ls='--')
ax.text(tu[-1], 12.05, '$V_{CC}$ = 12 V', ha='right', va='bottom', color=INK2, fontsize=9)
ax.axhline(pred['op']['c'], color=S1, lw=1, ls=':')
ax.text(tu[0] + 2, pred['op']['c'] - 0.08, f"靜態 $V_C$ = {pred['op']['c']:.2f} V", va='top', color=S1, fontsize=9)
ax.set_title(f"集極波形：{main['c_pp']:.2f} $V_{{pp}}$、{main['f'] / 1e3:.2f} kHz")
ax.set_xlabel('時間 (µs)')
ax.set_ylabel('V')
ax.set_ylim(9.0, 12.4)
ax.legend(loc='lower right', fontsize=9)
ax = axs[1]
for nd, col, lab in [('c', S1, '$V_C$'), ('n1', S2, '$V_{n1}$（第 1 級後）'), ('n2', S3, '$V_{n2}$（第 2 級後）'),
                     ('b', S4, '$V_B$（第 3 級後＝基極）')]:
    v = s[f'V({nd})'][m]
    ax.plot(tu, (v - v.mean()) / (np.ptp(v) / 2), color=col, label=lab, lw=1.8)
ax.set_title('四個節點的交流成分（各自正規化到 ±1）')
ax.set_xlabel('時間 (µs)')
ax.set_ylabel('正規化振幅')
ax.legend(loc='upper right', fontsize=8.5, ncol=2)
ax.set_ylim(-1.3, 1.6)
f.tight_layout()
f.savefig(f'{OUT}/lab6-waveforms.png', facecolor=SURF)
plt.close(f)

# ── 問題 3：起振與限幅 ──────────────────────────────────────────────────
s3 = steps('lab6-q3-startup.raw')[0]
t = s3['time']
m = (t >= 0.9e-3) & (t <= 3.2e-3)
f, ax = plt.subplots(figsize=(10.5, 3.8), dpi=160)
ax.plot(t[m] * 1e3, s3['V(c)'][m], color=S1, lw=1.2)
ax.axhline(12, color=INK2, lw=1, ls='--')
ax.text(3.18, 12.05, '$V_{CC}$ = 12 V（電晶體截止時 $V_C$ 只能爬到這裡）', ha='right', va='bottom', color=INK2, fontsize=9)
ax.annotate('1 ms：基極打一個 1 µA、1 µs 的小脈衝', xy=(1.0, pred['op']['c']), xytext=(1.05, 9.6),
            arrowprops=dict(arrowstyle='->', color=S2), color=S2, fontsize=9)
ax.set_title('講義問題 3：振幅先指數長大，約 1 ms 後被電晶體的截止／大訊號非線性擋住')
ax.set_xlabel('時間 (ms)')
ax.set_ylabel('$V_C$ (V)')
ax.set_ylim(9.2, 12.5)
f.tight_layout()
f.savefig(f'{OUT}/lab6-startup.png', facecolor=SURF)
plt.close(f)
env = []
for a in np.arange(1.0e-3, 3.0e-3, 0.25e-3):
    mm = (t >= a) & (t < a + 0.25e-3)
    env.append([float(a * 1e3), float(np.ptp(s3['V(c)'][mm]))])
pred['startup_env'] = env
mm = t >= t[-1] - 2e-3
tt = np.linspace(t[mm][0], t[mm][-1], 2 ** 14)
vv = np.interp(tt, t[mm], s3['V(c)'][mm])
vv -= vv.mean()
F = np.abs(np.fft.rfft(vv * np.hanning(len(vv))))
fr = np.fft.rfftfreq(len(vv), tt[1] - tt[0])
f1 = fr[np.argmax(F)]
h = [F[np.argmin(abs(fr - n * f1))] for n in range(1, 6)]
pred['thd'] = float(np.sqrt(sum(x * x for x in h[1:])) / h[0])
pred['ic_range_mA'] = [float(s3['Ic(Q1)'][mm].min() * 1e3), float(s3['Ic(Q1)'][mm].max() * 1e3)]

# ── 問題 2／4、β 與探棒 ─────────────────────────────────────────────────
pred['q2'] = [{'k': k, **(analyze(x) or {'f': None})} for k, x in zip([0.5, 1, 2], steps('lab6-q2-k.raw'))]
pred['q4'] = [{'RB': rb, **(analyze(x) or {'f': None})} for rb, x in zip([33, 56, 100, 150, 220], steps('lab6-q4-rb.raw'))]
pred['beta'] = [{'bf': b, **(analyze(x) or {'f': None})} for b, x in zip([100, 150, 200, 300], steps('lab6-beta.raw'))]
pred['vcc'] = [{'Vcc': v, **(analyze(x) or {'f': None})} for v, x in zip([9, 10, 12, 15], steps('lab6-param-vcc.raw'))]
pred['r33_removed'] = analyze(steps('lab6-param-r33.raw')[0])
pred['probe'] = [{'case': c, **(analyze(x) or {'f': None})} for c, x in
                 zip(['none', 'x10@n1', 'x1@n1', 'x10@b', 'x1@b'], steps('lab6-probe.raw'))]

f, axs = plt.subplots(1, 2, figsize=(11, 4.0), dpi=160)
ax = axs[0]
ks = [0.5, 1, 2]
fl = [r.get('f') for r in pred['q2']]
th = [F0 / k for k in ks]
x = np.arange(3)
ax.bar(x - 0.18, [v / 1e3 for v in th], 0.36, color=GRID, edgecolor=INK2, label='理論 $1/(2\\pi RC\\sqrt{6})$')
ax.bar(x + 0.18, [(v or 0) / 1e3 for v in fl], 0.36, color=S1, label='LTspice')
for i, v in enumerate(fl):
    ax.text(x[i] + 0.18, (v or 0) / 1e3 + 0.3, f'{v / 1e3:.2f}' if v else '不起振', ha='center', fontsize=9,
            color=S1 if v else S2)
ax.set_xticks(x, ['R × 0.5', 'R × 1（本實驗）', 'R × 2'])
ax.set_ylabel('振盪頻率 (kHz)')
ax.set_title('問題 2：階梯電阻全部乘 k')
ax.legend(fontsize=9, loc='upper right')
ax = axs[1]
rbs = [r['RB'] for r in pred['q4']]
pp = [r.get('c_pp') or 0 for r in pred['q4']]
ax.bar([str(r) + 'k' for r in rbs], pp, color=[S2 if v < 0.05 else S1 for v in pp])
for i, r in enumerate(pred['q4']):
    lab = f"{r['c_pp']:.2f} V\n{r['f'] / 1e3:.2f} kHz" if r.get('f') else '不起振'
    ax.text(i, pp[i] + 0.2, lab, ha='center', fontsize=8.5, color=INK if r.get('f') else S2)
ax.set_xlabel('$R_B$')
ax.set_ylabel('集極 $V_{pp}$ (V)')
ax.set_ylim(0, 11.5)
ax.set_title('問題 4：只換 $R_B$，偏壓一偏就不振或削波')
f.tight_layout()
f.savefig(f'{OUT}/lab6-q2-q4.png', facecolor=SURF)
plt.close(f)

with open(os.path.join(HERE, 'ltspice-pred.json'), 'w', encoding='utf-8') as fh:
    json.dump(pred, fh, indent=1, ensure_ascii=False)
print(json.dumps({k: pred[k] for k in ('f0_theory', 'ideal', 'main', 'op', 'thd', 'ic_range_mA')}, indent=1))
for k in ('q2', 'q4', 'beta', 'probe', 'vcc'):
    for r in pred[k]:
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items()
                  if a in ('k', 'RB', 'bf', 'case', 'Vcc', 'f', 'c_pp', 'b_pp', 'lead1', 'lead2', 'lead3', 'amp_shift')})
