from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable
import re
import xml.etree.ElementTree as ET

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

fonts = Path('/System/Library/Fonts')
katex_fonts = Path(__file__).resolve().parents[2] / 'node_modules/katex/dist/fonts'
for name, filename in {
    'Text': fonts / 'STHeiti Light.ttc',
    'Strong': fonts / 'STHeiti Medium.ttc',
    'Roman': fonts / 'Supplemental/STIXTwoText.ttf',
    'Italic': fonts / 'Supplemental/STIXTwoText-Italic.ttf',
    'Fallback': fonts / 'Supplemental/Arial Unicode.ttf',
    'KaMain': katex_fonts / 'KaTeX_Main-Regular.ttf',
    'KaAMS': katex_fonts / 'KaTeX_AMS-Regular.ttf',
}.items():
    if not filename.is_file():
        raise FileNotFoundError(f'Missing font: {filename}. See the PDF generator README.')
    pdfmetrics.registerFont(TTFont(name, str(filename)))


@dataclass
class Box:
    width: float
    up: float
    down: float
    paint: Callable


def noop(canvas, x, y):
    pass


def spacer(width):
    return Box(width, 0, 0, noop)


def arrange(offsets, width):
    up = max((box.up + dy for box, _, dy in offsets), default=0)
    down = max((box.down - dy for box, _, dy in offsets), default=0)

    def paint(canvas, x, y):
        for box, dx, dy in offsets:
            box.paint(canvas, x + dx, y + dy)

    return Box(width, up, down, paint)


def hstack(boxes):
    x = 0
    offsets = []
    for box in boxes:
        offsets.append((box, x, 0))
        x += box.width
    return arrange(offsets, x)


@lru_cache(maxsize=None)
def glyph_font(char, preferred):
    for name in dict.fromkeys((preferred, 'Roman', 'KaMain', 'KaAMS', 'Fallback', 'Text')):
        if ord(char) in pdfmetrics.getFont(name).face.charWidths:
            return name
    raise ValueError(f'Unsupported glyph: {char!r} ({ord(char):X})')


@lru_cache(maxsize=8000)
def glyphs(value, preferred, size):
    boxes = []
    current = None
    buffer = ''
    for char in value:
        if char in '\u2061\u2062\u2063\u200b':
            continue
        if char in '           ':
            if buffer:
                boxes.append(glyph_segment(buffer, current, size))
                buffer = ''
            boxes.append(spacer(size * (0.16 if char in '   ' else 0.25)))
            continue
        if char == '∣':
            char = '|'
        name = glyph_font(char, preferred)
        if name != current and buffer:
            boxes.append(glyph_segment(buffer, current, size))
            buffer = ''
        buffer += char
        current = name
    if buffer:
        boxes.append(glyph_segment(buffer, current, size))
    return hstack(boxes)


def glyph_segment(value, font, size):
    width = pdfmetrics.stringWidth(value, font, size)
    up = size * (0.81 if font in ('Text', 'Strong') else 0.71)
    down = size * 0.22

    def paint(canvas, x, y):
        canvas.setFont(font, size)
        canvas.drawString(x, y, value)

    return Box(width, up, down, paint)


def tag(element):
    return element.tag.split('}')[-1]


def length(value, size):
    if not value:
        return 0
    match = re.fullmatch(r'(-?(?:\d+(?:\.\d*)?|\.\d+))(em|ex|px|pt)?', value)
    if not match:
        return 0
    return float(match[1]) * {'em': size, 'ex': size * .45, 'px': .75, 'pt': 1, None: size}[match[2]]


def fraction(num, den, size, ruler=True):
    width = max(num.width, den.width) + size * 0.23
    axis = size * .22
    gap = size * .13
    numerator_y = axis + num.down + gap
    denominator_y = axis - den.up - gap
    group = arrange([
        (num, (width - num.width) / 2, numerator_y),
        (den, (width - den.width) / 2, denominator_y),
    ], width)

    def paint(canvas, x, y):
        group.paint(canvas, x, y)
        if ruler:
            canvas.setLineWidth(max(.44, .042 * size))
            canvas.line(x, y + axis, x + width, y + axis)

    return Box(width, group.up, group.down, paint)


