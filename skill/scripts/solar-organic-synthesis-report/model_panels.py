"""Render compact model, stock, and yield panels from frozen evidence."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib as mpl
import numpy as np

from figure_style import panel, save_panel
from course_tables import yield_deltas


INK = "#16324A"
BLUE = "#356FA3"
ORANGE = "#C45312"
GREEN = "#4B8B7A"
GOLD = "#D9A441"
GRAY = "#9AA5B1"
GRID = "#DCE5EB"
DISPLAY = {
    "S1": "아마이드 형성",
    "S2": "디에틸아민 치환",
    "U1": "Ugi 반응",
    "A2": "3성분 총괄",
    "A3": "에스터 아마이드화",
    "A4": "브로민화물 치환",
    "A5": "아마이드 환원",
}
ROUTES = {"S2": "염소 치환", "A2": "세 성분", "A3": "에스터", "A4": "브로민", "A5": "환원"}
SOLVENT = {"ClCCl": "DCM", "CCO": "EtOH", "ClCCCl": "1,2-DCE",
           "Cc1ccccc1": "톨루엔", "C1CCOC1": "THF", "ClC(Cl)Cl": "CHCl₃", "": "미기재"}


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _axes(fig, rows=1, cols=1, **kwargs):
    grid = fig.add_gridspec(rows, cols, **kwargs)
    if rows == cols == 1:
        return fig.add_subplot(grid[0, 0])
    return np.array([[fig.add_subplot(grid[i, j]) for j in range(cols)] for i in range(rows)]).squeeze()


def _common(ax, grid="y"):
    ax.grid(axis=grid, color=GRID, linewidth=.65)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def _stock(lid: Path, dest: Path):
    summary = _json(lid / "stock/summary.json")
    sim_rows = _rows(lid / "stock/similarity.csv")
    ids = [key for key in sim_rows[0] if key != "reaction"]
    matrix = np.array([[float(row[key]) for key in ids] for row in sim_rows])
    if ids != [row["reaction"] for row in sim_rows] or matrix.shape != (5, 5):
        raise ValueError("Unexpected stock similarity matrix")
    counts = summary["remaining_counts"]
    if len(counts) != 6 or sum(counts) != len(summary["stock_scenarios"]):
        raise ValueError("Unexpected stock exclusion distribution")

    fig = panel("stock", 7.1, "추출 경로의 전구체 유사도와 재고 의존성")
    ax, bx = _axes(fig, 1, 2, left=.075, right=.985, bottom=.17, top=.78,
                   width_ratios=[1.12, .88], wspace=.28)
    image = ax.imshow(matrix, vmin=0, vmax=1, cmap="Blues", aspect="equal")
    short = [ROUTES[key] for key in ids]
    ax.set_xticks(range(5), short, rotation=28, ha="right", fontsize=8)
    ax.set_yticks(range(5), short, fontsize=8)
    ax.set_title("전구체 집합 간 Morgan 유사도", fontsize=9.5, weight="bold")
    for (i, j), value in np.ndenumerate(matrix):
        ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=8,
                color="white" if value > .56 else INK)
    cbar = fig.colorbar(image, ax=ax, fraction=.045, pad=.03)
    cbar.ax.tick_params(labelsize=8)

    scenarios = summary["stock_scenarios"]
    amine, aniline = "CCNCC", "Cc1cccc(C)c1N"
    others = [len(paths) for key, paths in scenarios.items() if key not in (amine, aniline)]
    if len(set(others)) != 1 or list(np.bincount([len(v) for v in scenarios.values()], minlength=6)) != counts:
        raise ValueError("Stock scenarios cannot be grouped")
    remaining = [len(scenarios[amine]), len(scenarios[aniline]), others[0]]
    names = ["디에틸아민", "2,6-디메틸아닐린", f"나머지 {len(others)}종 각각"]
    bx.barh(range(3), remaining, height=.48, color=[ORANGE, BLUE, GREEN])
    bx.set(xticks=range(6), yticks=[], xlim=(0, 5.45), ylim=(2.56, -.65))
    bx.set_title("전구체 한 종류를 제외한 경우", fontsize=9.5, weight="bold")
    bx.set_xlabel("남는 경로 수 (전체 5개)", fontsize=9)
    for i, (label, n) in enumerate(zip(names, remaining)):
        bx.text(.05, i-.34, label, va="bottom", fontsize=8.5)
        bx.text(n+.10, i, str(n), va="center", fontsize=9, weight="bold")
    _common(bx, "x")
    save_panel(fig, dest, "stock")


def _conditions(lid: Path, dest: Path, words: list[str]):
    rows = _rows(lid / "inputs/comparison.csv")
    if [row["step_id"] for row in rows] != list(DISPLAY):
        raise ValueError("Unexpected condition rows")
    fig = panel("conditions", 9.5, words[0])
    ax, bx = _axes(fig, 1, 2, left=.17, right=.99, bottom=.22, top=.79,
                   width_ratios=[1.22, .95], wspace=.13)
    y = np.arange(len(rows))
    fp = np.array([float(row["v2_fp_C"]) for row in rows])
    graph = np.array([float(row["v2_graph_C"]) for row in rows])
    ax.axhspan(.55, 1.45, color="#FFF2CF", zorder=-2)
    for yi, left, right in zip(y, fp, graph):
        ax.plot([left, right], [yi, yi], color="#A6BAC8", lw=1.7)
    ax.scatter(fp, y, color=BLUE, s=36, zorder=3)
    ax.scatter(graph, y, color=ORANGE, marker="D", s=32, zorder=3)
    ax.set_yticks(y, [DISPLAY[row["step_id"]] for row in rows], fontsize=8.5)
    ax.set_ylim(len(rows)-.5, -.5)
    ax.set_xlim(-12, 68)
    ax.set_xlabel("예측 온도 (°C)", fontsize=9)
    ax.set_title(words[1], fontsize=9.5, weight="bold", pad=23)
    ax.text(.32, 1.035, "◆ Graph", ha="center", fontsize=8, color=ORANGE,
            weight="bold", transform=ax.transAxes)
    ax.text(.65, 1.035, "● FP", ha="center", fontsize=8, color=BLUE,
            weight="bold", transform=ax.transAxes)
    _common(ax, "x")
    bp = float(next(r["boiling_point_c"] for r in _rows(lid/"bonus/epi/summary.csv")
                    if r["id"] == "diethylamine"))
    third = _json(lid/"inputs/conditions/raw/askcos_v2_fp_S1.json")["recommendations"][2]
    if not {"O", "ClCCl", "O=C(Cl)CCl"} <= {r["smi_or_name"] for r in third["agents"]}:
        raise ValueError("Recheck the first-step FP rank 3 hydrolysis warning")
    ax.axvline(bp, color="#8D3E59", linestyle=":", lw=1.2)
    ax.text((fp[1]+graph[1])/2, .81, f"차이 {fp[1]-graph[1]:.2f}°C", color=INK,
            fontsize=8.5, ha="center", va="bottom")
    ax.text(bp, 5.53, f"끓는점 {bp:.1f}°C", fontsize=8, ha="center", va="center",
            color="#8D3E59", bbox=dict(facecolor="white", edgecolor="none",pad=.25))

    bx.set_xlim(-.5, 2.5)
    bx.set_ylim(6.5, -.5)
    bx.set_xticks(range(3), ["FP", "Graph", "Parrot"], fontsize=8.5)
    bx.xaxis.tick_top()
    bx.set_yticks([])
    bx.set_title(words[2], fontsize=9.5, weight="bold", pad=23)
    for yi, row in enumerate(rows):
        for xi, key in enumerate(("v2_fp_agents", "v2_graph_agents", "parrot_top1_agents")):
            bx.text(xi, yi, SOLVENT.get(row[key], row[key]), ha="center", va="center", fontsize=8.3)
    for edge in np.arange(-.5, 7, 1):
        bx.axhline(edge, color=GRID, lw=.65)
    bx.axhspan(.5, 1.5, color="#FFF2CF", zorder=-2)
    for spine in bx.spines.values():
        spine.set_visible(False)
    fig.text(.52, .055, "점선은 디에틸아민 끓는점  ·  1단계 FP 3위의 물과 산 염화물은 가수분해 우려",
             ha="center", fontsize=8.5, color="#8D3E59")
    save_panel(fig, dest, "conditions")


def _yield_data(lid: Path):
    evaluation = _rows(lid / "inputs/drfp_yield/evaluation.csv")
    observed = np.array([float(row["observed_pct"]) for row in evaluation])
    predicted = np.array([float(row["predicted_pct"]) for row in evaluation])
    summary = _rows(lid / "inputs/yields/summary.csv")
    metrics = _json(lid / "quant/summary.json")["evaluation"]
    mae = float(np.abs(observed - predicted).mean())
    r2 = float(1 - np.square(observed - predicted).sum() / np.square(observed - observed.mean()).sum())
    if len(observed) != metrics["n"] or not np.allclose([mae, r2], [metrics["mae_pp"], metrics["r2"]]):
        raise ValueError("Yield evaluation mismatch")
    return observed, predicted, summary, metrics


def _yields(lid: Path, dest: Path, words: list[str]):
    observed, predicted, summary, metrics = _yield_data(lid)
    fig = panel("yields", 9.5, words[0])
    ax, bx = _axes(fig, 1, 2, left=.08, right=.94, bottom=.235, top=.815,
                   width_ratios=[.88, 1.12], wspace=.31)
    ids = list(DISPLAY)
    delta = yield_deltas(summary)
    x = np.arange(7)
    width = .35
    ax.bar(x-width/2, [delta[key + "/parrot_top1"] for key in ids], width=width, color=GREEN, label="Parrot 성분")
    ax.bar(x+width/2, [delta.get(key + "/askcos_fp_selected", np.nan) for key in ids], width=width, color=BLUE, label="FP 성분")
    ax.axhline(0, color=INK, lw=.8)
    ax.set_xticks(x, ["아마이드", "치환", "Ugi", "세 성분", "에스터", "브로민", "환원"],
                  rotation=42, ha="right", fontsize=8)
    if "U1/askcos_fp_selected" not in delta:
        ax.text(ids.index("U1")+width/2, -.08, "–", ha="center", va="top", fontsize=10)
    finite = [value for value in delta.values() if not np.isnan(value)]
    ax.set_ylim(min(-.45, min(finite)-.25), max(.8, max(finite)+.82))
    ax.set_ylabel("기본 입력 대비 DRFP 변화 (%p)", fontsize=9)
    ax.set_title(words[1], fontsize=9.5, weight="bold")
    ax.legend(loc="upper center", frameon=False, fontsize=8, ncol=2, columnspacing=.7, handlelength=1.2)
    _common(ax)

    hb = bx.hexbin(observed, predicted, gridsize=28, mincnt=1, cmap="Blues", extent=(0, 100, 0, 100))
    bx.plot([0, 100], [0, 100], color=ORANGE, linestyle="--", lw=1.2, label="완전 일치")
    bx.set(xlim=(0, 100), ylim=(0, 100))
    bx.set_xlabel("관측 수율 (%)", fontsize=9)
    bx.set_ylabel("예측 수율 (%)", fontsize=9)
    bx.set_title(words[2], fontsize=9.5, weight="bold")
    bx.legend(loc="upper left", frameon=False, fontsize=8)
    bx.text(.98, .04, f"n={metrics['n']:,}   MAE={metrics['mae_pp']:.2f}%p   R²={metrics['r2']:.3f}",
            transform=bx.transAxes, ha="right", va="bottom", fontsize=8.5, weight="bold")
    color = fig.colorbar(hb, ax=bx, fraction=.045, pad=.025)
    color.ax.tick_params(labelsize=8)
    color.ax.set_title("건수", fontsize=8, pad=6)
    fig.text(.5,.018,"기준은 반응물만 입력한 예측값  ·  Ugi의 FP 추가 성분은 미기재", fontsize=8, ha="center",color=INK)
    _common(bx)
    save_panel(fig, dest, "yields")


def _domain(lid: Path, dest: Path):
    result = _json(lid / "quant/summary.json")
    ev = result["evaluation"]
    fig = panel("domain", 7.9, "DRFP 검증 오차와 학습 데이터 적용 범위")
    axes = _axes(fig, 1, 3, left=.07, right=.985, bottom=.21, top=.75, wspace=.5, width_ratios=(1,1.24,1.05))
    ax, bx, cx = axes
    vals = [ev["mae_pp"], ev["median_baseline_mae_pp"]]
    bars = ax.bar([0, 1], vals, color=[BLUE, GRAY], width=.62)
    ax.set_xticks([0, 1], ["DRFP +\nExtraTrees", "중앙값\n기준"], fontsize=8)
    ax.set_ylim(0, 25)
    ax.set_ylabel("MAE (%p)", fontsize=9)
    ax.set_title("전체 검증 오차", fontsize=9.5, weight="bold")
    for bar, value in zip(bars, vals):
        ax.text(bar.get_x()+bar.get_width()/2, value+.5, f"{value:.2f}", ha="center", fontsize=8.5)
    ax.text(.5, .09, f"반올림 전 차이\n{ev['absolute_mae_improvement_pp']:.2f}%p 감소",
            transform=ax.transAxes, ha="center", fontsize=8, color=INK,
            bbox={"facecolor": "white", "edgecolor": GRID, "pad": 2})
    _common(ax)

    bins = ev["similarity_bins"]
    x = np.arange(4)
    bx.plot(x, [item["mae_pp"] for item in bins], marker="o", color=BLUE, lw=1.7)
    bx.set_xticks(x, [item["range"].replace(" ", "") for item in bins], rotation=34, fontsize=8)
    bx.set_ylim(0, 25)
    bx.set_xlim(-.45,3.45)
    bx.set_ylabel("MAE (%p)", fontsize=9)
    bx.text(.5,.19,"숫자는 구간별 표본 수", fontsize=8, transform=bx.transAxes,ha="center")
    bx.set_title("유사도 구간별 오차", fontsize=9.5, weight="bold")
    for xi, item in zip(x, bins):
        bx.text(xi, item["mae_pp"] - 3.4, f"{item['n']}", ha="center", fontsize=8,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": .4})
    _common(bx)

    target = result["target_applicability"]
    names = ["아마이드", "치환", "Ugi", "세 성분", "에스터", "브로민", "환원"][::-1]
    if [r["step_id"] for r in target] != list(DISPLAY):
        raise ValueError("Unexpected similarity target order")
    values = [item["max_train_tanimoto"] for item in target][::-1]
    colors = [GOLD if item["step_id"] == "U1" else GREEN for item in target][::-1]
    cx.barh(names, values, color=colors, height=.64)
    cx.set_xlim(0, .56)
    cx.set_xticks([0, .2, .4])
    cx.set_xlabel("최대 Tanimoto 유사도", fontsize=9)
    cx.set_title("표적 반응의 학습 유사도", fontsize=9.5, weight="bold")
    cx.tick_params(axis="y", labelsize=8)
    for yi, value in enumerate(values):
        cx.text(value - .012, yi, f"{value:.3f}", va="center", ha="right", fontsize=8,
                color="white" if value >= .2 else INK)
    _common(cx, "x")
    save_panel(fig, dest, "domain")


def _literature(lid: Path, dest: Path):
    result = _json(lid / "quant/summary.json")["literature_comparison"]
    ugi, flow = result["ugi"], result["traditional_flow"]
    fig = panel("literature_yield", 6.7, "단계별 예측 수율과 문헌 수율")
    axes = _axes(fig, 1, 3, left=.088, right=.99, bottom=.25, top=.72, wspace=.28)
    specs = [
        ("Ugi 사례", ["DRFP\n점 추정", "문헌\n분리수율"],
         [ugi["drfp_reactants_only_prediction_pct"], ugi["literature_isolated_yield_pct"]], [BLUE, GOLD]),
        ("전통 경로 점 추정", ["아마이드\n형성", "디에틸아민\n치환"],
         flow["drfp_step_predictions_pct"], [BLUE, BLUE]),
        ("문헌 전체 경로", ["Raston\n재인용", "Jamison\n재인용"],
         flow["reported_overall_yields_pct"], [GOLD, GOLD]),
    ]
    for index, (ax, (title, labels, values, colors)) in enumerate(zip(axes, specs)):
        ax.scatter([0, 1], values, s=52, c=colors, edgecolor="white", linewidth=.8, zorder=3)
        ax.set_xticks([0, 1], labels, fontsize=8)
        ax.set_xlim(-.45, 1.45)
        ax.set_ylim(0, 100)
        ax.set_title(title, fontsize=9.5, weight="bold")
        if index == 0:
            ax.set_ylabel("수율 또는 점 추정치 (%)", fontsize=9)
        else:
            ax.tick_params(axis="y", labelleft=False)
        for xi, value in enumerate(values):
            ax.text(xi, value + 4, f"{value:.2f}%" if value % 1 else f"{value:.0f}%", ha="center", fontsize=8)
        _common(ax)
    fig.text(.5, .065, "Ugi 분리수율은 Cerra 등 [3], 전체 수율은 Fitzpatrick 등 [2]이 재인용한 값이다.",
             ha="center", fontsize=8.3, color="#5F6B76")
    save_panel(fig, dest, "literature_yield")


def render(lid: Path, dest: Path, labels: dict[str, list[str]]) -> None:
    """Write the five requested panels after validating the supplied label shape."""
    lid, dest = Path(lid), Path(dest)
    for key, length in (("conditions", 3), ("yields", 3)):
        words = labels.get(key)
        if not isinstance(words, list) or len(words) != length or not all(isinstance(word, str) and word.strip() for word in words):
            raise ValueError(f"Invalid {key} labels")
    dest.mkdir(parents=True, exist_ok=True)
    with mpl.rc_context({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 9,
                         "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                         "ytick.color": INK, "axes.edgecolor": GRID, "savefig.dpi": 300}):
        _stock(lid, dest)
        _conditions(lid, dest, labels["conditions"])
        _yields(lid, dest, labels["yields"])
        _domain(lid, dest)
        _literature(lid, dest)
