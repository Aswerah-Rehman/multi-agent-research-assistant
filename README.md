# 🔬 Multi-Agent Research Assistant

A multi-agent AI system that takes a research topic, finds **real** academic papers, analyses them, checks the evidence, and writes a cited report. Built with Python, LangGraph, Pydantic and Streamlit.

> **Design rule:** the AI never invents papers or references. Every paper and link comes from the [OpenAlex](https://openalex.org) API, and the reference list is built by code from that metadata, not written by the language model.

![App screenshot](docs/screenshots/sources.png)

## Features

- **Four specialised agents** (Researcher, Analyst, Reviewer, Writer) orchestrated as a LangGraph workflow
- **Review loop:** if the Reviewer approves too few sources, the graph goes back and searches again with new queries
- **Evidence checking:** the Analyst must return a quote from the abstract, and code verifies the quote really appears there
- **Relevance filtering:** off-topic papers are flagged and excluded
- **Human approval step:** tick or untick sources in the UI before the report is written
- **Citation safety:** citation numbers the model invents are removed automatically
- **Exports:** Markdown and PDF
- **Free to run:** works with a local model through [Ollama](https://ollama.com), or any OpenAI-compatible API
- **Tested:** 18 automated tests that run without an LLM

## Architecture

```mermaid
flowchart LR
    T[Research topic] --> R[Researcher]
    R --> A[Analyst]
    A --> V[Reviewer]
    V -- "too few usable sources" --> R
    V -- "enough sources" --> H[Human approval]
    H --> W[Writer]
    W --> O[Report: Markdown / PDF]
```

| Agent | What it does | Real data or AI? |
|---|---|---|
| Researcher | Writes search queries, searches OpenAlex, ranks and de-duplicates results | AI writes queries only; papers are real |
| Analyst | Extracts method, findings, limitations and an evidence quote from each abstract | AI, checked by code |
| Reviewer | Verifies quotes, checks relevance, DOI and citations; finds themes and gaps | Code plus AI |
| Writer | Writes the summary and comparison with `[n]` citations | AI prose; references built by code |

Every agent returns **Pydantic-validated** output. If the model returns malformed JSON, the error is sent back to it and it retries.

## Project structure

```
agents/      researcher.py, analyst.py, reviewer.py, writer.py
tools/       paper_search.py (OpenAlex), llm.py (structured LLM calls), pdf_export.py
workflow/    research_graph.py (LangGraph workflow)
models/      schemas.py (Pydantic models)
api/         server.py (FastAPI backend)
web/         index.html, style.css, app.js (frontend)
app/         streamlit_app.py (alternative interface)
tests/       unit and workflow tests
data/examples/   example outputs
```

## Installation

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Aswerah-Rehman/multi-agent-research-assistant.git
cd multi-agent-research-assistant
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:

```
OPENALEX_EMAIL=your_email@example.com
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=your-model-name
```

### Option A: free local model (Ollama)

1. Install [Ollama](https://ollama.com) and open it
2. Pull a small model, for example `ollama pull llama3.2`
3. Set `LLM_MODEL` in `.env` to the model name shown by `ollama list`

### Option B: any OpenAI-compatible API

Set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` for your provider. No code changes are needed.

## Usage

```bash
uvicorn api.server:app --port 8000
```

Open **http://127.0.0.1:8000** in your browser (and make sure Ollama is running).

1. Enter a research topic, or click an example, and press **Run research**
2. Watch the four agents work, one card at a time
3. In the **Sources** tab, untick any source you don't trust
4. Click **Generate report**, then download it as Markdown or PDF

Example topic: *The role of deep learning in medical image registration*. See [`data/examples/`](data/examples/) for a full example run.

An alternative Streamlit interface is also included: `streamlit run app/streamlit_app.py`.

## Tests

```bash
python -m pytest -v
```

The 18 tests use fake LLM responses, so they are fast and need no model or internet connection. They cover the evidence quote check, the invented-citation stripping, the Reviewer's rules, the retry loop and the stop conditions, and PDF generation.

## Design decisions

- **Hallucination control:** the LLM never produces paper metadata. It only writes queries, analyses and prose, and a step in code verifies each quote against the real abstract.
- **Provider independence:** all LLM calls go through one function (`tools/llm.py`), so the model can be changed from `.env`.
- **Small-model reliability:** structured output is validated and retried, because small local models often return imperfect JSON.

## Limitations

- Analysis uses **abstracts only**, not full paper text
- Small local models are noisy at judging relevance, which is why the human approval step exists
- Only OpenAlex is searched
- Claims in the report are cited but not yet automatically checked against their source sentences

## Roadmap

- Claim-level citation verification
- BibTeX export
- Full-text PDF reading and question answering
- Research history saved in SQLite

## Tech stack

Python · LangGraph · Pydantic · OpenAlex API · FastAPI · HTML/CSS/JavaScript · Streamlit · Ollama / OpenAI-compatible LLMs · fpdf2 · Pytest

## Screenshots

| Home | Agents working |
|---|---|
| ![Home](docs/screenshots/home.png) | ![Progress](docs/screenshots/progress.png) |

| Source review | Final report |
|---|---|
| ![Sources](docs/screenshots/sources.png) | ![Report](docs/screenshots/report.png) |
