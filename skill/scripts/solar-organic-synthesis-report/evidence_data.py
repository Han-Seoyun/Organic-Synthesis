"""Build one fail-closed fact packet from the frozen lidocaine evidence."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from rdkit import Chem


STEP_IDS = ("S1", "S2", "U1", "A2", "A3", "A4", "A5")
DISPLAY = {
    "S1": "아마이드 형성",
    "S2": "디에틸아민 친핵성 치환",
    "U1": "Ugi 다성분 반응",
    "A2": "세 성분 결합",
    "A3": "에스터 아마이드화",
    "A4": "브로민화물 치환",
    "A5": "아마이드 환원",
}
SOLVENTS = {
    "": "미기재",
    "ClCCl": "DCM",
    "CCO": "EtOH",
    "ClC(Cl)Cl": "Chloroform",
    "Cc1ccccc1": "Toluene",
    "C1CCOC1": "THF",
    "ClCCCl": "1,2-DCE",
}
YIELD_SOURCES = {
    "baseline": ("반응만", "drfp_baseline_pct", "bert_raw"),
    "parrot_top1": ("Parrot", "parrot_top1_drfp_pct", "parrot_top1_bert_raw"),
    "askcos_fp_selected": ("ASKCOS FP", "askcos_fp_selected_drfp_pct",
                            "askcos_fp_selected_bert_raw"),
}


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _same(left: str, right: str, tolerance: float = 1e-9):
    if abs(float(left) - float(right)) > tolerance:
        raise ValueError(f"Conflicting evidence: {left} != {right}")


def _reaction_key(reaction: str):
    parts = reaction.split(">")
    if len(parts) != 3:
        raise ValueError("Invalid reaction SMILES")
    reactants, product = parts[0], parts[-1]
    canonical = []
    for smiles in reactants.split("."):
        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            raise ValueError(f"Invalid reactant SMILES: {smiles}")
        canonical.append(Chem.MolToSmiles(molecule))
    product_molecule = Chem.MolFromSmiles(product)
    if product_molecule is None:
        raise ValueError("Invalid product SMILES")
    return tuple(sorted(canonical)), Chem.MolToSmiles(product_molecule)


def _condition_rows(comparison):
    rows = []
    for row in comparison:
        if row["step_id"] not in STEP_IDS:
            raise ValueError("Unknown reaction step")
        try:
            agents = [SOLVENTS[row[key]] for key in
                      ("v2_fp_agents", "v2_graph_agents", "parrot_top1_agents")]
        except KeyError as error:
            raise ValueError(f"Unknown solvent SMILES: {error.args[0]}") from error
        rows.append([
            DISPLAY[row["step_id"]], agents[0], f'{float(row["v2_fp_C"]):.2f}',
            agents[1], f'{float(row["v2_graph_C"]):.2f}', agents[2],
        ])
    if [row["step_id"] for row in comparison] != list(STEP_IDS):
        raise ValueError("Unexpected condition order")
    return rows


def _validate_raw_conditions(inputs: Path, comparison):
    raw = inputs / "conditions/raw"
    for row in comparison:
        step = row["step_id"]
        for model, temperature, agents in (
                ("fp", "v2_fp_temperature_raw", "v2_fp_agents"),
                ("graph", "v2_graph_temperature_raw", "v2_graph_agents")):
            response = _read_json(raw / f"askcos_v2_{model}_{step}.json")
            if response["status"] != "completed" or response["step_id"] != step:
                raise ValueError(f"Incomplete ASKCOS evidence: {step} / {model}")
            top = response["recommendations"][0]
            _same(row[temperature], top["temperature"])
            if (response["model"] != f"v2_{model}" or
                    _reaction_key(response["payload"]["smiles"]) != _reaction_key(row["reaction"]) or
                    round(top["temperature"]-273.15,2) != float(row[f"v2_{model}_C"])):
                raise ValueError(f"ASKCOS attribution or unit mismatch: {step} / {model}")
            returned = [item["smi_or_name"] for item in top["agents"] if item.get("role")!="REACTANT"]
            if returned != ([row[agents]] if row[agents] else []):
                raise ValueError(f"ASKCOS agent mismatch: {step} / {model}")
    parrot = [row for row in _read_csv(raw / "parrot.csv") if row["rxn_smiles"]]
    if len(parrot) != len(STEP_IDS):
        raise ValueError("Parrot top-1 evidence changed")
    for expected, actual in zip(comparison, parrot, strict=True):
        if actual["top-k"] != "top-1" or _reaction_key(actual["rxn_smiles"]) != _reaction_key(expected["reaction"]):
            raise ValueError("Parrot reaction attribution mismatch")
        if expected["parrot_top1_agents"] != actual["solvent1"]:
            raise ValueError("Parrot top-1 agent mismatch")


def _raw_variant(path: Path, variant: str):
    return {row["step_id"]: row for row in _read_json(path) if row["variant"] == variant}


def _yield_rows(summary, comparison, raw_root):
    by_id = {row["step_id"]: row for row in comparison}
    expected_order = []
    for source in YIELD_SOURCES:
        expected_order.extend((step, source) for step in STEP_IDS
                              if by_id[step][YIELD_SOURCES[source][1]])
    actual_order = [(row["step_id"], row["condition_source"]) for row in summary]
    if actual_order != expected_order:
        raise ValueError("Unexpected yield rows or order")
    raw = {
        "baseline": (_raw_variant(raw_root / "drfp_predictions_baseline.json", "baseline"),
                     _raw_variant(raw_root / "yieldbert_predictions_baseline.json", "baseline")),
        "parrot_top1": (_raw_variant(raw_root / "drfp_parrot_top.json", "top_condition"),
                       _raw_variant(raw_root / "yieldbert_parrot_top.json", "top_condition")),
        "askcos_fp_selected": (_raw_variant(raw_root / "drfp_askcos_fp_top.json", "top_condition"),
                              _raw_variant(raw_root / "yieldbert_askcos_fp_top.json", "top_condition")),
    }
    result = []
    for row in summary:
        source = row["condition_source"]
        label, drfp_column, bert_column = YIELD_SOURCES[source]
        comparison_row = by_id[row["step_id"]]
        _same(row["drfp_predicted_yield_pct"], comparison_row[drfp_column])
        _same(row["yieldbert_raw_output"], comparison_row[bert_column])
        drfp_raw, bert_raw = raw[source]
        step = row["step_id"]
        _same(row["drfp_predicted_yield_pct"], drfp_raw[step]["predicted_yield_pct"])
        _same(row["yieldbert_raw_output"], bert_raw[step]["raw_model_output"])
        if ("uspto_milligram_random_test_epochs_2_pretrained" not in bert_raw[step]["checkpoint"]
                or not bert_raw[step]["checkpoint"].endswith("checkpoint-30204-epoch-2")
                or row["reaction"] != bert_raw[step]["reaction"]):
            raise ValueError("Yield-BERT checkpoint or input mismatch")
        if row["reaction"] != drfp_raw[step]["reaction"]:
            raise ValueError(f"Reaction mismatch for {step} / {source}")
        if row["yieldbert_is_percent"] != "False":
            raise ValueError("Yield-BERT output must remain a raw, non-percent value")
        result.append([
            DISPLAY[row["step_id"]], label,
            f'{float(row["drfp_predicted_yield_pct"]):.2f}',
            f'{float(row["yieldbert_raw_output"]):.3f}',
        ])
    return result


def w13_facts(bonus):
    acid = _read_json(bonus / "mopac/acid_base/summary.json")
    sites = {r["site"]: r["mopac_pka"] for r in acid["mopac_oh_pka"]}
    if sites != {"carboxylic_OH": 3.487, "benzylic_alcohol_OH": 12.336}:
        raise ValueError("MOPAC site mismatch")
    charges = acid["formal_charge_checks"]
    if len(charges) != 14 or any(r["mopac_charge"] != r["expected_charge"] for r in charges):
        raise ValueError("MOPAC charge mismatch")
    ds = _read_json(bonus / "discovery/distance.json")
    near = [r for r in ds["atoms"] if r["within_3_5_A"]]
    if [r["atom_1based"] for r in near] != [11,14,15] or ds["result"]["nearest_distance_A"] != 2.325657:
        raise ValueError("Discovery Studio geometry mismatch")
    trial = _read_json(bonus / "harness/w13/summary.json")
    if trial["expected"]["nearest_distance_A"] != round(ds["result"]["nearest_distance_A"],2):
        raise ValueError("Harness distance mismatch")
    # OpenStax Table 24.1 and the FDA product label, references 12 and 13.
    amines = {"diethylammonium":10.98, "triethylammonium":10.76, "protonated_lidocaine":7.86}
    return {
        "pm6": {"Ugi_acid": acid["acid_smiles"], "sites": acid["mopac_oh_pka"],
                 "charge_checks": len(charges), "amine_pKa_literature": amines,
                 "delta_pKa_BH_minus_OH": {k: round(amines["diethylammonium"]-v,3) for k,v in sites.items()},
                 "scope": "S1 v1 includes triethylamine. The v2 Graph 2nd and 3rd candidates contain triethylamine and DIPEA without assigned roles. Neither is the selected FP input. S2 and Ugi diethylamine is a reactant. No separate base selected. Aqueous qualitative comparison only. Alcohol H19 is near carbonyl O1 and its pKa may be underestimated."},
        "distance": {"method": ds["method"], "result": ds["result"], "neighbors": near,
                     "scope": "Discovery Studio exported coordinates, one MMFF94 conformer, not an energy barrier."},
        "same_skill": trial,
        "harness_scope":"보존된 과거 SKILL.md를 공유한 1회 비교. 이번 개정본의 성능은 측정하지 않았다.",
        "proton_transfer_delta_pKa":round(amines["diethylammonium"]-amines["protonated_lidocaine"],2),
    }


def load_facts(skill_root: Path | None = None):
    """Return source-derived facts, raising if frozen sources disagree."""
    root = (skill_root or Path(__file__).resolve().parents[2]/'references').resolve()
    lidocaine = root / "lidocaine"
    inputs = lidocaine / "inputs"
    bonus = lidocaine / "bonus"
    comparison = _read_csv(inputs / "comparison.csv")
    _validate_raw_conditions(inputs, comparison)
    summary = _read_csv(inputs / "yields/summary.csv")
    manifest = _read_json(inputs / "run_manifest.json")
    steps = {row["id"]: row["reaction"] for row in _read_json(inputs / "steps.json")}
    forward = _read_json(inputs / "forward_checks.json")
    synthex = _read_json(bonus / "synthex/7f412cab4f722e71-comparison.json")
    metrics = _read_json(inputs / "drfp_yield/metrics.json")

    search = (inputs / "search.log").read_text(encoding="utf-8-sig")
    search_values = {key: int(re.search(rf"{key}:\s*(\d+)", search).group(1))
                     for key in ("number of routes", "number of solved routes")}
    route_search = manifest["route_search"]
    if (search_values["number of routes"], search_values["number of solved routes"]) != (
            route_search["candidates"], route_search["solved"]):
        raise ValueError("AiZynthFinder search summary mismatch")
    if manifest["route_map"]["AiZynthFinder"][0] != ["S2"]:
        raise ValueError("First AiZynthFinder export is not the final substitution step")
    forward_by_id = {row["id"]: row for row in forward}
    if list(forward_by_id) != ["S2", "A2", "A3", "A4", "A5"] or not all(
            row["match"] for row in forward_by_id.values()):
        raise ValueError("Forward checks do not match the five exported reactions")

    historical_synthex = next(model for model in manifest["models"]
                              if model["name"] == "synthex")
    if historical_synthex["status"] != "validation_only":
        raise ValueError("Historical SynthEx status changed")
    if synthex["origin"] != "generated" or synthex["status"] != "complete":
        raise ValueError("Latest SynthEx result is not an independent generated run")
    if [[step["matched_forward_id"] for step in route["forward_steps"]]
            for route in synthex["routes"]] != [[None], ["S1", "S2"]]:
        raise ValueError("SynthEx route attribution changed")
    if synthex["excluded"] != [{"index": 3, "reason": "failed"}]:
        raise ValueError("SynthEx failed strategy changed")

    live = bonus / "synthex/live-20261215T073751Z"
    current = _read_json(live / "manifest.json")
    live_routes = _read_json(live / "routes.json")
    if (current["run_id"] != synthex["run"] or current["target"] != manifest["target"]["smiles"]
            or current["config"]["llm"]["model"] != synthex["model"]
            or [r["status"] for r in live_routes] != ["ok","ok","failed"]
            or live_routes[2]["failure"]["category"] != "TimeoutError"
            or [r["reaction"] for r in synthex["routes"][1]["forward_steps"]] != [steps["S1"],steps["S2"]]):
        raise ValueError("SynthEx provenance mismatch")
    ugi_reactants = steps["U1"].split(">>", 1)[0].split(".")
    expected_ugi = ["Cc1cccc(C)c1[N+]#[C-]", "CCNCC", "C=O", "O=C(O)c1ccccc1CO"]
    if ugi_reactants != expected_ugi:
        raise ValueError("Ugi reactants changed")

    mopac = {row["molecule"]: row for row in
             _read_csv(bonus / "mopac/results/molecule_summary.csv")}
    charges = {(row["molecule"], row["descriptor"]): row["value"] for row in
               _read_csv(bonus / "mopac/results/reactive_center.csv")}
    epi = {row["id"]: row for row in _read_csv(bonus / "epi/summary.csv")}
    assessment = _read_csv(bonus / "epi/condition_assessment.csv")
    harness_sources = sorted((bonus / "harness").glob("live-*/comparison.csv"))
    if len(harness_sources) != 1:
        raise ValueError("Expected exactly one live harness comparison")
    harness_source = harness_sources[0]
    harness_rows = _read_csv(harness_source)
    input_hashes = {row["input_sha256"] for row in harness_rows}
    models = {row["model"] for row in harness_rows}
    if len(input_hashes) != 1 or models != {"solar-pro4-260806"}:
        raise ValueError("Harness inputs or models differ")
    legacy_harness = [[row["harness"], f'{row["facts_correct"]}/16', row["total_tokens"],
                row["elapsed_s"]] for row in harness_rows]

    w13 = w13_facts(bonus)
    labels = {"opencode":"OpenCode", "pi":"Pi", "feynman":"Feynman"}
    harness = [[labels[r["harness"]], f'{r["correct"]}/{r["fields"]}', str(r["tokens"]), str(r["seconds"])]
               for r in w13["same_skill"]["rows"]]
    return {
        "schema_version": 2,
        "yield_scope": {
            "course_example": "Buchwald–Hartwig 전용 예시. 아실 치환·알킬 SN2·Ugi에 그 모형의 수율을 적용하지 않는다.",
            "yieldbert": {"checkpoint":"USPTO milligram checkpoint-30204-epoch-2",
                          "applicable_as_yield_prediction":False,
                          "reason":"역변환 계수 미확보. 원시 회귀 출력은 백분율이 아니다."},
            "drfp_extratrees":{"training":"별도 USPTO 표본","sampled":metrics["sampled"],
                               "train":metrics["train"],"test":metrics["test"],
                               "status":"범용 모델 추정치. 표적의 동일 조건 실측 오차는 미확인."},
            "input_count":len({row["reaction"] for row in summary}),
            "not_evaluated":"Ugi FP 추가 조건 성분 없음. 누락된 수율을 보간하지 않는다."
        },
        "target": manifest["target"],
        "references": {model["name"]:model["revision"][:7] for model in manifest["models"]},
        "discovery": "Discovery Studio Visualizer 2025, 같은 CPK 구조의 측면, 염소 반대쪽, 염소 쪽. 중심 탄소는 반대쪽에서 일부 보임. PM7 최적화 좌표와 별개.",
        "interpretation": "합성 실측 수율 없음. DRFP+ExtraTrees는 물질 입력, 온도 입력 없음. Yield-BERT 역스케일 정보 없음. ASKCOS 점수는 순위. W13은 같은 스킬로 각 1회 비교했다. 오답은 w13.same_skill.rows의 wrong만 근거로 하며 발생 원인은 알 수 없다.",
        "condition_temperatures_c": sorted({round(r["temperature"]-273.15,2)
                for step in STEP_IDS for model in ("fp","graph")
                for r in _read_json(inputs/f"conditions/raw/askcos_v2_{model}_{step}.json")["recommendations"][:3]}),
        "conditions": _condition_rows(comparison),
        "condition_columns": ["반응", "ASKCOS FP 용매", "ASKCOS FP 온도(°C)",
                              "ASKCOS Graph 용매", "ASKCOS Graph 온도(°C)",
                              "Parrot 용매"],
        "yields": _yield_rows(summary, comparison, inputs / "yields/raw"),
        "yield_columns": ["반응", "입력 조건", "DRFP 예측 수율(%)",
                          "Yield-BERT 원출력"],
        "aizynthfinder": {
            "iterations": route_search["iterations"], "candidates": route_search["candidates"],
            "stock_solved": route_search["solved"], "exported": route_search["exported"],
            "first_export_scope": "디에틸아민 친핵성 치환 한 단계",
            "first_export_id": "S2", "forward_matches": len(forward),
        },
        "synthex": {
            "historical_run": {"run_id": manifest["run_id"], "status": "validation_only",
                               "revision": historical_synthex["revision"][:7]},
            "latest_independent_run": {"run_id": current["run_id"], "failure": "TimeoutError", "origin": "generated", "model": synthex["model"],
                                       "valid_routes": 2, "failed_strategy": 3,
                                       "route_scopes": ["산 염화물 아마이드 형성 한 단계",
                                                        "문헌과 같은 두 단계 경로"]},
        },
        "ugi": {"reactant_smiles": ugi_reactants,
                "reactants": ["2,6-dimethylphenyl isocyanide", "diethylamine",
                              "formaldehyde", "2-(hydroxymethyl)benzoic acid"]},
        "yield_validation": {"test_n": metrics["test"],
                             "MAE_pp": f'{metrics["MAE_pp"]:.2f}',
                             "R2": f'{metrics["R2"]:.3f}',
                             "median_baseline_MAE_pp": f'{metrics["baseline_median_MAE_pp"]:.2f}'},
        "mopac": {"charges_e": {str(mol+" "+key):v for (mol,key),v in charges.items() if key.startswith("charge_")},
                  "lidocaine_dipole_D": mopac["lidocaine"]["dipole_D"],
                  "intermediate_dipole_D": mopac["s1_intermediate"]["dipole_D"],
                  "lidocaine_alpha_C_charge_e": charges[("lidocaine", "charge_alpha_C")],
                  "intermediate_alpha_C_charge_e": charges[("s1_intermediate", "charge_alpha_C")]},
        "epi": {"pure_values": {k: {v:r[v] for v in ("melting_point_c","melting_point_type","boiling_point_c","boiling_point_type")} for k,r in epi.items()},
                "lidocaine_mp_C": epi["lidocaine"]["melting_point_c"],
                "intermediate_mp_C": epi["s1_intermediate"]["melting_point_c"],
                "diethylamine_bp_C": epi["diethylamine"]["boiling_point_c"],
                "state_checks": [{key: row[key] for key in
                                  ("step_id", "condition_model", "temperature_c", "compound_name",
                                   "pure_phase_at_temperature", "assessment")}
                                 for row in assessment]},
        "w13": w13,
        "legacy_harness": legacy_harness,
        "harness": harness,
        "harness_columns": ["하네스", "정확한 필드", "총 토큰", "시간(초)"],
        "legacy_harness_details": [{k:r[k] for k in ("harness","wrong_facts","markdown_fence")} for r in harness_rows],
        "harness_scope": "동일 SKILL.md 전문과 자료를 전달한 각 1회의 분석·검토 비교. 17개 필드 일치 수. 생성 여부는 응답값이며 실제 도구 실행은 차단했다.",
    }


if __name__ == "__main__":
    print(json.dumps(load_facts(), ensure_ascii=False, indent=2))
