from __future__ import annotations

import re

from app.core.config import settings
from app.utils.text import strip_html


def _clean(text: str) -> str:
    text = strip_html(text)
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    """
    面向中文知识库的结构感知切片：
    1. Markdown/Word 标题会作为上下文前缀保留，提升 RAG 可解释性。
    2. 优先按标题、段落和句号切分；超长段落才滑窗。
    3. 保持适度 overlap，避免跨段知识断裂。
    """
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap
    text = _clean(text)
    if not text:
        return []

    lines = [line.strip() for line in text.split("\n")]
    sections: list[tuple[str, str]] = []
    current_title = ""
    buffer: list[str] = []
    title_pattern = re.compile(r"^(#{1,6}\s+.+|第[一二三四五六七八九十\d]+[章节篇].*|\d+(?:\.\d+)*\s+.+)$")

    def flush() -> None:
        nonlocal buffer
        body = "\n".join(x for x in buffer if x).strip()
        if body:
            sections.append((current_title, body))
        buffer = []

    for line in lines:
        if title_pattern.match(line):
            flush()
            current_title = re.sub(r"^#{1,6}\s*", "", line).strip()
        else:
            buffer.append(line)
    flush()

    if not sections:
        sections = [("", text)]

    chunks: list[str] = []
    for title, body in sections:
        prefix = f"标题：{title}\n" if title else ""
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", body) if p.strip()]
        current = ""
        for paragraph in paragraphs:
            paragraph_chunks = _sentence_chunks(paragraph, chunk_size - len(prefix), overlap)
            for part in paragraph_chunks:
                candidate = f"{current}\n\n{part}" if current else part
                if len(prefix) + len(candidate) <= chunk_size:
                    current = candidate
                else:
                    if current:
                        chunks.append((prefix + current).strip())
                    current = part
        if current:
            chunks.append((prefix + current).strip())
    return _dedupe_chunks(chunks)


def _sentence_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    sentences = [s for s in re.split(r"(?<=[。！？!?；;\.])", text) if s.strip()]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > chunk_size:
            if current:
                chunks.append(current.strip())
                current = ""
            chunks.extend(_sliding_chunks(sentence, chunk_size, overlap))
        elif len(current) + len(sentence) <= chunk_size:
            current += sentence
        else:
            chunks.append(current.strip())
            current = sentence
    if current:
        chunks.append(current.strip())
    return chunks


def _sliding_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    results: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        chunk = text[start : start + chunk_size].strip()
        if chunk:
            results.append(chunk)
        start += step
    return results


def _dedupe_chunks(chunks: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for chunk in chunks:
        key = re.sub(r"\s+", "", chunk)[:200]
        if key and key not in seen:
            seen.add(key)
            result.append(chunk)
    return result
