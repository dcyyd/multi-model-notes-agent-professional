from __future__ import annotations

from pathlib import Path

from docx import Document
from pypdf import PdfReader


def parse_text_file(path: str) -> str:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(path)
    if suffix in {".docx", ".doc"}:
        return parse_docx(path)
    if suffix in {".md", ".markdown", ".txt"}:
        return p.read_text(encoding="utf-8", errors="ignore")
    raise ValueError(f"暂不支持的文件类型：{suffix}")


def parse_pdf(path: str) -> str:
    reader = PdfReader(path)
    pages: list[str] = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(f"\n\n# Page {i}\n{text}")
    return "\n".join(pages).strip()


def parse_docx(path: str) -> str:
    doc = Document(path)
    lines: list[str] = []
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            lines.append(paragraph.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                lines.append(" | ".join(cells))
    return "\n".join(lines).strip()
