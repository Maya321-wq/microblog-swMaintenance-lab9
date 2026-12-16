"""Build reports/Lab10_Sentry_Report.docx from the Markdown report.

Usage:  python scripts/build_lab10_report.py
Supports the Markdown subset used by the report: headings, paragraphs,
bullet/numbered lists, tables, fenced code blocks, block quotes, horizontal
rules, **bold** and `code` spans.
"""
import os
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'reports', 'Lab10_Sentry_Report.md')
OUT = os.path.join(ROOT, 'reports', 'Lab10_Sentry_Report.docx')
SHOTS = os.path.join(ROOT, 'evidence', 'lab10', 'screenshots')
INLINE = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)')


def shade(element, fill):
    """Apply a background colour to a paragraph or table cell."""
    props = element.get_or_add_pPr() if hasattr(element, 'get_or_add_pPr') \
        else element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    props.append(shd)


def add_inline(paragraph, text, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            run = paragraph.add_run(part[2:-2].replace('`', ''))
            run.bold = True
        elif part.startswith('`') and part.endswith('`'):
            run = paragraph.add_run(part[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
            run.bold = bold
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
            run.bold = bold
        else:
            run = paragraph.add_run(part)
            run.bold = bold


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip('|').split('|')]
             for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r':?-+:?', c) or not c
                                         for c in r)]
    table = doc.add_table(rows=len(cells), cols=len(cells[0]))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    # Full page width, column widths chosen by Word from the content.
    tbl_pr = table._tbl.tblPr
    width = tbl_pr.find(qn('w:tblW'))
    if width is None:
        width = OxmlElement('w:tblW')
        tbl_pr.append(width)
    width.set(qn('w:type'), 'pct')
    width.set(qn('w:w'), '5000')
    for grid_col in table._tbl.tblGrid.findall(qn('w:gridCol')):
        grid_col.attrib.pop(qn('w:w'), None)
    for cell_width in table._tbl.iter(qn('w:tcW')):
        cell_width.set(qn('w:type'), 'auto')
        cell_width.set(qn('w:w'), '0')
    for i, row in enumerate(cells):
        for j, value in enumerate(row[:len(cells[0])]):
            cell = table.cell(i, j)
            cell.text = ''
            para = cell.paragraphs[0]
            add_inline(para, value, bold=(i == 0))
            for run in para.runs:
                run.font.size = Pt(9)
            if i == 0:
                shade(cell._tc, 'D9E2F3')
    doc.add_paragraph()


def add_code(doc, lines):
    para = doc.add_paragraph()
    shade(para._p, 'F2F2F2')
    run = para.add_run('\n'.join(lines))
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)


def find_screenshots(text):
    """Return every saved image for 'SCREENSHOT S<n>' (S<n>_*, S<n>b_*...)."""
    match = re.search(r'SCREENSHOT (S\d)', text)
    if not match:
        return []
    pattern = re.compile(match.group(1) + r'[a-z]?_.+\.png$')
    return [os.path.join(SHOTS, name) for name in sorted(os.listdir(SHOTS))
            if pattern.match(name)] if os.path.isdir(SHOTS) else []


def add_quote(doc, text):
    para = doc.add_paragraph()
    is_screenshot = re.search(r'SCREENSHOT S\d', text) is not None
    shade(para._p, 'FFF2CC' if is_screenshot else 'EAF1FB')
    add_inline(para, text)
    images = find_screenshots(text) if is_screenshot else []
    for image in images:
        doc.add_picture(image, width=Inches(6.0))
        caption = doc.add_paragraph(os.path.relpath(image, ROOT))
        caption.alignment = 1
        caption.runs[0].italic = True
        caption.runs[0].font.size = Pt(8)
    if is_screenshot and not images:
        box = doc.add_paragraph('[ Insert screenshot here ]')
        box.alignment = 1
        box.runs[0].italic = True
        box.runs[0].font.color.rgb = RGBColor(0x80, 0x80, 0x80)


def build():
    doc = Document()
    doc.styles['Normal'].font.name = 'Calibri'
    doc.styles['Normal'].font.size = Pt(11)
    with open(SRC, encoding='utf-8') as fh:
        lines = fh.read().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith('```'):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                block.append(lines[i])
                i += 1
            add_code(doc, block)
        elif stripped.startswith('|'):
            block = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                block.append(lines[i])
                i += 1
            add_table(doc, block)
            continue
        elif stripped.startswith('#'):
            level = len(stripped) - len(stripped.lstrip('#'))
            text = stripped[level:].strip().replace('`', '')
            if level == 1:
                doc.add_heading(text, 0)
            else:
                doc.add_heading(text, min(level - 1, 4))
        elif stripped.startswith('>'):
            add_quote(doc, stripped.lstrip('>').strip())
        elif stripped == '---':
            pass
        elif re.match(r'^\s*[-*] ', line):
            para = doc.add_paragraph(style='List Bullet')
            add_inline(para, re.sub(r'^\s*[-*] ', '', line))
        elif re.match(r'^\s*\d+\. ', line):
            # Literal numbers: Word's shared 'List Number' style would keep
            # counting across separate lists.
            number, text = re.match(r'^\s*(\d+)\. (.*)', line).groups()
            para = doc.add_paragraph()
            para.paragraph_format.left_indent = Inches(0.3)
            para.paragraph_format.first_line_indent = Inches(-0.25)
            para.add_run(f'{number}. ')
            add_inline(para, text)
        elif stripped:
            para = doc.add_paragraph()
            add_inline(para, stripped)
        i += 1
    doc.save(OUT)
    print(f'Wrote {os.path.relpath(OUT, ROOT)}')


if __name__ == '__main__':
    build()
