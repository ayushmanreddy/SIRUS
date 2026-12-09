from __future__ import annotations

import io

import pytest

from app.config import Settings
from app.documents.extraction import extract_document
from app.documents.structure import structured_blocks
from app.rag.hierarchical_chunking import estimated_token_count, hierarchical_chunks


def _settings() -> Settings:
    return Settings(database_url="sqlite:///./unused.db", ocr_enabled=False)


def test_text_structure_preserves_sections_lists_tables_and_offsets():
    data = b"# POLICY\n\nIntro paragraph.\n\n- first item\n- second item\n\nOwner | Status\n"
    document = extract_document("policy.txt", "text/plain", data, _settings())
    blocks = structured_blocks(document)
    assert [block.kind for block in blocks] == ["heading", "paragraph", "list", "list", "table"]
    assert blocks[1].section_path == ("POLICY",)
    assert blocks[-1].text == "Owner | Status"
    assert all(document.pages[0].text[block.char_start:block.char_end].strip() for block in blocks)


def test_docx_structure_detects_heading_and_table():
    from docx import Document

    source = Document()
    source.add_heading("OPERATIONS", level=1)
    source.add_paragraph("A paragraph.")
    table = source.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Owner"
    table.rows[0].cells[1].text = "Dev"
    buffer = io.BytesIO()
    source.save(buffer)
    blocks = structured_blocks(extract_document("plan.docx", "application/vnd.openxmlformats", buffer.getvalue(), _settings()))
    assert any(block.kind == "heading" and block.text == "OPERATIONS" for block in blocks)
    assert any(block.kind == "table" and block.text == "Owner | Dev" for block in blocks)


def test_hierarchical_chunks_are_deterministic_and_provenanced():
    document = extract_document("notes.txt", "text/plain", b"# TITLE\n\n" + b"sentence " * 200, _settings())
    blocks = structured_blocks(document)
    kwargs = {"source_sha256": document.sha256, "version": "v2-test", "parent_token_budget": 32, "child_token_budget": 16, "child_token_overlap": 4}
    first = hierarchical_chunks(blocks, **kwargs)
    second = hierarchical_chunks(blocks, **kwargs)
    assert [(chunk.chunk_id, chunk.parent_chunk_id) for chunk in first] == [(chunk.chunk_id, chunk.parent_chunk_id) for chunk in second]
    assert len(first) > 1
    assert all(chunk.metadata["token_count_exact"] is False for chunk in first)
    assert all(chunk.metadata["token_count_estimate"] == estimated_token_count(chunk.text) for chunk in first)
    assert all(chunk.char_start < chunk.char_end and chunk.page_number == 1 for chunk in first)


def test_hierarchical_chunk_settings_reject_invalid_overlap():
    with pytest.raises(ValueError, match="STRUCTURED_CHILD_TOKEN_OVERLAP"):
        Settings(database_url="sqlite:///./unused.db", structured_child_token_budget=16, structured_child_token_overlap=16)
