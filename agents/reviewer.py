
from models.schemas import (
    Paper,
    PaperAnalysis,
    ReviewLLM,
    ReviewReport,
    SourceCheck,
)
from tools.llm import ask_structured


def check_source(analysis: PaperAnalysis, paper: Paper | None) -> SourceCheck:
    issues = []

    if not analysis.quote_verified:
        issues.append("evidence quote not found in abstract")

    if not analysis.url:
        issues.append("no source link")

    if not analysis.relevant:
        issues.append(f"not relevant: {analysis.relevance_reason}")

    if paper and not paper.doi:
        issues.append("no DOI")

    if paper and paper.cited_by_count < 5:
        issues.append("low citation count (<5)")

    # Hard rules: only these make a source unusable
    usable = analysis.quote_verified and bool(analysis.url) and analysis.relevant

    return SourceCheck(
        openalex_id=analysis.openalex_id,
        title=analysis.title,
        year=paper.year if paper else None,
        cited_by_count=paper.cited_by_count if paper else 0,
        usable=usable,
        issues=issues,
    )


def run_reviewer(analyses: list[PaperAnalysis], papers: list[Paper]) -> ReviewReport:
    by_id = {p.openalex_id: p for p in papers}
    checks = [check_source(a, by_id.get(a.openalex_id)) for a in analyses]
    usable_ids = [c.openalex_id for c in checks if c.usable]

    usable_analyses = [a for a in analyses if a.openalex_id in usable_ids]

    if not usable_analyses:
        return ReviewReport(
            source_checks=checks,
            usable_ids=[],
            common_themes=[],
            research_gaps=[],
            contradictions=[],
        )

    summary = "\n".join(
        f"[{i + 1}] {a.title}\n  method: {a.method}\n  findings: {a.key_findings}"
        f"\n  limitations: {a.limitations}"
        for i, a in enumerate(usable_analyses)
    )

    prompt = (
        "You are a critical research reviewer. Using ONLY the papers below, list "
        "common_themes, research_gaps (what these papers do not cover or "
        "mention as limitations) and contradictions (where papers disagree; "
        "empty list if none). Refer to papers by their [number]. "
        "Do not use outside knowledge.\n\n" + summary
    )

    review = ask_structured(prompt, ReviewLLM)

    return ReviewReport(
        source_checks=checks,
        usable_ids=usable_ids,
        common_themes=review.common_themes,
        research_gaps=review.research_gaps,
        contradictions=review.contradictions,
    )
