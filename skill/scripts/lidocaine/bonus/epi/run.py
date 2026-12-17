"""Retrieve a fixed MPBPWIN property set from the official EPI Suite web API."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


HERE = (Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/epi')
CONDITIONS_CSV = HERE.parents[1] / "inputs" / "comparison.csv"
API = "https://episuite.dev/api"
MODULE = "physicalProperties"
COMPOUNDS = (
    {"id": "lidocaine", "name": "Lidocaine free base", "cas": "137-58-6", "role": "target"},
    {"id": "s1_intermediate", "name": "2-chloro-N-(2,6-dimethylphenyl)acetamide", "cas": "1131-01-7", "role": "S1 product; S2 substrate"},
    {"id": "dimethylaniline", "name": "2,6-dimethylaniline", "cas": "87-62-7", "role": "S1 substrate"},
    {"id": "chloroacetyl_chloride", "name": "Chloroacetyl chloride", "cas": "79-04-9", "role": "S1 substrate"},
    {"id": "diethylamine", "name": "Diethylamine", "cas": "109-89-7", "role": "S2 substrate"},
    {"id": "dcm", "name": "Dichloromethane", "cas": "75-09-2", "role": "predicted S1/S2 condition agent"},
    {"id": "ethanol", "name": "Ethanol", "cas": "64-17-5", "role": "predicted S2 condition agent"},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selected(result: dict, key: str) -> tuple[float | None, str | None, str | None]:
    item = result.get(key, {}).get("selectedValue") or {}
    return item.get("value"), item.get("units"), item.get("valueType")


def phase(temp: float, mp: float | None, bp: float | None) -> str:
    if mp is None or bp is None:
        return "undetermined"
    if temp < mp:
        return "solid"
    if temp < bp:
        return "liquid"
    return "gas"


def main() -> None:
    raw = HERE / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = "lidocaine-course-reproducibility/1.0"
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))

    with tempfile.TemporaryDirectory(prefix="epi-stage-", dir=HERE) as temp_name:
        stage = Path(temp_name)
        raw_stage = stage / "raw"
        raw_stage.mkdir()
        api_response = session.get(API, timeout=60)
        api_response.raise_for_status()
        api_info = api_response.json()
        (raw_stage / "api.json").write_text(
            json.dumps(api_info, indent=2), encoding="utf-8"
        )

        rows = []
        for compound in COMPOUNDS:
            response = session.get(
                f"{API}/submit",
                params={"cas": compound["cas"], "modules": MODULE},
                timeout=120,
            )
            response.raise_for_status()
            result = response.json()
            (raw_stage / f"{compound['id']}.json").write_text(
                json.dumps(result, indent=2), encoding="utf-8"
            )
            mp, mp_units, mp_type = selected(result, "meltingPoint")
            bp, bp_units, bp_type = selected(result, "boilingPoint")
            vp, vp_units, vp_type = selected(result, "vaporPressure")
            chemical = result["chemicalProperties"]
            rows.append(
                {
                    **compound,
                    "resolved_cas": chemical.get("cas"),
                    "resolved_smiles": chemical.get("smiles"),
                    "melting_point_c": mp,
                    "melting_point_type": mp_type,
                    "boiling_point_c": bp,
                    "boiling_point_type": bp_type,
                    "vapor_pressure_25c_mmhg": vp,
                    "vapor_pressure_type": vp_type,
                    "phase_25c_pure": phase(25.0, mp, bp),
                    "units_check": f"{mp_units}|{bp_units}|{vp_units}",
                }
            )

        fields = tuple(rows[0])
        summary_stage = stage / "summary.csv"
        with summary_stage.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    assertions = {
        "api_openapi": api_info.get("openapi"),
        "api_version": api_info.get("info", {}).get("version"),
        "api_status": api_info.get("x-epi-status"),
        "compound_count": len(rows),
        "cas_all_resolved": all(row["resolved_cas"] for row in rows),
        "units_all_expected": all(
            row["units_check"] == "celsius|celsius|mmHg" for row in rows
        ),
        "all_values_present": all(
            row[key] is not None
            for row in rows
            for key in ("melting_point_c", "boiling_point_c", "vapor_pressure_25c_mmhg")
        ),
    }
    if not all((assertions["cas_all_resolved"], assertions["units_all_expected"], assertions["all_values_present"])):
        raise RuntimeError(f"EPI response validation failed: {assertions}")

        for path in raw_stage.iterdir():
            path.replace(raw / path.name)
        summary_stage.replace(HERE / "summary.csv")

    by_id = {row["id"]: row for row in rows}
    with CONDITIONS_CSV.open(encoding="utf-8-sig", newline="") as stream:
        condition_source = {row["step_id"]: row for row in csv.DictReader(stream)}
    assessments = []
    scenarios = (
        ("S1", "ASKCOS v2 FP", "v2_fp_C", ("dimethylaniline", "chloroacetyl_chloride", "dcm")),
        ("S2", "ASKCOS v2 FP", "v2_fp_C", ("s1_intermediate", "diethylamine", "lidocaine", "ethanol")),
        ("S2", "ASKCOS v2 Graph", "v2_graph_C", ("s1_intermediate", "diethylamine", "lidocaine", "dcm")),
    )
    for step, model, temperature_key, compound_ids in scenarios:
        temperature = float(condition_source[step][temperature_key])
        for compound_id in compound_ids:
            row = by_id[compound_id]
            pure_phase = phase(temperature, row["melting_point_c"], row["boiling_point_c"])
            boiling_margin = round(row["boiling_point_c"] - temperature, 2)
            flag = {
                "solid": "pure compound below selected melting point",
                "gas": "temperature at or above selected normal boiling point",
                "liquid": "pure compound between selected melting and boiling points",
            }[pure_phase]
            assessments.append(
                {
                    "step_id": step,
                    "condition_model": model,
                    "temperature_c": temperature,
                    "compound_id": compound_id,
                    "compound_name": row["name"],
                    "role": row["role"],
                    "pure_phase_at_temperature": pure_phase,
                    "boiling_point_margin_c": boiling_margin,
                    "assessment": flag,
                }
            )
    with (HERE / "condition_assessment.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=tuple(assessments[0]))
        writer.writeheader()
        writer.writerows(assessments)

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": API,
        "module_requested": MODULE,
        "module_output": "MPBPWIN v1.44",
        "transport": "official EPI Suite beta web API",
        "condition_source": CONDITIONS_CSV.relative_to(HERE.parents[2]).as_posix(),
        "python": platform.python_version(),
        "requests": requests.__version__,
        "assertions": assertions,
        "files": {},
    }
    for path in sorted(HERE.rglob("*")):
        if path.is_file() and path.name != "manifest.json" and "__pycache__" not in path.parts:
            manifest["files"][path.relative_to(HERE).as_posix()] = sha256(path)
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
