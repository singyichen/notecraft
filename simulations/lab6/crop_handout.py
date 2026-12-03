#!/usr/bin/env python3
"""從 App_Lab6.pdf 截出筆記要用的圖到 public/note-images/ec-week13-handout/。

用法：cd simulations/lab6 && ../lab1/.venv/bin/python crop_handout.py
裁切框以 200 dpi（2667×1500）為基準。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.normpath(os.path.join(
    HERE, '..', '..', 'src', 'content', 'notes', '_references',
    '電子學實作系列', '第十二週', 'App_Lab6.pdf'))
OUT = os.path.normpath(os.path.join(
    HERE, '..', '..', 'public', 'note-images', 'ec-week13-handout'))

DPI = 200

CROPS = [
    ('lab6-feedback-loop', 5, (480, 500, 1680, 1040)),       # 第 5 頁：回授方塊圖
    ('lab6-barkhausen-gain', 6, (250, 650, 2330, 1070)),     # 第 6 頁：|Aβ|>1 長大、<1 衰減
    ('lab6-barkhausen-phase', 7, (750, 690, 1920, 1400)),    # 第 7 頁：0° 建設性、180° 破壞性
    ('lab6-principle-blocks', 8, (1590, 20, 2600, 1375)),    # 第 8 頁：CE 放大器方塊＋RC 階梯
    ('lab6-schematic', 9, (1790, 170, 2625, 820)),           # 第 9 頁：完整電路圖
    ('lab6-rc-stage', 10, (1765, 195, 2620, 1150)),          # 第 10 頁：RC 階梯＋相位換算式
]


def render(page: int, tmp: str) -> Image.Image:
    prefix = os.path.join(tmp, f'p{page}')
    subprocess.run(['pdftoppm', '-png', '-r', str(DPI), '-f', str(page), '-l', str(page),
                    PDF, prefix], check=True)
    hits = [f for f in os.listdir(tmp) if f.startswith(f'p{page}-') and f.endswith('.png')]
    return Image.open(os.path.join(tmp, hits[0])).convert('RGB')


def main() -> int:
    if not os.path.exists(PDF):
        print(f'找不到講義：{PDF}', file=sys.stderr)
        return 1
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cache: dict[int, Image.Image] = {}
        for name, page, box in CROPS:
            if page not in cache:
                cache[page] = render(page, tmp)
            im = cache[page]
            if im.size != (2667, 1500):
                raise RuntimeError(f'第 {page} 頁算出 {im.size}，裁切框是照 (2667, 1500) 訂的')
            path = os.path.join(OUT, f'{name}.png')
            im.crop(box).save(path)
            print('寫出', os.path.relpath(path, os.path.join(HERE, '..', '..')), im.crop(box).size)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
