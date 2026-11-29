# Miller twin + Fix A / Fix B — build notes (27 Nov 2026)

## What this build is

Three pieces, all in `~/workspace/crater-refactor/`:

1. **Fix A** — turn-bound endings no longer rewritten into questions.
2. **Fix B** — link transitions never silently default to the OMNIPRO
   edge list; every machine compiles with its own reviewed list (or
   none, loudly).
3. **The Miller proof twin** — hand-authored from Owner's Manual OM-230
   693C, measured honestly against the Miller oracle (O1–O5):
   **13/38 (34%), O1 pass, O3 70/71**. That is the twin's honest
   ceiling as built; the 25 blocked rows are itemised below, not hidden.

## Fix A — turn-bound overwrite

Root cause (verified in code): `backend/diagnostics/graph.py`
`persist_node` appends a `diagnosis_unavailable` timeline entry when
`result["turn_bound_reached"]` (set by `agent.py`
`_apply_forced_safeguards`), but `backend/api/routes/diagnostics.py`
`_apply_early_tournament` only guarded the step rewrite with
`_unexpressible`. A turn-bound ending was rewritten into a
discriminating-test question and the session stayed `active` forever
(`DiagnosticStatus` has only active/concluded/escalated-legacy — no
unavailable status).

Fix (`diagnostics.py:710-714`): `_turn_bound` = any timeline entry of
kind `diagnosis_unavailable` at `state.turns_taken`; the rewrite runs
only `if discriminating is not None and not _unexpressible and not
_turn_bound:`.

Test: `tests/test_verify_before_conclusion.py`
`test_early_tournament_does_not_rewrite_turn_bound_ending`. Verified 4
passed in the `-k "early_tournament or turn_limit or turn_bound"`
selection, and mutation-checked — removing `and not _turn_bound`
makes it FAIL, restoring it makes it pass.

## Fix B — silent OMNIPRO edge-list fallback

`backend/simulation/edges.py` gained
`load_edge_list_for_product(manufacturer, model, family=None)`,
mirroring `load_seed_for_product`. `compiler.py`
`compile_machine_model(model, *, name, description="",
edge_list=None)` emits NO link transitions plus a loud warning when
`edge_list=None` — the OMNIPRO list is never a default.

Wired call sites: `backend/api/routes/simulation.py`
`compile_revision` (product-based lookup);
`backend/simulation/drafting.py:816` (sandbox compile, OMNIPRO list
explicitly); `benchmark/run_phase3a_baseline.py` (product-based);
`run_phase3b_oracle.py` / `run_phase3c_oracle.py` (proof = OMNIPRO
list, crater = product-based); `benchmark/run_phase4_offtable.py`
(proof = OMNIPRO list).

Deliberately NOT touched: `backend/api/routes/diagnostics.py:225`
and `backend/simulation/repair_actions.py:281` call
`load_edge_list()` directly (not via the compiler) as an explicit
OMNIPRO fallback for the upstream walk / repair-action downstream
lookup — a different code path, out of scope.

Docker: `docker/gateway/Dockerfile` (after `COPY benchmark`) and
`docker/twin-verifier/Dockerfile` (after `COPY alembic`) now have
`COPY families ./families`, so `families/miller/edges.json` is
reachable inside the images.

Product-row compatibility: the live DB product row for the Miller
machine is ingested as manufacturer `"miller"`, model `"220"`,
family `"220"` (product id
`01c956e5-84e5-484c-a280-ee9e15c348a0`). Candidate rows
`("miller", "220", …)` and `("miller", "220 220", …)` point at the
Miller list, with a comment recording that **the product row itself
needs correcting** (to Miller Electric / 252 / Millermatic) before the
live compile route picks the seed up. Verified live:
`("Miller Electric","252","Millermatic")` → `miller-edge-list-v1`,
28 edges; `("miller","220","220")` → same;
`("Harbor Freight","220","OMNIPRO")` → `omnipro-edge-list-v3`,
20 edges.

Test fallout (not a compiler regression): 5 failures in
`tests/test_phase3b_archetypes.py` — fixtures compiled the OMNIPRO
proof model without `edge_list`, so under the no-default rule they
correctly got no links. Fix: fixtures pass the OMNIPRO list
explicitly (same fix applied in `test_benchmark_oracle_runner.py`,
`test_phase5_learning.py`, `test_phase4_backtracking.py`,
`test_phase456_readiness_repairs.py`,
`test_phase456_followup_walk.py`). `test_phase2_dedupe.py:148`
deliberately left alone (asserts exactly 4 seed transitions on a
model with no archetype-bound entities). 7 failures in
`test_benchmark_oracle_runner.py` were a pre-existing path bug
(`WORKSPACE = REPO.parents[1]` = `/home/hatch`; oracle files live
under `~/workspace/crater-benchmarks/evaluations/`; fixed to
`WORKSPACE = REPO.parent`). Re-run after both fixes:
**38 passed, 0 failed** for those two suites (511s).

## The Miller proof twin

