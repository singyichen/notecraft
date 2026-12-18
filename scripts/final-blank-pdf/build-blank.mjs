// 電子學期末的兩份空白作答卷（列印手寫用）：一題一頁、全英文題目＋電路圖、下方留白。
// 版面比照 scripts/midterm-answer-pdf/build-blank.mjs 產生的「期中考空白作答卷.pdf」。
//
//   node scripts/final-blank-pdf/build-blank.mjs
//
// 題目直接取自兩篇筆記的 :en[…]，改了筆記重跑即可；正文第 31–42 題是和 Lab 1／Lab 2 相關的期中範圍例題，「附錄」之後的其他期中例題不收。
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
  // ── 第 11 題之後：和實驗不同的 CH12 例題 ──
  "12-1": { src: "ec-week11-ch12/03-example-12-1.png", crop: [34, 34, 505, 420], width: 330 },
  "12-3": { src: "ec-week11-ch12/06-loop-gain-alt.png", crop: [34, 34, 866, 345], width: 560 },
  "12-4": { src: "ec-week11-ch12/03-example-12-1.png", crop: [34, 34, 505, 420], width: 330 },
  "12-5": null, // 講義的圖就是答案
  "12-7": { src: "ec-week11-ch12/09-cg-feedback-circuit.png", crop: [34, 34, 456, 416], width: 340 },
  "12-8": { src: "ec-final-mock/ex12-8.svg" },
  "12-9": { src: "ec-week11-ch12/19-cg-input-pole.png", crop: [34, 34, 1068, 500], width: 620 },
  "12-10": { src: "ec-final-mock/ex12-10.svg" }, // 原圖用框線標出回授網路與減法器
  "12-11": { src: "ec-final-mock/ex12-11.svg" },
  "12-15": { src: "ec-final-mock/ex12-10.svg" },
  "12-16": { src: "ec-week11-ch12/30-example-vv-input-impedance.png", crop: [20, 20, 470, 420], width: 360 }, // (b) 是解題用的開迴路電路
  "12-17": { src: "ec-final-mock/ex12-10.svg" },
  "12-18": { src: "ec-week11-ch12/33-example-vc-circuit.png", crop: [34, 50, 630, 510], width: 430 },
  "12-19": { src: "ec-week11-ch12/33-example-vc-circuit.png", crop: [34, 50, 630, 510], width: 430 },
  "12-20": { src: "ec-week11-ch12/33-example-vc-circuit.png", crop: [34, 50, 630, 510], width: 430 },
  "12-34": { src: "ec-week11-ch12/37a-magnitude-response.png", width: 560 }, // 原圖下半是答案
  "12-35": null, // 講義的圖就是答案
  "12-36": null,
  "12-42": { src: "ec-final-mock/ex12-42.svg" }, // 原圖已畫上補償電容
  "12-43": { src: "ec-final-mock/ex12-43.svg" }, // 原圖已畫上補償後的極點
  // ── 第 31 題之後：期中範圍、和 Lab 1／Lab 2 相關的例題 ──
  "2-19": null, // 原題沒有圖
  "2-21": { src: "ec-week1-ch2/33-example-2-21-circuit.png", width: 300 },
  "3-18": null,
  "3-27": { src: "ec-week2-ch3/23-diode-capacitor-load-resistor-ripple.png", crop: [0, 80, 345, 160], width: 360 }, // (b) 波形標了 V_R
  "3-28": { src: "ec-week2-ch3/27-maximum-diode-current.png", crop: [0, 0, 545, 230], width: 360 }, // 右半是推導用的波形
  "3-31": { src: "ec-week2-ch3/31-complete-full-wave-rectifier.png", crop: [0, 0, 335, 165], width: 380 }, // 右半波形與 (b) 的導通分析是解題過程
  "3-33": { src: "ec-week2-ch3/35-line-vs-load-regulation.png", crop: [0, 0, 255, 185], width: 300 }, // (b)(c) 是小訊號模型（答案）
  "4-3": { src: "ec-final-mock/ex4-3.png", width: 480 }, // 原圖是 JPEG，轉成 PNG 才讀得到尺寸
  "4-8": null, // 講義的圖就是答案
  "4-13": null,
  "4-14": null,
  "4-16": { src: "ec-week4-ch4/34-example-4-16-soft-saturation-region.png", crop: [0, 0, 345, 245], width: 340 }, // (b) 是答案的可接受區域
};
// 投影片題幹引用的教科書圖號，單獨印出來沒有對應的圖
const REWORD = [
  ["depicted in Fig. 12.67", "shown below"],
  ["three-stage amplifier shown in Fig. 12.69(a)", "three-stage amplifier shown below"],
  ["noninverting amplifier of Fig. 12.2 from", "noninverting amplifier shown below from"],
  ["The circuit of Fig. 12.2 is designed", "The circuit shown below is designed"],
  ["Plot the closed-loop frequency response given by Eq. (12.22) for $K = 0$, $0.1$, and $0.5$.", "With negative feedback, a one-pole amplifier has the closed-loop transfer function $\\dfrac{Y}{X}(s) = \\dfrac{A_0/(1+KA_0)}{1+s/[(1+KA_0)\\omega_0]}$. Plot its closed-loop frequency response for $K = 0$, $0.1$, and $0.5$."],
  ["Figure 12.11 depicts a transistor-level realization of the feedback circuit shown in Fig. 12.2.", "The circuit shown below is a transistor-level realization of a noninverting feedback amplifier."],
  ["for simplicity, (a) Identify the four components of the feedback system, (b) Determine the open-loop and closed-loop voltage gain, (c) Determine", "for simplicity. (a) Identify the four components of the feedback system. (b) Determine the open-loop and closed-loop voltage gain. (c) Determine"],
  ["The common-gate stage of Fig. 12.11 must", "The common-gate stage shown below must"],
  ["the CG topology of Fig. 12.19(d) appears", "the CG topology shown in (b) below appears"],
  ["advantage of this circuit?", "advantage of this circuit over (a)?"],
  ["the circuit of Fig. 12.25", "the circuit shown below"],
  ["depicted in Fig. 12.26", "shown below"],
  ["shown in Fig. 12.32", "shown below"],
  ["shown in Fig. 12.34(a)", "shown below"],
  ["shown in Fig. 12.36", "shown below"],
  ["shown in Fig. 12.38(a), assume $\\lambda = 0$ and $R_F$ is very large and (a) prove that the feedback is negative; (b) calculate the open-loop gain; (c) calculate", "shown below, assume $\\lambda = 0$ and $R_F$ is very large. (a) Prove that the feedback is negative. (b) Calculate the open-loop gain. (c) Calculate"],
  ["of the circuit studied in Example 12-18.", "of the circuit shown below (the circuit of Example 12-18). Assume $\\lambda = 0$ and $R_F$ is very large."],
  ["Figure 12.63(a) depicts the magnitude response of an amplifier.", "The figure below depicts the magnitude response of an amplifier."],
  ["shown in Fig. 12.75(a) employs", "shown below employs"],
  ["plotted in Fig. 12.77(a)", "plotted below"],
  ["The circuit in the previous page: $V_{in}$ has", "In the circuit shown below, $V_{in}$ has"],
  ["peak diode current in Example 3-27 assuming", "peak diode current in Example 3-27 (Problem 34) assuming"],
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

// ── 講義例題（Lab 1–6 範圍） ──
const ex = questions("電子學實作系列-期末考講義練習題.mdx", /^### Example (\d+)-(\d+)：.*（第 ([\d–]+) 頁）$/gm, /^## 附錄：期中範圍/m);
if (ex.length !== Object.keys(EXAMPLE_FIGS).length) throw new Error(`講義例題應有 ${Object.keys(EXAMPLE_FIGS).length} 題，抓到 ${ex.length}`);
render("電子學期末講義例題空白作答卷", ex.map(({ head: [, ch, n, slides], en }, i) => ({
  no: i + 1, en,
  title: i === 0 && "Final Exam — Worked Examples from the Lecture Slides",
  sub: `${ex.length} Problems (Chapters 2, 3, 4, 6, 8 and 12)`,
  src: `Example ${ch}-${n}`,
  fig: figure(EXAMPLE_FIGS[`${ch}-${n}`]),
  foot: `Example ${ch}-${n} — Ch. ${ch} slides, p. ${slides}`,
})));
