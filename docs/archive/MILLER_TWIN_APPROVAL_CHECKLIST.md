# Miller twin — human approval checklist

For Nishant, as human reviewer. Built from `MILLER_TWIN_FIXES_BUILD_NOTES.md`
(27 Nov 2026) and the build report sent 26 Nov 2026, 21:43 UTC.
Nothing here is approved until you say so.

## Measured result to approve (or not)

- Miller proof twin: **13/38 (34%), O1 pass, O3 70/71**, 1,147 transitions,
  16 seed rules. Runs: 0/38 → 9/38 → 13/38.
- Passing rows: miller-12, 14, 15, 17, 18, 21, 44, 45, 46, 47, 52, 53, 58.
- Honest ceiling is 13/38. Blocked 25 rows are itemised in the build notes:
  11 HL.P meter-code rows (manual never defines the codes), 2 weld-quality,
  4 arc, plus transmission / downstream / gas-hose / load-feedback /
  2 indistinguishable solenoid rows.
- **Do not present as live proof:** the live ingested Miller twin still has
  1 transition. 13/38 is measured on the hand-authored proof twin only.
- Ranking unchanged, as expected: ~22/38 on the chat side. Twin work makes
  guesses provable; it does not make them better.
- Tests: 94 passed, 0 failed across the eight re-check suites.
- Refreshed zip: 481 files, sha256
  `fe1c31918f440cf03149b240e07cbc05d5faa4217ae42174d304917dd365f0e8`.

## Reviewer decisions 1–5 — approve / overturn each

Recorded in `backend/simulation/miller_proof.py` docstring.

1. `gas_flow@gun` reads the gas nozzle, not the gun — so a plugged nozzle
   (miller-53) stays visible. Contradicts
   `families/miller/observable_paths.json`, which maps it to the gun.
   Proof twin took the nozzle branch, recorded.
2. Gun Liner / Cable Liner = ONE physical liner; both names kept as fault
   entry points, seed forwards gun-liner faults onto the cable-liner path.
   Explicit modelling decision, not a silent merge.
3. The live twin's 11 missing components are ADDED in the proof twin from
   the manual. The live ingested twin still lacks them — that is an
   ingestion gap, not fixed by this build.
4. `meter_display` / `weld_quality` / `arc` stay explicitly unmodelled,
   exactly as the mapping records.
5. Power/control head completion (27 Nov, after the 9/38 run): three power
   links are real edges in Miller edge list v2 (input-power → breaker →
   receptacle; unit → board); three board control relations are
   relations-only (board → drive motor, board → solenoid, board → unit).
   Weakest new link: unit → board (PC1 runs on unit power, read from
   Figure 7-1, not a procedure step).

## Oracle edits — review, not approved ground truth

- Both oracle copies edited identically (md5
  `d306344c7aa9dd9bac055c8dbda897d9`): disconnect seed rule deleted +
  miller-01 injection `fault='stuck_open'`; cylinder seed rule deleted +
  miller-52 injection `level='empty'`; breaker rule now conditions on
  `fault='tripped'`; fan vocabulary normalised
  (`running`/`stopped` → `normal`/`absent`); test models updated.
- The oracle's review block still says status `draft-for-review`,
  reviewer null. These edits are new items for your review.

## Bug fixes in this build

- Fix A: turn-bound ending (`diagnosis_unavailable`) can no longer be
  rewritten into another test question; session ends.
- Fix B: compiler no longer silently defaults to the OMNIPRO edge list;
  every machine compiles with its own list or fails loudly.
- Deliberately NOT touched: `backend/api/routes/diagnostics.py:225` and
  `backend/simulation/repair_actions.py:281` still call `load_edge_list()`
  directly as an explicit OMNIPRO fallback for other paths — out of scope.
- Live DB product row still needs correcting: `"miller"` / `"220"` →
  Miller Electric / 252 / Millermatic, before the live compile route
  picks the seed up.

## Still separate — OMNIPRO

- OMNIPRO proof twin (648 transitions, O2 20/35, O3 57/58) is the same
  shape; making it the approved live twin is still pending your review.

## After you approve

1. You push the `.gitignore` fix (yours — you said you will do it yourself).
2. The other LLM runs the final Miller + OMNIPRO regression from the
   handoff (mock-server method). Only after the twin work — which is now
   done, pending your approval.
