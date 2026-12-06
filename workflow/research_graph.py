from typing import TypedDict, cast

from langgraph.graph import END, START, StateGraph

from agents.analyst import run_analyst
from agents.researcher import run_researcher
from agents.reviewer import run_reviewer
from models.schemas import Paper, PaperAnalysis, ReviewReport

MIN_USABLE = 3      # sources the Reviewer must approve
MAX_ATTEMPTS = 3    # search rounds before we give up


class ResearchState(TypedDict, total=False):
    topic: str
    papers: list[Paper]          # every paper found so far
    new_papers: list[Paper]      # papers from the latest round
    analyses: list[PaperAnalysis]
    review: ReviewReport
    tried_queries: list[str]
    attempts: int


def researcher_node(state: ResearchState) -> dict:
    attempt = state["attempts"] + 1
    print(f"[Researcher] round {attempt}")
    try:
        result = run_researcher(
            state["topic"],
            exclude_ids={p.openalex_id for p in state["papers"]},
            avoid_queries=state["tried_queries"],
        )
        new, queries = result.papers, result.queries
    except RuntimeError:
        new, queries = [], []
    print(f"            found {len(new)} new papers")
    return {
        "papers": state["papers"] + new,
        "new_papers": new,
        "tried_queries": state["tried_queries"] + queries,
        "attempts": attempt,
    }


def analyst_node(state: ResearchState) -> dict:
    print(f"[Analyst]    analyzing {len(state['new_papers'][:6])} papers")
    new = run_analyst(state["new_papers"], state["topic"], max_papers=6)
    return {"analyses": state["analyses"] + new}


def reviewer_node(state: ResearchState) -> dict:
    report = run_reviewer(state["analyses"], state["papers"])
    print(f"[Reviewer]   {len(report.usable_ids)} usable sources")
    return {"review": report}


def route_after_review(state: ResearchState) -> str:
    enough = len(state["review"].usable_ids) >= MIN_USABLE
    if enough or state["attempts"] >= MAX_ATTEMPTS:
        return END
    print("[Router]     not enough usable sources, searching again")
    return "researcher"


def build_graph():
    # TypedDict works at runtime, but strict type checkers flag LangGraph's TypedDictLike protocol
    graph = StateGraph(ResearchState)  # type: ignore
    graph.add_node("researcher", researcher_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reviewer", reviewer_node)

    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "analyst")
    graph.add_edge("analyst", "reviewer")
    graph.add_conditional_edges("reviewer", route_after_review, ["researcher", END])
    return graph.compile()


def run_pipeline(topic: str) -> ResearchState:
    app = build_graph()
    initial: ResearchState = {
        "topic": topic,
        "papers": [],
        "analyses": [],
        "tried_queries": [],
        "attempts": 0,
    }
    return cast(ResearchState, app.invoke(initial))


def stream_pipeline(topic: str):
    app = build_graph()
    initial = {
        "topic": topic,
        "papers": [],
        "analyses": [],
        "tried_queries": [],
        "attempts": 0,
    }
    for event in app.stream(initial, stream_mode="updates"):
        for node, update in event.items():
            yield node, update
