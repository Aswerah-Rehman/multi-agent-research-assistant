from typing import TypedDict

import requests

from models.schemas import Paper, ResearchResult, SearchPlan
from tools.llm import ask_structured
from tools.paper_search import search_papers


class _FoundEntry(TypedDict):
    paper: Paper
    hits: int
    best_rank: int


def run_researcher(
    topic: str,
    max_papers: int = 10,
    exclude_ids: set[str] | None = None,
    avoid_queries: list[str] | None = None,
) -> ResearchResult:
    exclude_ids = exclude_ids or set()
    avoid = f" Do NOT reuse these queries: {avoid_queries}." if avoid_queries else ""

    plan = ask_structured(
        "Write 3 different short academic search queries (3-6 keywords each) "
        f"to find research papers on this topic: {topic}.{avoid}",
        SearchPlan,
    )

    found: dict[str, _FoundEntry] = {}
    for query in plan.queries:
        try:
            results = search_papers(query, max_results=10)
        except requests.RequestException:
            continue  # skip a failed query, keep the others
        for rank, paper in enumerate(results):
            if paper.openalex_id in exclude_ids:
                continue  # already seen in an earlier attempt
            if paper.openalex_id not in found:
                found[paper.openalex_id] = {
                    "paper": paper,
                    "hits": 0,
                    "best_rank": rank,
                }
            entry = found[paper.openalex_id]
            entry["hits"] += 1
            entry["best_rank"] = min(entry["best_rank"], rank)

    if not found:
        raise RuntimeError("No new papers found.")

    # Most queries matched first, then best OpenAlex relevance rank
    ranked = sorted(found.values(), key=lambda e: (-e["hits"], e["best_rank"]))
    papers = [e["paper"] for e in ranked[:max_papers]]
    return ResearchResult(topic=topic, queries=plan.queries, papers=papers)