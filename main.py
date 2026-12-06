import json

from models.tools.paper_search import search_papers

query = "deep learning medical image registration"
papers = search_papers(query, max_results=10)

for p in papers:
    print(f"{p.year} | {p.title}")
    print(f"   {', '.join(p.authors[:3])}")
    print(f"   {p.url}\n")

with open("data/examples/results.json", "w") as f:
    json.dump([p.model_dump() for p in papers], f, indent=2)
print(f"Saved {len(papers)} papers to data/examples/results.json")