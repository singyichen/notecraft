from collections import defaultdict
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Callable
import json

from PIL import Image
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.generic import RectangleObject
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from drawings import make_bode
from mathboxes import glyphs, relation_anchor
from text_layout import TextLayout, paint_box

RASTER_WIDTH = 909
RASTER_HEIGHT = 1287
W, H = A4
M = 33
CONTENT = W - 2 * M
RAIL_WIDTH = 125
QUESTION_WIDTH = CONTENT - RAIL_WIDTH - 15
GUTTER = 17
TOP = H - 62
BOTTOM = 35
INK = colors.HexColor('#14314D')
GRAY = colors.HexColor('#50687C')
RULE = colors.HexColor('#CDDDE2')
SOFT = colors.HexColor('#EFF6F7')
GIVEN = colors.HexColor('#096D70')
SEEK = colors.HexColor('#AE4C13')
LECTURE_EXAMPLES = ('6-6', '8-3', '8-4', '4-5', '4-6', '4-7', '4-10', '4-11', '12-37', '12-38',
                    '12-1', '12-3', '12-4', '12-5', '12-7', '12-8', '12-9', '12-10', '12-11', '12-15', '12-16',
                    '12-17', '12-18', '12-19', '12-20', '12-34', '12-35', '12-36', '12-42', '12-43',
                    '2-19', '2-21', '3-18', '3-27', '3-28', '3-31', '3-33', '4-3', '4-8', '4-13', '4-14', '4-16')
NOTE_IMAGES = Path(__file__).resolve().parents[2] / 'public/note-images'


def question_name(exam, index):
    if exam == 'mock':
        return f'模擬 {chr(65 + index // 5)}{index % 5 + 1}'
    return f'講義例題 {LECTURE_EXAMPLES[index]}'


@dataclass
class Line:
    height: float
    draw: Callable
    kind: str = ''


@dataclass
class Placement:
    question_scale: float
    question_height: float
    crop: tuple
    prompt_x: float
    column_width: float
    columns: list
    extras: list
    summary: Line
    body_size: float


def paint(canvas, box, x, y, color=INK):
    paint_box(canvas, box, x, y, color)


def text(layout, text, width, size, indent=0, gap=2, color=INK, font='Text', kind=''):
    rows = layout.wrap(text, width - indent, size, font)
    heights = [max(size * 1.40, row.up + row.down + size * .21) for row in rows]

    def draw(canvas, x, y):
        for row, height in zip(rows, heights):
            baseline = y - row.up - (height - row.up - row.down) / 2
            paint(canvas, row, x + indent, baseline, color)
            y -= height

    return Line(sum(heights) + gap, draw, kind)


def formula_group(layout, formulas, width, size, indent):
    boxes = [layout.math(formula, size, True) for formula in formulas]
    anchors = [relation_anchor(layout.markup(formula, True), size) for formula in formulas]
    positions = [anchor for formula, anchor in zip(formulas, anchors)
                 if anchor is not None and not formula.startswith('=')]
    shared = max(positions, default=0)
    if positions and shared - min(positions) > size * 1.30:
        shared = min(positions)
    lines = []
    hang = 0  # 上一行關係符號的位置，供「= …」這類接續行對齊
    for i, (formula, box, anchor) in enumerate(zip(formulas, boxes, anchors)):
        if i and formula.startswith('='):
            dx = hang
        else:
            dx = max(0, shared - anchor) if anchor is not None else 0
            hang = dx + (anchor or 0)
        dx = min(dx, max(0, width - indent - box.width))
        scale = min(1, (width - indent - dx) / box.width) if box.width else 1
        height = max(size * 1.20, (box.up + box.down) * scale + 2.5)

        def draw(canvas, x, top, box=box, dx=dx, scale=scale, height=height):
            baseline = top - box.up * scale - (height - (box.up + box.down) * scale) / 2
            canvas.saveState()
            canvas.translate(x + indent + dx, baseline)
            canvas.scale(scale, scale)
            paint(canvas, box, 0, 0)
            canvas.restoreState()

        lines.append(Line(height, draw, 'math_start' if i == 0 else 'math'))
    return lines


def spacer(height):
    return Line(height, lambda canvas, x, y: None, 'gap')


def transcribe(layout, question, width, size):
    rows = []
    for part in question['parts']:
        rows.append(text(layout, part['label'], width, size * 1.06, gap=1, color=GIVEN, font='Strong', kind='part'))
        for step in part['steps']:
            if step.get('note'):
                rows.append(text(layout, step['note'], width, size, indent=5, gap=1,
                                 kind='note_with_math' if step.get('math') else 'note'))
            if step.get('math'):
                rows.extend(formula_group(layout, step['math'], width, size * 1.13, 9))
        rows.append(spacer(3.6))
    return rows[:-1] if rows else rows


