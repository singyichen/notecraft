import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    Flowable,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from text_layout import TextLayout, paint_box

SOURCE = Path(__file__).parent / 'data' / 'sop.md'
TITLE = '電子學期末小抄｜考場 SOP 與試做評估'

TEAL = colors.HexColor('#126467')
TITLE_COLOR = colors.HexColor('#143942')
BODY_COLOR = colors.HexColor('#1B3046')
GREEN_WASH = colors.HexColor('#EDF6F5')
BORDER_COLOR = colors.HexColor('#D2E2E4')
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 49.5
USABLE_WIDTH = PAGE_WIDTH - 2 * MARGIN - 12


class RichText(Flowable):
    """Wrapped text with KaTeX formulas, and an optional hanging number."""

    def __init__(self, layout, value, size, leading, after=0, indent=0, marker='',
                 font='Text', color=BODY_COLOR):
        super().__init__()
        self.layout, self.value, self.size, self.leading = layout, value, size, leading
        self.after, self.indent, self.marker = after, indent, marker
        self.font, self.color = font, color

    def wrap(self, available_width, available_height):
        self.rows = self.layout.wrap(self.value, available_width - self.indent, self.size, self.font)
        self.heights = [max(self.leading, row.up + row.down + 2) for row in self.rows]
        self.width, self.height = available_width, sum(self.heights)
        return self.width, self.height

    def getSpaceAfter(self):
        return self.after

    def draw(self):
        top = self.height
        for index, (row, height) in enumerate(zip(self.rows, self.heights)):
            # 一般行固定基線；算式較高的行才往下讓位。
            baseline = top - max((height - self.size) / 2 + self.size * .84, row.up + 1)
            if index == 0 and self.marker:
                self.canv.setFillColor(TEAL)
                self.canv.setFont('Strong', self.size)
                self.canv.drawString(0, baseline, self.marker)
            paint_box(self.canv, row, self.indent, baseline, self.color)
            top -= height


class Equation(Flowable):
    def __init__(self, layout, formula, size, indent):
        super().__init__()
        self.box = layout.math(formula, size, True)
        self.indent = indent

    def wrap(self, available_width, available_height):
        if self.indent + self.box.width > available_width:
            raise ValueError('SOP equation is wider than the page')
        self.width, self.height = available_width, self.box.up + self.box.down + 7
        return self.width, self.height

    def draw(self):
        paint_box(self.canv, self.box, self.indent, self.box.down + 3.5, TITLE_COLOR)


def make_table(layout, lines, compact):
    size, leading = (9.3, 13.0) if compact else (10.3, 15.6)
    shares = [0.13, 0.30, 0.57] if compact else [0.22, 0.25, 0.53]
    values = []
    for index, line in enumerate(lines):
        if index == 1:
            if not re.fullmatch(r'[\s|\-:]+', line):
                raise ValueError('Expected a Markdown separator after the SOP table heading')
            continue
        columns = [item.strip() for item in line.strip().strip('|').split('|')]
        if len(columns) != 3:
            raise ValueError(f'Expected three SOP table columns, got {len(columns)}')
        values.append([
            RichText(layout, cell, size, leading,
                     font='Strong' if index == 0 or col == 0 else 'Text',
                     color=colors.white if index == 0 else BODY_COLOR)
            for col, cell in enumerate(columns)
        ])
    pad = 3.6 if compact else 10.2
    table = Table(values, colWidths=[USABLE_WIDTH * share for share in shares], repeatRows=1, hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#17535D')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F3F8F8')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), pad),
        ('BOTTOMPADDING', (0, 0), (-1, -1), pad),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('LINEBELOW', (0, 1), (-1, -1), 0.45, BORDER_COLOR),
    ]))
    return table


def story(layout, sections: list[str]) -> list[Flowable]:
    flowables = []
    for index, section in enumerate(sections):
        compact = index == 2
        size, leading = (10.0, 14.6) if compact else (11.15, 17.9)

        def paragraph(value, after, **options):
            return RichText(layout, value, size, leading, after=after, **options)

        for block in section.strip().split('\n\n'):
            if block.startswith('# '):
                flowables.append(RichText(layout, block[2:], 24.2, 29.5, after=13,
                                          font='Strong', color=TITLE_COLOR))
            elif block.startswith('## '):
                if flowables and not isinstance(flowables[-1], PageBreak):
                    flowables.append(Spacer(1, 8 if compact else 10))
                flowables.append(RichText(layout, block[3:], 15.1 if compact else 17, 21, after=8,
                                          font='Strong', color=TITLE_COLOR))
            elif block.startswith('|'):
                flowables.extend([make_table(layout, block.splitlines(), compact), Spacer(1, 3.5)])
            elif re.match(r'^\d+\. ', block):
                for line in block.splitlines():
                    numbered = re.match(r'^(\d+\.) (.+)$', line)
                    if line.startswith('$$'):
                        flowables.append(Equation(layout, line.strip('$'), 11, 18))
                    elif numbered:
                        flowables.append(paragraph(numbered[2], 0 if compact else 12,
                                                   indent=16, marker=numbered[1]))
                    else:
                        flowables.append(paragraph(line, 0, indent=16))
                    if compact and not line.startswith('$$') and not numbered:
                        flowables.append(Spacer(1, 4))
            elif index == 0 and block.startswith('**'):
                callout = Table([[paragraph(block, 0)]], colWidths=[USABLE_WIDTH])
                callout.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, -1), GREEN_WASH),
                    ('TOPPADDING', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                    ('LEFTPADDING', (0, 0), (-1, -1), 13),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 13),
                    ('LINEBEFORE', (0, 0), (-1, -1), 2.2, TEAL),
                ]))
                flowables.extend([callout, Spacer(1, 11)])
            else:
                flowables.append(paragraph(block, 7))
        if index < len(sections) - 1:
            flowables.append(PageBreak())
    return flowables


def furniture(canvas, doc):
    canvas.saveState()
    left = MARGIN + 6
    right = PAGE_WIDTH - left
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(2)
    canvas.line(left, PAGE_HEIGHT - 36, left + 43, PAGE_HEIGHT - 36)
    if doc.page > 1:
        canvas.setFillColor(colors.HexColor('#355C68'))
        canvas.setFont('Strong', 8.4)
        canvas.drawString(left + 56, PAGE_HEIGHT - 39, '電子學期末小抄使用 SOP 與試做評估')
    canvas.setStrokeColor(BORDER_COLOR)
    canvas.setLineWidth(0.7)
    canvas.line(left, 42, right, 42)
    canvas.setFillColor(colors.HexColor('#496674'))
    canvas.setFont('Text', 8.5)
    canvas.drawString(left, 26, '電子學實作期末複習')
    canvas.drawRightString(right, 26, f'{doc.page} / 3')
    canvas.restoreState()


def build_sop(output_path: Path, math_markup: dict[str, str]) -> None:
    source = SOURCE.read_text(encoding='utf-8')
    sections = re.split(r'(?=^## (?:我實際怎麼查小抄|小抄證據與需補推的題目)$)', source, flags=re.M)
    if len(sections) != 3:
        raise ValueError('Expected one SOP section, one example section, and one evaluation section')

    layout = TextLayout(math_markup, strong_color=TITLE_COLOR, keyword_color=TEAL)
    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=48,
        bottomMargin=54,
        title=TITLE,
        lang='zh-Hant',
    )
    document.build(story(layout, sections), onFirstPage=furniture, onLaterPages=furniture)
