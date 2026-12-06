import json

from agents.analyst import run_analyst
from models.schemas import ResearchResult

with open("data/examples/research_result.json") as f:
    research = ResearchResult.model_validate_json(f.read())

analyses = run_analyst(research.papers, max_papers=5)

for a in analyses:
    print(f"\n{a.title}")
    print(f"  method:   {a.method}")
    print(f"  findings: {a.key_findings}")
    print(f"  quote verified: {a.quote_verified}")

with open("data/examples/analysis.json", "w") as f:
    json.dump([a.model_dump() for a in analyses], f, indent=2)
print(f"\nAnalyzed {len(analyses)} papers")