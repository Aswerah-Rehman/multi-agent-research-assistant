from workflow.research_graph import run_pipeline

TOPIC = "The role of deep learning in medical image registration"

state = run_pipeline(TOPIC)
review = state["review"]

print("\n--- RESULT ---")
for c in review.source_checks:
    print(f"{'OK ' if c.usable else 'BAD'} {c.title}  {c.issues}")
print("\nThemes:", review.common_themes)
print("Gaps:", review.research_gaps)
print("Contradictions:", review.contradictions)

with open("data/examples/final_state.json", "w") as f:
    f.write(review.model_dump_json(indent=2))