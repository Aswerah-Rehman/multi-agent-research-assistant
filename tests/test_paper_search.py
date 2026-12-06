from tools import paper_search
from tools.paper_search import _rebuild_abstract, search_papers


def test_rebuild_abstract():
    inverted = {"Deep": [0], "learning": [1], "works": [2]}
    assert _rebuild_abstract(inverted) == "Deep learning works"


def test_rebuild_abstract_none():
    assert _rebuild_abstract(None) is None


def test_search_papers_parses_response(monkeypatch):
    fake_json = {
        "results": [
            {
                "id": "https://openalex.org/W1",
                "title": "Test Paper",
                "publication_year": 2023,
                "doi": "https://doi.org/10.1/test",
                "cited_by_count": 5,
                "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                "primary_location": {"landing_page_url": "https://example.com"},
                "abstract_inverted_index": {"Hello": [0], "world": [1]},
            },
            {"id": "https://openalex.org/W2", "title": None},  # should be skipped
        ]
    }

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return fake_json

    monkeypatch.setattr(paper_search.requests, "get", lambda *a, **k: FakeResponse())

    papers = search_papers("anything")

    assert len(papers) == 1
    assert papers[0].title == "Test Paper"
    assert papers[0].authors == ["Ada Lovelace"]
    assert papers[0].abstract == "Hello world"
