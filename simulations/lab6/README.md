# Lab 6 BJT 相移振盪器：模擬檔案

電子學實作系列第 13 週（12/5）`App_Lab6.pdf`（第 12 週發，收在
`src/content/notes/_references/電子學實作系列/第十二週/`）的 LTspice 網表、CircuitJS 電路、
出圖與記錄簿腳本。筆記是 `src/content/notes/電子學實作系列第13週-Lab6BJT相移振盪器實驗.mdx`。

## 元件分配是推定的

講義沒寫 $V_{CC}$，也沒寫哪顆電阻放哪個位置。以元件表窮舉分配、用小訊號迴路增益篩選後，
採用：$V_{CC}$ = 12 V、RB 100k、RC 2k、RE 1k、R11/R21 6.34k、R12/R22 160 Ω、R31 12k、
R32 1k、R33 2k、C1–C3 與 Co 1 nF、CE 1 µF。6.34k＋160 = 6.5 kΩ 配 1 nF 剛好得到
$1/(2\pi RC\sqrt6)$ = 9.996 kHz，是這組推定最強的證據。實驗當天以助教說明為準。

## 檔案

| 檔案 | 內容 |
| --- | --- |
| `model-2n2222.txt` | 2N2222（LTspice 內建 NXP 參數，`BF={bf}` 可 `.step`） |
| `circuit.inc.txt` | 共用電路本體；參數 `V0 Vcc tr RBv RCv REv CEv Cl k` |
| `bodies/*.body` | 各分析的本體；`build-cir.sh` 把模型、本體與 `circuit.inc.txt` 串成自足的 `.cir` |
| `lab6-osc-tran` | 上電起振到穩態 20 ms：f、各節點 Vpp、各級相移 |
| `lab6-op` | 直流工作點 |
| `lab6-q2-k` | 講義問題 2：階梯電阻 ×0.5／×1／×2 |
| `lab6-q3-startup` | 講義問題 3：電源先穩定、基極打 1 µA 小脈衝，看振幅成長與限幅 |
| `lab6-q4-rb` | 講義問題 4：RB = 33k／56k／100k／150k／220k |
| `lab6-beta` | 2N2222 β = 100／150／200／300 |
| `lab6-probe` | 示波器 ×10／×1 探棒夾在第 1 級或基極的負載效應 |
| `lab6-param-vcc` | Vcc = 9／10／12／15 V（講義步驟 4） |
| `lab6-param-r33` | 拔掉 R33（`build-cir.sh` 之後用 sed 把 R33 改成 1T） |
| `plot.py` | 出 `public/note-images/ec-week13-ltspice/` 三張圖、寫 `ltspice-pred.json` |
| `crop_handout.py` | 截講義第 5–10 頁的圖到 `ec-week13-handout/` |
| `annotate_current_path.py` | Tinkercad 兩張電流分析圖（`-current`） |
| `build_record_xlsx.py` | `src/content/notes/_references/電子學實作系列/第十三週/Lab6-數據記錄.xlsx`（直流偏壓／頻率與Vpp／各級相位／參數影響） |
| `circuitjs/*.txt` | 主電路、階梯電阻 ×2、RB = 150k |

## 跑法

```bash
cd simulations/lab6
./build-cir.sh && sed -i '' 's/^R33 m3 0 {k\*2k}/R33 m3 0 1T/' lab6-param-r33.cir
../tools/run-lt.sh lab6-*.cir
../lab1/.venv/bin/python plot.py
../lab1/.venv/bin/python crop_handout.py
../lab1/.venv/bin/python annotate_current_path.py
../lab1/.venv/bin/python build_record_xlsx.py --force
node ../../.claude/skills/lab-workflow/scripts/circuitjs-link.mjs circuitjs/*.txt
```

## 模擬結果（12 V）

| 量 | 理論 | LTspice |
| --- | --- | --- |
| f | 9.996 kHz | 9.935 kHz |
| 集極 Vpp | — | 2.45 V（9.42–11.87 V） |
| V_B／V_E／V_C | 1.35／0.66／10.68 V | 1.315／0.672／10.66 V |
| 三級相移 | 55.8°／56.4°／67.8°（理想階梯） | 51.5°／56.0°／81.2° |
| 放大器相移、增益 | 180°、29 | 171.4°、26.2 |
| THD | — | 7.8% |

掃描：R ×2 → 5.80 kHz、×0.5 不起振；RB 150k、220k 不起振，33k 削波；Vcc 9 V 不起振、
15 V 3.95 Vpp；β = 100 只剩 0.82 Vpp。

## Tinkercad

| 設計 | 連結 |
| --- | --- |
| Lab 6: BJT Phase-shift Oscillator | <https://www.tinkercad.com/things/8Sr7kWNjpIe> |
| Lab 6: DC Bias Check (C1 removed) | <https://www.tinkercad.com/things/iUNmzCsoDAM> |

完整版開模擬會讓電源掉到 0 V／2 A：回授迴路閉合且 CE 在時求解器發散（拔掉 C1 或 CE
任一顆就恢復 12.0 V、805 µA）。直流檢查版讀到 V_E 0.700、V_B 1.32、V_C 10.6 V。
截圖用 `simulations/tools/crop_tinkercad.py` 裁進 `public/note-images/ec-week13-tinkercad/`；
放大版 `lab6-tinkercad-zoom.png` 是手動裁的（Tinkercad 滾輪放大四格後的截圖）。
全尺寸「電路試驗板」的列序是上半 A–E、下半 F–J，和小板相反；上方兩條軌的孔名都叫
`X<欄>`（用 y 區分 −／+），代操作工具在 `.claude/skills/lab-workflow/scripts/tinkercad/lib-l6.cjs`。