Files: `backend/simulation/miller_proof.py` (34 entities, 28
relations, 42 states, 2 quantities; `observable_paths()` with the 7
reviewed mapped ports; `build_test_models()` modelling 26 tests, 9
deliberately unmodelled),
`backend/simulation/golden_rules/miller_wire_feed.json` (seed
`miller-wire-feed-v1`, 16 rules after the fixes below),
`benchmark/run_miller_proof.py` (builds model + seed + Miller edge
list, runs O1–O5 over the 38 twin-expressible rows of
`c002b-miller.json`; writes
`frozen/miller-proof-report-<UTC date>.json`),
`families/miller/edges.json` (now **v2**, 31 edges).

Design rule for the seed: a rule writes only (a) a component's own
`fault` field remapping a non-library fault value to a library one,
(b) a free observable field no archetype row writes (`weld_output`,
`wire_speed`), or (c) a field of an unbound component — so no seed
rule fights an archetype row in the compiler lint.

### Reviewer decisions (in the `miller_proof.py` docstring — Nishant
### must approve/overturn as human reviewer)

1. `gas_flow@gun` reads the gas nozzle (not the gun): gas leaving
   the gun must pass the nozzle, so a plugged nozzle (miller-53)
   stays visible. This contradicts
   `families/miller/observable_paths.json`, which maps it to the gun
   and says a plugged nozzle must drive that port absent via a seed
   rule — the proof twin took the other branch, recorded.
2. Gun Liner / Cable Liner = ONE physical liner; both names kept as
   fault entry points, seed forwards gun-liner faults onto the
   cable-liner path. Explicit modelling decision, not a silent merge.
3. The live twin's 11 missing components are ADDED in the proof twin
   from the manual (a proof twin is authored from the manual, not the
   ingested snapshot — the live ingested twin still lacks them; that
   is an ingestion gap).
4. `meter_display` / `weld_quality` / `arc` stay explicitly
   unmodelled, exactly as the mapping records.
5. Power/control head completion (27 Nov 2026, after the 9/38 run):
   three power links are real edges in the Miller edge list v2
   (input-power → breaker → receptacle; unit → board) and three board
   control relations are relations-only (board → drive motor, board →
   solenoid, board → unit): the board's `control_out` carries no
   nominal value in this twin and the unit has no control port, so no
   link edge can carry them — the seed rules carry the control effects
   as rule-11 overrides and the relations record the control ancestry
   for O4. Weakest new link: unit → board (PC1 runs on unit power,
   read from Figure 7-1, not a procedure step).

### Measurements (all three runs, same report file — the file holds
### the latest)

- **Run 1 (26 Nov): 0/38, O1 FAIL, O3 69/71, 1,134 transitions.**
  Causes found by probe (`/tmp/probe_cycle.py`, scratch, not part of
  the build): exactly ONE real cycle (size-18 SCC: the disconnect
  switch's 17 transitions + the seed rule that read the disconnect's
  `state` — an archetype OUTPUT — and wrote its `fault` — an archetype
  INPUT); the giant cycle warning was a `lint.py` `order_transitions`
  artifact (one fallback id per Kahn stall, not hundreds of cycles);
  the cylinder seed rule fought the fault-agnostic storage totality
  rows (5 quarantines); propagation did not settle, so 5 of 7 nominal
  observables read null. Control: the OMNIPRO proof compile gives
  648 transitions, 0 cycle warnings, 0 quarantines, settles — the
  compiler/lint/engine are sound; the Miller twin data was the defect.
- **Run 2 (27 Nov, after the six fix groups): 9/38 (24%), O1 PASS,
  O3 70/71, 1,133 transitions, 16 seed rules.** Fixes: deleted the
  disconnect seed rule + changed miller-01's injection to
  `fault='stuck_open'`; deleted the cylinder seed rule + changed
  miller-52's injection to `level='empty'`; breaker seed rule now
  conditions on `fault='tripped'` (+ miller-02 injection); O4 owners
  derived runner-side from the proof twin's own observable paths;
  fan vocabulary normalised (`running`/`stopped` → `normal`/`absent`)
  in the oracle, the fault-injection registry and
  `repair_actions.json`; test models updated (`disconnect_check`,
  `breaker_check`, `bottle_level_check`). Both oracle copies edited
  identically (md5 `d306344c7aa9dd9bac055c8dbda897d9`); the oracle's
  review block still says status `draft-for-review`, reviewer null —
  **these oracle edits are new items for Nishant's human review, not
  approved ground truth.**
- **Run 3 (27 Nov, after the O4 power/control fix): 13/38 (34%),
  O1 PASS, O3 70/71, 1,147 transitions, 16 seed rules, 16 warnings
  (the seed "not translated" notes only).** Passing rows: miller-12,
  14, 15, 17, 18, 21, 44, 45, 46, 47, 52, 53, 58. O4 spurious-output
  reasons fell from 8 rows to 2 (miller-19, miller-51 — both by-design
  blocks, below).

### The honest ceiling is 13/38 — blocked 25 rows

- 11 carry `meter_display` (miller-01–11; HL.P codes undefined in
  the manual) — and there is deliberately NO `weld_output=absent`
  seed rule: it would conflict with the two `weld_output=low` rules.
