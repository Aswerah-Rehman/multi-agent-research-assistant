from models.schemas import Paper, PaperAnalysis


def make_paper(i=1, abstract="Deep networks align images quickly. They beat classical methods."):
    return Paper(
        openalex_id=f"W{i}",
        title=f"Paper {i}",
        authors=["Ada Lovelace", "Alan Turing"],
        year=2023,
        doi=f"https://doi.org/10.1/{i}",
        url=f"https://example.com/{i}",
        cited_by_count=10,
        abstract=abstract,
    )


def make_analysis(i=1, **overrides):
    data = dict(
        openalex_id=f"W{i}",
        title=f"Paper {i}",
        url=f"https://example.com/{i}",
        method="m",
        key_findings=["f"],
        evidence_quote="q",
        quote_verified=True,
        relevant=True,
        relevance_reason="ok",
    )
    data.update(overrides)
    return PaperAnalysis(**data)
