import os

import requests
from dotenv import load_dotenv

from models.schemas import Paper

load_dotenv()

OPENALEX_URL = "https://api.openalex.org/works"


def _rebuild_abstract(inverted_index: dict | None) -> str | None:
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    if not inverted_index:
        return None
    words = {}
    for word, positions in inverted_index.items():
        for pos in positions:
            words[pos] = word
    return " ".join(words[i] for i in sorted(words))


def search_papers(query: str, max_results: int = 10) -> list[Paper]:
    params = {
        "search": query,
        "per-page": max_results,
        "mailto": os.getenv("OPENALEX_EMAIL"),
    }
    response = requests.get(OPENALEX_URL, params=params, timeout=15)
    response.raise_for_status()

    papers = []
    for work in response.json().get("results", []):
        if not work.get("title"):
            continue
        location = work.get("primary_location") or {}
        papers.append(
            Paper(
                openalex_id=work["id"],
                title=work["title"],
                authors=[
                    a["author"]["display_name"]
                    for a in work.get("authorships", [])
                ],
                year=work.get("publication_year"),
                doi=work.get("doi"),
                url=location.get("landing_page_url") or work.get("doi"),
                cited_by_count=work.get("cited_by_count", 0),
                abstract=_rebuild_abstract(work.get("abstract_inverted_index")),
            )
        )
    return papers