import { readFile, writeFile } from 'node:fs/promises';
import katex from 'katex';

const [destination, ...sources] = process.argv.slice(2);
if (!destination || sources.length === 0) {
    throw new Error('Usage: node typeset.mjs OUTPUT_JSON SOURCE_JSON_OR_MD ...');
}

const formulas = new Map();

function render(formula, display) {
    const key = (display ? 'D:' : 'I:') + formula;
    if (formulas.has(key)) return;

    try {
        const markup = katex.renderToString(formula, {
            output: 'mathml',
            displayMode: display,
            throwOnError: true,
        });
        const math = markup.match(/<math[\s\S]*<\/math>/);
        if (!math) throw new Error('KaTeX did not return MathML');
        formulas.set(key, math[0]);
    } catch (error) {
        throw new Error('Failed to render ' + key, { cause: error });
    }
}

function collect(value) {
    if (typeof value === 'string') {
        for (const match of value.matchAll(/\$([^$]+)\$/g)) {
            render(match[1], false);
        }
        return;
    }
    if (Array.isArray(value)) {
        value.forEach(collect);
        return;
    }
    if (value && typeof value === 'object') {
        for (const [key, item] of Object.entries(value)) {
            if (key === 'math') item.forEach(formula => render(formula, true));
            else collect(item);
        }
    }
}

for (const source of sources) {
    const content = await readFile(source, 'utf8');
    if (source.endsWith('.md')) {
        // $$…$$ 是獨立算式，其餘 $…$ 是行內算式。
        collect(content.replace(/\$\$([^$]+)\$\$/g, (_, formula) => {
            render(formula, true);
            return '';
        }));
    } else {
        collect(JSON.parse(content));
    }
}
await writeFile(destination, JSON.stringify(Object.fromEntries(formulas)), 'utf8');
