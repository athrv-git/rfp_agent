from typing import Tuple
from docx import Document
from docx.shared import Pt
import os

def export_docx(markdown_text: str, out_path: str) -> str:
    # Simple markdown→docx (headings + paragraphs). For production, replace with richer md2docx.
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    for line in markdown_text.splitlines():
        if line.startswith("#### "):
            doc.add_heading(line[5:], level=4)
        elif line.startswith("### "):
            doc.add_heading(line[4:], level=3)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("# "):
            doc.add_heading(line[2:], level=1)
        else:
            doc.add_paragraph(line)
    doc.save(out_path)
    return out_path

def export_txt(markdown_text: str, out_path: str) -> str:
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(markdown_text)
    return out_path

def export_both(markdown_text: str, basename: str="proposal", out_dir: str=".") -> Tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    docx_path = os.path.join(out_dir, f"{basename}.docx")
    txt_path = os.path.join(out_dir, f"{basename}.txt")
    export_docx(markdown_text, docx_path)
    export_txt(markdown_text, txt_path)
    return docx_path, txt_path