def root(content, size, index=None):
    top = content.up + size * .10
    low = -max(content.down, size * .17)
    lead = size * .64 + (index.width * .42 if index else 0)
    width = lead + content.width + size * .09

    def paint(canvas, x, y):
        start = x + lead - size * .61
        path = canvas.beginPath()
        path.moveTo(start, y + .03 * size)
        path.lineTo(start + size * .12, y + .09 * size)
        path.lineTo(start + size * .27, y + low + size * .06)
        path.lineTo(x + lead - size * .05, y + top)
        path.lineTo(x + width, y + top)
        canvas.setLineWidth(max(.50, .047 * size))
        canvas.drawPath(path)
        content.paint(canvas, x + lead, y)
        if index:
            index.paint(canvas, x, y + top - size * .25)

    return Box(width, top + size * .06, -low, paint)


def stretch(box, target_up, target_down, size):
    if target_up + target_down <= 1.14 * size:
        return box
    scale = (target_up + target_down) / (box.up + box.down)
    dy = box.down * scale - target_down

    def paint(canvas, x, y):
        canvas.saveState()
        canvas.translate(x, y + dy)
        canvas.scale(1, scale)
        box.paint(canvas, 0, 0)
        canvas.restoreState()

    return Box(box.width, target_up, target_down, paint)


def row(elements, size, display):
    entries = [(item, build(item, size, display)) for item in elements if tag(item) != 'annotation']
    if not entries:
        return spacer(0)
    fences = {'(', ')', '[', ']', '{', '}', '∣', '|', '⟨', '⟩', '‖', '∥'}
    ordinary = [b for e, b in entries if not (tag(e) == 'mo' and e.text in fences)]
    target_up = max((b.up for b in ordinary), default=0)
    target_down = max((b.down for b in ordinary), default=0)
    spaced = []
    for index, (element, box) in enumerate(entries):
        operator = element.text or ''
        if tag(element) == 'mo':
            if operator in fences and element.get('stretchy') != 'false' and element.get('fence') == 'true':
                box = stretch(box, target_up, target_down, size)
            elif operator in '=≈≃≠≤≥<>>→⇒↔≫≪∝≡≥':
                if index:
                    spaced.append(spacer(.22 * size))
                spaced.append(box)
                spaced.append(spacer(.22 * size))
                continue
            elif operator in {'+', '−', '±', '∓', '×', '·', '÷'}:
                binary = index > 0 and not (
                    tag(entries[index - 1][0]) == 'mo' and entries[index - 1][0].text in {'(', '[', '=', '≈', '−', '+'}
                )
                if binary:
                    spaced.append(spacer(.14 * size))
                spaced.append(box)
                if binary:
                    spaced.append(spacer(.14 * size))
                continue
            elif operator in {',', ';'}:
                spaced.extend((box, spacer(.15 * size)))
                continue
        spaced.append(box)
    return hstack(spaced)


def table(element, size, display):
    lines = []
    for record in element:
        cells = [row(cell, size, display) for cell in record]
        lines.append(cells)
    if not lines:
        return spacer(0)
    count = max(map(len, lines))
    widths = [max((line[i].width for line in lines if i < len(line)), default=0) for i in range(count)]
    gap = .45 * size
    baseline = 0
    offsets = []
    last_down = 0
    for line_index, line in enumerate(lines):
        if line_index:
            baseline -= last_down + max((box.up for box in line), default=0) + .28 * size
        last_down = max((box.down for box in line), default=0)
        x = 0
        for i, box in enumerate(line):
            dx = widths[i] - box.width if i % 2 == 0 else 0
            offsets.append((box, x + dx, baseline))
            x += widths[i] + gap
    shift = -(baseline - last_down) / 2 if len(lines) > 1 else 0
    return arrange([(box, dx, dy + shift) for box, dx, dy in offsets], sum(widths) + gap * (count - 1))


