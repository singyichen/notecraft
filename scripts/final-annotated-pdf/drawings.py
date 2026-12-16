"""Draw the circuit illustration and Bode plot for the annotated workbooks."""

import math
from pathlib import Path
import subprocess

from PIL import Image
from reportlab.lib import colors


def build_d1_diagram(work_dir: Path) -> Path:
    """Rasterize the source SVGs and arrange them in the D1 answer panel."""
    rasterizer = Path(__file__).with_name("render-diagram.mjs")
    subprocess.run(["node", str(rasterizer), str(work_dir)], check=True)
    with (
        Image.open(work_dir / "d1-symbols.png") as symbols,
        Image.open(work_dir / "d1-amplifier.png") as amplifier,
    ):
        width = 2400
        gap = 30
        symbols_height = round(symbols.height / symbols.width * width)
        amplifier_width = round(width * 0.87)
        amplifier_height = round(amplifier.height / amplifier.width * amplifier_width)
        panel = Image.new("RGBA", (width, symbols_height + gap + amplifier_height))
        panel.paste(
            symbols.resize((width, symbols_height), Image.Resampling.LANCZOS),
            (0, 0),
        )
        panel.paste(
            amplifier.resize(
                (amplifier_width, amplifier_height), Image.Resampling.LANCZOS
            ),
            ((width - amplifier_width) // 2, symbols_height + gap),
        )
        output = work_dir / "D1.png"
        panel.save(output)
    return output


def make_bode(canvas, x, y, width, height, labels):
    """Example 12-38 的迴路波德圖：左振幅、右相位，以臨界值 gmRD = 2 為例。

    labels：dc／wp／wpx／w／mag／ph 六個已排版的數學標籤。
    """
    accent = colors.HexColor("#135A96")
    ink = colors.HexColor("#35506B")
    rule = colors.HexColor("#C6D9E8")
    mark = colors.HexColor("#AE4C13")

    def line(x1, y1, x2, y2, stroke=rule, thickness=0.55, dash=None):
        canvas.saveState()
        canvas.setStrokeColor(stroke)
        canvas.setLineWidth(thickness)
        if dash:
            canvas.setDash(*dash)
        canvas.line(x1, y1, x2, y2)
        canvas.restoreState()

    def math_label(name, label_x, label_y, align="left", color=ink):
        box = labels[name]
        shift = {"left": 0, "center": box.width / 2, "right": box.width}[align]
        canvas.setFillColor(color)
        canvas.setStrokeColor(color)
        box.paint(canvas, label_x - shift, label_y)

    def words(label_x, label_y, value, align="left", color=ink, size=7.6):
        canvas.setFillColor(color)
        canvas.setFont("Roman", size)
        {"left": canvas.drawString, "center": canvas.drawCentredString,
         "right": canvas.drawRightString}[align](label_x, label_y, value)

    canvas.setFillColor(colors.HexColor("#F2F6FA"))
    canvas.roundRect(x, y, width, height, 5, fill=1, stroke=0)
    low, high = -1.0, 1.0  # log10(ω/ωp)
    crossover = math.log10(math.sqrt(3))
    half = width / 2
    bottom, top = y + 21, y + height - 18

    def panel(panel_x, name, minimum, maximum, value_at):
        left, right = panel_x + 46, panel_x + half - 24

        def px(log_frequency):
            return left + (right - left) * (log_frequency - low) / (high - low)

        def py(value):
            return bottom + (top - bottom) * (value - minimum) / (maximum - minimum)

        line(left, bottom, left, top + 5, ink, 0.8)
        line(left, bottom, right + 8, bottom, ink, 0.8)
        math_label(name, left, top + 9, "center")
        math_label("w", right + 11, bottom - 2.5)
        line(px(0), bottom, px(0), py(value_at(0)), rule, 0.7, (2, 2))
        line(px(crossover), bottom, px(crossover), top, mark, 0.7, (2, 2))
        math_label("wp", px(0), bottom - 11, "center")
        math_label("wpx", px(crossover) + 4, bottom - 11, "center", mark)
        canvas.setStrokeColor(accent)
        canvas.setLineWidth(1.4)
        path = canvas.beginPath()
        for step in range(161):
            at = low + (high - low) * step / 160
            (path.moveTo if step == 0 else path.lineTo)(px(at), py(value_at(at)))
        canvas.drawPath(path)
        canvas.setFillColor(mark)
        canvas.circle(px(crossover), py(value_at(crossover)), 2.1, fill=1, stroke=0)
        return left, right, px, py

    dc = 20 * math.log10(8)  # (gmRD)^3 = 8，臨界情形
    gain = lambda at: dc - 30 * math.log10(1 + 10 ** (2 * at))
    phase = lambda at: -3 * math.degrees(math.atan(10 ** at))

    left, right, px, py = panel(x, "mag", -44, 24, gain)
    line(left, py(0), right, py(0), ink, 0.55, (2, 2))
    words(left - 5, py(0) - 2.5, "0 dB", "right")
    math_label("dc", left - 4, py(dc) - 2.5, "right")
    words(px(0.72) + 5, py(gain(0.72)) + 1, "−60 dB/dec", color=accent)

    left, right, px, py = panel(x + half, "ph", -290, 12, phase)
    for degrees in (0, -135, -180, -270):
        line(left - 2.5, py(degrees), left, py(degrees), ink, 0.7)
        words(left - 5, py(degrees) - 2.5, f"{degrees}°".replace("-", "−"), "right")
    line(left, py(-135), px(0), py(-135), rule, 0.7, (2, 2))
    line(left, py(-180), px(crossover), py(-180), mark, 0.7, (2, 2))
    line(left, py(-270), right, py(-270), rule, 0.7, (2, 2))
    words(x + width - 10, y + height - 11, "drawn for the critical case: DC gain = 8", "right", size=7)
