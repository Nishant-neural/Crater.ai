"""Measure the Miller proof twin against the Miller oracle (O1-O5).

Run: python3 -m benchmark.run_miller_proof [--out-dir DIR]

Builds the hand-authored Miller proof model (backend/simulation/
miller_proof.py), applies the Miller golden seed, compiles it with
the reviewed Miller edge list (Fix B: the machine's own list, never
another family's), and runs benchmark/oracle.py run_oracle over the
38 twin-expressible rows of c002b-miller.json (63 rows total: 38
twin-expressible, 16 settings, 9 technique — only the 38 are scored).

Prints the headline (O1 gate, O2, O3, per-case rates), every failing
row with its reasons, and the ranked gap list; writes the full report
JSON to the out dir (default: frozen/).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from backend.simulation.compiler import compile_machine_model
from backend.simulation.edges import load_edge_list_for_product
from backend.simulation.expert_rules import apply_expert_seed, load_seed_for_product
from backend.simulation.miller_proof import (
    build_miller_proof_model,
    build_test_models,
    observable_paths,
)
from benchmark.oracle import OracleRow, run_oracle

REPO = Path(__file__).resolve().parents[1]
DEFAULT_ORACLE = Path.home() / "workspace" / "crater-benchmarks" / "evaluations" / "c002b-miller.json"
DEFAULT_OUT = REPO / "frozen"


def _load_oracle_rows(path: Path) -> tuple[list[OracleRow], dict[str, dict]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = data.get("cases") or {}
    rows: list[OracleRow] = []
    rank_by_case: dict[str, int] = {}
    for raw in data.get("rows") or []:
        case_id = str(raw.get("case_id") or "")
        rank_by_case[case_id] = rank_by_case.get(case_id, 0) + 1
        rows.append(OracleRow(
            row_id=str(raw.get("row_id") or ""),
            case_id=case_id,
            case_rank=rank_by_case[case_id],
            symptom=str(raw.get("symptom") or ""),
            cause=str(raw.get("cause") or ""),
            remedy="",
            remedy_source="c002b-miller",
            source_pages=list(raw.get("source_pages") or []),
            category=str(raw.get("category") or ""),
            fault=dict(raw.get("fault") or {}) if raw.get("fault") else None,
            observables=dict(raw.get("observables") or {}),
            tests=dict(raw.get("tests") or {}),
            basis=str(raw.get("basis") or ""),
            flags=list(raw.get("flags") or []),
        ))
    return rows, cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oracle", type=Path, default=DEFAULT_ORACLE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    rows, cases = _load_oracle_rows(args.oracle)
    model = build_miller_proof_model()
    seed = load_seed_for_product("Miller Electric", "252", "Millermatic")
    assert seed is not None, "Miller seed not found (golden_rules/miller_wire_feed.json)"
    model, seed_warnings, applied = apply_expert_seed(model, seed)
    edge_list = load_edge_list_for_product("Miller Electric", "252", "Millermatic")
    assert edge_list is not None, "Miller edge list not found (families/miller/edges.json)"
    definition, warnings = compile_machine_model(
        model, name="Millermatic 252 — proof twin",
        description="Miller proof twin: hand-authored canonical model, archetype tables + reviewed Miller links + Miller golden seed.",
        edge_list=edge_list,
    )
    warnings = list(warnings) + seed_warnings
    # O4 needs each case's observable -> owning component name. The oracle
    # JSON carries no observable_components (that mapping lives in
    # families/miller/observable_paths.json, written for the live twin);
    # derive it from THIS twin's own observable paths, so the owner matches
    # the port the proof twin actually reads (gas_flow@gun is the nozzle
    # here, reviewer decision 1 in miller_proof.py). Ports with no path
    # stay None: explicitly unmodelled (meter_display, weld_quality, arc).
    paths = observable_paths(definition)
    by_id = {c.id: c.name for c in definition.components}
    owners = {port: by_id.get(path.split(".", 1)[0])
              for port, path in paths.items()}
    for case in cases.values():
        ports = set(case.get("observables") or []) | set((case.get("nominal") or {}).keys())
        case["observable_components"] = {port: owners.get(port) for port in sorted(ports)}
    report = run_oracle(
        definition.model_dump(mode="json"), rows, cases,
        observable_paths=paths,
        test_models=build_test_models(definition),
    )

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_path = args.out_dir / f"miller-proof-report-{stamp}.json"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "twin": "Millermatic 252 — proof twin",
        "oracle": "c002b-miller.json (oracle-vocabulary-miller-v1)",
        "date": stamp,
        "transitions": len(definition.transitions),
        "components": len(definition.components),
        "seed_applied": applied,
        "compiler_warnings": warnings,
        "headline": report.headline,
        "discriminability": report.discriminability,
        "per_case": report.per_case,
        "gap_list": report.gap_list,
        "rows": [r.to_dict() for r in report.rows],
        "o1": report.o1.to_dict(),
    }
    out_path.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")

    print(f"transitions: {len(definition.transitions)}  components: {len(definition.components)}")
    print(f"seed rules applied: {len(applied['rules_applied'])}  skipped: {len(applied['skipped'])}")
    if applied["skipped"]:
        print(f"  skipped: {applied['skipped']}")
    print(f"compiler warnings: {len(warnings)}")
    for w in warnings:
        print(f"  - {w}")
    print(f"O1 gate: {'pass' if report.headline['o1_gate'] == 'pass' else 'FAIL'}")
    print(f"headline: {report.headline['passed']}/{report.headline['denominator']} "
          f"({report.headline['rate']:.0%})" if report.headline['rate'] is not None else "headline: n/a")
    d = report.discriminability
    print(f"O3 pairs separated: {d['pairs_separated']}/{d['pairs_total']} "
          f"({d['rate']:.0%})" if d['rate'] is not None else "O3: n/a")
    print("per-case:")
    for case_id, c in sorted(report.per_case.items()):
        print(f"  {case_id}: {c['passed']}/{c['denominator']}")
    print("failing rows:")
    for r in report.rows:
        if r.outcome == "fail" and r.row.category == "twin_expressible":
            print(f"  {r.row.row_id}: {'; '.join(r.reasons)}")
    print("gap list:")
    for g in report.gap_list:
        print(f"  {g['reason']}: {g['rows_blocked']} rows {g['row_ids']}")
    print(f"report: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
