---
name: lab-workflow
description: Use when the author has a lab handout (App_LabN.pdf、實驗講義) for the 電子學實作系列 and wants it turned into a runnable lab manual — 「幫我整理實驗」「Lab 2 要做什麼」「先模擬再接線」「預報／結報要寫什麼」「把實驗數據記進筆記」「把電流流動路徑標出來」「畫一張電流分析圖」— or asks to simulate a course circuit in CircuitJS, Tinkercad, or LTspice, or to annotate the current path on a wiring diagram. Also triggers on "prepare the lab", "pre-lab / post-lab report", "simulate this experiment", "mark the current flow".
---

# Lab Workflow：實驗講義 → 三種模擬 → 記錄表 → 筆記

## Overview

把一份實驗講義變成「實驗當天要翻的那一頁」。核心原則：**講義的逐頁詳解和實驗手冊是兩件事**——詳解放講義所屬週次的筆記（用 `pdf-image-extract` 與 `@ai-reference` 流程），手冊放實驗週次的筆記；手冊裡每個實驗固定走「看懂 → 預演 → 預報 → 實測 → 對照」五段，三個模擬工具各司其職，**不用 `@ai-visualize` 元件代替模擬**。

| 工具 | 模型 | 拿來做什麼 | 不做什麼 |
| --- | --- | --- | --- |
| CircuitJS | 通用 | 一鍵連結看電流方向與波形形狀 | 抄數值、預演接線 |
| Tinkercad | 通用 | 照配方表在虛擬麵包板預演接線與儀器接法 | 精確數據 |
| LTspice | 真實型號 | 產生可進報告的曲線與預報值，和實測對照 | 麵包板與儀器外觀 |
| KiCad | — | 結報用的正式電路圖（含電表），ERC 驗證後匯出 SVG／PDF | 模擬、預演接線 |

## When to use

- 作者給了 `App_LabN.pdf` 或說「第 N 週要做實驗」「整理實驗」「預報」「結報」
- 作者要把某個課程電路丟到 CircuitJS／Tinkercad／LTspice 看
- 不適用：純理論章節（走 `electronics-foundation`）；已做完實驗只要出考題（走 `exam-review`）

## 流程

1. **讀講義**：用 `scripts/pdf-extract-text.mjs` 抽全文，文字少的頁用 `pdftoppm -png -r 80` 轉圖再看。每個實驗抓出：目標、理論名詞、步驟（含掃描級距）、器材表、量測欄位、講義問題。目標與步驟照講義投影片的順序**用中文改寫成條列**，英文術語只在對應中文名詞後面括號附一次（例如「導通電壓（knee voltage）」），不要把英文原句粗體放前面再接中文翻譯。**先確認講義參數自洽**（例如齊納電壓 vs 輸入振幅、電容 vs 週期），不自洽要在筆記點破而不是照抄。
2. **CircuitJS**：每個實驗寫一個文字檔到 `simulations/<lab>/circuitjs/`，用 `scripts/circuitjs-link.mjs --check` 產連結並看截圖。直流實驗加滑桿模擬「每次加 0.1 V」；交流實驗放 Vin／Vout 兩個示波器；多組參數各給一個連結。格式與佈局見 `references/circuitjs-format.md`。
3. **Tinkercad**：每個實驗一張接線配方表 + 一張儀器設定表，寫法與陷阱見 `references/tinkercad-recipes.md`。作者要求代操作時，才用 Playwright 驅動本機 Chrome（需作者在該視窗登入）。
4. **電流分析圖**：Tinkercad 的接線圖（麵包板與線路圖檢視）截圖之後，**每張都要再產一張電流分析圖**——用 `simulations/tools/current_overlay.py` 的原語在原圖上疊出電流路徑、方向箭頭、步驟編號、電表接法與被省略的迴路，輸出加 `-current` 後綴、原圖不覆蓋，並在筆記配上逐步說明表與預期讀數估算式。接線圖只說明「接在哪」，分析圖才說明「為什麼會動」。量座標的方法、畫法規範與檢查清單見 `references/current-path-overlay.md`。
5. **LTspice**：`simulations/<lab>/*.cir` 用內建庫的真實 `.model`，`../tools/run-lt.sh` 批次跑，`plot.py` 出圖到 `public/note-images/<slug>/`，並算出峰值、rms、平均、漣波，見 `references/ltspice-batch.md`。
6. **記錄表**：預報表（理論公式、LTspice、CircuitJS 三欄預期值）與結報表（實測、預報值、誤差、原因）都留空欄給作者填；記錄表欄位對齊講義的量測項目，多加一欄可互相驗證的量（例如同時抄 $V_R / R$ 與電流表）。
   **結報交件版（`--final`）的所有正文段落**（實驗目的、實驗原理、模擬與器材說明、數據解讀、結果分析、講義問題答案、心得）照 `references/report-voice.md` 的契約寫：先給答案或當天狀況、拿自己的讀值講、理論點後面接一句它對這次實驗代表什麼、最多幾處「一開始以為／後來發現」、收在自己的判斷上，各段長短要有差；數據與結論不動，只動口吻。寫完用 `pdftotext` 撈出全文逐段過一次該檔的自檢。
