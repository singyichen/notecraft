import re
from itertools import groupby

from mathboxes import Box, from_markup, glyphs, hstack


class TextLayout:
    def __init__(self, math_markup, strong_color=None, keyword_color=None):
        self.math_markup = math_markup
        self.strong_color = strong_color
        self.keyword_color = keyword_color

    def markup(self, expression, display):
        return self.math_markup[('D:' if display else 'I:') + expression]

    def math(self, expression, size, display):
        return from_markup(self.markup(expression, display), size, display)

    def wrap(self, value, width, size, font='Text'):
        """Break text into lines. Supports $math$, **strong** and `keyword`."""
        tokens = []  # (box, blank, literal, look)
        for segment in re.split(r'(\$[^$]+\$|\*\*[^*]+\*\*|`[^`]+`)', value):
            if segment.startswith('$'):
                tokens.append((self.math(segment[1:-1], size * 1.04, False), False, '', None))
                continue
            look = (font, None)
            if segment.startswith('**'):
                segment, look = segment[2:-2], ('Strong', self.strong_color)
            elif segment.startswith('`'):
                segment, look = segment[1:-1], ('Strong', self.keyword_color)
            for word in re.findall(r'[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)*|[ \t]+|.', segment):
                tokens.append((glyphs(word, look[0], size), not word.strip(), word, look))

        def joined(items):
            # Draw neighbouring characters of one look as a single run.
            chunks = []
            for look, group in groupby(items, key=lambda token: token[3]):
                group = list(group)
                if look is None:
                    chunks.extend(box for box, *_ in group)
                else:
                    run = glyphs(''.join(literal for _, _, literal, _ in group), look[0], size)
                    chunks.append(tinted(run, look[1]) if look[1] else run)
            return hstack(chunks)

        rows = []
        pending = []
        stops = '，。、；：！？）》】」』〕'
        openers = '（《【「『〔'
        for token in tokens:
            box, blank, literal, _ = token
            if not pending and blank:
                continue
            is_stop = bool(literal) and literal in stops
            limit = width + size * .52 if is_stop else width
            if pending and sum(item[0].width for item in pending) + box.width > limit:
                while pending and pending[-1][1]:
                    pending.pop()
                next_line = []
                if is_stop and len(pending) > 1:
                    next_line = [pending.pop()]
                while len(pending) > 1 and pending[-1][2] and pending[-1][2] in openers:
                    next_line.insert(0, pending.pop())
                if pending:
                    rows.append(joined(pending))
                pending = next_line
                if blank:
                    continue
            pending.append(token)
        if pending:
            rows.append(joined(pending))
        return rows


def tinted(box, color):
    def paint(canvas, x, y):
        canvas.saveState()
        canvas.setFillColor(color)
        canvas.setStrokeColor(color)
        box.paint(canvas, x, y)
        canvas.restoreState()

    return Box(box.width, box.up, box.down, paint)


def paint_box(canvas, box, x, y, color):
    canvas.setFillColor(color)
    canvas.setStrokeColor(color)
    box.paint(canvas, x, y)
