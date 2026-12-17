"""Build the report's model-setting table from frozen execution records."""
from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "references/lidocaine"

REPOS = {
    "AiZynthFinder": "https://github.com/MolecularAI/aizynthfinder",
    "SynthEx": "https://github.com/schwallergroup/synthex/tree/submission",
    "ASKCOS": "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
    "Parrot": "https://github.com/wangxr0526/Parrot",
    "Yield-BERT": "https://github.com/rxn4chemistry/rxn_yields",
    "DRFP": "https://github.com/reymond-group/drfp",
}

_SOURCES = {
    "AiZynthFinder": ["inputs/run_manifest.json", "inputs/search.log"],
    "SynthEx": [
        "bonus/synthex/live-20261215T073751Z/manifest.json",
        "bonus/synthex/7f412cab4f722e71-comparison.json",
    ],
    "ASKCOS": [
        "inputs/conditions/provenance.json",
        "inputs/conditions/raw/askcos_summary.json",
    ],
    "Parrot": [
        "inputs/conditions/provenance.json",
        "inputs/conditions/raw/parrot.csv",
    ],
    "Yield-BERT": [
        "inputs/run_manifest.json",
        "inputs/yields/run_manifest.json",
        "inputs/yields/raw/yieldbert_predictions.json",
    ],
    "DRFP": [
        "inputs/run_manifest.json",
        "inputs/yields/run_manifest.json",
        "inputs/drfp_yield/metrics.json",
        "inputs/drfp_yield/README.md",
    ],
}


