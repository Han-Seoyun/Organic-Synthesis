"""Compact report figures for the frozen bonus-analysis evidence.

The plots in this module are presentation-only.  They read the checked EPI,
MOPAC, Discovery Studio and conformer outputs and never recalculate or replace
the stored scientific results.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.patheffects as path_effects
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

from figure_style import panel, save_panel


INK = "#16324A"
BLUE = "#1266A3"
ORANGE = "#C45312"
TEAL = "#008A83"
MUTED = "#617986"
GRID = "#DCE7EC"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _properties(lid: Path, dest: Path, words: list[str]) -> None:
    epi = {row["id"]: row for row in _rows(lid / "bonus/epi/summary.csv")}
    s2 = next(row for row in _rows(lid / "inputs/comparison.csv") if row["step_id"] == "S2")
    charge = {
        (row["molecule"], row["descriptor"]): float(row["value"])
        for row in _rows(lid / "bonus/mopac/results/reactive_center.csv")
        if row["unit"] == "electron"
    }

    fig = panel("properties", 8.8, words[0])
    gs = fig.add_gridspec(1, 2, left=.15, right=.975, bottom=.21, top=.78,
                          width_ratios=(1.35, 1), wspace=.38)
    phase = fig.add_subplot(gs[0, 0])
    pm7 = fig.add_subplot(gs[0, 1])
    phase.set_title(words[1], fontsize=9.5, weight="bold", pad=7)
    pm7.set_title(words[2], fontsize=9.5, weight="bold", pad=7)

    # Show the critical S2 volatility window, with the solid-state thresholds
    # retained in the companion phase table. Keep annotations clear of markers.
    keys = ["diethylamine", "ethanol", "dcm"]
    if (s2["v2_fp_agents"], s2["v2_graph_agents"]) != ("CCO", "ClCCl"):
        raise ValueError("Check the selected S2 component labels")
    names = ["디에틸아민", "에탄올 (FP)", "DCM (Graph)"]
    fp_c, graph_c = float(s2["v2_fp_C"]), float(s2["v2_graph_C"])
    dea_bp = float(epi["diethylamine"]["boiling_point_c"])
    for y, key in enumerate(keys):
        row = epi[key]
        mp, bp = (float(row[f"{kind}_point_c"]) for kind in ("melting","boiling"))
        phase.plot([mp, bp], [y, y], lw=4, color="#9FC5D4", zorder=1)
        for kind, value in (("melting", mp), ("boiling", bp)):
            est = row[f"{kind}_point_type"] == "ESTIMATED"
            phase.scatter(value, y, s=30, facecolor="white" if est else INK,
                          edgecolor=INK, linewidth=.9, zorder=3)
            phase.text(value, y+.16, f"{value:.1f}" + ("*" if est else ""),
                       va="top", ha="center", fontsize=8, color=INK,
                       bbox=dict(facecolor="white", edgecolor="none",pad=.4))
    phase.set(xlim=(-137,103), ylim=(2.58,-.93), xlabel="순물질 온도 (°C)",
              yticks=range(3), yticklabels=names)
    phase.axvline(graph_c, color=ORANGE, lw=1.2, ls=":",zorder=0)
    phase.axvline(fp_c, ymin=.30, color=BLUE, lw=1.2, ls="--",zorder=0)
    phase.grid(axis="x", color=GRID, lw=.7)
    phase.text(-128,-.65, f"FP 온도 − 디에틸아민 끓는점 = {fp_c-dea_bp:+.2f} °C",
               fontsize=8.5, weight="bold", color=BLUE, va="center",
               bbox=dict(facecolor="white", edgecolor="none",pad=.6))
    fig.text(.135,.045,f"··· Graph {graph_c:.2f} °C", fontsize=8.5, color=ORANGE)
    fig.text(.35,.045,f"– – FP {fp_c:.2f} °C", fontsize=8.5, color=BLUE)

    descriptors = ["carbonyl_C", "carbonyl_O", "amide_N", "alpha_C"]
    atom_names = ["카보닐 C", "카보닐 O", "아마이드 N", "α-C"]
    for y, descriptor in enumerate(descriptors):
        before = charge["s1_intermediate", f"charge_{descriptor}"]
        after = charge["lidocaine", f"charge_{descriptor}"]
        pm7.plot([before, after], [y, y], color="#AFC3CD", lw=1.6, zorder=1)
        pm7.scatter(before, y, color=BLUE, s=35, marker="o", label="염소화 중간체" if y == 0 else None)
        pm7.scatter(after, y, color=ORANGE, s=35, marker="D", label="리도카인" if y == 0 else None)
        pm7.text(before, y - .23, f"{before:+.3f}", ha="center", fontsize=8, color=BLUE)
        pm7.text(after, y + .36, f"{after:+.3f}",
                 ha="center", fontsize=8, color=ORANGE)
    pm7.axvline(0, color=INK, lw=.8)
    pm7.set(xlim=(-.73, .73), ylim=(3.48, -.55), xlabel="PM7 부분전하 (e)",
            yticks=range(4), yticklabels=atom_names)
    pm7.set_xticks((-.5, 0, .5))
    pm7.grid(axis="x", color=GRID, lw=.7)
    pm7.legend(handles=(Line2D([], [], marker="o", ls="", color=BLUE, label="중간체"),
                        Line2D([], [], marker="D", ls="", color=ORANGE, label="리도카인")),
               loc="upper left", frameon=False, ncol=1, fontsize=8.2)
    fig.text(.975, .035, "2단계 치환 전후의 동일한 원자 비교",
             ha="right", fontsize=8, color=MUTED)
    save_panel(fig, dest, "properties")


def _image_extent(ax, image: np.ndarray) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    alpha = image[:, :, 3] if image.shape[-1] == 4 else np.max(image[:, :, :3], axis=2)
    yy, xx = np.where(alpha > .08)
    pad = 30
    bounds = (max(0, xx.min() - pad), min(image.shape[1], xx.max() + pad),
              max(0, yy.min() - pad), min(image.shape[0], yy.max() + pad))
    x0, x1, y0, y1 = bounds
    cropped = image[y0:y1, x0:x1]
    ax.imshow(cropped)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_axis_off()
    return cropped, bounds


def _colour_center(image: np.ndarray, bounds: tuple[int, int, int, int], colour: str) -> tuple[float, float]:
    x0, _x1, y0, _y1 = bounds
    rgb = image[:, :, :3]
    if colour == "cyan":
        mask = (rgb[:, :, 2] > .38) & (rgb[:, :, 1] > .20) & (rgb[:, :, 0] < .25)
    elif colour == "green":
        mask = (rgb[:, :, 1] > .38) & (rgb[:, :, 0] < .30) & (rgb[:, :, 2] < .30)
    else:
        mask = (rgb[:, :, 0] > .38) & (rgb[:, :, 1] < .32) & (rgb[:, :, 2] < .32)
    yy, xx = np.where(mask)
    # Thin coloured bonds pull a simple centroid away from the sphere.
    def centre(coords):
        mass = np.bincount(coords).astype(float) ** 5
        return float(np.average(np.arange(len(mass)), weights=mass))
    return centre(xx) - x0, centre(yy) - y0


def _access(lid: Path, dest: Path, words: list[str]) -> None:
    source = lid / "bonus/discovery"
    fig = panel("access", 6.9, words[0])
    gs = fig.add_gridspec(1, 3, left=.018, right=.982, bottom=.13, top=.76, wspace=.045)
    axes = [fig.add_subplot(gs[0, i]) for i in range(3)]
    images: list[np.ndarray] = []
    bounds: list[tuple[int, int, int, int]] = []
    for ax, stem, title in zip(axes, ("profile", "back", "front"), words[1:], strict=True):
        image = mpimg.imread(source / f"{stem}.png")
        images.append(image)
        _cropped, bound = _image_extent(ax, image)
        bounds.append(bound)
        ax.set_title(title, fontsize=9.5, weight="bold", pad=5)

    profile = images[0]
    c12 = _colour_center(profile, bounds[0], "cyan")
    cl13 = _colour_center(profile, bounds[0], "green")
    o11 = _colour_center(profile, bounds[0], "red")
    # Project along the C–Cl axis itself. The viewing angle is fixed by the
    # archived side view, so an oblique label leader must not serve as attack arrow.
    model = _json(source / "distance.json")["method"]
    xyz = np.loadtxt(source / "xyz.csv", delimiter=",", skiprows=1)[:, 1:]
    length = np.linalg.norm(xyz[model["center_index_0based"]]-xyz[model["leaving_index_0based"]])
    point = np.asarray(c12)+(np.asarray(c12)-cl13)*model["approach_offset_A"]/length
    for label, xy, offset, colour in [
            ("C12", c12, (-8,-38), "#006E80"), ("Cl13", cl13, (12,-24), "#16831B"),
            ("O11", o11, (-27,-21), "#A92121")]:
        axes[0].annotate(label, xy=xy, xytext=offset, textcoords="offset points",
                         ha="center", annotation_clip=False, fontsize=8, weight="bold",color=colour,
                         arrowprops=dict(arrowstyle="-",lw=.85,color=colour))
    axes[0].annotate("", xy=c12, xytext=point,
                     arrowprops=dict(arrowstyle="->",lw=1.8,color=ORANGE))
    axes[0].scatter(*point, marker="o",color=ORANGE,s=20,zorder=4)
    axes[0].annotate("가상점", xy=point, xytext=(-16,-13), textcoords="offset points",
                     fontsize=8.2, ha="center", color=ORANGE)
    fig.text(.5, .045, "같은 중간체의 세 방향  ·  C12에서 C–Cl 결합 반대쪽 3.0 Å에 가상점을 설정",
             ha="center", fontsize=8.3, color=MUTED)
    save_panel(fig, dest, "access")


def _distance(lid: Path, dest: Path) -> None:
    data = _json(lid / "bonus/discovery/distance.json")
    atoms = [row for row in data["atoms"] if not row["excluded_center_or_direct_neighbor"]]
    atoms.sort(key=lambda row: row["distance_to_approach_A"])
    shown = atoms[:8]
    values = [float(row["distance_to_approach_A"]) for row in shown]
    names = [f'{row["element"]}{row["atom_1based"]}' for row in shown]
    offsets = (2.5, 3.0, 3.5)
    radii = (3.0, 3.5, 4.0)
    grid = np.array([[next(int(row["nearby_atom_count"]) for row in data["sensitivity"]
                          if float(row["approach_offset_A"]) == offset
                          and float(row["count_radius_A"]) == radius)
                      for radius in radii] for offset in offsets])

    fig = panel("distance", 8.0, "Discovery Studio 좌표의 후면 접근 거리")
    gs = fig.add_gridspec(1, 2, left=.095, right=.955, bottom=.18, top=.78,
                          width_ratios=(1.5, 1), wspace=.32)
    bars = fig.add_subplot(gs[0, 0])
    sensitivity = fig.add_subplot(gs[0, 1])
    colours = [ORANGE if value <= 3.5 else "#8CA7B2" for value in values]
    objects = bars.bar(range(len(values)), values, color=colours, width=.93)
    bars.axhline(3.5, color=INK, ls="--", lw=1.2, label="계수 반경 3.5 Å")
    for i in range(3):
        bars.text(i, values[i] - .15, f"{values[i]:.3f}", ha="center", va="top",
                  fontsize=8, color="white", weight="bold")
    bars.set(ylim=(0, max(values) + .65), ylabel="가상 접근점까지 거리 (Å)",
             xlabel="가까운 원자 8개")
    bars.set_xticks(range(len(values)), names, rotation=35, ha="right")
    bars.legend(frameon=False, loc="upper left", fontsize=8.2)
    bars.grid(axis="y", color=GRID, lw=.7)
    bars.set_axisbelow(True)

    image = sensitivity.imshow(grid, cmap="Blues", vmin=0, vmax=max(5, int(grid.max())))
    sensitivity.set_xticks(range(3), [f"{x:.1f}" for x in radii])
    sensitivity.set_yticks(range(3), [f"{x:.1f}" for x in offsets])
    sensitivity.set(xlabel="계수 반경 (Å)", ylabel="가상 접근점 거리 (Å)",
                    title="기준 변화에 따른 원자 수")
    sensitivity.title.set_fontsize(9.5)
    sensitivity.title.set_weight("bold")
    for i in range(3):
        for j in range(3):
            label = sensitivity.text(j, i, str(grid[i, j]), ha="center", va="center",
                                     fontsize=9, weight="bold",
                                     color="white" if grid[i, j] >= 4 else INK)
            label.set_path_effects([path_effects.withStroke(linewidth=1, foreground="white", alpha=.2)])
    sensitivity.add_patch(Rectangle((.5, .5), 1, 1,
                              fill=False, edgecolor=ORANGE, linewidth=2.1))
    cbar = fig.colorbar(image, ax=sensitivity, shrink=.78, pad=.05)
    cbar.set_label("원자 수", fontsize=8.5)
    cbar.ax.tick_params(labelsize=8)
    fig.text(.97, .05, "가상점 3.0 Å · 반경 3.5 Å에서 원자 3개",
             ha="right", fontsize=8, color=MUTED)
    save_panel(fig, dest, "distance")


def _ensemble(lid: Path, dest: Path) -> None:
    summary = _json(lid / "ensemble/summary.json")
    result = summary["results"]
    method = summary["method"]
    low, median, high = (float(result[key]) for key in
                         ("all_min_clearance_A", "all_median_clearance_A", "all_max_clearance_A"))
    cone_low, cone_high = (float(x) for x in result["cone_open_fraction_range_pct"])
    cone_median = float(result["cone_open_fraction_median_pct"])

    fig = panel("ensemble", 7.0, "2단계 후면 접근의 기하학적 범위")
    gs = fig.add_gridspec(1, 2, left=.105, right=.95, bottom=.28, top=.73, wspace=.34)
    clearance = fig.add_subplot(gs[0, 0])
    cone = fig.add_subplot(gs[0, 1])

    clearance.hlines(0, low, high, color=BLUE, lw=4)
    clearance.scatter([low, high], [0, 0], color=BLUE, s=38, zorder=3)
    clearance.scatter([median], [0], color=ORANGE, marker="D", s=43, zorder=4)
    clearance.set_xlim(low - .00004, high + .00004)
    clearance.set_xticks((low, median, high), ("최소", "중앙", "최대"))
    clearance.set_ylim(-.65, .65)
    clearance.set_yticks([])
    clearance.set_xlabel("C–Cl 반대축 최소 여유 (Å)")
    clearance.set_title("수렴 구조의 최소 여유 범위", fontsize=9.5, weight="bold", pad=7)
    clearance.grid(axis="x", color=GRID, lw=.7)
    clearance.text(.5, .20, f"{low:.6f}–{high:.6f} Å",
                   transform=clearance.transAxes, ha="center", fontsize=9, weight="bold", color=INK)
    clearance.text(.5, .04, f"전체 폭 {high-low:.6f} Å · 중앙값 {median:.6f} Å",
                   transform=clearance.transAxes, ha="center", fontsize=8, color=MUTED)

    cone.hlines(0, cone_low, cone_high, color=TEAL, lw=4)
    cone.scatter([cone_low, cone_high], [0, 0], color=TEAL, s=38, zorder=3)
    cone.scatter([cone_median], [0], color=ORANGE, marker="D", s=43, zorder=4)
    cone.set_xlim(60.5, 65.2)
    cone.set_xticks((61, 62, 63, 64, 65))
    cone.set_ylim(-.65, .65)
    cone.set_yticks([])
    cone.set_xlabel("40° 원뿔의 열린 방향 (%)")
    cone.set_title("97개 표본 방향의 기하학 지표", fontsize=9.5, weight="bold", pad=7)
    cone.grid(axis="x", color=GRID, lw=.7)
    cone.text(.5, .20, f"{cone_low:.1f}–{cone_high:.1f}%",
              transform=cone.transAxes, ha="center", fontsize=9, weight="bold", color=INK)
    cone.text(.5, .04, f"중앙값 {cone_median:.1f}% · 여유 >0.30 Å인 방향",
              transform=cone.transAxes, ha="center", fontsize=8, color=MUTED)
    fig.text(.5, .035,
             f"ETKDGv3 {method['requested_conformers']}개 요청 중 {method['converged_conformers']}개 수렴 · "
             "사실상 동일한 MMFF94 에너지 최소점",
             ha="center", fontsize=8, color=MUTED)
    save_panel(fig, dest, "ensemble")


def render(lid: Path, dest: Path, labels: dict[str, list[str]]) -> None:
    """Render the four bonus figures into *dest* from frozen evidence."""
    lid = Path(lid)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if len(labels["properties"]) != 3 or len(labels["access"]) != 4:
        raise ValueError("Unexpected Solar label shape for bonus figures")
    _properties(lid, dest, labels["properties"])
    _access(lid, dest, labels["access"])
    _distance(lid, dest)
    _ensemble(lid, dest)