def trim(rows):
    while rows and rows[0].kind == 'gap':
        rows = rows[1:]
    while rows and rows[-1].kind == 'gap':
        rows = rows[:-1]
    return rows


def row_height(rows):
    return sum(row.height for row in rows)


def choose_cut(rows):
    cuts = []
    for index in range(2, len(rows) - 1):
        if rows[index - 1].kind in ('part', 'note_with_math'):
            continue
        left, right = trim(rows[:index]), trim(rows[index:])
        if not left or not right:
            continue
        continuation = right[0].kind != 'part'
        h1, h2 = row_height(left), row_height(right) + (11 if continuation else 0)
        cost = max(h1, h2) + (16 if continuation else 0) + abs(h1 - h2) * .035
        cuts.append((cost, left, right, continuation, max(h1, h2)))
    return min(cuts, key=lambda record: record[0])[1:] if cuts else None


def summary(layout, question, size):
    inner = text(layout, '答　' + question['answer'], CONTENT - 20, size * .97, gap=0, color=GIVEN, font='Strong')
    english = text(layout, question['answer_en'], CONTENT - 20, size * .97, gap=0, font='Roman')
    height = inner.height + english.height + 12

    def draw(canvas, x, y):
        canvas.setFillColor(SOFT)
        canvas.roundRect(x, y - height, CONTENT, height, 4, fill=1, stroke=0)
        inner.draw(canvas, x + 10, y - 5.5)
        english.draw(canvas, x + 10, y - 6.5 - inner.height)

    return Line(height, draw)


def extra_for(layout, exam, index, question, d1_diagram, compact=False):
    if exam == 'mock' and index == 15:
        image_height = 130 if compact else 145

        def draw(canvas, x, top):
            canvas.drawImage(d1_diagram, x, top - image_height, width=CONTENT, height=image_height,
                             preserveAspectRatio=True, anchor='c', mask='auto')

        return 'before', Line(image_height + 4, draw)
    if exam == 'lecture' and index == 9:
        chart_height = 112 if compact else 128
        figure_labels = {name: layout.wrap(value, 120, 8.2)[0]
                         for name, value in question['figure_labels'].items()}

        def draw(canvas, x, top):
            make_bode(canvas, x, top - chart_height, CONTENT, chart_height, figure_labels)

        return 'after', Line(chart_height + 8, draw)
    if figure := question.get('figure'):
        left, upper, crop_width, crop_height = figure['crop']
        with Image.open(NOTE_IMAGES / figure['src']) as source:
            picture = ImageReader(source.convert('RGB').crop((left, upper, left + crop_width, upper + crop_height)))
        figure_height = figure['height'] * (.85 if compact else 1)

        def draw(canvas, x, top):
            canvas.drawImage(picture, x, top - figure_height, width=CONTENT, height=figure_height,
                             preserveAspectRatio=True, anchor='c')

        return 'after', Line(figure_height + 8, draw)
    return None


def detected_crop(exam, index, raster_path, marks):
    with Image.open(raster_path) as raster:
        image = raster.convert('L')
    if image.size != (RASTER_WIDTH, RASTER_HEIGHT):
        image = image.resize((RASTER_WIDTH, RASTER_HEIGHT), Image.Resampling.BILINEAR)
    first_page_of_section = (exam == 'mock' and index % 5 == 0) or (exam == 'lecture' and index == 0)
    beginning = 145 if first_page_of_section else 53
    region = image.crop((35, beginning, RASTER_WIDTH - 30, round(RASTER_HEIGHT * .923)))
    bounds = region.point(lambda value: 255 if value < 155 else 0).getbbox()
    if bounds is None:
        raise ValueError(f'Unable to locate the prompt for {question_name(exam, index)}')
    x0, y0, x1, y1 = (bounds[0] + 35, bounds[1] + beginning, bounds[2] + 35, bounds[3] + beginning)
    for mark in marks:
        for a, b, c, d in mark['rects']:
            x0, y0, x1, y1 = min(a, x0), min(b, y0), max(c, x1), max(d, y1)
    return max(24, x0 - 24), max(39, y0 - 11), min(RASTER_WIDTH - 23, x1 + 23), min(RASTER_HEIGHT * .92, y1 + 12)


