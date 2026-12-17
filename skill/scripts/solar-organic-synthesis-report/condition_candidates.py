"""Traceable top-three condition candidates for the lidocaine report.

The raw model payloads remain the source of truth.  This module only normalizes
their different schemas and adds a chemical consistency check
for the main route and alternative transformations.  It does not rank candidates again or infer missing model fields.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path


LID = Path(__file__).resolve().parents[2] / "references/lidocaine"
CONDITIONS = LID / "inputs/conditions"
RAW = CONDITIONS / "raw"
STEPS = ("S1", "S2", "U1", "A2", "A3", "A4", "A5")
ASKCOS_MODELS = ("v1", "v2_fp", "v2_graph")
DISPLAY = {
    "v1": "ASKCOS v1",
    "v2_fp": "ASKCOS v2 FP",
    "v2_graph": "ASKCOS v2 Graph",
    "parrot": "Parrot",
}
ALIASES = {
    "ClCCl": "DCM",
    "c1ccccc1": "benzene",
    "O": "water",
    "CCO": "EtOH",
    "CN(C)C=O": "DMF",
    "O=C(O[K])O[K]": "K₂CO₃",
    "O=C(O[Na])O[Na]": "Na₂CO₃",
    "CCOC(C)=O": "EtOAc",
    "CC#N": "MeCN",
    "CCOCC": "Et₂O",
    "CCN(CC)CC": "Et₃N",
    "CCN(C(C)C)C(C)C": "DIPEA",
    "CCCCCC": "hexane",
    "ClC(Cl)Cl":"CHCl₃", "C1CCOC1":"THF", "Cc1ccccc1":"toluene",
    "ClCCCl":"1,2-DCE", "COCCOC":"1,2-DME", "C1COCCO1":"1,4-dioxane",
    "O=S(Cl)Cl":"SOCl₂", "c1ccncc1":"pyridine", "CO":"MeOH",
}
PARROT_SLOTS = ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2")
SLOT_LABEL = {"catalyst1": "촉매", "solvent1": "용매", "solvent2": "용매",
              "reagent1": "시약", "reagent2": "시약"}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _alias(value: str) -> str:
    return ALIASES.get(value, value)


def _screen(step: str, model: str, rank: int, components: list[dict],
            temperature_c: float | None) -> dict:
    """Return only screens supported by the preserved course evidence."""
    names = {item["value"] for item in components}
    if step not in {"S1", "S2"}:
        code,note={
            "U1":("ugi_scope","네 성분 Ugi 총괄식의 중간체와 부산물 확인 필요"),
            "A2":("lumped_steps","세 성분 총괄식으로 두 친핵체의 반응 순서 미확정"),
            "A3":("ester_activation","에스터 활성화 및 입체장애 검토 필요"),
            "A4":("leaving_group","브로민 전구체의 확보 가능성 별도 검토"),
            "A5":("selective_reduction","아마이드 두 자리 중 선택적 환원 근거 필요"),
        }[step]
        if not components:
            code,note="missing_components","추가 성분 미기재 · 무용매로 단정 불가"
        elif step=="A2" and "O" in names:
            code,note="water_with_acid_chloride","산 염화물과 물의 가수분해 경쟁"
        elif step=="A5" and model=="v2_fp" and rank==1:
            code,note="no_reductant","에탄올만 제시 · 환원제 미기재"
        return {"status":"review","codes":[code],"summary":note}
    if step == "S1":
        notes = []
        codes = []
        if "O" in names:
            codes.append("water_with_acid_chloride")
            notes.append("물과 산 염화물의 가수분해 우려")
        if not ({"CCN(CC)CC", "CCN(C(C)C)C(C)C"} & names):
            codes.append("no_separate_acid_scavenger")
            notes.append("별도 산 포착제 없음")
        else:
            codes.append("amine_base_candidate")
            notes.append("아민 염기 후보 포함")
        return {"status": "caution" if "water_with_acid_chloride" in codes else "review",
                "codes": codes, "summary": " · ".join(notes)}
    if model == "v1":
        return {"status": "unresolved", "codes": ["unit_unconfirmed"],
                "summary": "원자료 온도 단위 미표기"}
    if temperature_c is None:
        return {"status": "unresolved", "codes": ["temperature_missing"],
                "summary": "온도 없음·디에틸아민 휘발성 판정 불가"}
    if temperature_c > 55.5:
        return {"status": "caution", "codes": ["above_diethylamine_normal_bp"],
                "summary": "아민 끓는점 초과 · 휘발 주의"}
    return {"status": "screened", "codes": ["below_diethylamine_normal_bp"],
            "summary": "아민 끓는점 미만"}


def _askcos_candidates(step: str, model: str, selected: dict) -> list[dict]:
    path = RAW / f"askcos_{model}_{step}.json"
    raw = _load(path)
    if raw["status"] != "completed" or (raw["model"],raw["step_id"]) != (model,step):
        raise ValueError(f"Incomplete ASKCOS output: {step} {model}")
    result = []
    for rank, candidate in enumerate(raw["recommendations"][:3], 1):
        agents = []
        for agent in candidate["agents"]:
            value = agent["smi_or_name"]
            if not value:
                continue
            agents.append({"value": value, "display": _alias(value),
                           "role": agent.get("role"), "amount": agent.get("amt")})
        components = [item for item in agents if item["role"] != "REACTANT"]
        temperature_raw = float(candidate["temperature"])
        temperature_c = None if model == "v1" else temperature_raw - 273.15
        row = {
            "step_id": step,
            "model": model,
            "model_display": DISPLAY[model],
            "rank": rank,
            "source": path.relative_to(LID).as_posix(),
            "agents": agents,
            "condition_components": components,
            "temperature_raw": temperature_raw,
            "temperature_unit": None if model == "v1" else "K",
            "temperature_c": None if temperature_c is None else round(temperature_c, 2),
            "score": float(candidate["score"]),
            "score_semantics": "ASKCOS 순위 점수; 수율 아님",
            "selected_condition": model == selected["model"] and candidate == selected["candidate"],
        }
        row["screening"] = _screen(step, model, rank, components, temperature_c)
        result.append(row)
    return result


def _parrot_candidates(step: str, candidates: list[dict]) -> list[dict]:
    result = []
    for rank, candidate in enumerate(candidates[:3], 1):
        components = []
        for slot in PARROT_SLOTS:
            value = candidate[slot]
            if not value or value == "[EOS]":
                continue
            components.append({"value": value, "display": _alias(value),
                               "role": SLOT_LABEL[slot], "slot": slot, "amount": None})
        row = {
            "step_id": step,
            "model": "parrot",
            "model_display": DISPLAY["parrot"],
            "rank": rank,
            "source": (RAW / "parrot.csv").relative_to(LID).as_posix(),
            "agents": components,
            "condition_components": components,
            "temperature_raw": None,
            "temperature_unit": None,
            "temperature_c": None,
            "score": float(candidate["scores"]),
            "score_semantics": "Parrot beam 점수; 수율 아님",
            "selected_condition": False,
        }
        row["screening"] = _screen(step, "parrot", rank, components, None)
        result.append(row)
    return result


def all_candidates() -> list[dict]:
    """Return top three preserved candidates for all seven steps and four models."""
    detail = _load(CONDITIONS / "detail.json")
    with (RAW/"parrot.csv").open(encoding="utf-8-sig",newline="") as stream:
        source = list(csv.DictReader(stream))
    if source != [row for step in STEPS for row in detail[step]["parrot_candidates"]]:
        raise ValueError("Parrot slots or ranking differ from raw CSV")
    rows = []
    for step in STEPS:
        if any(c["top-k"] != f"top-{i}" for i,c in enumerate(detail[step]["parrot_candidates"],1)):
            raise ValueError("Unexpected Parrot rank order")
        selected = detail[step]["selected_askcos"]
        for model in ASKCOS_MODELS:
            rows.extend(_askcos_candidates(step, model, selected))
        rows.extend(_parrot_candidates(step, detail[step]["parrot_candidates"]))
    with (LID/"inputs/yields/summary.csv").open(encoding="utf-8-sig",newline="") as stream:
        used = {(r["step_id"], r["condition_source"]) for r in csv.DictReader(stream)}
    for r in rows:
        source = {"parrot": "parrot_top1", "v2_fp": "askcos_fp_selected"}.get(r["model"])
        r["used_for_yield_comparison"] = ((r["step_id"],source) in used and
            (r["rank"] == 1 if r["model"] == "parrot" else r["selected_condition"]))
    return rows


def _components_cell(row: dict) -> str:
    if not row["condition_components"]:
        return "추가 성분 없음"
    parts = []
    for item in row["condition_components"]:
        role = item.get("role") or ""
        parts.append(f"{role} {item['display']}".strip())
    return " · ".join(parts)


def alternative_rows(labels, candidates):
    """Fit all 45 alternative outputs on a compact, model-by-step grid."""
    series = {(r["step_id"],r["model"],r["rank"]):r for r in candidates}
    rows=[["반응","모델","1위 · °C","2위 · °C","3위 · °C"]]
    for step in STEPS[2:]:
        for model in ("v2_fp","v2_graph","parrot"):
            row=[labels[step],DISPLAY[model].replace("ASKCOS v2 ","")]
            for rank in (1,2,3):
                r=series[step,model,rank]
                temp=r["temperature_c"]
                row.append(_components_cell(r)+(" / —" if temp is None else f" / {temp:.2f}"))
            rows.append(row)
    return rows


def condition_rows(candidates=None) -> list[list[str]]:
    """Return a compact 19-row table for the S1/S2 main-route report section."""
    header = ["단계", "모델·순위", "조건 성분", "온도 (°C)", "점수", "화학 검토"]
    rows = [header]
    wanted = {"v2_fp", "v2_graph", "parrot"}
    for item in (all_candidates() if candidates is None else candidates):
        if item["step_id"] not in {"S1", "S2"} or item["model"] not in wanted:
            continue
        rows.append([
            "1단계" if item["step_id"] == "S1" else "2단계",
            f"{item['model_display'].replace('ASKCOS ', '')} {item['rank']}위",
            _components_cell(item),
            "없음" if item["temperature_c"] is None else f"{item['temperature_c']:.2f}",
            f"{item['score']:.5g}",
            item["screening"]["summary"],
        ])
    return rows


if __name__ == "__main__":
    print(json.dumps({"all_candidates": all_candidates(),
                      "main_route_table": condition_rows()},
                     ensure_ascii=False, indent=2))
