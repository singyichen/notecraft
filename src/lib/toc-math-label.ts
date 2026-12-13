// 目錄標籤去掉 KaTeX 的重複文字。
//
// rehype-katex 把 `$\beta$` 輸出成三段：MathML（給螢幕閱讀器）、MathML 裡的 LaTeX 原文 annotation、
// 視覺用的 HTML。Astro 收集標題時把整棵子樹的文字串起來，所以目錄會出現「β\betaβ」。
// 標題 id 也是由這串文字算出來的，改它會讓既有的錨點連結失效，所以這裡只修目錄顯示的文字：
// 用同一個 KaTeX 重新渲染每段 `$…$`，把「MathML 文字＋原文＋HTML 文字」整段換回 HTML 文字。
import katex from "katex";

const ENTITIES: Record<string, string> = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#x27;": "'", "&#39;": "'" };

function textOf(html: string): string {
  return html
    .replace(/<annotation[\s\S]*?<\/annotation>/g, "")
    .replace(/<[^>]+>/g, "")
    .replace(/&(?:amp|lt|gt|quot|#x27|#39);/g, (m) => ENTITIES[m] ?? m);
}

const cache = new Map<string, { polluted: string; clean: string } | null>();

function pieces(latex: string) {
  if (cache.has(latex)) return cache.get(latex) ?? null;
  let v: { polluted: string; clean: string } | null = null;
  try {
    const opts = { strict: false, throwOnError: false } as const;
    const mathml = textOf(katex.renderToString(latex, { ...opts, output: "mathml" }));
    const html = textOf(katex.renderToString(latex, { ...opts, output: "html" }));
    v = { polluted: mathml + latex + html, clean: html };
  } catch {
    v = null;
  }
  cache.set(latex, v);
  return v;
}

/** 收集筆記原文裡所有行內數學 `$…$` 的 LaTeX 原文（不含 `$$` 區塊）。 */
export function inlineMathSources(body: string): string[] {
  const out = new Set<string>();
  for (const m of body.matchAll(/(?<!\$)\$(?!\$)([^$\n]+?)\$(?!\$)/g)) out.add(m[1]);
  return [...out];
}

export function cleanTocLabel(text: string, sources: string[]): string {
  let s = text;
  for (const latex of sources) {
    if (!s.includes(latex)) continue;
    const p = pieces(latex);
    if (p && s.includes(p.polluted)) s = s.split(p.polluted).join(p.clean);
  }
  return s.replace(/​/g, "");
}