def rail_list(marks):
    result = []
    counters = defaultdict(int)
    for mark in marks:
        counters[mark['kind']] += 1
        result.append({**mark, 'number': counters[mark['kind']]})
    return result


def rail_lines(layout, marks):
    rows = []
    for kind, label, color in [('given', '已知', GIVEN), ('seek', '所求', SEEK)]:
        selected = [mark for mark in marks if mark['kind'] == kind]
        if not selected:
            continue
        rows.append(text(layout, label, RAIL_WIDTH, 9.75, gap=4, color=color, font='Strong'))
        for mark in selected:
            desc = text(layout, mark['label'], RAIL_WIDTH - 18, 8.25, gap=2.5, color=INK)

            def draw(canvas, x, y, mark=mark, desc=desc, color=color):
                badge(canvas, x + 5.4, y - 5.7, mark['number'], color, 5.15)
                desc.draw(canvas, x + 15, y)

            rows.append(Line(desc.height, draw))
        rows.append(spacer(3))
    return rows


def place(layout, exam, index, raw_page, raster_path, marks, question, d1_diagram):
    full_width, full_height = float(raw_page.mediabox.width), float(raw_page.mediabox.height)
    x0, y0, x1, y1 = detected_crop(exam, index, raster_path, marks)
    source_width = (x1 - x0) * full_width / RASTER_WIDTH
    source_height = (y1 - y0) * full_height / RASTER_HEIGHT
    max_scale = min(1.02, QUESTION_WIDTH / source_width)
    rail_height = row_height(rail_lines(layout, marks)) + 1
    best = None
    min_scale = .56
    scales = [max_scale - i * .025 for i in range(18) if max_scale - i * .025 >= min_scale]
    if not scales:
        scales = [max_scale]
    for size in (10.5, 10.1, 9.7, 9.35, 9.05, 8.7):
        answer = summary(layout, question, size)
        for mode in (1, 2):
            column_width = CONTENT if mode == 1 else (CONTENT - GUTTER) / 2
            rows = transcribe(layout, question, column_width, size)
            if mode == 1:
                columns = [(rows, False)]
                table_height = row_height(rows)
            else:
                cut = choose_cut(rows)
                if cut is None:
                    continue
                first, last, continuation, table_height = cut
                columns = [(first, False), (last, continuation)]
            for compact in (False, True):
                diagram = extra_for(layout, exam, index, question, d1_diagram, compact=compact)
                extras = [diagram] if diagram else []
                for scale in scales:
                    question_height = max(source_height * scale, rail_height)
                    estimate = TOP - question_height - 37 - row_height([item for _, item in extras]) - table_height - answer.height
                    if estimate < BOTTOM + 2:
                        continue
                    score = size * 5 + scale * 22 - .65 * (mode - 1) - .37 * compact
                    if best is None or score > best[0]:
                        best = (score, Placement(scale, question_height, (x0, y0, x1, y1), M,
                                                 column_width, columns, extras, answer, size))
                    break
    if best is None:
        raise ValueError(f'No single-page layout for {question_name(exam, index)}')
    return best[1]


