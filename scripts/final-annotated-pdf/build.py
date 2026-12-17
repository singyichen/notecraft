"""Rebuild the two annotated finals and the A4 cheatsheet study guide."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
REFERENCES = HERE.parents[1] / 'src/content/notes/_references/電子學實作系列'
DATA = HERE / 'data'

SOURCES = {
    'mock': '電子學期末模擬卷空白作答卷.pdf',
    'lecture': '電子學期末講義例題空白作答卷.pdf',
}
OUTPUTS = {
    'mock': ('電子學期末模擬卷 A–D｜題解同頁標註版.pdf', 20),
    'lecture': ('電子學期末講義例題｜題解同頁標註版.pdf', 30),
    'sop': ('電子學期末小抄｜考場 SOP 與試做評估.pdf', 3),
}


def prepare(selected, staging):
    exams = [kind for kind in selected if kind in SOURCES]
    for tool in ('node', 'pdftoppm') if exams else ('node',):
        if not shutil.which(tool):
            raise FileNotFoundError(f'Missing command on PATH: {tool}. See {HERE / "README.md"}')
    for exam in exams:
        source = REFERENCES / SOURCES[exam]
        if not source.is_file():
            raise FileNotFoundError(f'Missing question PDF: {source}')
    math_path = staging / 'mathml.json'
    subprocess.run(
        ['node', HERE / 'typeset.mjs', math_path, *(DATA / ('sop.md' if kind == 'sop' else f'{kind}.json') for kind in selected)],
        check=True,
    )
    return json.loads(math_path.read_text(encoding='utf-8'))


def render_exam(exam, staging, math_markup, output_path):
    from drawings import build_d1_diagram
    from workbook import build_workbook

    source = REFERENCES / SOURCES[exam]
    raster_prefix = staging / exam
    subprocess.run(['pdftoppm', '-r', '110', '-png', source, raster_prefix], check=True)
    diagram_path = build_d1_diagram(staging) if exam == 'mock' else None
    build_workbook(exam, source, DATA / f'{exam}.json', math_markup,
                   raster_prefix, output_path, diagram_path)


def build(selected, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.final-annotated-', dir=output_dir) as temporary:
        staging = Path(temporary)
        math_markup = prepare(selected, staging)
        for kind in selected:
            name, page_count = OUTPUTS[kind]
            artifact = staging / name
            if kind == 'sop':
                from sop import build_sop
                build_sop(artifact, math_markup)
            else:
                render_exam(kind, staging, math_markup, artifact)
            actual = len(PdfReader(artifact).pages)
            if actual != page_count:
                raise ValueError(f'{name}: expected {page_count} pages, got {actual}')
        for kind in selected:
            name, _ = OUTPUTS[kind]
            destination = output_dir / name
            (staging / name).replace(destination)
            print(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=REFERENCES,
                        help='Destination directory (default: project reference folder)')
    parser.add_argument('--only', choices=OUTPUTS, nargs='+',
                        help='Build selected outputs (default: mock lecture sop)')
    args = parser.parse_args()
    selected = list(dict.fromkeys(args.only or OUTPUTS))
    build(selected, args.output_dir.resolve())


if __name__ == '__main__':
    # Keep generated files out of the script directory when running directly.
    sys.dont_write_bytecode = True
    main()
