from __future__ import annotations

import math
import uuid
from dataclasses import dataclass

from app.documents.structure import StructuredBlock
from app.rag.chunking import _find_boundary

_NAMESPACE = uuid.UUID("8b9fabda-913f-44d6-9d8d-376aaf0a6572")


@dataclass(frozen=True)
class HierarchicalChunk:
    chunk_id: str
    parent_chunk_id: str
    page_number: int
    chunk_index: int
    text: str
    char_start: int
    char_end: int
    metadata: dict[str, object]


def estimated_token_count(text: str) -> int:
    """Deterministic character estimate, not exact model tokenization."""
    return math.ceil(len(text) / 4)


def hierarchical_chunks(
    blocks: list[StructuredBlock], *, source_sha256: str, version: str, parent_token_budget: int, child_token_budget: int, child_token_overlap: int
) -> list[HierarchicalChunk]:
    parent_chars = parent_token_budget * 4
    child_chars = child_token_budget * 4
    overlap_chars = child_token_overlap * 4
    output: list[HierarchicalChunk] = []
    child_index = 0
    for block_index, block in enumerate(blocks):
        if block.kind == "heading" or not block.text:
            continue
        for parent_index, (start, end) in enumerate(_windows(block.text, parent_chars, 0)):
            parent_id = str(uuid.uuid5(_NAMESPACE, f"{source_sha256}:{version}:{block.page_number}:{block_index}:{parent_index}:{block.char_start + start}:{block.char_start + end}"))
            parent_text = block.text[start:end]
            for child_part, (child_start, child_end) in enumerate(_windows(parent_text, child_chars, overlap_chars)):
                absolute_start = block.char_start + start + child_start
                absolute_end = block.char_start + start + child_end
                chunk_id = str(uuid.uuid5(_NAMESPACE, f"{parent_id}:{child_part}:{absolute_start}:{absolute_end}"))
                text = parent_text[child_start:child_end]
                output.append(HierarchicalChunk(
                    chunk_id, parent_id, block.page_number, child_index, text, absolute_start, absolute_end,
                    {
                        "chunking_version": version,
                        "parent_chunk_id": parent_id,
                        "section_path": list(block.section_path),
                        "block_kind": block.kind,
                        "token_count_estimate": estimated_token_count(text),
                        "token_count_exact": False,
                    },
                ))
                child_index += 1
    return output


def _windows(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    if not text:
        return []
    windows: list[tuple[int, int]] = []
    start = 0
    while start < len(text):
        target = min(start + size, len(text))
        end = _find_boundary(text, start, target)
        if end <= start:
            end = target
        windows.append((start, end))
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return windows
