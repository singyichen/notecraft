// 電子學期末的兩份空白作答卷（列印手寫用）：一題一頁、全英文題目＋電路圖、下方留白。
// 版面比照 scripts/midterm-answer-pdf/build-blank.mjs 產生的「期中考空白作答卷.pdf」。
//
//   node scripts/final-blank-pdf/build-blank.mjs
//
// 題目直接取自兩篇筆記的 :en[…]，改了筆記重跑即可；期中範圍的例題（「附錄」之後）不收。
// 圖：模擬卷用 public/note-images/ec-final-mock/；講義例題見下方 EXAMPLE_FIGS，露出答案的部分一律裁掉。
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import katex from "katex";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const NOTES = path.join(ROOT, "src/content/notes");
const OUT = path.join(NOTES, "_references/電子學實作系列");
const IMG = path.join(ROOT, "public/note-images");
const CHROME = process.env.CHROME_BIN ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

const MAX_W = 640; // 圖的可用寬度（CSS px）
const MAX_H = 470; // 圖再高就沒有地方寫答案

// crop = [x, y, w, h]（原圖像素）；width 是印出來的寬度
const EXAMPLE_FIGS = {
  "6-6": { src: "ec-week7-ch6/20-example-6-6-circuit.png", width: 330 },
  "8-3": { src: "ec-final-mock/ex8-3.svg" },
  "8-4": { src: "ec-final-mock/ex8-4.svg" },
  "4-5": { src: "ec-week4-ch4/09-example-4-5-simple-stage.png", width: 330 },
  "4-6": null, // 原題沒有圖
  "4-7": { src: "ec-week4-ch4/13-example-4-7-circuit-and-vx-vs-rc.png", crop: [0, 90, 520, 300], width: 350 }, // (b) 是答案曲線
  "4-10": { src: "ec-week4-ch4/23-example-4-10-circuit-and-model.png", crop: [0, 0, 375, 185], width: 375 }, // 右半是小訊號模型（答案）
  "4-11": { src: "ec-week4-ch4/24-example-4-11-circuit.png", width: 370 }, // 第二張小訊號等效電路是答案
  "12-37": { src: "ec-week11-ch12/41-example-oscillation.png", crop: [33, 33, 973, 862], width: 440 },
  "12-38": { src: "ec-week11-ch12/45-three-stage-amp.png", crop: [60, 50, 1080, 300], width: 620 }, // 第二張 Bode 圖是答案
};
// 投影片題幹引用的教科書圖號，單獨印出來沒有對應的圖
const REWORD = [
  ["depicted in Fig. 12.67", "shown below"],
  ["three-stage amplifier shown in Fig. 12.69(a)", "three-stage amplifier shown below"],
];

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const inline = (s) => s.split(/(\$[^$]+\$)/).map((t) =>
  /^\$.+\$$/.test(t) ? katex.renderToString(t.slice(1, -1), { throwOnError: true }) : esc(t)).join("");

/** 句首的 (a)(b)(i)(ii) 各自成段；句中的「(a) 5, or (b) 50」與「the result of (b).」不動。 */
function paragraphs(text) {
  return text.replace(/(^|[.?!:] )(?=\((?:[a-d]|i{1,3}|iv|v)\) )/g, "$1\u0000").split("\u0000")
    .filter((p) => p.trim())
    .map((p) => {
      const m = p.match(/^(\([a-z]+\)) (.*)$/s);
      return m ? `<p class="part"><span class="mark">${m[1]}</span>${inline(m[2].trim())}</p>` : `<p>${inline(p.trim())}</p>`;
    }).join("\n");
}

function figure(f) {
  if (!f) return "";
  const file = path.join(IMG, f.src);
  if (!fs.existsSync(file)) throw new Error(`找不到圖：${f.src}`);
  let w, h;
  if (file.endsWith(".svg")) {
    [w, h] = fs.readFileSync(file, "utf8").match(/viewBox="0 0 (\d+) (\d+)"/).slice(1).map(Number);
  } else {
    const b = fs.readFileSync(file);
    [w, h] = [b.readUInt32BE(16), b.readUInt32BE(20)]; // PNG IHDR
  }
  const [cx, cy, cw, ch] = f.crop ?? [0, 0, w, h];
  const k = Math.min((f.width ?? cw) / cw, MAX_W / cw, MAX_H / ch);
  return `<div class="fig" style="width:${cw * k}px;height:${ch * k}px"><img src="file://${encodeURI(file)}" style="width:${w * k}px;left:${-cx * k}px;top:${-cy * k}px"></div>`;
}