7. **寫進筆記**：用 `templates/lab-section.md` 的段落順序，每個實驗掛 `@ai-reference` 到講義步驟頁；LTspice 結果另立「進階」小節放理論 vs 模擬對照表；附錄收 CircuitJS 文字檔。寫完跑粗體自檢 grep、「中文為主」自檢 grep（兩條指令見 CLAUDE.md 工作慣例）、remark 清單檢查、`astro build`、preview 截圖。

## 產出位置

| 產出 | 位置 |
| --- | --- |
| 實驗手冊 | `src/content/notes/電子學實作系列第<實驗週>週-*.mdx` |
| CircuitJS 文字檔 | `simulations/<lab>/circuitjs/*.txt` |
| LTspice 網表、plot.py、README | `simulations/<lab>/` |
| 電流分析圖的座標腳本 | `simulations/<lab>/annotate_current_path.py`（畫法原語在 `simulations/tools/current_overlay.py`） |
| 圖 | `public/note-images/ec-week<N>-<tool>/`（電流分析圖是原名加 `-current`） |
| 當天填數據的 Excel 記錄簿 | `src/content/notes/_references/電子學實作系列/第<實驗週>週/LabN-數據記錄.xlsx`（產生腳本仍在 `simulations/<lab>/build_record_xlsx.py`）。放 `_references/` 才會被複製進正式站，筆記裡的連結在正式站也能開右側抽屜；放 `simulations/` 只有 dev 開得起來 |
| 結報成品（.docx） | `src/content/notes/_outputs/<lab>/<學號>_<姓名>_<Lab>.docx` |

結報成品放 notesDir 底下的 `_outputs/` 而不是 `simulations/<lab>/report/`，是為了能在
`/references` 的講義庫直接預覽（dev 的 `/notes-assets/*` 服務 notesDir 底下任何檔案）。
那個目錄**不會**被複製進 `dist/`（build 只複製 `_references/`），所以帶學號姓名的結報
不會上公開站；同時它也在 `.gitignore` 裡，不進版控。產生腳本仍住在
`simulations/<lab>/report/`。

## Common mistakes

- 用 `@ai-visualize` 元件「示意」實驗 → 那是插圖不是模擬，作者看不到電流與讀值。
- 把 Tinkercad 的 Amplitude 當峰值 → 它是峰對峰值。
- 橋式電路的實體示波器兩通道同時接輸入與輸出 → 大地短路一顆二極體，手冊必須寫接地做法。
- 直接抄 CircuitJS／Tinkercad 的數值當預報值 → 通用模型導通電壓約 0.5 V，預報值以 LTspice 真實型號為準。
- LTspice 網表用 `.lib` 引用元件庫 → 線上版開不起來，`.model` 要內嵌。
- 濾波電容大的 `.tran` 只跑 50 ms → 還沒到穩態，漣波算錯。
- 圖沒用 Read 打開看就貼進筆記 → 圖例重疊、座標軸錯了都看不到；電流分析圖尤其如此，路徑偏一排孔、箭頭方向相反只有看圖才發現。
- 只給 Tinkercad 接線圖、沒有電流分析圖 → 作者沒有電路學背景，看得懂接法不等於看得懂電流；兩張要成對出現。
- 自繪麵包板圖的儀器面板憑印象畫 → 端子順序要照實機（GPE-3323 是 CH1+ CH1− CH2+ CH2−，紅黑紅黑），作者照圖接線，順序錯就插錯孔；交圖前用 Read 打開，逐一對照面板端子與實機照片。
- 電流分析圖覆蓋掉原始接線圖 → 原圖是接線證據、分析圖是教材，兩張都要留。
- 講義的英文目標／步驟整句粗體照抄再接中文 → 作者要的是中文為主、英文術語括號附註；knee voltage 一律寫「導通電壓」，不寫「膝點」。
- 結報交件版任何一段寫成教科書條目（「本實驗以……藉此觀察並驗證」、三條平行條列、每題「定義 → 機制 → 所以……」收尾、原理段落可以原封搬去別人的報告）→ 一看就是 AI 寫的，助教會退。那是作者署名交出去的東西，整份照 `references/report-voice.md` 用當天的操作與自己的讀值講，長短不一、留幾處轉折；不是只改實驗目的和講義問題。
