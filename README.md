# Trading Post-Mortem AI — Multi-Agent Pipeline

A production-shaped multi-agent system that audits options-trading logs and
generates a markdown post-mortem report — built to demonstrate the patterns
real AI/ML teams expect in 2026: **deterministic guardrails**, **structured
LLM output via forced tool-calling**, **stateful graph orchestration**, and
**a tested, containerized, CI-checked codebase** — not just a prompt wrapper.

## Why this design

The original spec called for a linear 4-step pipeline. Two changes were made
to make it closer to what ships in production:

1. **Conditional graph routing, not pure linear.** If the deterministic
   guardrail finds a critical error (e.g. a missing `shown_profit` column),
   the graph short-circuits straight to a reporting node instead of burning
   LLM calls on unusable data. This is the difference between a toy chain
   and an actual state machine.
2. **Forced tool-calling for structured extraction**, not "please respond in
   JSON." The ingestion agent calls Claude with `tool_choice` pinned to a
   schema, then re-validates every record with Pydantic before it's trusted
   downstream. Free-text JSON parsing is a common source of silent failures
   in real systems — this avoids it entirely.

It also upgrades the model reference from Claude 3.5 Sonnet to **Claude
Sonnet 4.6**, adds **real market data** via `yfinance` with a clearly-labeled
mock fallback (rather than mocking unconditionally), and adds the things a
hiring manager actually checks: tests, CI, and a Dockerfile.

## Architecture

```
START
  │
  ▼
validate_data  (deterministic — Pandas, zero LLM calls, zero silent drops)
  │
  ├── critical error ──────────────────► synthesize_critique (abort report)
  │
  ▼ (ok)
ingest_trades  (Claude + forced tool-calling → Pydantic-validated trades)
  │
  ▼
enrich_market_context  (yfinance real data, mock fallback if offline)
  │
  ▼
synthesize_critique  (Claude → final markdown report)
  │
  ▼
END
```

State is a single `TypedDict` (`SharedState`) threaded through every node —
each node reads what it needs and returns a partial update that LangGraph
merges back in.

## Project layout

```
trading-postmortem-ai/
├── src/
│   ├── state.py        # SharedState TypedDict
│   ├── validation.py   # Module 1 — deterministic guardrail
│   ├── agents.py        # Modules 3 & 4 — LLM ingestion/enrichment/synthesis
│   └── graph.py          # Module 2 — LangGraph topology + conditional routing
├── app.py                # Module 5 — Streamlit dashboard
├── main.py               # CLI entry point
├── tests/test_validation.py  # Unit tests for the guardrail (no API calls)
├── sample_data/sample_trades.csv  # Seeded with a duplicate + a bad value
├── Dockerfile
├── .github/workflows/ci.yml   # Runs tests on every push
└── requirements.txt
```

## Setup

### Windows — one command

```powershell
.\setup.ps1
```
This checks your Python version, creates the venv, and installs only the
core dependencies needed for mock mode (see below). If it warns about your
Python version, install 3.11-3.13 from [python.org](https://www.python.org/downloads/)
and re-run it.

### Manual setup (any OS)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Tip: Use a stable Python release — 3.11, 3.12, or 3.13. Very new releases
> (e.g. 3.14 at time of writing) and pre-release builds sometimes lack
> pre-built wheels for these packages, which can make installs hang or fail.

**Note on dependencies:** `requirements.txt` only includes what's needed to
run in mock mode — `pandas`, `pydantic`, `streamlit`, `langgraph`, `pytest`.
The Anthropic SDK, `python-dotenv`, and `yfinance` are *not* required unless
you want real Claude-generated reports — see below.

### Running it for free (no API key)

**You don't need an Anthropic API key to try this project.** If
`ANTHROPIC_API_KEY` isn't set, every LLM-driven node automatically falls back
to a deterministic, rule-based implementation — same graph, same validation
guardrail, same Streamlit dashboard, just template-based instead of
Claude-written text for the ingestion normalization and the final report
prose. The fallback is always labeled clearly in the output ("MOCK MODE")
so it's never mistaken for a real model response, and the underlying numbers
(profit totals, row counts, flagged issues) are always real, computed
figures — only the natural-language reasoning is templated instead of
generated.

This is on by default — `requirements.txt` alone is enough, no `.env` file needed.

### Running it for real (with an API key)

```bash
pip install -r requirements-llm.txt   # adds anthropic, python-dotenv, yfinance
cp .env.example .env                   # then add your ANTHROPIC_API_KEY
```
With the key set, `ingest_trades` and `synthesize_critique` automatically
switch to calling Claude Sonnet 4.6 instead — nothing else in the code
changes.

## Run it

**CLI:**
```bash
python main.py sample_data/sample_trades.csv --out report.md
```

**Dashboard:**
```bash
streamlit run app.py
```

**Tests** (no API key needed — the guardrail is pure Python):
```bash
pytest tests/ -v
```

**Docker:**
```bash
docker build -t trading-postmortem-ai .
docker run -p 8501:8501 --env-file .env trading-postmortem-ai
```

## Verified behavior

The validation guardrail, the conditional graph routing, and the free mock
mode were all run and tested directly while building this:

- 7/7 unit tests pass (`pytest tests/`).
- On the seeded sample CSV (which contains a duplicate `execution_id` and a
  malformed `shown_profit` value), **all 7 rows are retained** — both issues
  are flagged in `validation_logs`, none are dropped or silently fixed.
- On a CSV missing the `shown_profit` column, the graph correctly routes to
  the abort branch and returns a clear failure report **without calling the
  LLM at all**.
- With no `ANTHROPIC_API_KEY` set, `python main.py sample_data/sample_trades.csv`
  runs the full pipeline end-to-end (validation → ingestion → enrichment →
  synthesis) and produces a labeled mock report with real computed totals —
  zero API calls, zero network access required.

## Extending this for a portfolio / interview talking point

- Swap the mock-fallback market data for a paid feed (e.g. Polygon.io) by
  only touching `_fetch_real_market_data` in `agents.py` — nothing else
  changes, because the node contract is stable.
- Add a `human_review` node with a LangGraph interrupt before
  `synthesize_critique` for a human-in-the-loop approval step.
- Swap `StateGraph` checkpointing in for persistence across sessions
  (LangGraph supports this natively) if you want multi-session memory.