def build(element, size, display):
    name = tag(element)
    children = [item for item in element if tag(item) != 'annotation']
    if name in ('math', 'semantics', 'mrow', 'mtd', 'mpadded', 'mphantom'):
        value = row(children, size, display)
        return spacer(value.width) if name == 'mphantom' else value
    if name == 'mstyle':
        if element.get('displaystyle') is not None:
            display = element.get('displaystyle') == 'true'
        return row(children, size, display)
    if name in ('mi', 'mn', 'mo', 'mtext', 'ms'):
        txt = element.text or ''
        font = 'Italic' if name == 'mi' and len(txt) == 1 and txt.isalpha() and element.get('mathvariant') != 'normal' else 'Roman'
        box = glyphs(txt, font, size)
        # 斜體 f 的左下勾會凸出字框，補一點間距才不會貼到前一個符號。
        return hstack([spacer(size * .09), box]) if font == 'Italic' and txt == 'f' else box
    if name == 'mspace':
        return spacer(length(element.get('width'), size))
    if name == 'mfrac':
        scale = .91 if display else .80
        num, den = (build(item, size * scale, False) for item in children)
        return fraction(num, den, size, ruler=element.get('linethickness') != '0px')
    if name in ('msub', 'msup', 'msubsup'):
        base = build(children[0], size, display)
        lowered = name in ('msub', 'msubsup')
        script = [(base, 0, 0)]
        for i, item in enumerate(children[1:]):
            box = build(item, size * .70, False)
            dy = -max(size * .25, base.down - size * .03) if lowered and i == 0 else max(size * .50, base.up - size * .18)
            script.append((box, base.width + size * .03, dy))
        return arrange(script, max(b.width + dx for b, dx, _ in script) + size * .04)
    if name in ('msqrt', 'mroot'):
        if name == 'msqrt':
            return root(row(children, size, display), size)
        return root(build(children[0], size, display), size, build(children[1], size * .49, False))
    if name == 'mtable':
        return table(element, size, display)
    if name in ('mover', 'munder', 'munderover'):
        base = build(children[0], size, display)
        offsets = [(base, 0, 0)]
        for i, item in enumerate(children[1:]):
            accent = build(item, size * .80, False)
            below = name == 'munder' or (name == 'munderover' and i == 0)
            distance = -(base.down + accent.up + size * .13) if below else base.up + accent.down + size * .10
            offsets.append((accent, (base.width - accent.width) / 2, distance))
        leading = max(0, -min(dx for _, dx, _ in offsets))
        right = max(dx + b.width for b, dx, _ in offsets)
        return arrange([(b, dx + leading, y) for b, dx, y in offsets], right + leading)
    if name == 'menclose':
        inside = row(children, size, display)
        if element.get('notation') != 'box':
            return inside
        gap = .20 * size

        def paint(canvas, x, y):
            canvas.setLineWidth(.55)
            canvas.rect(x, y - inside.down - gap, inside.width + 2 * gap, inside.up + inside.down + 2 * gap)
            inside.paint(canvas, x + gap, y)

        return Box(inside.width + 2 * gap, inside.up + gap, inside.down + gap, paint)
    raise ValueError(f'Unsupported MathML tag: {name}: {ET.tostring(element, encoding="unicode")}')


@lru_cache(maxsize=8000)
def from_markup(markup, size, display):
    return build(ET.fromstring(markup), size, display)


def relation_anchor(markup, size):
    element = ET.fromstring(markup)
    while tag(element) in ('math', 'semantics', 'mrow', 'mstyle'):
        children = [node for node in element if tag(node) != 'annotation']
        if len(children) == 1:
            element = children[0]
            continue
        for index, node in enumerate(children):
            if tag(node) == 'mo' and (node.text or '') in ('=', '≈', '≃', '≤', '≥', '<', '>'):
                return row(children[:index], size, True).width + (.22 * size if index else 0)
        return None
    return None
