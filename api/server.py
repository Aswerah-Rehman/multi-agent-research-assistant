import json
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agents.writer import run_writer
from tools.pdf_export import markdown_to_pdf
from workflow import research_graph as rg

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="Multi-Agent Research Assistant")
JOBS: dict[str, dict] = {}  # finished research runs, kept in memory
MAX_JOBS = 20


def sse(event: str, data: dict) -> str:
    """Format one Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def build_result(job_id: str, state: dict) -> dict:
    review = state["review"]
    analyses = {a.openalex_id: a for a in state["analyses"]}
    sources = []
    for c in review.source_checks:
        a = analyses[c.openalex_id]
        sources.append(
            {
                "id": c.openalex_id,
                "title": c.title,
                "year": c.year,
                "citations": c.cited_by_count,
                "usable": c.usable,
                "issues": c.issues,
                "url": a.url,
                "method": a.method,
                "findings": a.key_findings,
                "quote": a.evidence_quote,
                "quote_verified": a.quote_verified,
            }
        )
    return {
        "job_id": job_id,
        "sources": sources,
        "themes": review.common_themes,
        "gaps": review.research_gaps,
        "contradictions": review.contradictions,
        "stats": {
            "found": len(state["papers"]),
            "analysed": len(state["analyses"]),
            "approved": len(review.usable_ids),
            "rounds": state["attempts"],
        },
    }


@app.get("/api/research")
def research(topic: str):
    topic = topic.strip()
    if not topic:
        raise HTTPException(400, "Topic is required")

    def events():
        state = {"topic": topic}
        try:
            for node, update in rg.stream_pipeline(topic):
                state.update(update)
                if node == "researcher":
                    yield sse("progress", {
                        "agent": "researcher",
                        "message": f"Round {update['attempts']}: found {len(update['new_papers'])} new papers",
                    })
                elif node == "analyst":
                    yield sse("progress", {
                        "agent": "analyst",
                        "message": f"{len(update['analyses'])} papers analysed so far",
                    })
                elif node == "reviewer":
                    usable = len(update["review"].usable_ids)
                    retry = usable < rg.MIN_USABLE and state.get("attempts", 0) < rg.MAX_ATTEMPTS
                    yield sse("progress", {
                        "agent": "reviewer",
                        "message": f"{usable} usable sources" + (" - not enough, searching again" if retry else ""),
                        "retry": retry,
                    })
            if "review" not in state:
                raise RuntimeError("The pipeline produced no review.")
            job_id = uuid.uuid4().hex
            JOBS[job_id] = state
            while len(JOBS) > MAX_JOBS:
                JOBS.pop(next(iter(JOBS)))
            yield sse("done", build_result(job_id, state))
        except Exception as e:  # report any failure to the page
            yield sse("failure", {"message": str(e)})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


class ReportRequest(BaseModel):
    job_id: str
    selected_ids: list[str]


@app.post("/api/report")
def report(req: ReportRequest):
    state = JOBS.get(req.job_id)
    if not state:
        raise HTTPException(404, "This research run has expired. Please run it again.")
    if not req.selected_ids:
        raise HTTPException(400, "Select at least one source.")
    approved = state["review"].model_copy(update={"usable_ids": req.selected_ids})
    try:
        markdown = run_writer(state["topic"], state["analyses"], state["papers"], approved)
    except Exception as e:
        raise HTTPException(500, str(e))
    return {"markdown": markdown}


class PdfRequest(BaseModel):
    markdown: str


@app.post("/api/pdf")
def pdf(req: PdfRequest):
    return Response(
        markdown_to_pdf(req.markdown),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=report.pdf"},
    )


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
