from agents.researcher import run_researcher

result = run_researcher("The role of deep learning in medical image registration")

print("Queries used:", result.queries, "\n")
for p in result.papers:
    print(f"{p.year} | {p.cited_by_count} cites | {p.title}")
    print(f"   {p.url}")

with open("data/examples/research_result.json", "w") as f:
    f.write(result.model_dump_json(indent=2))