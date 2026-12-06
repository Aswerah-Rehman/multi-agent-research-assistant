from pydantic import BaseModel, Field


class Paper(BaseModel):
    openalex_id: str
    title: str
    authors: list[str]
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    cited_by_count: int = 0
    abstract: str | None = None


class SearchPlan(BaseModel):
    queries: list[str] = Field(min_length=1, max_length=5)


class ResearchResult(BaseModel):
    topic: str
    queries: list[str]
    papers: list[Paper]


class AnalysisLLM(BaseModel):
    method: str
    key_findings: list[str] = Field(min_length=1, max_length=4)
    limitations: str | None = None
    evidence_quote: str  # exact sentence copied from the abstract


class PaperAnalysis(BaseModel):
    """What we store: LLM output plus facts we control."""
    openalex_id: str
    title: str
    url: str | None = None
    method: str
    key_findings: list[str]
    limitations: str | None = None
    evidence_quote: str
    quote_verified: bool = False