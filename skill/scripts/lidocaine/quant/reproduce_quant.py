"""리도카인 수율 모델의 적용 범위와 문헌 수율 비교를 재현한다."""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


HERE = (Path(__file__).resolve().parents[3] / 'references/lidocaine/quant')
INPUTS = HERE.parent / "inputs"
EVALUATION = INPUTS / "drfp_yield" / "evaluation.csv"
METRICS = INPUTS / "drfp_yield" / "metrics.json"
YIELDS = INPUTS / "yields" / "summary.csv"
SEED = 20261216
DISPLAY_NAMES = {
    "S1": "아마이드 형성",
    "S2": "디에틸아민 치환",
    "U1": "Ugi 반응",
    "A2": "3성분 총괄",
    "A3": "에스터 아마이드화",
    "A4": "브로민화물 치환",
    "A5": "아마이드 환원",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def percentile_ci(values: np.ndarray, rng: np.random.Generator, statistic, n=5000):
    indices = rng.integers(0, len(values), size=(n, len(values)))
    estimates = statistic(values[indices], axis=1)
    return [float(v) for v in np.quantile(estimates, [0.025, 0.975])]


def load_data():
    with EVALUATION.open(encoding="utf-8", newline="") as stream:
        evaluation = list(csv.DictReader(stream))
    with YIELDS.open(encoding="utf-8", newline="") as stream:
        target = list(csv.DictReader(stream))
    with METRICS.open(encoding="utf-8") as stream:
        frozen = json.load(stream)
    return evaluation, target, frozen


def calculate():
    evaluation, target_rows, frozen = load_data()
    observed = np.array([float(row["observed_pct"]) for row in evaluation])
    predicted = np.array([float(row["predicted_pct"]) for row in evaluation])
    similarity = np.array([float(row["max_train_tanimoto"]) for row in evaluation])
    errors = np.abs(observed - predicted)
    median = json.loads((HERE.parent/'holdout/summary.json').read_text('utf8'))['training_median_pct']
    baseline_errors = np.abs(observed - median)
    mae = float(errors.mean())
    rmse = float(np.sqrt(np.mean((observed - predicted) ** 2)))
    r2 = float(1 - np.sum((observed - predicted) ** 2) / np.sum((observed - observed.mean()) ** 2))
    rng = np.random.default_rng(SEED)

    bins = [(0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.0000001)]
    bin_results = []
    for low, high in bins:
        mask = (similarity >= low) & (similarity < high)
        bin_results.append({
            "range": f"[{low:.1f}, {min(high, 1.0):.1f})" if high <= 1 else "[0.7, 1.0]",
            "n": int(mask.sum()),
            "mae_pp": float(errors[mask].mean()),
            "baseline_mae_pp": float(baseline_errors[mask].mean()),
        })

    seen = set()
    targets = []
    for row in target_rows:
        if row["condition_source"] != "baseline" or row["step_id"] in seen:
            continue
        seen.add(row["step_id"])
        targets.append({
            "step_id": row["step_id"],
            "display_name_ko": DISPLAY_NAMES[row["step_id"]],
            "predicted_yield_pct": float(row["drfp_predicted_yield_pct"]),
            "max_train_tanimoto": float(row["drfp_max_train_tanimoto"]),
            "local_bin_n": int(row["drfp_bin_n"]),
            "local_bin_mae_pp": float(row["drfp_bin_mae_pp"]),
        })

    ugi = next(item for item in targets if item["step_id"] == "U1")
    traditional = [next(item for item in targets if item["step_id"] == step) for step in ("S1", "S2")]
    result = {
        "schema_version": "1.0",
        "generated_by": "quant/reproduce_quant.py",
        "seed": SEED,
        "inputs": {
            "evaluation_csv_sha256": sha256(EVALUATION),
            "metrics_json_sha256": sha256(METRICS),
            "yield_summary_csv_sha256": sha256(YIELDS),
        },
        "evaluation": {
            "n": len(observed),
            "mae_pp": mae,
            "mae_95pct_bootstrap_ci_pp": percentile_ci(errors, rng, np.mean),
            "rmse_pp": rmse,
            "r2": r2,
            "median_baseline_prediction_pct": median,
            "median_baseline_mae_pp": float(baseline_errors.mean()),
            "absolute_mae_improvement_pp": float(baseline_errors.mean() - mae),
            "relative_mae_improvement_pct": float((baseline_errors.mean() - mae) / baseline_errors.mean() * 100),
            "matches_frozen_metrics": all([
                math.isclose(float(baseline_errors.mean()), frozen["baseline_median_MAE_pp"], abs_tol=1e-12),
                math.isclose(mae, frozen["MAE_pp"], abs_tol=1e-12),
                math.isclose(rmse, frozen["RMSE_pp"], abs_tol=1e-12),
                math.isclose(r2, frozen["R2"], abs_tol=1e-12),
            ]),
            "similarity_bins": bin_results,
        },
        "target_applicability": targets,
        "literature_comparison": {
            "ugi": {
                "literature_isolated_yield_pct": 69.0,
                "drfp_reactants_only_prediction_pct": ugi["predicted_yield_pct"],
                "absolute_difference_pp": abs(69.0 - ugi["predicted_yield_pct"]),
                "citation": "Cerra et al., React. Chem. Eng. 2023, 8, 656–660, DOI 10.1039/D2RE00454B, Scheme 5",
                "conditions": "CHCl3, 80 °C, residence time 66 min; automated flash chromatography; throughput 0.1 mmol h−1",
                "direct_model_validation": False,
                "reason": "모델 입력은 조건과 phthalide 부산물을 생략한 주생성물 중심 표현이며 문헌 실험 조건과 동일하지 않다.",
            },
            "traditional_flow": {
                "reported_overall_yields_pct": [85.0, 90.0],
                "citation": "Fitzpatrick et al., Angew. Chem. Int. Ed. 2018, DOI 10.1002/anie.201809080",
                "source_level": "secondary citation in Fitzpatrick et al.; original Raston and Jamison reports were not independently verified in this packet",
                "drfp_step_predictions_pct": [item["predicted_yield_pct"] for item in traditional],
                "product_of_step_point_estimates_pct": float(np.prod([item["predicted_yield_pct"] / 100 for item in traditional]) * 100),
                "direct_model_validation": False,
                "reason": "문헌값은 최적화된 flow 공정의 단계 또는 전체 수율이며 DRFP 값은 서로 다른 개별 반응의 점 추정치다.",
            },
        },
        "report_rules": [
            "DRFP의 기준 모델 대비 MAE 개선은 1.08%p이며 R²는 0.078이다.",
            "표적 반응의 최대 학습 Tanimoto는 각 경로와 함께 제시한다.",
            "U1의 69% 문헌 수율과 66.09% 예측의 근접성은 비동일 조건의 사례 비교로만 해석한다.",
            "전통 flow 전체 수율 85%와 90%는 Fitzpatrick et al.이 재인용한 값으로 표시하며 직접 검증값처럼 쓰지 않는다.",
            "Yield-BERT raw output은 역변환 계수가 확보될 때까지 수율 백분율 또는 모델 성능 비교에 사용하지 않는다.",
        ],
    }
    return result


def configure_plot():
    plt.rcParams.update({
        "font.family": "Malgun Gothic",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def plot_domain(result, path=None):
    configure_plot()
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.15), constrained_layout=True)
    ev = result["evaluation"]
    colors = ["#356FA3", "#9AA5B1"]
    axes[0].bar(["DRFP +\nExtraTrees", "중앙값\n기준 모델"], [ev["mae_pp"], ev["median_baseline_mae_pp"]], color=colors)
    axes[0].set_title("(a) 평가 데이터의 평균절대오차")
    axes[0].set_ylabel("평균절대오차 (%p)")
    axes[0].set_ylim(0, 25)
    for index, value in enumerate([ev["mae_pp"], ev["median_baseline_mae_pp"]]):
        axes[0].text(index, value + .5, f"{value:.2f}", ha="center")
    axes[0].text(
        .5, 2.15,
        f"검증 MAE 절대 개선 {ev['absolute_mae_improvement_pp']:.2f}%p\n(단계별 수율 차이 아님)",
        ha="center", va="center", color="#B14E43", weight="bold", fontsize=9,
    )

    bins = ev["similarity_bins"]
    axes[1].plot([b["range"] for b in bins], [b["mae_pp"] for b in bins], marker="o", lw=2, color="#356FA3")
    axes[1].set_title("(b) 학습 데이터 유사도 구간별 오차")
    axes[1].set_xlabel("최대 Tanimoto 유사도")
    axes[1].set_ylabel("평균절대오차 (%p)")
    axes[1].set_ylim(18, 23)
    for index, b in enumerate(bins):
        axes[1].text(index, b["mae_pp"] + .22, f"n={b['n']}", ha="center", fontsize=8)

    target = result["target_applicability"]
    names = [item["display_name_ko"] for item in target]
    values = [item["max_train_tanimoto"] for item in target]
    bar_colors = ["#D9A441" if item["step_id"] == "U1" else "#4B8B7A" for item in target]
    axes[2].barh(names[::-1], values[::-1], color=bar_colors[::-1])
    axes[2].set_title("(c) 리도카인 반응의 학습 데이터 유사도")
    axes[2].set_xlabel("학습 데이터와의 최대 Tanimoto 유사도")
    axes[2].set_xlim(0, .55)
    for index, value in enumerate(values[::-1]):
        axes[2].text(value + .01, index, f"{value:.3f}", va="center", fontsize=8)
    fig.suptitle("DRFP 수율 모델의 검증 오차와 적용 범위", fontsize=15, weight="bold")
    fig.savefig(path or HERE / "domain.png", bbox_inches="tight")
    plt.close(fig)


def plot_literature(result, path=None):
    configure_plot()
    fig, axes = plt.subplots(1,3,figsize=(11.4,4.8),sharey=True,constrained_layout=True)
    ugi = result["literature_comparison"]["ugi"]
    flow = result["literature_comparison"]["traditional_flow"]
    groups=[
        (axes[0],["DRFP\n점 추정", "문헌\n분리수율"],
         [ugi["drfp_reactants_only_prediction_pct"],ugi["literature_isolated_yield_pct"]],
         ["#356FA3","#D9A441"],"Ugi 반응","조건이 달라 직접 검증 아님"),
        (axes[1],["아마이드\n형성", "디에틸아민\n치환"],flow["drfp_step_predictions_pct"],
         ["#356FA3","#356FA3"],"DRFP 단계별 점 추정","전체 경로 수율로 곱하지 않음"),
        (axes[2],["전체 수율\n85%", "전체 수율\n90%"],flow["reported_overall_yields_pct"],
         ["#D9A441","#D9A441"],"전통 flow 문헌값","Fitzpatrick et al.의 재인용"),
    ]
    for ax,labels,values,colors,title,note in groups:
        x=np.arange(2)
        ax.scatter(x,values,s=105,c=colors,edgecolor="white",linewidth=1.1,zorder=3)
        for xi,value in zip(x,values):
            ax.text(xi,value+2.0,f"{value:g}%" if float(value).is_integer() else f"{value:.2f}%",ha="center")
        ax.set_xticks(x,labels)
        ax.set_xlim(-.5,1.5)
        ax.set_ylim(45,100)
        ax.set_title(title,weight="bold",pad=10)
        ax.grid(axis="y",color="#E4E7EB",lw=.8)
        ax.text(.5,47,note,ha="center",va="bottom",fontsize=8.5,color="#5F6B76")
    axes[0].set_ylabel("문헌값 또는 모델 점 추정치 (%)")
    fig.suptitle("서로 다른 범위의 수율값을 분리한 서술적 비교",fontsize=15,weight="bold")
    fig.savefig(path or HERE / "literature_yield.png", bbox_inches="tight")
    plt.close(fig)


def write_chart_data(result):
    with (HERE / "domain.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["panel", "category", "value", "unit", "n"])
        evaluation = result["evaluation"]
        writer.writerow(["기준 성능", "DRFP + ExtraTrees", evaluation["mae_pp"], "평균절대오차_%p", evaluation["n"]])
        writer.writerow(["기준 성능", "중앙값 기준 모델", evaluation["median_baseline_mae_pp"], "평균절대오차_%p", evaluation["n"]])
        for item in evaluation["similarity_bins"]:
            writer.writerow(["유사도 구간", item["range"], item["mae_pp"], "평균절대오차_%p", item["n"]])
        for item in result["target_applicability"]:
            writer.writerow(["표적 반응", item["display_name_ko"], item["max_train_tanimoto"], "Tanimoto_유사도", item["local_bin_n"]])
    ugi = result["literature_comparison"]["ugi"]
    flow = result["literature_comparison"]["traditional_flow"]
    rows = [
        ["Ugi DRFP 점 추정치", ugi["drfp_reactants_only_prediction_pct"], "prediction", False, "프로젝트 모델 출력"],
        ["Ugi 문헌 분리수율", ugi["literature_isolated_yield_pct"], "literature", False, "Cerra et al. Scheme 5 직접 확인"],
        ["아마이드 형성 DRFP 점 추정치", flow["drfp_step_predictions_pct"][0], "prediction", False, "프로젝트 모델 출력"],
        ["디에틸아민 치환 DRFP 점 추정치", flow["drfp_step_predictions_pct"][1], "prediction", False, "프로젝트 모델 출력"],
        ["전통 flow 전체 수율 85%", flow["reported_overall_yields_pct"][0], "literature", False, "Fitzpatrick et al.의 재인용"],
        ["전통 flow 전체 수율 90%", flow["reported_overall_yields_pct"][1], "literature", False, "Fitzpatrick et al.의 재인용"],
    ]
    with (HERE / "literature_yield.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["category", "yield_pct", "value_type", "direct_model_validation", "source_note"])
        writer.writerows(rows)
    manifest = {
        "domain.png": {
            "input_csv": "domain.csv",
            "columns": ["panel", "category", "value", "unit", "n"],
            "aggregation": "평가 3,199건의 전체 및 최대 Tanimoto 구간별 절대오차 평균; 표적은 baseline 행 중 step_id별 첫 행",
            "sorting": "유사도 구간 오름차순; 표적은 짧은 한국어 반응명으로 원자료 순서를 유지",
            "palette": ["#356FA3", "#9AA5B1", "#4B8B7A", "#D9A441"],
            "figsize_inches": [12.2, 4.15],
            "dpi": 300,
            "font": "Malgun Gothic",
        },
        "literature_yield.png": {
            "input_csv": "literature_yield.csv",
            "columns": ["category", "yield_pct", "value_type", "direct_model_validation", "source_note"],
            "aggregation": "집계 없음; 문헌값과 baseline DRFP 점 추정치의 서술적 배치",
            "sorting": "Ugi 비교 뒤 전통 두 단계 경로 비교",
            "palette": ["#356FA3", "#D9A441"],
            "figsize_inches": [11.4, 4.8],
            "dpi": 300,
            "font": "Malgun Gothic",
        },
    }
    (HERE / "figure_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figures-only',type=Path)
    args=parser.parse_args()
    result = calculate()
    if args.figures_only:
        args.figures_only.mkdir(parents=True,exist_ok=True)
        plot_domain(result,args.figures_only/'domain.png')
        plot_literature(result,args.figures_only/'literature_yield.png')
        return
    (HERE / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_chart_data(result)
    plot_domain(result)
    plot_literature(result)
    print(json.dumps({"summary": str(HERE / 'summary.json'), "plots": [str(HERE / 'domain.png'), str(HERE / 'literature_yield.png')]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
