"""Reproduce the S1-intermediate conformer accessibility experiment.

The metric is geometric.  It samples the incoming SN2 axis opposite C--Cl
from 2.0 to 5.0 Angstrom from the electrophilic carbon.  At every point it
measures the distance to the van-der-Waals surface of every atom except the
electrophilic carbon and leaving chlorine.  The minimum of those distances is
the axial clearance.  This is a conformer comparison, not an activation
barrier or a reaction-yield prediction.
"""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem

ROOT = (Path(__file__).resolve().parents[3] / 'references/lidocaine/ensemble')
INPUT = ROOT.parent / "inputs" / "steps.json"
SEED = 3676
N_CONFORMERS = 128
VDW = Chem.GetPeriodicTable()
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False})


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_rows(rows,figure_path):
    clearance=np.array([float(row["axial_min_clearance_A"]) for row in rows])
    cone_open=np.array([float(row["cone_open_fraction"])*100 for row in rows])
    rank=np.arange(1,len(rows)+1)
    median=float(np.median(clearance))
    deviation=(clearance-median)*10_000
    fig,axes=plt.subplots(1,2,figsize=(11.2,4.8),constrained_layout=True)
    axes[0].scatter(rank,deviation,s=38,c="#2563eb",edgecolor="white",linewidth=.35)
    axes[0].axhline(0,color="#9f1239",lw=1.5,label="중앙값")
    axes[0].set(xlabel="MMFF94 최적화 콘포머 순서",ylabel=r"중앙값 대비 최소 여유 ($10^{-4}$ Å)")
    spread=float(clearance.max()-clearance.min())
    axes[0].text(.02,.97,f"절대 범위 {spread:.6f} Å",transform=axes[0].transAxes,
                 ha="left",va="top",fontsize=9,color="#5F6B76")
    axes[0].legend(frameon=False,fontsize=9)
    axes[0].grid(alpha=.2)
    axes[1].scatter(rank,cone_open,s=38,c="#059669",edgecolor="white",linewidth=.35)
    axes[1].axhline(np.median(cone_open),color="#9f1239",lw=1.5,label="중앙값")
    axes[1].set(xlabel="MMFF94 최적화 콘포머 순서",ylabel="40° 원뿔의 열린 방향 (%)")
    axes[1].legend(frameon=False,fontsize=9)
    axes[1].grid(axis="y",alpha=.2)
    fig.suptitle("콘포머별 친핵성 치환 반대축 접근 여유",fontsize=15,fontweight="bold")
    fig.savefig(figure_path,dpi=300,bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot-only',type=Path)
    args=parser.parse_args()
    if args.plot_only:
        with (ROOT/'conformers.csv').open(encoding='utf8') as handle:
            rows=list(csv.DictReader(handle))
        args.plot_only.parent.mkdir(parents=True,exist_ok=True)
        plot_rows(rows,args.plot_only)
        return
    steps = json.loads(INPUT.read_text(encoding="utf-8"))
    product = steps[0]["reaction"].split(">>")[1]
    mol = Chem.AddHs(Chem.MolFromSmiles(product))
    match = mol.GetSubstructMatch(Chem.MolFromSmarts("Cl[CH2]C(=O)N"))
    if len(match) != 5:
        raise RuntimeError("The fixed Cl-CH2-C(=O)-N reactive-center match failed")
    chlorine, carbon, carbonyl_c, oxygen, nitrogen = match

    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    params.numThreads = 1
    params.pruneRmsThresh = 0.10
    conformer_ids = list(AllChem.EmbedMultipleConfs(mol, N_CONFORMERS, params))
    optimized = AllChem.MMFFOptimizeMoleculeConfs(
        mol, numThreads=1, maxIters=2000, nonBondedThresh=100.0
    )
    rows = []
    distances = np.linspace(2.0, 5.0, 61)
    cone_distances = np.linspace(2.5, 5.0, 51)
    for conf_id, (status, energy) in zip(conformer_ids, optimized):
        if status != 0:
            continue
        pos = mol.GetConformer(conf_id).GetPositions()
        leaving = pos[chlorine] - pos[carbon]
        incoming_axis = -leaving / np.linalg.norm(leaving)
        reference = np.array([1.0, 0.0, 0.0])
        if abs(np.dot(reference, incoming_axis)) > 0.9:
            reference = np.array([0.0, 1.0, 0.0])
        basis_1 = np.cross(incoming_axis, reference)
        basis_1 /= np.linalg.norm(basis_1)
        basis_2 = np.cross(incoming_axis, basis_1)
        path = pos[carbon] + distances[:, None] * incoming_axis
        clearances = []
        for point in path:
            surfaces = []
            for atom in mol.GetAtoms():
                idx = atom.GetIdx()
                if idx in (carbon, chlorine):
                    continue
                radius = VDW.GetRvdw(atom.GetAtomicNum())
                surfaces.append(np.linalg.norm(point - pos[idx]) - radius)
            clearances.append(min(surfaces))
        neighbors = [a for a in mol.GetAtoms() if a.GetIdx() not in (carbon, chlorine)]
        centers = pos[[a.GetIdx() for a in neighbors]]
        radii = np.array([VDW.GetRvdw(a.GetAtomicNum()) for a in neighbors])
        cone_clearances = []
        for angle_deg in (0, 10, 20, 30, 40):
            azimuths = (0,) if angle_deg == 0 else range(0, 360, 15)
            angle = np.deg2rad(angle_deg)
            for azimuth_deg in azimuths:
                azimuth = np.deg2rad(azimuth_deg)
                direction = (np.cos(angle) * incoming_axis + np.sin(angle) *
                             (np.cos(azimuth) * basis_1 + np.sin(azimuth) * basis_2))
                ray = pos[carbon] + cone_distances[:, None] * direction
                ray_min = float(np.min(np.linalg.norm(ray[:,None,:] - centers, axis=2) - radii))
                cone_clearances.append(ray_min)
        rows.append(
            {
                "conformer_id": int(conf_id),
                "mmff94_energy_kcal_mol": float(energy),
                "axial_min_clearance_A": float(min(clearances)),
                "clearance_at_2A_A": float(clearances[0]),
                "clearance_at_3A_A": float(clearances[20]),
                "clearance_at_5A_A": float(clearances[-1]),
                "cone_open_fraction": float(np.mean(np.array(cone_clearances) > 0.30)),
            }
        )
    if len(rows) < 10:
        raise RuntimeError("Too few converged conformers")
    rows.sort(key=lambda row: row["mmff94_energy_kcal_mol"])
    minimum = rows[0]["mmff94_energy_kcal_mol"]
    for row in rows:
        row["relative_energy_kcal_mol"] = row["mmff94_energy_kcal_mol"] - minimum

    csv_path = ROOT / "conformers.csv"
    fields = [
        "conformer_id", "mmff94_energy_kcal_mol", "relative_energy_kcal_mol",
        "axial_min_clearance_A", "clearance_at_2A_A", "clearance_at_3A_A",
        "clearance_at_5A_A", "cone_open_fraction",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    energies = np.array([row["relative_energy_kcal_mol"] for row in rows])
    clearance = np.array([row["axial_min_clearance_A"] for row in rows])
    cone_open = np.array([row["cone_open_fraction"] * 100 for row in rows])
    low_mask = energies <= 5.0
    figure_path = ROOT / "ensemble.png"
    plot_rows(rows,figure_path)

    summary = {
        "schema_version": "1.0",
        "target": "2-chloro-N-(2,6-dimethylphenyl)acetamide (S1 intermediate)",
        "question": "How much does geometric clearance along the nominal SN2 backside axis vary across conformers?",
        "method": {
            "embedding": "RDKit ETKDGv3",
            "optimization": "MMFF94, maximum 2000 iterations",
            "random_seed": SEED,
            "requested_conformers": N_CONFORMERS,
            "converged_conformers": len(rows),
            "axis": "opposite the C-Cl bond from the electrophilic CH2 carbon",
            "sampled_range_A": [2.0, 5.0],
            "sample_count": len(distances),
            "metric": "minimum distance from sampled axis points to the van-der-Waals surface of non-target atoms",
        },
        "reactive_center_atom_indices": {
            "chlorine": chlorine, "electrophilic_carbon": carbon,
            "carbonyl_carbon": carbonyl_c, "oxygen": oxygen, "amide_nitrogen": nitrogen,
        },
        "results": {
            "all_min_clearance_A": float(clearance.min()),
            "all_median_clearance_A": float(np.median(clearance)),
            "all_max_clearance_A": float(clearance.max()),
            "within_5_kcal_mol_n": int(low_mask.sum()),
            "within_5_kcal_mol_min_clearance_A": float(clearance[low_mask].min()),
            "within_5_kcal_mol_median_clearance_A": float(np.median(clearance[low_mask])),
            "within_5_kcal_mol_max_clearance_A": float(clearance[low_mask].max()),
            "pearson_energy_clearance": float(np.corrcoef(energies, clearance)[0, 1]),
            "relative_energy_range_kcal_mol": [float(energies.min()), float(energies.max())],
            "cone_open_fraction_median_pct": float(np.median(cone_open)),
            "cone_open_fraction_range_pct": [float(cone_open.min()), float(cone_open.max())],
        },
        "interpretation_ko": "27개 최적화 구조가 사실상 같은 MMFF94 에너지 최소점으로 수렴했다. C-Cl 결합 반대축의 최소 여유는 0.322 Å 부근으로 일정했고, 40도 원뿔에서 열린 방향의 비율은 약 61.9-63.9%였다. 단일 화면의 방향 인상보다 재현 가능한 기하학적 비교를 제공하지만 반응 장벽이나 수율로 해석하지 않는다.",
        "files": {
            "input_steps_sha256": sha256(INPUT),
            "conformers_csv_sha256": sha256(csv_path),
            "figure_sha256": sha256(figure_path),
        },
        "versions": {"rdkit": rdBase.rdkitVersion, "numpy": np.__version__},
    }
    summary_path = ROOT / "summary.json"
    if summary_path.is_file():
        previous = json.loads(summary_path.read_text(encoding="utf-8"))
        for key in ("pm7_repeated_initial_structures", "epi_temperature_matrix"):
            if key in previous:
                summary[key] = previous[key]
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["results"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