def _json(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"))


def _short(revision: str):
    return revision[:10] + ("+dirty" if revision.endswith("+dirty") else "")


def _model(manifest, name: str):
    matches = [item for item in manifest["models"] if item["name"].lower() == name.lower()]
    if len(matches) != 1:
        raise ValueError(f"Missing or duplicate model record: {name}")
    return matches[0]


def model_sources():
    """Return source paths relative to ``references/lidocaine`` and validate them."""
    if set(_SOURCES) != set(REPOS):
        raise ValueError("Model source inventory does not match the report models")
    for model, names in _SOURCES.items():
        if not names or len(names) != len(set(names)):
            raise ValueError(f"Invalid source list: {model}")
        for name in names:
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
                raise ValueError(f"Missing model evidence: {model} / {name}")
    return {model: list(names) for model, names in _SOURCES.items()}


def model_rows():
    """Return a compact, source-derived setting table with its header row."""
    model_sources()
    run = _json("inputs/run_manifest.json")

    aizynth = _model(run, "aizynthfinder")
    route = run["route_search"]
    search = (ROOT / "inputs/search.log").read_text(encoding="utf-8-sig")
    required_search = ("Selected as stock: zinc", "Selected as expansion policy: uspto",
                       "Selected as filter policy: uspto")
    if aizynth["status"] != "used" or not all(token in search for token in required_search):
        raise ValueError("AiZynthFinder execution record is incomplete")

    synthex_manifest = _json("bonus/synthex/live-20261215T073751Z/manifest.json")
    synthex_result = _json("bonus/synthex/7f412cab4f722e71-comparison.json")
    synthex_config = synthex_manifest["config"]
    if (synthex_result["status"], synthex_result["origin"], synthex_result["completion_enabled"]) != (
            "complete", "generated", False):
        raise ValueError("SynthEx independent run attribution changed")
    if len(synthex_result["routes"]) != 2 or synthex_result["excluded"] != [{"index": 3, "reason": "failed"}]:
        raise ValueError("SynthEx route outcome changed")

    conditions = _json("inputs/conditions/provenance.json")
    askcos_summary = _json("inputs/conditions/raw/askcos_summary.json")
    askcos_models = conditions["askcos"]["models"]
    if (len(askcos_summary) != 21 or any(row["status"] != "completed" or
                                        row["candidate_count"] != 5 for row in askcos_summary)):
        raise ValueError("ASKCOS candidate execution record changed")
    if sorted({row["model"] for row in askcos_summary}) != ["v1", "v2_fp", "v2_graph"]:
        raise ValueError("ASKCOS model inventory changed")

    parrot = conditions["parrot"]
    with (ROOT / "inputs/conditions/raw/parrot.csv").open(encoding="utf-8-sig", newline="") as stream:
        parrot_rows = [row for row in csv.DictReader(stream) if row["rxn_smiles"]]
    if len(parrot_rows) != 7 or any(row["top-k"] != "top-1" for row in parrot_rows):
        raise ValueError("Parrot output inventory changed")

    yield_run = _json("inputs/yields/run_manifest.json")
    yieldbert = _model(run, "rxn_yields")
    predictions = _json("inputs/yields/raw/yieldbert_predictions.json")
    checkpoints = {row["checkpoint"].replace("\\", "/").rsplit("/", 1)[-1]
                   for row in predictions}
    if not predictions or any("uspto_milligram_random_test_epochs_2_pretrained" not in row["checkpoint"] for row in predictions):
        raise ValueError("Unexpected Yield-BERT training scope")
    if (yield_run["status"] != "completed" or yield_run["records"] != 20 or
            checkpoints != {"checkpoint-30204-epoch-2"} or
            any(row["interpretation"] != "uncalibrated checkpoint output; not percent yield"
                for row in predictions)):
        raise ValueError("Yield-BERT execution semantics changed")

    drfp = _model(run, "drfp")
    metrics = _json("inputs/drfp_yield/metrics.json")
    drfp_run = yield_run["models"]["drfp_extratrees"]
    if (drfp_run["output_semantics"] != "percentage estimate" or
            metrics != drfp_run["metrics"] or metrics["sampled"] != 16000):
        raise ValueError("DRFP regression metadata changed")

    synthex_version = synthex_manifest["dependency_versions"]["synthex"]
    synthex_revision = _short(synthex_manifest["code_revision"])
    agents = synthex_config["agents"]
    replay = (ROOT.parents[1]/"scripts/drfp_yield/model.py").read_text(encoding="utf-8-sig")
    if not all(s in replay for s in ("n_folded_length=2048, radius=3", "n_estimators=80", "random_state=42")):
        raise ValueError("Check DRFP replay settings")
    rows = [
        ["AiZynthFinder", _short(aizynth["revision"]),
         f"USPTO 정책·필터 · ZINC 재고 · {route['iterations']}회",
         f"실행 · {route['candidates']}경로({route['solved']} solved), {route['exported']}개 추출"],
        ["SynthEx", f"{synthex_version} · {synthex_revision}",
         f"{synthex_config['llm']['model']} · 전략 {agents['strategy_count']}개 · 경로 ≤{agents['route_step_limit']}단계 · completion 끔",
         "독립 생성 2건 · 세 번째 시간 초과"],
        ["ASKCOS", _short(conditions["askcos"]["commit"]),
         f"{'·'.join(askcos_models)} · 각 5건 요청",
         "7개 반응 · 세 모델 완료"],
        ["Parrot", _short(parrot["commit"]) + ("+dirty" if _model(run, "Parrot")["modified"] else ""),
         f"USPTO · beam {parrot['beam_candidates_per_step']}",
         "7개 반응 · 상위 3개 비교"],
        ["Yield-BERT", _short(yieldbert["revision"]),
         "USPTO mg · 체크포인트 30204 (epoch 2) · 역변환 계수 미확보",
         f"실행 · {yield_run['records']}개 원시 출력 · 수율 % 아님"],
        ["DRFP", _short(drfp["revision"]),
         f"USPTO · 2,048비트 · 반경 3 · ExtraTrees 80개 · seed 42 · 학습 {metrics['train']}, 검증 {metrics['test']}",
         f"학습·예측 완료 · MAE {metrics['MAE_pp']:.2f}%p, R² {metrics['R2']:.3f}"],
    ]
    if [row[0] for row in rows] != list(REPOS):
        raise ValueError("Unexpected model table order")
    table = [["역할","모델","저장소","버전·설정","실행"]]
    for role,(model,revision,config,status) in zip(
            ("경로","경로","조건","조건","수율","수율"),rows,strict=True):
        repository = REPOS[model].split("/",3)[-1].split("/tree/")[0]
        table.append([role,model,repository,revision+"\n"+config,status])
    return table


if __name__ == "__main__":
    print(json.dumps({"rows": model_rows(), "sources": model_sources()},
                     ensure_ascii=False, indent=2))
