from pydantic import BaseModel


class Paper(BaseModel):
    openalex_id: str
    title: str
    authors: list[str]
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    cited_by_count: int = 0
    abstract: str | None = None