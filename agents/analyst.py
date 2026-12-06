import re

from models.schemas import AnalysisLLM, Paper, PaperAnalysis
from tools.llm import ask_structured


def _normalize(text: str) -> str:
    return re.sub(r"\W+", " ", text).lower().strip()


def analyze_paper(paper: Paper) -> PaperAnalysis | None:
    if not paper.abstract:
        return None

    prompt = (
        "Analyze this research paper using ONLY the abstract below. "
        "Do not add outside knowledge.\n"
        "- method: the approach used, in one sentence\n"
        "- key_findings: 1-4 findings stated in the abstract\n"
        "- limitations: only if the abstract mentions them, otherwise null\n"
        "- evidence_quote: ONE sentence copied word-for-word from the abstract\n\n"
        f"Title: {paper.title}\n\nAbstract: {paper.abstract}"
    )
    try:
        out = ask_structured(prompt, AnalysisLLM)
    except ValueError:
        return None  # model failed repeatedly; skip this paper

    quote = _normalize(out.evidence_quote)
    verified = bool(quote) and quote in _normalize(paper.abstract)

    return PaperAnalysis(
        openalex_id=paper.openalex_id,
        title=paper.title,
        url=paper.url,
        method=out.method,
        key_findings=out.key_findings,
        limitations=out.limitations,
        evidence_quote=out.evidence_quote,
        quote_verified=verified,
    )


def run_analyst(papers: list[Paper], max_papers: int = 5) -> list[PaperAnalysis]:
    candidates = [p for p in papers if p.abstract][:max_papers]
    results = []
    for paper in candidates:
        analysis = analyze_paper(paper)
        if analysis:
            results.append(analysis)
    return results