function questions(note, headRe, endRe) {
  let md = fs.readFileSync(path.join(NOTES, note), "utf8");
  const end = md.search(endRe);
  if (end < 0) throw new Error(`${note} 找不到結尾標記`);
  md = md.slice(0, end);
  const heads = [...md.matchAll(headRe)];
  return heads.map((h, i) => {
    const body = md.slice(h.index, heads[i + 1]?.index ?? md.length);
    const en = body.match(/^> :en\[(.*)\]$/m)?.[1];
    if (!en) throw new Error(`${h[0]} 沒有英文題幹`);
    return { head: h, en: REWORD.reduce((s, [a, b]) => s.replace(a, b), en) };
  });
}

function render(name, pages) {
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${name}</title>
<link rel="stylesheet" href="file://${ROOT}/node_modules/katex/dist/katex.min.css">
<style>
@page { size: A4; margin: 15mm 18mm 14mm; }
* { box-sizing: border-box; }
body { margin: 0; font: 12.5pt/1.5 "Times New Roman", Times, serif; color: #000; }
.page { height: 267mm; overflow: hidden; break-after: page; position: relative; }
.page:last-child { break-after: auto; }
h1 { font-size: 14pt; font-weight: 400; text-align: center; margin: 0 0 14px; }
.sub { margin: 0 0 12px; }
.q { display: grid; grid-template-columns: 8mm 1fr; }
.q > div > p { margin: 0 0 3px; text-align: justify; }
.part { padding-left: 8mm; position: relative; }
.part > .mark { position: absolute; left: 0; }
.src { color: #444; }
.fig { position: relative; overflow: hidden; margin: 12px auto 0; }
.fig img { position: absolute; max-width: none; }
.katex { font-size: 1.04em; }
footer { position: absolute; bottom: 0; right: 0; font-size: 9.5pt; color: #555; }
</style></head><body>
${pages.map((p, i) => `<div class="page">${p.title ? `<h1>${p.title}</h1><p class="sub">${p.sub}</p>` : ""}
<div class="q"><div>${p.no}.</div><div>${p.src ? `<p class="src">${p.src}</p>` : ""}${paragraphs(p.en)}</div></div>
${p.fig}<footer>${p.foot} &nbsp;·&nbsp; ${i + 1} / ${pages.length}</footer></div>`).join("\n")}
</body></html>`;
  const tmp = path.join(os.tmpdir(), `${name}.html`);
  const pdf = path.join(OUT, `${name}.pdf`);
  fs.writeFileSync(tmp, html);
  execFileSync(CHROME, ["--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--virtual-time-budget=20000",
    "--no-pdf-header-footer", `--print-to-pdf=${pdf}`, `file://${tmp}`], { stdio: "ignore" });
  const n = Number(execFileSync("pdfinfo", [pdf], { encoding: "utf8" }).match(/Pages:\s+(\d+)/)[1]);
  if (n !== pages.length) throw new Error(`${name}：${pages.length} 題卻印成 ${n} 頁`);
  console.log(`✓ ${path.relative(ROOT, pdf)}（${n} 頁）`);
}

// ── 模擬卷 A–D，每卷 5 題 ──
const mock = questions("電子學實作系列-期末考計算題模擬卷.mdx", /^### ([A-D])(\d)　.*$/gm, /^## 出處與誠實說明/m);
if (mock.length !== 20) throw new Error(`模擬卷應有 20 題，抓到 ${mock.length}`);
render("電子學期末模擬卷空白作答卷", mock.map(({ head: [, set, no], en }) => ({
  no, en,
  title: no === "1" && `Final Exam — Mock Paper ${set}`,
  sub: "5 Problems (20 points each, total 100 points)",
  // D1 考的就是畫電路，圖只在筆記的詳解裡
  fig: set + no === "D1" ? "" : figure({ src: `ec-final-mock/${(set + no).toLowerCase()}.svg` }),
  foot: `Mock Paper ${set} — Problem ${no}`,
})));

// ── 講義例題（Lab 3–6 範圍） ──
const ex = questions("電子學實作系列-期末考講義練習題.mdx", /^### Example (\d+)-(\d+)：.*（第 ([\d–]+) 頁）$/gm, /^## 附錄：期中範圍/m);
if (ex.length !== Object.keys(EXAMPLE_FIGS).length) throw new Error(`講義例題應有 ${Object.keys(EXAMPLE_FIGS).length} 題，抓到 ${ex.length}`);
render("電子學期末講義例題空白作答卷", ex.map(({ head: [, ch, n, slides], en }, i) => ({
  no: i + 1, en,
  title: i === 0 && "Final Exam — Worked Examples from the Lecture Slides",
  sub: `${ex.length} Problems (Chapters 4, 6, 8 and 12)`,
  src: `Example ${ch}-${n}`,
  fig: figure(EXAMPLE_FIGS[`${ch}-${n}`]),
  foot: `Example ${ch}-${n} — Ch. ${ch} slides, p. ${slides}`,
})));
