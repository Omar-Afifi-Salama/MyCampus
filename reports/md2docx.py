#!/usr/bin/env python3
"""md2docx.py — convert our project markdown files to Word documents.

Handles the subset of Markdown our reports use: ATX headings, paragraphs,
pipe tables, bullet/numbered lists, bold/italic inline, code spans, and
images.  Used to give the reports folder its .docx version.
"""
import re
import sys

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

TEAL = RGBColor(0x2E, 0x40, 0x57)


def add_runs(par, text):
    """Split inline markdown (**bold**, *italic*, `code`) into runs."""
    pos = 0
    for m in re.finditer(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`", text):
        if m.start() > pos:
            par.add_run(text[pos:m.start()])
        if m.group(1) is not None:
            run = par.add_run(m.group(1)); run.bold = True
        elif m.group(2) is not None:
            run = par.add_run(m.group(2)); run.italic = True
        else:
            run = par.add_run(m.group(3)); run.font.name = "Consolas"
        pos = m.end()
    if pos < len(text):
        par.add_run(text[pos:])


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    if not cells:
        return
    ncol = max(len(r) for r in cells)
    t = doc.add_table(rows=len(cells), cols=ncol)
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(cells):
        for j in range(ncol):
            val = row[j] if j < len(row) else ""
            cell = t.cell(i, j)
            cell.text = val.replace("**", "")
            for par in cell.paragraphs:
                for run in par.runs:
                    run.font.size = Pt(9)
                    if i == 0:
                        run.bold = True


def convert(md_path, docx_path):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Cambria"
    style.font.size = Pt(11)
    lines = open(md_path).read().split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            par = doc.add_paragraph()
            run = par.add_run("\n".join(code))
            run.font.name = "Consolas"; run.font.size = Pt(8.5)
            i += 1
            continue
        if (line.startswith("|") and i + 1 < len(lines)
                and set(lines[i + 1].replace("|", "").replace("-", "")
                        .replace(":", "").strip()) <= {""} and lines[i + 1].strip()):
            rows = [line]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            add_table(doc, rows)
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            level = len(m.group(1))
            head = doc.add_heading("", level=min(level, 3))
            add_runs(head, m.group(2))
            for run in head.runs:
                run.font.color.rgb = TEAL
            i += 1
            continue
        m = re.match(r"^[-*]\s+(.*)", line)
        if m:
            par = doc.add_paragraph(style="List Bullet")
            add_runs(par, m.group(1)); i += 1
            continue
        m = re.match(r"^\d+\.\s+(.*)", line)
        if m:
            par = doc.add_paragraph(style="List Number")
            add_runs(par, m.group(1)); i += 1
            continue
        if line.strip().startswith("![") and "](" in line:
            mm = re.search(r"!\[.*?\]\((.+?)\)", line)
            if mm:
                src = mm.group(1)
                try:
                    doc.add_picture(src, width=Inches(5.8))
                    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                except Exception:
                    pass
            i += 1
            continue
        if line.strip().startswith("#") or line.strip().startswith("---"):
            i += 1
            continue
        if line.strip():
            par = doc.add_paragraph()
            add_runs(par, line.strip())
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        i += 1
    doc.save(docx_path)
    print("wrote", docx_path)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