- 2 carry `weld_quality` (26, 28); 4 carry `arc` (59, 60, 62, 63).
- 1 transmission-row disagreement (48: oracle expects feeder HIGH
  on tension-high; the archetype says too-tight slips → low).
- 3 downstream-of-the-rolls (49, 50, 51: oracle expects
  `wire_out@feeder` low, but the fault is downstream of the rolls).
- 1 gas hose not a topology node (55).
- 1 load feedback (19: a clogged liner drags the feed, so wire_speed
  goes erratic — a downstream fault changing an upstream observable.
  No flow edge can express that without inventing a backward link).
- 2 indistinguishable by construction (56, 57: solenoid
  `wiring_fault` vs `faulty` expect identical observables AND
  identical tests — `solenoid_check` returns `faulty` for both).
  Oracle limitation, not a twin defect; needs a distinguishing test
  or a merge, not a twin change.

An earlier 16/38 ceiling (in `MAPPING_NOTES.md`) wrongly counted
56/57 as passes; it is superseded by 13/38.

### What the twin does NOT claim

- The live ingested Miller twin still has 1 transition; the proof
  twin's 13/38 is measured on the hand-authored twin, not the live
  one. Do not present it as live proof.
- The OMNIPRO proof twin (648 transitions, O2 20/35, O3 57/58) is
  the same shape; making it the approved live twin is still pending
  Nishant's review.
- Twin work makes guesses *provable*; it does not move ranking
  (~22/38 on Miller stays). A hallucinated transition validating a
  wrong fix is worse than no verification — the human-approval gate
  must hold.

## Verification status

- Miller proof: 13/38 as above (`frozen/miller-proof-report-2026-11-26.json`).
- Phase 3b + oracle-runner suites: 38 passed, 0 failed (after Fix B
  fixture + path fixes).
- Remaining re-check suites (fixtures edited, Fix B): `test_phase5_learning`,
  `test_phase4_backtracking`, `test_phase456_readiness_repairs`,
  `test_phase456_followup_walk`, full `test_verify_before_conclusion`,
  drafting trio (`test_step5_cuts`, `test_twin_verifier_service`,
  `test_phase3d_layer2_layer3`) — **re-run together 27 Nov 2026 after
  the O4 fix: 94 passed, 0 failed in 313s** (388 warnings, all
  pre-existing `datetime.utcnow()` deprecations).

## Still open (not blockers)

- Nishant reviews/approves the twins as human reviewer (including
  the oracle edits and reviewer decisions 1–5), then publishes.
- Refresh the project zip (stale since before the drafting restore).
- Final Miller + OMNIPRO regression run by the other LLM using the
  handoff (mock-server method) — only after the twin work.
- Deferred: ranking/scorer work (miller-16 split-cause, HL.P rows,
  omni-04/omni-08 zero cases), Step 3a observations schema,
  entity-merge proposal tool for ingestion duplicates, frontend
  library replacements, `legacy_projection.py` / `db/twin_models.py` /
  `knowledge/library_types.py` deletion decisions.
- Live DB product row correction: manufacturer `"miller"` / model
  `"220"` → Miller Electric / 252 / Millermatic (see Fix B above).

## 28 Nov 2026 — human approval and promotion

Nishant approved both proof twins as live ("i approve the twins you
built as live ones"). The five Miller reviewer decisions in
``backend/simulation/miller_proof.py`` plus the 27 Nov oracle edits
(miller-01/02/52 fault fields, fan vocabulary) are the approved basis;
the OMNIPRO proof twin (648 transitions, O2 20/35, O3 57/58) is approved
as the live OMNIPRO twin.

Promotion is ``scripts/promote_proof_twins.py``. Dry run verified 28 Nov:
Miller 1,147 transitions / 34 components / 16 warnings (seed notes
only), OMNIPRO 648 transitions / 18 components / 4 warnings (2 seed
rules subsumed by archetype rows, 2 wingnut rule-11 overrides). The
script recompiles exactly as the benchmark runners do, asserts those
counts, stamps the approval (approved_by, approved_at,
measured_definition_sha256) into the definition metadata, exports the
pinned definitions to
``frozen/approved-miller-twin-2026-11-28.json`` (promoted sha256
``57299de9afa2ce57425451d24be3bb9e7a04e7433f4ba41497bd274c710f6d4c``)
and ``frozen/approved-omnipro-twin-2026-11-28.json`` (promoted sha256
``e77d2cc63113388ed68c75aa86501c8c4697dca8f02cdc9ef74cedf10a4cb909``),
and with ``--apply`` creates the ACTIVE twins via
``service.create_twin`` — superseding the old 1-transition active twins
(Miller ``a7a67556-495f-488e-8742-1040b7397229``, OMNIPRO
``427ad1be-3e48-49ee-8087-67d482d9d41b``) by recency, since diagnosis and
the verifier pick the latest ACTIVE twin per revision. Nothing is
deleted; re-running ``--apply`` is idempotent. The DB write must run
where the live Postgres is (Nishant's laptop, twin-verifier container):
``docker compose exec twin-verifier python -m scripts.promote_proof_twins --apply``.
