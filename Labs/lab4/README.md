# Lab 4: PhishDesk

PhishDesk is a two-agent phishing report desk for employees of a fictional company, Tavor Freight. A **Defender** agent classifies each request, Python code routes it, and an **Analyst** agent answers with three Python tools and its own knowledge.

- [AGENT.md](AGENT.md): system specification
- [REPORT.md](REPORT.md): lab report, including the Part A answers, results and reflection
- [evidence/](evidence): screenshots and the Part A transcript
- [evaluation/test_results.md](evaluation/test_results.md): live test results, with links to the transcripts

## Run

You need Python 3.12 or 3.13 and [uv](https://docs.astral.sh/uv/). From this folder:

```powershell
uv sync
```

```powershell
uv run streamlit run app.py
```

Open <http://localhost:8501> and stop with Ctrl+C.

**Demo mode** is the default. It needs no key: model replies are scripted for the prompts in the example picker, and the Python tools are real.

**Groq mode** uses live models. Copy `.env.example` to `.env.local`, fill in the two keys (one key can serve both) and select Groq in the app. Git ignores `.env.local`.

## Test

The offline tests need no key:

```powershell
uv run pytest -q
```

The live evaluation needs Groq keys, takes about 10 minutes and overwrites the results of run 2 in `evaluation/`:

```powershell
uv run python evaluate.py
```

## Credit

PhishDesk is built on the course's reference project, the train ticket assistant in [HIT-ai-cybersecurity-labs, lab 4](https://github.com/melofon/HIT-ai-cybersecurity-labs/tree/main/labs/lab4%20LLM%20Agent%20Workflow).

- **Adapted from it:** `lab_support/runtime.py` (Groq setup and trace), the page structure of `app.py`, the scripted demo approach, the project settings, and the overall pattern of a shared scope, a Defender with structured output and a score threshold.
- **New here:** the phishing desk scope and instructions, the `prohibited_part` flag, the clarify route, all of `tools.py`, the tests and `evaluate.py`.

The code and documents were written with the help of Claude Code, an AI assistant.

## Files

| File | Content |
| --- | --- |
| `agents.py` | Shared scope, both agents and the Defender's output format |
| `workflow.py` | Thresholds, router and fixed replies |
| `tools.py` | Simulated data, the tools and their Python-enforced limits |
| `app.py` | Streamlit interface |
| `evaluate.py` | Live test cases and Defender metrics |
| `lab_support/` | Model setup, trace and scripted demo replies |
| `tests/` | Offline tests |
