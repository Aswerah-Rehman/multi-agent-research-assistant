import requests

from models.schemas import ResearchResult, SearchPlan
from tools.llm import ask_structured
from tools.paper_search import search_papers


def run_researcher(topic: str, max_papers: int = 10) -> ResearchResult:
    plan = ask_structured(
        "Write 3 different short academic search queries (3-6 keywords each) "
        f"to find research papers on this topic: {topic}",
        SearchPlan,
    )

    found = {}
    for query in plan.queries:
        try:
            results = search_papers(query, max_results=10)
        except requests.RequestException:
            continue  # skip a failed query, keep the others
        for paper in results:
            found.setdefault(paper.openalex_id, paper)  # de-duplicate

    if not found:
        raise RuntimeError("No papers found. OpenAlex may be unreachable.")

    papers = sorted(found.values(), key=lambda p: p.cited_by_count, reverse=True)
    return ResearchResult(topic=topic, queries=plan.queries, papers=papers[:max_papers])