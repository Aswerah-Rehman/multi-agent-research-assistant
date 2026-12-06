import re

from pydantic import BaseModel

from models.schemas import Paper, PaperAnalysis, ReviewReport
from tools.llm import ask_structured


class ReportLLM(BaseModel):
    summary: str
    comparison: str


def _authors(authors: list[str]) -> str:
    if not authors:
        return "Unknown authors"
    return ", ".join(authors[:3]) + (" et al." if len(authors) > 3 else "")


def _bad_cites(text: str, n: int) -> set[int]:
    return {int(m) for m in re.findall(r"\[(\d+)\]", text) if not 1 <= int(m) <= n}


def _strip_cites(text: str, bad: set[int]) -> str:
    for num in bad:
        text = text.replace(f"[{num}]", "")
    return text


def run_writer(
    topic: str,
    analyses: list[PaperAnalysis],
    papers: list[Paper],
    review: ReviewReport,
) -> str:
    by_id = {p.openalex_id: p for p in papers}
    usable = [a for a in analyses if a.openalex_id in set(review.usable_ids)]
    if not usable:
        raise ValueError("No usable sources to write a report from.")
    n = len(usable)

    sources = "\n\n".join(
        f"[{i}] {a.title}\n  method: {a.method}\n  findings: {a.key_findings}"
        f"\n  limitations: {a.limitations}"
        for i, a in enumerate(usable, start=1)
    )
    prompt = (
        f"Write part of a research report on: {topic}\n"
        "- summary: 100-170 words overviewing what the sources show\n"
        "- comparison: 150-250 words comparing the approaches across sources\n"
        "Use ONLY facts from the sources below. After every factual claim add "
        f"its source number like [2]. Valid numbers are 1 to {n}. "
        "Do not mention any paper that is not listed.\n\n" + sources
    )

    report: ReportLLM | None = None
    for _ in range(3):
        report = ask_structured(prompt, ReportLLM)
        if not (_bad_cites(report.summary, n) | _bad_cites(report.comparison, n)):
            break
        prompt += f"\nReminder: cite only numbers 1 to {n}."
    if report is None:
        raise RuntimeError("Failed to generate report.")
    # Last resort: remove any invented citation numbers
    report.summary = _strip_cites(report.summary, _bad_cites(report.summary, n))
    report.comparison = _strip_cites(report.comparison, _bad_cites(report.comparison, n))

    def bullets(items: list[str], empty: str) -> str:
        return "\n".join(f"- {x}" for x in items) if items else empty

    refs = []
    for i, a in enumerate(usable, start=1):
        p = by_id.get(a.openalex_id)
        year = p.year if p and p.year else "n.d."
        authors = _authors(p.authors) if p else "Unknown authors"
        refs.append(f"{i}. {authors} ({year}). *{a.title}*. {a.url or ''}")

    return (
        f"# Research Report: {topic}\n\n"
        f"## Summary\n{report.summary}\n\n"
        f"## Comparison of Approaches\n{report.comparison}\n\n"
        f"## Common Themes\n{bullets(review.common_themes, 'None identified.')}\n\n"
        f"## Research Gaps\n"
        f"{bullets(review.research_gaps, 'No gaps stated in the reviewed abstracts.')}\n\n"
        f"## Method and Limitations\n"
        f"Based on the abstracts of {n} papers retrieved from OpenAlex. "
        f"Full texts were not read.\n\n"
        f"## References\n" + "\n".join(refs) + "\n"
    )