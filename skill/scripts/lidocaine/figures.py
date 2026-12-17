"""Offline replay of the fixed lidocaine evidence. No model or report calls."""
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib as mpl
import numpy as np
import PIL
from rdkit import Chem, rdBase

mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = (Path(__file__).resolve().parents[2] / 'references/lidocaine')
SRC = ROOT / "inputs"
IDS = ("S1", "S2", "U1", "A2", "A3", "A4", "A5")
SOURCES = ("baseline", "parrot_top1", "askcos_fp_selected")
INK, BLUE, ORANGE = "#16324A", "#1266A3", "#C45312"
GRID, GOLD = "#DCE5EB", "#FFF2CF"
SOLVENT = {"ClCCl": "DCM", "CCO": "EtOH", "ClCCCl": "1,2-DCE",
           "Cc1ccccc1": "톨루엔", "C1CCOC1": "THF", "ClC(Cl)Cl": "CHCl₃", "": "N/A"}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((SRC / name).read_text(encoding="utf-8-sig"))


def rows(name):
    with (SRC / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def canonical(reaction):
    return [sorted(Chem.MolToSmiles(Chem.MolFromSmiles(s)) for s in side.split("."))
            for side in reaction.split(">>")]


def load():
    hashes = read("hashes.json")
    # Keep the historical comparison index intact. Verify the packaged model too.
    evidence = json.loads((ROOT / "solar-bundle-live.json").read_bytes())["hashes"]
    for name in ("README.md", "requirements.txt", "model.joblib"):
        key = "drfp_yield/" + name
        hashes[key] = evidence["references/lidocaine/inputs/" + key]
    check(set(hashes) == {p.relative_to(SRC).as_posix() for p in SRC.rglob("*")
                          if p.is_file() and p != SRC / "hashes.json"}, "input inventory")
    for name, expected in hashes.items():
        check(digest(SRC / name) == expected, name)
    data = rows("comparison.csv")
    check([r["step_id"] for r in data] == list(IDS), "step order")
    check(read("steps.json") == [dict(id=r["step_id"], reaction=r["reaction"])
                                  for r in data], "reaction mapping")
    parrot = [r for r in rows("conditions/raw/parrot.csv") if r["top-k"] == "top-1"]
    for r, top in zip(data, parrot, strict=True):
        check((canonical(r["reaction"]), r["parrot_top1_agents"]) ==
              (canonical(top["rxn_smiles"]), top["solvent1"]),
              "Parrot reaction or solvent")
        for model in ("v2_fp", "v2_graph"):
            rec = read(f"conditions/raw/askcos_{model}_{r['step_id']}.json")["recommendations"][0]
            check(round(rec["temperature"] - 273.15, 2) == float(r[model + "_C"]), "temperature")
            agents = " / ".join(a["smi_or_name"] for a in rec["agents"]
                                if a.get("smi_or_name") and a.get("role", "").lower() != "reactant")
            check(agents == r[model + "_agents"], "agent mapping")
    raw = {}
    for j, suffix in enumerate(("predictions_baseline", "parrot_top", "askcos_fp_top")):
        for item in read(f"yields/raw/drfp_{suffix}.json"):
            if (item["variant"] == "baseline") == (j == 0):
                raw[item["step_id"], j] = item
    matrix = np.full((7, 3), np.nan)
    for row in rows("yields/summary.csv"):
        i, j = IDS.index(row["step_id"]), SOURCES.index(row["condition_source"])
        value = float(row["drfp_predicted_yield_pct"])
        col = SOURCES[j] + "_drfp_pct" if j else "drfp_baseline_pct"
        check(np.isnan(matrix[i, j]) and 0 <= value <= 100 and
              value == float(data[i][col]), "duplicate or inconsistent yield")
        item = raw[IDS[i], j]
        check(row["reaction"] == item["reaction"] and value == item["predicted_yield_pct"],
              "DRFP source mismatch")
        matrix[i, j] = value
    check(np.argwhere(np.isnan(matrix)).tolist() == [[2, 2]], "missing yield")
    test = rows("drfp_yield/evaluation.csv")
    x, y = np.array([(float(r["observed_pct"]), float(r["predicted_pct"])) for r in test]).T
    mae = np.abs(x-y).mean()
    r2 = 1 - ((x-y)**2).sum() / ((x-x.mean())**2).sum()
    m = read("drfp_yield/metrics.json")
    check(len(x) == m["test"] == 3199 and np.allclose([mae, r2], [m["MAE_pp"], m["R2"]],
          atol=1e-10, rtol=0) and min(x.min(), y.min()) >= 0 and max(x.max(), y.max()) <= 100,
          "holdout metrics or limits")
    return data, matrix, x, y, mae, r2


def structures(keys):
    fig, axes = plt.subplots(len(keys), figsize=(10, 1.97*len(keys)+1))
    fig.subplots_adjust(top=1-.83/fig.get_figheight(), bottom=.02, hspace=.32)
    for ax, key in zip(axes, keys):
        ax.imshow(plt.imread(SRC / f"{key}.png"))
        ax.axis("off")
    return fig, axes


DISPLAY = ("아마이드 형성", "디에틸아민 치환", "Ugi 다성분 반응", "세 성분 결합", "에스터 아마이드화", "브로민화물 치환", "아마이드 환원")

def conditions(data):
    fig, (ax, table) = plt.subplots(1, 2, figsize=(10, 5.4), width_ratios=[1.15, 1])
    fig.subplots_adjust(left=.17, right=.99, top=.75, bottom=.15, wspace=.05)
    for panel in (ax, table):
        panel.set_ylim(6.5, -.5)
        panel.axhspan(.5, 1.5, color=GOLD, zorder=-2)
        for y in np.arange(.5, 6.5):
            panel.axhline(y, color=GRID, lw=.7)
    ax.set_yticks(range(7), DISPLAY, fontsize=10)
    ax.set_xlim(-5, 68)
    ax.set_xlabel("예측 온도 (°C)")
    ax.grid(axis="x", color=GRID, lw=.65)
    table.set_xlim(-.5, 2.5)
    table.set_xticks(range(3), ["FP", "Graph", "Parrot"])
    table.xaxis.tick_top()
    table.set_yticks([])
    for i, r in enumerate(data):
        a, b = float(r["v2_fp_C"]), float(r["v2_graph_C"])
        ax.plot([a, b], [i, i], lw=2, color="#A6BAC8")
        for v, color, symbol, label in [(a, BLUE, "o", "FP"), (b, ORANGE, "D", "Graph")]:
            ax.scatter(v, i, c=color, marker=symbol, s=60, zorder=3, label=label if not i else None)
        for j, col in enumerate(["v2_fp_agents", "v2_graph_agents", "parrot_top1_agents"]):
            table.text(j, i, SOLVENT[r[col]], ha="center", va="center")
    ax.legend(loc="lower left", bbox_to_anchor=(0, .985), ncol=2, frameon=False)
    fig.text(.5, .027, "노란색은 디에틸아민 치환 반응이다. 각 행은 1순위 추천이며 N/A는 추가 물질이 기재되지 않은 경우다.",
             ha="center", fontsize=10)
    return fig, [ax, table]


def yields(matrix, x, y, mae, r2):
    fig, (ax, scatter) = plt.subplots(1, 2, figsize=(10.8, 6.0))
    fig.subplots_adjust(left=.16, right=.98, top=.79, bottom=.24, wspace=.35)
    cmap = mpl.colormaps["YlGnBu"].with_extremes(bad="#E7EBEF")
    im = ax.imshow(matrix, cmap=cmap, vmin=55, vmax=70, aspect="auto")
    ax.set_yticks(range(7), DISPLAY, fontsize=10)
    ax.set_xticks(range(3), ["기본값", "Parrot", "FP"])
    for (i, j), v in np.ndenumerate(matrix):
        ax.text(j, i, "N/A" if np.isnan(v) else f"{v:.2f}", ha="center", va="center",
                color="white" if v >= 64 else INK, weight="bold")
    fig.colorbar(im, cax=fig.add_axes([.17, .113, .342, .022]), orientation="horizontal",
                 ticks=[55, 60, 65, 70], label="단계별 예측 수율 (%)")
    scatter.scatter(x, y, color=BLUE, alpha=.16, s=10, edgecolors="none")
    scatter.plot([0, 100], [0, 100], "--", color=ORANGE, lw=1.6, label="완전 일치")
    scatter.set(xlim=(0, 100), ylim=(0, 100), xlabel="관측 수율 (%)", ylabel="예측 수율 (%)")
    scatter.legend(loc="upper left", frameon=False, fontsize=10)
    fig.text(.76,.075,f"검증 n = {len(x):,}    MAE = {mae:.2f}%p    R² = {r2:.3f}",ha="center",fontsize=11,weight="bold")
    fig.text(.76,.035,"MAE는 검증 오차이며 단계별 예측 차이를 뜻하지 않는다.",ha="center",fontsize=9,color="#5F6B76")
    return fig, [ax, scatter]


DEFAULT = {
    "route": ["리도카인의 합성 경로", "S1 중간체 형성", "S2 치환 반응 (A1)", "U1 우기 반응"],
    "alternatives": ["AiZynthFinder의 대안 경로", "A2 세 성분 반응", "A3 에스터의 아마이드화", "A4 브로민화 중간체", "A5 아마이드 환원"],
    "conditions": ["단계별 반응 조건 예측", "ASKCOS v2 온도", "모델별 추천 물질"],
    "yields": ["단계별 예측 수율과 모델 성능", "입력별 예측 수율", "검증 자료의 수율 비교"]
}


def render(dest, labels):
    data, matrix, *test = load()
    dest.mkdir(parents=True, exist_ok=True)
    for key, draw in [("route", lambda: structures(IDS[:3])), ("alternatives", lambda: structures(IDS[3:])),
                      ("conditions", lambda: conditions(data)), ("yields", lambda: yields(matrix, *test))]:
        fig, axes = draw()
        words = labels[key]
        check(isinstance(words, list) and len(words) == len(axes)+1 and all(isinstance(w, str) and w.strip() and w.isprintable() and any("가" <= ch <= "힣" or (ch.isascii() and ch.isalpha()) for ch in w)
              and "\n" not in w for w in words), "한국어 설명 또는 영어 원어 그림 문구 배열")
        title = fig.suptitle(words[0], y=.975, fontsize=18, weight="bold")
        for ax, word in zip(axes, words[1:]):
            ax.set_title(word, pad=31 if key == "conditions" else 7, fontsize=12, weight="bold")
        fig.canvas.draw()
        for item in [title] + [ax.title for ax in axes]:
            rect = item.get_window_extent()
            check(rect.x0 >= 0 and rect.x1 <= fig.bbox.width and rect.y1 <= fig.bbox.height,
                  f"{key} label outside canvas")
        check(title.get_window_extent().y0 > max(a.title.get_window_extent().y1 for a in axes),
              "title overlap")
        check(not axes[0].title.get_window_extent().overlaps(axes[1].title.get_window_extent()),
              "panel overlap")
        fig.savefig(dest / f"{key}.png")
        plt.close(fig)
    return {key: digest(dest / f"{key}.png") for key in DEFAULT}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "preview")
    args = parser.parse_args()
    labels = json.loads(args.labels.read_text(encoding="utf-8-sig")) if args.labels else DEFAULT
    check(set(labels) == set(DEFAULT), "label keys")
    check(not args.out.resolve().is_relative_to(SRC), "read-only inputs")
    check(not args.labels or args.out.resolve() != ROOT / "preview", "use separate Solar output")
    with mpl.rc_context(), TemporaryDirectory() as tmp:
        mpl.rcdefaults()
        mpl.rcParams.update({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 11, "text.color": INK,
                             "axes.labelcolor": INK, "axes.edgecolor": GRID, "figure.dpi": 300,
                             "savefig.dpi": 300, "xtick.color": INK, "ytick.color": INK,
                             "axes.spines.top": False, "axes.spines.right": False})
        first = render(Path(tmp), labels)
        second = render(args.out, labels)
        check(first == second, "PNG mismatch")
    result = dict(png_sha256=second, inputs_sha256=digest(SRC / "hashes.json"),
                  script_sha256=digest(Path(__file__)), labels=labels, identical_runs=2,
                  python=platform.python_version(), matplotlib=mpl.__version__, numpy=np.__version__,
                  pillow=PIL.__version__, rdkit=rdBase.rdkitVersion, mode="external labels" if args.labels else "preview")
    (args.out / "verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Verified inputs and two identical renders:", args.out)


if __name__ == "__main__":
    main()

