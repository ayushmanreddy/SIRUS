from pathlib import Path


SITE = (Path(__file__).resolve().parents[1] / "site" / "index.html").read_text(encoding="utf-8")


def test_query_ui_distinguishes_retrieval_from_verification():
    assert "Retrieved evidence" in SITE
    assert "retrieval is not verification" in SITE
    assert "Claim verification" in SITE
    assert "Verified claims supported" in SITE
    assert "Evidence retrieved, not verified" in SITE


def test_query_ui_renders_v2_contract_without_breaking_v1_fields():
    for field in (
        "data.evidence_retrieved",
        "data.claims",
        "data.evidence_trace",
        "s.document_name",
        "s.page",
        "s.chunk_index",
        "c.semantic_verified",
        "c.verification_rejection",
    ):
        assert field in SITE


def test_query_ui_exposes_conflicts_and_degraded_service_state():
    assert "Conflicting evidence detected" in SITE
    assert "e.status===503" in SITE
    assert "Service degraded" in SITE
    assert "No answer was generated" in SITE


def test_alternate_local_interfaces_do_not_fetch_third_party_fonts():
    root = Path(__file__).resolve().parents[1] / "site"
    for name in ("sirus-ui.html", "knowledge-desk.html"):
        assert "fonts.googleapis.com" not in (root / name).read_text(encoding="utf-8")


def test_primary_ui_displays_proxy_configuration_and_preview_status():
    assert "/interface/config" in SITE
    assert "backend-status" in SITE
    assert "Experimental" in SITE


def test_primary_ui_does_not_present_hybrid_rank_scores_as_percent_matches():
    assert "retrieval score" in SITE
    assert "% match" not in SITE


def test_primary_ui_uses_safe_dom_markdown_with_clickable_citations():
    assert "function renderSafeMarkdown" in SITE
    assert "function inlineMarkdown" in SITE
    assert 'link.href="#source-"+id' in SITE
    assert 'source.id = "source-" + source.dataset.citation' in SITE
    assert 'source.scrollIntoView({ behavior: "smooth", block: "nearest" })' in SITE
    assert "innerHTML" not in SITE


def test_primary_ui_keeps_documents_upload_and_inspector_available():
    for element in (
        'id="drawer"',
        'id="file"',
        'id="technical-output"',
        'id="sidebar-toggle"',
        'id="mobile-menu"',
        'api("/documents/ingest"',
        'new FormData()',
    ):
        assert element in SITE


def test_primary_ui_keeps_verification_visible_but_details_optional():
    assert 'verification.className="verification"' in SITE
    assert 'document.createElement("details")' in SITE
    assert "Conflicting evidence detected" in SITE
    assert "Technical inspector" in SITE
