"""Score JSON-only Solar Pro 4 harness extractions against frozen evidence."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path


ROOT = (Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/harness')
LIDOCAINE_ROOT = ROOT.parents[1]
INPUT_ROOT = LIDOCAINE_ROOT / "inputs"
EXPECTED_INPUT_INDEX_SHA256 = "628deaca830a047137a2ef3567940b7cd7762f3a6952bd9c1201fe70bd41a6c3"
EXPECTED_BUNDLE_SHA256 = "e700ed4b713f45065113adfd99e18c26fb37df05f5cca7ef6d9b60dc8cf65cfc"
NUMERIC_PATHS = {
    "route_search.iterations",
    "route_search.candidates",
    "route_search.stock_solved",
    "route_search.exported",
    "s2.fp_temperature_c",
    "s2.graph_temperature_c",
    "s2.drfp_baseline_pct",
    "s2.drfp_parrot_pct",
    "s2.drfp_fp_pct",
    "drfp_holdout.n",
    "drfp_holdout.mae_pp",
    "drfp_holdout.r2",
}


def load_json(path: Path):
    text = path.read_text(encoding="utf-8-sig").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.fullmatch(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(1))


def sha256(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_frozen_inputs(expected):
    if sha256(INPUT_ROOT / "hashes.json") != EXPECTED_INPUT_INDEX_SHA256:
        raise ValueError("The frozen input index changed after packet preparation.")
    if sha256(LIDOCAINE_ROOT / "solar-bundle.json") != EXPECTED_BUNDLE_SHA256:
        raise ValueError("The frozen Solar skill bundle changed after packet preparation.")
    hashes = load_json(INPUT_ROOT / "hashes.json")
    for relative, digest in hashes.items():
        if sha256(INPUT_ROOT / relative) != digest:
            raise ValueError(f"Frozen evidence hash mismatch: {relative}")

    manifest = load_json(INPUT_ROOT / "run_manifest.json")
    metrics = load_json(INPUT_ROOT / "drfp_yield" / "metrics.json")
    synthex = load_json(INPUT_ROOT / "synthex" / "status.json")
    with (INPUT_ROOT / "comparison.csv").open(encoding="utf-8-sig", newline="") as stream:
        s2 = next(row for row in csv.DictReader(stream) if row["step_id"] == "S2")
    derived = {
        "target_id": manifest["target_id"],
        "target_smiles": manifest["target"]["smiles"],
        "route_search": {
            "iterations": manifest["route_search"]["iterations"],
            "candidates": manifest["route_search"]["candidates"],
            "stock_solved": manifest["route_search"]["solved"],
            "exported": manifest["route_search"]["exported"],
        },
        "s2": {
            "fp_temperature_c": float(s2["v2_fp_C"]),
            "graph_temperature_c": float(s2["v2_graph_C"]),
            "parrot_top1_agent_smiles": s2["parrot_top1_agents"],
            "drfp_baseline_pct": float(s2["drfp_baseline_pct"]),
            "drfp_parrot_pct": float(s2["parrot_top1_drfp_pct"]),
            "drfp_fp_pct": float(s2["askcos_fp_selected_drfp_pct"]),
        },
        "drfp_holdout": {"n": metrics["test"], "mae_pp": metrics["MAE_pp"], "r2": metrics["R2"]},
        "synthex_independent_prediction": bool(synthex["llm_generated"]),
    }
    for path, value in flatten(derived):
        expected_value = dict(flatten(expected))[path]
        if not same(path, value, expected_value):
            raise ValueError(f"Expected value is inconsistent with evidence: {path}")


def flatten(value, prefix=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from flatten(child, f"{prefix}.{key}" if prefix else key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from flatten(child, f"{prefix}[{index}]")
    else:
        yield prefix, value


def same(path, actual, expected):
    if path in NUMERIC_PATHS:
        return isinstance(actual, (int, float)) and not isinstance(actual, bool) and math.isclose(
            float(actual), float(expected), rel_tol=0, abs_tol=1e-9
        )
    if path.startswith("required_limitations["):
        words = set(re.findall(r"[a-z]+", str(actual).lower()))
        index = int(path.split("[")[1].split("]")[0])
        required = (
            {"no", "experimental", "yield"},
            {"synthex", "no", "independent", "prediction"},
            {"small", "differences", "not", "route", "ranking"},
        )[index]
        return isinstance(actual, str) and len(actual.split()) <= 25 and required <= words
    return actual == expected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("outputs", type=Path, nargs="+", help="Harness JSON output files")
    args = parser.parse_args()
    expected = load_json(ROOT / "expected.json")
    validate_frozen_inputs(expected)
    expected_flat = dict(flatten(expected))
    results = []
    for path in args.outputs:
        try:
            actual = load_json(path)
            actual_flat = dict(flatten(actual))
            keys_ok = set(actual_flat) == set(expected_flat)
            checks = {key: same(key, actual_flat.get(key), value) for key, value in expected_flat.items()}
            passed = sum(checks.values())
            results.append({
                "file": str(path),
                "schema_exact": keys_ok,
                "passed_fields": passed,
                "total_fields": len(checks),
                "score": round(passed / len(checks), 6),
                "failed_fields": [key for key, status in checks.items() if not status],
            })
        except Exception as error:
            results.append({"file": str(path), "schema_exact": False, "score": 0,
                            "error": f"{type(error).__name__}: {error}"})
    print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(item.get("score") == 1 and item["schema_exact"] for item in results) else 1)


if __name__ == "__main__":
    main()
