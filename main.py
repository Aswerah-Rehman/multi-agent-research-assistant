
import json

from agents.analyst import run_analyst
from agents.researcher import run_researcher
from agents.reviewer import run_reviewer

TOPIC = "The role of deep learning in medical image registration"

# Step 20: Find and rank research papers
research = run_researcher(TOPIC)

print("Queries:", research.queries)
print("\nPapers found:")

for p in research.papers:
    print(f"  {p.year} | {p.title}")

# Step 21: Analyze papers against the research topic
analyses = run_analyst(research.papers, TOPIC, max_papers=6)

# Review papers and reject irrelevant sources
report = run_reviewer(analyses, research.papers)

print("\nSource checks:")

for c in report.source_checks:
    print(f"{'OK ' if c.usable else 'BAD'} {c.title}  {c.issues}")

print("\nThemes:", report.common_themes)
print("Gaps:", report.research_gaps)
print("Contradictions:", report.contradictions)

# Save results
with open("data/examples/research_result.json", "w") as f:
    f.write(research.model_dump_json(indent=2))

with open("data/examples/analysis.json", "w") as f:
    json.dump([a.model_dump() for a in analyses], f, indent=2)

with open("data/examples/review.json", "w") as f:
    f.write(report.model_dump_json(indent=2))

print("\nResults saved successfully!")