def badge(canvas, x, y, number, color, radius=5.55):
    canvas.setFillColor(color)
    canvas.circle(x, y, radius, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont('Strong', radius * 1.28)
    canvas.drawCentredString(x, y - radius * .44, str(number))


def ink_map(raster_path):
    """題面墨跡（深色像素）遮罩，尺寸與 rects 的座標系相同。"""
    with Image.open(raster_path) as raster:
        image = raster.convert('L')
    if image.size != (RASTER_WIDTH, RASTER_HEIGHT):
        image = image.resize((RASTER_WIDTH, RASTER_HEIGHT), Image.Resampling.BILINEAR)
    return image.point(lambda value: 1 if value < 170 else 0)


def marker_position(rects, every_rect, ink, used, allowed, radius):
    """沿著框的外緣找編號位置，以「不蓋到任何墨跡」為第一優先，不再需要引線。"""
    left, top, right, bottom = allowed
    reach = radius + 1.5  # 多留一點空隙，避免貼著字
    span = range(-int(reach), int(reach) + 1)
    disk = [(i, j) for i in span for j in span if i * i + j * j <= reach * reach]

    def cost(cx, cy, preference):
        px, py = round(cx), round(cy)
        if not (left + radius <= cx <= right - radius and top + radius <= cy <= bottom - radius):
            return 1e6
        covered = sum(ink.getpixel((px + i, py + j)) for i, j in disk)
        crowded = sum(max(0, 2 * radius + 2 - ((cx - x) ** 2 + (cy - y) ** 2) ** .5) for x, y in used)
        framed = sum(a - radius * .3 < cx < c + radius * .3 and b - radius * .3 < cy < d + radius * .3
                     for a, b, c, d in every_rect)
        return 4 * covered + 60 * crowded + 6 * framed + preference

    candidates = []
    for order, (a, b, c, d) in enumerate(rects):
        base = order * 9
        gap = radius + 2
        for cy in ((b + d) / 2, b + 4, d - 4):
            candidates += [(c + gap, cy, base), (a - gap, cy, base + 1)]
        for lift in (gap, radius * .75, radius * .5):
            x = a + radius
            while x <= c - radius:
                drift = min(x - a, c - x) / 40
                candidates += [(x, b - lift, base + 2 + drift), (x, d + lift, base + 3 + drift)]
                x += 2
    best = min(candidates, key=lambda item: cost(*item))
    covered = sum(ink.getpixel((round(best[0]) + i, round(best[1]) + j)) for i, j in disk)
    return best[0], best[1], covered


def annotate(canvas, marks, ink, plan, page_width, page_height):
    x0, y0, x1, y1 = plan.crop
    dx = plan.question_scale * page_width / RASTER_WIDTH
    dy = plan.question_scale * page_height / RASTER_HEIGHT

    def to_pdf(rect):
        a, b, c, d = rect
        return plan.prompt_x + dx*(a-x0), TOP - dy*(d-y0), plan.prompt_x + dx*(c-x0), TOP - dy*(b-y0)

    every_rect = [rect for mark in marks for rect in mark['rects']]
    allowed = (x0 - 6/dx, y0 - 4/dy, x0 + (QUESTION_WIDTH + 4)/dx, y1)
    used = []
    badges = []
    for mark in marks:
        color = GIVEN if mark['kind'] == 'given' else SEEK
        canvas.saveState()
        canvas.setFillColor(color)
        canvas.setFillAlpha(.065)
        canvas.setStrokeColor(color)
        canvas.setStrokeAlpha(.94)
        canvas.setLineWidth(.68)
        if mark['kind'] == 'seek':
            canvas.setDash(2, 1.4)
        for a, b, c, d in map(to_pdf, mark['rects']):
            canvas.roundRect(a, b, c-a, d-b, min(2.1, (d-b)*.25), fill=1, stroke=1)
        canvas.restoreState()
        for radius in (4.6, 4.1, 3.6):  # 行間太窄時改用小一號的編號
            cx, cy, covered = marker_position(mark['rects'], every_rect, ink, used, allowed, radius/dx)
            if not covered:
                break
        used.append((cx, cy))
        badges.append((plan.prompt_x + dx*(cx-x0), TOP - dy*(cy-y0), mark['number'], color, radius))
    for x, y, number, color, radius in badges:
        badge(canvas, x, y, number, color, radius)


def heading(canvas, exam, index, question):
    canvas.setStrokeColor(GIVEN)
    canvas.setLineWidth(2)
    canvas.line(M, H-31, M+18, H-31)
    paint(canvas, glyphs(question_name(exam, index), 'Strong', 9.8), M+26, H-34, GIVEN)
    title = glyphs(question['title'], 'Strong', 16.7)
    paint(canvas, title, M+108, H-36, INK)
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(.6)
    canvas.line(M, H-47, W-M, H-47)


def render_page(layout, raw_page, exam, index, q, raster_path, d1_diagram):
    marks = rail_list(q['annotations'])
    placement = place(layout, exam, index, raw_page, raster_path, marks, q, d1_diagram)
    packet = BytesIO()
    canvas = Canvas(packet, pagesize=A4, pageCompression=1)
    heading(canvas, exam, index, q)
    page_width, page_height = float(raw_page.mediabox.width), float(raw_page.mediabox.height)
    annotate(canvas, marks, ink_map(raster_path), placement, page_width, page_height)

    rail_x = M + QUESTION_WIDTH + 15
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(.55)
    canvas.line(rail_x-8, TOP-1, rail_x-8, TOP-placement.question_height)
    y = TOP-2
    for line in rail_lines(layout, marks):
        line.draw(canvas, rail_x, y)
        y -= line.height

    y = TOP-placement.question_height-9
    canvas.setStrokeColor(RULE)
    canvas.line(M, y, W-M, y)
    y -= 16
    paint(canvas, glyphs('分步作答', 'Strong', 11.2), M, y, GIVEN)
    if q.get('source'):
        ref = q['source'] if isinstance(q['source'], str) else '、'.join(q['source'])
        slide = f'講義　{q["slide"]}　｜　' if q.get('slide') else ''
        reference = layout.wrap(slide + '小抄　' + ref, CONTENT - 59, 7.5)
        if len(reference) > 1:
            raise ValueError(f'Reference line too long for {question_name(exam, index)}')
        paint(canvas, reference[0], M+59, y+.75, GRAY)
    y -= 11

    for where, line in placement.extras:
        if where == 'before':
            line.draw(canvas, M, y)
            y -= line.height

    min_y = y
    for colindex, (rows, continued) in enumerate(placement.columns):
        x = M + colindex*(placement.column_width+GUTTER)
        column_y = y
        if continued:
            label = text(layout, '接續左欄', placement.column_width, 7.6, color=GRAY, gap=0)
            label.draw(canvas, x, column_y)
            column_y -= 11
        for row in rows:
            row.draw(canvas, x, column_y)
            column_y -= row.height
        min_y = min(min_y, column_y)
    if len(placement.columns) == 2:
        x = M+placement.column_width+GUTTER/2
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(.5)
        canvas.line(x, y, x, min_y+2)

    y = min_y-5
    for where, line in placement.extras:
        if where == 'after':
            line.draw(canvas, M, y)
            y -= line.height
    placement.summary.draw(canvas, M, y)
    y -= placement.summary.height
    if y < BOTTOM-10:
        raise ValueError(f'Actual overflow for {question_name(exam, index)}: {y}')
    footer = glyphs(f'{index+1} / {20 if exam == "mock" else len(LECTURE_EXAMPLES)}', 'Text', 8.2)
    paint(canvas, footer, W-M-footer.width, 19, GRAY)
    canvas.showPage()
    canvas.save()

    page = PdfReader(packet).pages[0]
    x0,y0,x1,y1 = placement.crop
    source_left = x0 * page_width / RASTER_WIDTH
    source_right = x1 * page_width / RASTER_WIDTH
    source_top = page_height - y0 * page_height / RASTER_HEIGHT
    source_bottom = page_height - y1 * page_height / RASTER_HEIGHT
    raw_page.cropbox = RectangleObject((source_left, source_bottom, source_right, source_top))
    scale = placement.question_scale
    transform = Transformation().scale(scale,scale).translate(placement.prompt_x-scale*source_left,
                                                               TOP-scale*source_top)
    page.merge_transformed_page(raw_page, transform, over=False)
    print(question_name(exam, index), 'q scale', round(scale,2), 'solution pt', placement.body_size,
          'cols', len(placement.columns), 'bottom', round(y,1), 'marks', len(marks), flush=True)
    return page


def build_workbook(exam, source_path, data_path, math_markup, raster_prefix, output_path, d1_diagram_path=None):
    questions = json.loads(data_path.read_text(encoding='utf-8'))
    document = PdfReader(source_path)
    expected = 20 if exam == 'mock' else len(LECTURE_EXAMPLES)
    if not (len(questions) == len(document.pages) == expected):
        raise ValueError(f'{source_path.name} and its JSON must both contain {expected} questions')
    layout = TextLayout(math_markup)
    d1_diagram = ImageReader(str(d1_diagram_path)) if d1_diagram_path else None
    if exam == 'mock' and d1_diagram is None:
        raise ValueError('Mock paper D1 requires the circuit diagram')

    writer = PdfWriter()
    writer.add_metadata({'/Title': output_path.stem, '/Lang': 'zh-Hant'})
    page_digits = len(str(expected))
    for index, (source_page, question) in enumerate(zip(document.pages, questions)):
        label = question_name(exam, index)
        marks = question['annotations']
        if {mark['kind'] for mark in marks} != {'given', 'seek'}:
            raise ValueError(f'{label} requires both given and seek annotations')
        for mark in marks:
            if not mark['label'] or not mark['rects'] or not all(
                0 <= x0 < x1 <= RASTER_WIDTH and 0 <= y0 < y1 <= RASTER_HEIGHT
                for x0, y0, x1, y1 in mark['rects']
            ):
                raise ValueError(f'Invalid annotation in {label}: {mark}')
        raster_path = raster_prefix.with_name(f'{raster_prefix.name}-{index + 1:0{page_digits}d}.png')
        page = render_page(layout, source_page, exam, index, question, raster_path, d1_diagram)
        writer.add_page(page)
        writer.add_outline_item(f'{label}　{question["title"]}', index)
    with output_path.open('wb') as stream:
        writer.write(stream)
