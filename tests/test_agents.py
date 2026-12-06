import pytest

from agents import analyst, reviewer, writer
from models.schemas import AnalysisLLM, ReviewLLM, ReviewReport
from tests.helpers import make_analysis, make_paper


# ---------- Analyst ----------
def _fake_llm_output(quote):
    return AnalysisLLM(
        method="m", key_findings=["f"], relevant=True,
        relevance_reason="ok", evidence_quote=quote,
    )


def test_analyst_verifies_real_quote(monkeypatch):
    monkeypatch.setattr(
        analyst, "ask_structured",
        lambda prompt, schema, **k: _fake_llm_output("Deep networks align images quickly."),
    )
    result = analyst.analyze_paper(make_paper(), "topic")
    assert result.quote_verified is True


def test_analyst_flags_invented_quote(monkeypatch):
    monkeypatch.setattr(
        analyst, "ask_structured",
        lambda prompt, schema, **k: _fake_llm_output("This sentence is not in the abstract."),
    )
    result = analyst.analyze_paper(make_paper(), "topic")
    assert result.quote_verified is False


def test_analyst_skips_paper_without_abstract(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("LLM must not be called without an abstract")

    monkeypatch.setattr(analyst, "ask_structured", boom)
    assert analyst.analyze_paper(make_paper(abstract=None), "topic") is None


def test_analyst_survives_llm_failure(monkeypatch):
    def fail(*a, **k):
        raise ValueError("bad output")

    monkeypatch.setattr(analyst, "ask_structured", fail)
    assert analyst.analyze_paper(make_paper(), "topic") is None


# ---------- Reviewer ----------
def test_reviewer_rejects_unverified_and_irrelevant(monkeypatch):
    monkeypatch.setattr(
        reviewer, "ask_structured",
        lambda *a, **k: ReviewLLM(common_themes=["t"], research_gaps=["g"], contradictions=[]),
    )
    analyses = [
        make_analysis(1),
        make_analysis(2, quote_verified=False),
        make_analysis(3, relevant=False, relevance_reason="off topic"),
    ]
    papers = [make_paper(1), make_paper(2), make_paper(3)]

    report = reviewer.run_reviewer(analyses, papers)

    assert report.usable_ids == ["W1"]
    issues = {c.openalex_id: c.issues for c in report.source_checks}
    assert any("not found" in i for i in issues["W2"])
    assert any("not relevant" in i for i in issues["W3"])
    assert report.research_gaps == ["g"]


def test_reviewer_skips_llm_when_nothing_usable(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("LLM must not be called with no usable sources")

    monkeypatch.setattr(reviewer, "ask_structured", boom)
    report = reviewer.run_reviewer([make_analysis(1, quote_verified=False)], [make_paper(1)])
    assert report.usable_ids == []
    assert report.research_gaps == []


def test_reviewer_flags_missing_doi_and_low_citations(monkeypatch):
    monkeypatch.setattr(
        reviewer, "ask_structured",
        lambda *a, **k: ReviewLLM(common_themes=[], research_gaps=[], contradictions=[]),
    )
    paper = make_paper(1).model_copy(update={"doi": None, "cited_by_count": 1})
    report = reviewer.run_reviewer([make_analysis(1)], [paper])
    issues = report.source_checks[0].issues
    assert "no DOI" in issues
    assert "low citation count (<5)" in issues


# ---------- Writer ----------
def _review(ids):
    return ReviewReport(
        source_checks=[], usable_ids=ids,
        common_themes=["theme"], research_gaps=[], contradictions=[],
    )


def test_writer_strips_invented_citations_and_builds_real_references(monkeypatch):
    monkeypatch.setattr(
        writer, "ask_structured",
        lambda prompt, schema, **k: writer.ReportLLM(
            summary="Method X works [1] and also [9].", comparison="Compared [1]."
        ),
    )
    md = writer.run_writer(
        "topic", [make_analysis(1)], [make_paper(1)], _review(["W1"])
    )
    assert "[9]" not in md
    assert "[1]" in md
    assert "## References" in md
    assert "Paper 1" in md
    assert "https://example.com/1" in md
    assert "Ada Lovelace" in md


def test_writer_refuses_without_usable_sources():
    with pytest.raises(ValueError):
        writer.run_writer("topic", [make_analysis(1)], [make_paper(1)], _review([]))
