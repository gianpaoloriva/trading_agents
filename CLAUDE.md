# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Pantheon is a simulated backtest arena where 10 trading agents — each one a Greek deity — compete with **distinct strategies, distinct LLM providers, and (planned) distinct analytical toolkits**. The goal is to make divergence in cognitive style visible and measurable, not to predict markets.

The project is **pre-code**: only scaffolding (folders, configs, persona prompts) exists. All Python modules are empty `__init__.py`. The phased work order lives in `TODO.md`; check it before starting work and update it as phases close.

## Architecture mental model (the part that requires multiple files)

Each agent at runtime is the composition of three things:

```
PantheonAgent
├── Strategy / Skill kit   (strategies/, deterministic indicator/analytical code)
├── LLM Agent              (pydantic_ai.Agent: model + system prompt + tools)
└── Market feed            (markets/<type>.py — synthetic in milestone 1)
```

**Two-layer cognition.** Deterministic strategy code produces signals/features. The `pydantic_ai.Agent` receives them plus a windowed market view and emits a typed `Decision(action, quantity, reasoning, confidence)`. Strategies/skills are testable without LLM calls; the LLM adds interpretation but cannot drift off-schema (Pydantic AI validates output).

**Skill kit pattern (planned, not yet built).** Beyond a single fixed strategy, each god will get a *toolkit* of pure analytical Python functions registered as Pydantic AI tools (`agent.tool_plain(fn)`). The model chooses which tools to invoke per tick — this is what makes agents cognitively distinct, not just numerically tuned. Skills will live in `strategies/skills/<domain>.py` (macro, momentum, valuation, seasonal, volatility, ...). Each god will reference its kit via `skill_kit:` in `config/agents.yaml`. The current `strategy: { type, params }` block in the YAML is a v0 placeholder to be replaced.

**System prompt composition.** The actual system prompt sent to a model is *not* what's literally in `agents.yaml`. It will be composed at runtime by a still-to-be-written `llm/prompt_builder.py` as:

```
llm/prompts/_base.md       (invariants: contest rules, Decision schema, hard constraints)
+ llm/prompts/<god>.md     (persona: identity, cognitive style, voice, examples)
+ auto-generated skill-kit description from registered tool docstrings
```

`agents.yaml` only points to the persona via `prompt_file:`.

**LLM provider abstraction.** `agents.yaml` has a top-level `models:` block with logical aliases (`claude_opus`, `ollama_llama8b`, ...). Each agent references an alias, never a provider/model pair directly. Swapping a model for one agent = one YAML line; swapping the model behind an alias for many agents at once = one YAML line.

**Determinism vs intelligence.** The "same data → same decision" rule (inherited conceptually from AITL) is intentionally softened: deterministic strategies/skills + `temperature=0` on LLMs + caching of LLM calls keyed on `(agent_name, market_state_hash)` give reproducible backtests without forcing the LLM into a pure narrator role.

**Persistence.** Ticks, decisions, reasoning, and portfolio snapshots all go into a single SQLite file (`PANTHEON_DB_PATH`, default `data/pantheon.db`). The Streamlit dashboard reads the same DB — there is **no HTTP API in milestone 1**. FastAPI is intentionally deferred until live paper-trading.

## Files to read first

When picking up cold, read in this order:

1. `README.md` — pantheon table (god ↔ strategy ↔ LLM ↔ market) and architecture overview
2. `TODO.md` — phase-by-phase work plan, marks current progress
3. `config/agents.yaml` — the canonical registry; nothing about an agent should exist that is not reflected here
4. `llm/prompts/_base.md` — invariants every agent must satisfy at runtime
5. `llm/prompts/zeus.md` and `llm/prompts/hermes.md` — the only two fully-written personas

## Non-obvious rules

- **8 of 10 personas are stubs.** `athena`, `apollo`, `ares`, `poseidon`, `hades`, `dionysus`, `artemis`, `hephaestus` markdown files contain explicit `TODO` markers in `## Stile cognitivo`, `Buoni esempi`, `Da evitare`. Do **not** flip `enabled: true` in `agents.yaml` for any of these until the persona is expanded.
- **Active pilots are Zeus + Hermes.** Deliberately one Anthropic and one Ollama, so the multi-provider abstraction is exercised end-to-end before scaling to 10.
- **Persona files are the source of truth for character.** Don't put persona text in YAML or Python. The `domain:` one-liner in YAML is just a human label.
- **`AITL/` is a separate, excluded project.** Sibling folder with its own `.git/` (AI Trading League). It inspired the contest concept but is **not** part of Pantheon's codebase. `.gitignore` excludes it. Never add or modify files inside `AITL/` from work on this repo.

## Conventions

- **Italian** for user-facing artifacts: README, TODO, persona prompts (`_base.md` and per-god `.md`), commit messages, and YAML comments.
- **English** for code, identifiers, type hints, log messages, exceptions.
- Persona file basename matches the YAML key in lowercase (`zeus:` → `zeus.md`).
- Pydantic models for LLM outputs (e.g. `Decision`) live near where they're used; the framework choice (Pydantic AI) means schemas double as runtime validation.

## Commands

`pyproject.toml` declares dependencies and a `dev` extra. Once code lands:

```bash
pip install -e ".[dev]"                       # install project + dev deps
pytest                                        # run all tests
pytest tests/path/to/test_x.py::test_y        # single test
ruff check .                                  # lint (config in pyproject.toml)
mypy .                                        # type check
streamlit run dashboard/app.py                # dashboard (once it exists)
```

The backtest runner (planned: `engine/backtest.py`) is not yet implemented. When you add it, document its CLI flags here.

## Environment

`.env.example` lists the keys the project consumes:

- `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY` — only required if an enabled agent uses that provider
- `OLLAMA_HOST` — default `http://localhost:11434`
- `PANTHEON_DB_PATH` — SQLite location
- `PANTHEON_LOG_LEVEL`
- `PANTHEON_DRY_RUN=true` — skips LLM calls and uses template reasoning; meant for fast tests
