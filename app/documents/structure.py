from __future__ import annotations

import re
from dataclasses import dataclass

from app.documents.extraction import ExtractedDocument

_LIST_RE = re.compile(r"^(?:[-*+] |\d+[.)] )")


@dataclass(frozen=True)
class StructuredBlock:
    page_number: int
    kind: str
    text: str
    char_start: int
    char_end: int
    section_path: tuple[str, ...]


def structured_blocks(document: ExtractedDocument) -> list[StructuredBlock]:
    """Recover conservative structure from extracted page text without replacing OCR."""
    blocks: list[StructuredBlock] = []
    for page in document.pages:
        path: list[str] = []
        paragraph: list[str] = []
        paragraph_start = 0

        def flush_paragraph(end: int) -> None:
            nonlocal paragraph
            if paragraph:
                text = "\n".join(paragraph).strip()
                if text:
                    blocks.append(StructuredBlock(page.page_number, "paragraph", text, paragraph_start, end, tuple(path)))
            paragraph = []

        offset = 0
        for line in page.text.splitlines(keepends=True):
            raw = line.rstrip("\r\n")
            stripped = raw.strip()
            line_end = offset + len(raw)
            if not stripped:
                flush_paragraph(offset)
            elif _is_heading(stripped):
                flush_paragraph(offset)
                level = len(stripped) - len(stripped.lstrip("#")) or 1
                title = stripped.lstrip("#").strip()
                path = path[: level - 1] + [title]
                blocks.append(StructuredBlock(page.page_number, "heading", title, offset, line_end, tuple(path)))
            else:
                kind = "table" if "|" in stripped else "list" if _LIST_RE.match(stripped) else "paragraph"
                if kind != "paragraph":
                    flush_paragraph(offset)
                    blocks.append(StructuredBlock(page.page_number, kind, stripped, offset, line_end, tuple(path)))
                else:
                    if not paragraph:
                        paragraph_start = offset
                    paragraph.append(stripped)
            offset += len(line)
        flush_paragraph(len(page.text))
    return blocks


def _is_heading(text: str) -> bool:
    bare = text.lstrip("#").strip()
    return bool(text.startswith("#") or (len(bare) <= 100 and bare.isupper() and any(char.isalpha() for char in bare)))
