from agents.writer import run_writer
from workflow.research_graph import run_pipeline

TOPIC = "The role of deep learning in medical image registration"

state = run_pipeline(TOPIC)
markdown = run_writer(TOPIC, state["analyses"], state["papers"], state["review"])

with open("data/examples/report.md", "w") as f:
    f.write(markdown)
print(markdown)
