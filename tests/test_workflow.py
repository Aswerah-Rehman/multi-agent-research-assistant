from langgraph.graph import END

from models.schemas import ResearchResult, ReviewReport
from tests.helpers import make_analysis, make_paper
from workflow import research_graph
from workflow.research_graph import route_after_review, run_pipeline


def _state(n_usable, attempts):
    review = ReviewReport(
        source_checks=[], usable_ids=[f"W{i}" for i in range(n_usable)],
        common_themes=[], research_gaps=[], contradictions=[],
    )
    return {"review": review, "attempts": attempts}


def test_router_stops_when_enough_sources():
    assert route_after_review(_state(research_graph.MIN_USABLE, 1)) == END


def test_router_retries_when_too_few_sources():
    assert route_after_review(_state(0, 1)) == "researcher"


def test_router_gives_up_after_max_attempts():
    assert route_after_review(_state(0, research_graph.MAX_ATTEMPTS)) == END


def _patch_agents(monkeypatch, usable_per_round):
    calls = {"n": 0}

    def fake_researcher(topic, exclude_ids=None, avoid_queries=None, **k):
        calls["n"] += 1
        return ResearchResult(
            topic=topic, queries=[f"q{calls['n']}"], papers=[make_paper(calls["n"])]
        )

    def fake_analyst(papers, topic, max_papers=6):
        return [make_analysis(int(p.openalex_id[1:])) for p in papers]

    def fake_reviewer(analyses, papers):
        ids = [a.openalex_id for a in analyses] if usable_per_round else []
        return ReviewReport(
            source_checks=[], usable_ids=ids,
            common_themes=[], research_gaps=[], contradictions=[],
        )

    monkeypatch.setattr(research_graph, "run_researcher", fake_researcher)
    monkeypatch.setattr(research_graph, "run_analyst", fake_analyst)
    monkeypatch.setattr(research_graph, "run_reviewer", fake_reviewer)
    return calls


def test_pipeline_retries_then_succeeds(monkeypatch):
    calls = _patch_agents(monkeypatch, usable_per_round=True)
    monkeypatch.setattr(research_graph, "MIN_USABLE", 2)

    state = run_pipeline("topic")

    assert calls["n"] == 2          # one retry was needed
    assert state["attempts"] == 2
    assert len(state["review"].usable_ids) == 2


def test_pipeline_stops_at_max_attempts(monkeypatch):
    calls = _patch_agents(monkeypatch, usable_per_round=False)

    state = run_pipeline("topic")

    assert calls["n"] == research_graph.MAX_ATTEMPTS
    assert state["review"].usable_ids == []
