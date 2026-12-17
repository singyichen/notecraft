# 電子學期末 PDF 產生器

從兩份空白卷和本目錄保留的作答資料，重製模擬卷 A–D 題解同頁標註版（20 頁）、講義例題題解同頁標註版（30 頁）與考場 SOP（3 頁）。預設輸出到 [電子學實作系列參考資料夾](../../src/content/notes/_references/電子學實作系列/)。

## 重製方式

目前版面使用 macOS 的繁體中文與 STIX 字型，已在 Python 3.12 驗證。請使用專案指定的 Node.js 版本，並在 PATH 上提供 Poppler 的 `pdftoppm`。執行專案的 `npm ci` 安裝 KaTeX 與 Astro 的選用相依套件 Sharp，再於 Python 環境安裝下列相依套件。

```bash
python3 -m pip install -r scripts/final-annotated-pdf/requirements.txt
python3 scripts/final-annotated-pdf/build.py
```

需要先核對輸出時，可寫到其他目錄。`--only` 接受 `mock`、`lecture`、`sop`，可同時選多份。

```bash
python3 scripts/final-annotated-pdf/build.py \
  --only mock lecture sop \
  --output-dir /tmp/notecraft-final-pdf
```

`--only sop` 不需要空白卷與 `pdftoppm`，可單獨產生。直接重製會更新選定的 PDF，排版失敗時會保留既有輸出。
重製時使用專案現有的空白卷。模擬 C5(c) 會沿用目前題圖加總點的正號。

## 修改內容

- `data/mock.json` 與 `data/lecture.json` 保存解答、小抄定位及框選資料，順序與各自空白卷一致。`parts[].steps[].math` 是獨立 LaTeX 算式，行內數學式用 `$…$` 標記。
- 講義例題的 `parts` 依老師講義 Solution 的順序、算式和數字翻譯；講義沒寫但題目需要的步驟標「補充」，講義印錯處在該步驟註明。`slide` 是講義頁碼，印在「分步作答」旁。以 `=` 開頭的算式會對齊上一行的等號。
- `answer` 是頁尾的中文答案，`answer_en` 是其下的英文結論句，兩者都必填。講義 12-38 另有 `figure_labels`，是波德圖上的數學標籤；答案是圖的講義例題另有 `figure`（`src` 相對於 `public/note-images/`、`crop` 是原圖像素的左、上、寬、高、`height` 是印出的高度 pt），放在解答下方。
- `annotations` 的 `kind` 是 `given` 或 `seek`，`label` 是旁欄文字。`rects` 以空白卷轉成 **909 × 1287** 像素後的左上角為原點，每框依序記錄左、上、右、下。空白卷重新排版後，需對照新題面更新框選座標。編號位置由 `workbook.py` 的 `marker_position` 依題面墨跡自動挑空白處，不必手動指定。
- `data/sop.md` 是考場 SOP 的唯一原稿，行內算式寫 `$…$`，獨立算式自成一行寫 `$$…$$`，關鍵字用反引號。`sop.py` 排版成 A4，公式與作答卷共用同一套排版。
- `assets/` 保存模擬 D1 的元件符號與 741 反相放大器 SVG。`drawings.py` 合成 D1 圖並繪製講義 12-38 的波德圖。
- `typeset.mjs` 將作答資料與 SOP 的 LaTeX 轉成 MathML。`mathboxes.py` 與 `text_layout.py` 用向量文字繪製公式，`workbook.py` 把原題、標註和解答排在同一頁。
