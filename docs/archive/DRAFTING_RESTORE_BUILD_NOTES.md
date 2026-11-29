# Drafting restore — build notes (27 Nov 2026)

## What was done

Restored `backend/simulation/drafting.py` (960 lines, Phase 3D Layer 2
LLM slot-filling) into the refactor tree. Phase 1 Step 5 had cut it;
the cut was sequencing, not rejection — drafting is authoring-time
tooling, not the diagnosis loop — and the twin work now needs the
workflow visible again.

## The human-approval gate (already in the module, verified)

- Authorization states enforced in code (`DraftAuthorization`):
  `draft → candidate → in review → approved / rejected / needs revision`.
  Approving requires a reviewer AND a checklist hash
  (`ApprovalRecord`); a bare approve raises `ValueError`. Verified by
  test: bare approve blocked, signed approve works, illegal
  `draft → approved` blocked.
- Candidate versions are `0.x` and compile ONLY inside
  `sandbox_archetype_library` (in-memory test twin, never persisted,
  never pinned to an approved twin). Only approved versions can pin.
- Library improves through repeated human review: the bounded revision
  loop (max 2 rounds, structured rejection reasons, re-draft flagged
  fields only) — after the cap a human writes it (Layer 1 fallback).
- Six pre-review code checks, zero LLM judgement: schema, value
  provenance (quarantine, never silent drop), port-signature collision,
  template executability, oracle (O1–O5), binding (§8 unique-match).

## Adaptations for the refactor tree (minimal — the tool is NOT being perfected)

1. `from backend.llm import gateway` →
   `from backend.llm.model_router import gateway` (identical
   `complete_result` interface, verified).
2. Oracle import: the oracle moved to `benchmark/oracle.py` in Phase 3
   and backend code must not import the harness scorer at module level.
   Check 5 now imports it lazily and, if unavailable, returns a visible
   FLAG ("oracle tooling unavailable — O1–O5 were NOT run") so the draft
   continues to review with the flag on it. It never silently passes.
3. Tests updated: `test_step5_cuts.py` (drafting removed from
   CUT_MODULES), `test_twin_verifier_service.py`
   (`test_drafting_restored_with_human_approval_gate` — gate enforced,
   plus a scan that no runtime module imports drafting;
   `test_oracle_moved_to_harness_scorer` allowlists drafting.py only,
   with the reason recorded),
   `test_phase3d_layer2_layer3.py` (docstring).

## Verification

- `py_compile` clean; module imports in the refactor tree.
- Smoke: approval state machine (bare approve blocked, signed approve
  works, illegal transition blocked); `archetype_to_draft` round-trip
  of the `transmission` archetype (10 rows); sandbox register/restore
  works. Note: check 3 correctly REJECTS the round-trip draft — it
  copies the existing archetype's port signature with no distinguishing
  evidence ("indistinguishable from transmission"). That is the check
  working as designed, not a failure; the round-trip is a calibration
  baseline, not a submittable draft.
- `pytest tests/test_twin_verifier_service.py tests/test_step5_cuts.py
  tests/test_phase3d_layer2_layer3.py`: **41 passed**. (The phase1 venv
  needed `celery`, `prometheus_client`, `redis` added to collect the
  twin-verifier service tests — test-only env, not project deps.)

## What this is NOT

- Drafting is NOT wired into any runtime path: nothing in `backend/`
  imports it (enforced by test). No diagnosis session calls it.
- Results/demo twins are authored directly (by Muse), not through this
  tool. The tool shows the workflow — LLM drafting + human review can
  lead to a twin like the ones being built — and stays usable for it.
  It is not being perfected; the twin data is the work.
- The delivered zip (`crater-refactor-phase3.zip`) is now stale: it
  does not contain the restored `drafting.py`. Refresh it when the twin
  work lands, before the handoff run.
