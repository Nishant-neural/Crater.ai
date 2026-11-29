# Crater.ai — Machine Intelligence for Complex Physical Products

> **Research prototype, not production software.** Crater.ai diagnoses
> complex physical machines from their manuals, schematics and expert
> knowledge — and proves a repair in a deterministic digital twin
> *before* a technician touches the machine.

![Status: prototype](https://img.shields.io/badge/status-prototype-orange)
![Python](https://img.shields.io/badge/python-3.11+-blue)
![Tests](https://img.shields.io/badge/tests-68%20files-green)
<!-- Add a real CI badge here once .github/workflows/ci.yml lands -->

<!-- TODO: replace with a real screenshot or 60-second GIF of a diagnosis session -->
<!-- ![Diagnosis session](docs/images/diagnosis-session.png) -->

---

## What it does

A technician enters a symptom. Crater.ai:

1. Ingests the machine's manuals — text, tables, diagrams, OCR.
2. Builds a structured machine model — components, connections,
   signals, states, failure modes, procedures — instead of treating
   the manual as unrelated text chunks.
3. Retrieves evidence with hybrid search (semantic + BM25) plus
   graph expansion over the machine model, then reranks it.
4. Runs a diagnostic loop: rank hypotheses, ask the next most
   discriminating question, update on the technician's answer.
5. Recommends a repair, then **verifies it in a digital twin**
   before the repair is trusted.

The twin is a deterministic state machine. Its transitions come
only from explicit simulation rules or approved library templates —
never from an LLM improvising physics. A diagnosis is never
concluded on a twin result the twin cannot express.

## Why this exists

Most RAG systems answer from chunks. That fails on machines,
because the same component is named differently in different
sections, a wiring diagram is the identity of a component, and a
wrong repair costs real downtime.

Crater.ai's bet is: **prove the fix, don't just cite it.**

- Facts are kept independent of chunks; a bad fact is quarantined,
  not a whole chunk dropped.
- Ambiguous links are left open, not guessed.
- An unseen fault gets ranked best guesses + a discriminating test,
  never a bare "unavailable".

## Results — measured, not claimed

Benchmark harness in `benchmark/` (15 cases, Miller + OMNIPRO).
Phase 1 gate, 21–23 Nov 2026:

| Machine | Top-5 diagnosis | Citations | Discriminating question |
| --- | --- | --- | --- |
| Miller (38 cases) | 22 / 38 | 79 / 79 | 17 / 17 |
| OMNIPRO 220 (35 cases) | 24 / 35 | 35 / 35 | 8 / 9 |

Proof twins (hand-authored, human-approved 28 Nov 2026, in `frozen/`):

| Twin | Transitions | Twin check |
| --- | --- | --- |
| Miller | 1,147 | 13 / 38 faults reproduce their documented symptom |
| OMNIPRO 220 | 648 | O2 20 / 35, O3 57 / 58 fault pairs distinguishable |

Honest limits: the live ingested twins still have 1 transition each
until the approved proof twins are promoted on the deployment
machine (`scripts/promote_proof_twins.py --apply`). Top-1 accuracy
is low; top-5 plus the right next question is the working loop.
No auth, no multi-tenancy, no production hardening yet.

Reproduce it: `benchmark/harness.py` + the frozen reports in
`frozen/` and `benchmark/evaluations/`. See `docs/evaluation.md`.

## Architecture

```text
Manuals / schematics / expert notes
        ↓  multimodal ingestion (text, tables, diagrams, OCR)
Persisted machine facts (per-fact quarantine)
        ↓  global integration (code-first, no merge on name alone)
Canonical machine model (components, signals, states, procedures)
        ↓  hybrid + graph-aware retrieval, reranking
Diagnostic agent (LangGraph loop: hypothesise → ask → update)
        ↓  repair recommendation
Digital-twin verifier (deterministic simulation, fault injection)
```

Services (`docker-compose.yml`, 11 containers):

| Service | Job |
| --- | --- |
| `gateway` | API entry, rate limits, auth shim |
| `ingestion` | PDF → chunks → facts → model |
| `diagnosis-agent` | Retrieval + diagnostic loop |
| `twin-verifier` | Deterministic twin + verification jobs |
| `frontend` | Technician diagnostic workstation (React + Vite) |
| `postgres`, `qdrant`, `redis` | Metadata, vectors, queues |

Contracts: `contracts/` (OpenAPI per service).
Tests: `tests/` — 68 files, unit + integration + contract + oracle.

## Quickstart

```bash
git clone https://github.com/Nishant-neural/Crater.ai.git
cd Crater.ai
cp .env.example .env        # add your LLM keys, or run in mock mode below
docker compose up --build
```

Open the frontend at `http://localhost:5173`
(or the gateway at `http://localhost:8000` — see `docker-compose.yml`).

No API key? Run the benchmark with the mock LLM instead:

```bash
python benchmark/harness.py --help
```

See `docs/` for the full setup, including Tesseract OCR and Qdrant.

## Tech stack

Python 3.11, FastAPI, LangGraph, SQLAlchemy + Alembic, Postgres,
Qdrant, Redis + Celery, sentence-transformers, React 19 + Vite.
LLM providers are swappable (Anthropic / Gemini / OpenRouter)
behind `backend/llm/provider.py` — extraction, diagnosis and
reranking can use different providers.

## Repository structure

```text
.
├── backend/            # monolith source the services are split from
├── docker/             # per-service Dockerfiles + Traefik config
├── docker-compose.yml  # 11 services, one command to run
├── contracts/          # OpenAPI specs per service
├── benchmark/          # harness, oracle runner, evaluations
├── frozen/             # approved twins + frozen benchmark reports
├── families/miller/    # Miller twin mapping (edges, faults, repairs)
├── frontend/           # React diagnostic workstation
├── scripts/            # promote_proof_twins.py, smoke checks
├── tests/              # 68 test files
└── docs/               # architecture, evaluation, decisions
    └── archive/        # build notes — working diary, not front-page docs
```

## Limitations

- Prototype: no auth, no multi-tenancy, no production hardening.
- Ingestion is the slow, expensive step; diagnosis is cheap once
  the model is built.
- Schematic extraction is vision-LLM based, not pixel-perfect CAD.
- The twin only expresses what its simulation rules cover;
  adjustment-type causes (e.g. "insufficient wire-feed pressure")
  are held as unproven, not faked as verified.

## License

MIT — see `LICENSE`.
