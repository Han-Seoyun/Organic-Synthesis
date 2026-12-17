"""Quantify the S2 backside approach using frozen Discovery Studio coordinates."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from rdkit import Chem


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[3] / "references/lidocaine/bonus/discovery"
CENTER_INDEX = 11       # zero-based Discovery Studio / RDKit index, C12 in one-based labels
LEAVING_INDEX = 12      # Cl13
APPROACH_OFFSET_A = 3.0
COUNT_RADIUS_A = 3.5
OFFSETS_A = (2.5, 3.0, 3.5)
RADII_A = (3.0, 3.5, 4.0)


def read_coordinates(path: Path) -> tuple[np.ndarray, list[int]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    indices = [int(row["index"]) for row in rows]
    if indices != list(range(len(rows))):
        raise ValueError("Discovery Studio atom indices are not contiguous")
    xyz = np.array([[float(row[k]) for k in ("x", "y", "z")] for row in rows])
    return xyz, indices


def analyse(data: Path = DATA) -> dict:
    # MolFromMolFile cannot open some non-ASCII Windows paths. Reading the
    # frozen text first keeps the analysis portable without changing content.
    mol = Chem.MolFromMolBlock((data / "intermediate.mol").read_text(encoding="ascii"),
                               removeHs=False, sanitize=True)
    if mol is None:
        raise ValueError("Cannot read intermediate.mol")
    xyz, indices = read_coordinates(data / "xyz.csv")
    if len(indices) != mol.GetNumAtoms():
        raise ValueError("Coordinate and structure atom counts differ")
    mol_xyz = np.asarray(mol.GetConformer().GetPositions())
    if not np.allclose(xyz, mol_xyz, atol=0.00051):
        raise ValueError("Discovery Studio coordinates differ from the frozen MOL coordinates")

    center = mol.GetAtomWithIdx(CENTER_INDEX)
    leaving = mol.GetAtomWithIdx(LEAVING_INDEX)
    if center.GetSymbol() != "C" or leaving.GetSymbol() != "Cl" or not mol.GetBondBetweenAtoms(CENTER_INDEX, LEAVING_INDEX):
        raise ValueError("Expected the S2 C-Cl reaction center at indices 11-12")
    direct = {atom.GetIdx() for atom in center.GetNeighbors()}
    excluded = direct | {CENTER_INDEX}
    axis = xyz[CENTER_INDEX] - xyz[LEAVING_INDEX]
    axis /= np.linalg.norm(axis)

    def at(offset: float, radius: float) -> tuple[np.ndarray, np.ndarray, int, int, float]:
        point = xyz[CENTER_INDEX] + axis * offset
        distances = np.linalg.norm(xyz - point, axis=1)
        eligible = np.array([i for i in indices if i not in excluded], dtype=int)
        nearest = min(eligible, key=lambda i: (distances[i], i))
        return point, distances, int(np.sum(distances[eligible] <= radius)), int(nearest), float(distances[nearest])

    point, distances, count, nearest, nearest_distance = at(APPROACH_OFFSET_A, COUNT_RADIUS_A)
    atoms = []
    for i in indices:
        atoms.append({
            "index_0based": i,
            "atom_1based": i + 1,
            "element": mol.GetAtomWithIdx(i).GetSymbol(),
            "distance_to_approach_A": round(float(distances[i]), 6),
            "excluded_center_or_direct_neighbor": bool(i in excluded),
            "within_3_5_A": bool(i not in excluded and distances[i] <= COUNT_RADIUS_A),
        })
    sensitivity = []
    for offset in OFFSETS_A:
        for radius in RADII_A:
            _, _, n, near, near_distance = at(offset, radius)
            sensitivity.append({
                "approach_offset_A": offset,
                "count_radius_A": radius,
                "nearby_atom_count": n,
                "nearest_index_0based": near,
                "nearest_atom_1based": near + 1,
                "nearest_element": mol.GetAtomWithIdx(near).GetSymbol(),
                "nearest_distance_A": round(near_distance, 6),
            })
    return {
        "method": {
            "reaction_step": "S2 nucleophilic substitution",
            "coordinate_source": "Discovery Studio Visualizer 2025 xyz.csv",
            "center_index_0based": CENTER_INDEX,
            "center_atom_1based": CENTER_INDEX + 1,
            "leaving_index_0based": LEAVING_INDEX,
            "leaving_atom_1based": LEAVING_INDEX + 1,
            "approach_definition": "3.0 A from the reaction carbon, opposite the C-Cl bond",
            "approach_offset_A": APPROACH_OFFSET_A,
            "count_radius_A": COUNT_RADIUS_A,
            "excluded_indices_0based": sorted(excluded),
            "excluded_atoms_1based": [i + 1 for i in sorted(excluded)],
            "approach_point_xyz_A": [round(float(x), 6) for x in point],
        },
        "result": {
            "nearby_atom_count": count,
            "nearest_index_0based": nearest,
            "nearest_atom_1based": nearest + 1,
            "nearest_element": mol.GetAtomWithIdx(nearest).GetSymbol(),
            "nearest_distance_A": round(nearest_distance, 6),
        },
        "atoms": atoms,
        "sensitivity": sensitivity,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot(result: dict, path: Path) -> None:
    atoms = [row for row in result["atoms"] if not row["excluded_center_or_direct_neighbor"]]
    atoms.sort(key=lambda row: row["distance_to_approach_A"])
    values = [row["distance_to_approach_A"] for row in atoms]
    labels = [f'{row["element"]}{row["atom_1based"]}' for row in atoms]
    grid = np.array([[next(row["nearby_atom_count"] for row in result["sensitivity"]
                           if row["approach_offset_A"] == offset and row["count_radius_A"] == radius)
                      for radius in RADII_A] for offset in OFFSETS_A])

    with plt.rc_context({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 10}):
        fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.45, 1]})
        colors = ["#C45312" if value <= COUNT_RADIUS_A else "#7E9CA8" for value in values]
        left.bar(range(len(values)), values, color=colors)
        left.axhline(COUNT_RADIUS_A, color="#16324A", linestyle="--", linewidth=1.3, label="3.5 Å 계수 반경")
        left.set(xlabel="접근점과 가까운 순서의 원자", ylabel="접근점까지의 거리 (Å)", ylim=(0, max(values) + 0.5))
        left.set_xticks(range(len(values)), labels, rotation=65, fontsize=8)
        left.legend(frameon=False, loc="upper left")
        image = right.imshow(grid, cmap="Blues", vmin=0, vmax=max(1, int(grid.max())))
        right.set_xticks(range(len(RADII_A)), [f"{x:.1f}" for x in RADII_A])
        right.set_yticks(range(len(OFFSETS_A)), [f"{x:.1f}" for x in OFFSETS_A])
        right.set(xlabel="계수 반경 (Å)", ylabel="접근점 거리 (Å)", title="접근점 주변 원자 수의 민감도")
        for i in range(grid.shape[0]):
            for j in range(grid.shape[1]):
                right.text(j, i, str(grid[i, j]), ha="center", va="center", color="white" if grid[i, j] >= 4 else "#16324A", weight="bold")
        fig.colorbar(image, ax=right, shrink=0.76, label="원자 수")
        fig.suptitle("Discovery Studio 좌표로 계산한 염소 반대쪽 접근 거리", weight="bold", color="#16324A")
        fig.tight_layout()
        fig.savefig(path, dpi=300, bbox_inches="tight")
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=DATA)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = analyse(args.data)
    (args.out / "distance.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(args.out / "distance_atoms.csv", result["atoms"])
    write_csv(args.out / "distance_sensitivity.csv", result["sensitivity"])
    plot(result, args.out / "distance.png")
    print(json.dumps(result["result"], ensure_ascii=False))


if __name__ == "__main__":
    main()
