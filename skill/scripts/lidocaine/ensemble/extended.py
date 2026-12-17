"""Repeat PM7 from independent starts and recompute the EPI temperature matrix."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from rdkit import Chem
from rdkit.Chem import AllChem

HERE = (Path(__file__).resolve().parents[3] / 'references/lidocaine/ensemble')
LIDOCAINE = HERE.parent
EPI_SOURCE = LIDOCAINE / "bonus" / "epi" / "summary.csv"
CONDITIONS = LIDOCAINE / "inputs" / "comparison.csv"
S1 = "Cc1cccc(C)c1NC(=O)CCl"
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False})


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_mop(path: Path, mol: Chem.Mol, conf_id: int, label: str) -> None:
    conf = mol.GetConformer(conf_id)
    lines = ["PM7 PRECISE GNORM=0.5 CHARGE=0", label, "Independent ETKDGv3 starting geometry"]
    for atom in mol.GetAtoms():
        point = conf.GetAtomPosition(atom.GetIdx())
        lines.append(f"{atom.GetSymbol():<2} {point.x: .10f} 1 {point.y: .10f} 1 {point.z: .10f} 1")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def parse_mopac(path: Path, atom_count: int) -> tuple[float, float, list[float]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "SCF FIELD WAS ACHIEVED" not in text or "JOB ENDED NORMALLY" not in text:
        raise RuntimeError(f"MOPAC convergence failure: {path}")
    heat = float(re.search(r"FINAL HEAT OF FORMATION\s*=\s*([-+0-9.]+)", text).group(1))
    gradient = float(re.search(r"GRADIENT NORM\s*=\s*([-+0-9.]+)", text).group(1))
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if "NET ATOMIC CHARGES AND DIPOLE" in line)
    charges = []
    for line in lines[start + 1:]:
        match = re.match(r"\s*\d+\s+[A-Za-z]+\s+([-+0-9.Ee]+)\s+", line)
        if match:
            charges.append(float(match.group(1)))
        elif charges:
            break
    if len(charges) != atom_count:
        raise RuntimeError(f"Expected {atom_count} PM7 charges, found {len(charges)}")
    return heat, gradient, charges


def pm7_repeats(executable: Path) -> dict:
    raw = HERE / "pm7_raw"
    raw.mkdir(exist_ok=True)
    mol = Chem.AddHs(Chem.MolFromSmiles(S1))
    pattern = Chem.MolFromSmarts("Cl[CH2]C(=O)N")
    chlorine, alpha_c, carbonyl_c, oxygen, amide_n = mol.GetSubstructMatch(pattern)
    params = AllChem.ETKDGv3()
    params.randomSeed = 20261216
    params.numThreads = 1
    params.pruneRmsThresh = 0.25
    ids = list(AllChem.EmbedMultipleConfs(mol, numConfs=48, params=params))
    if len(ids) < 3:
        raise RuntimeError("Fewer than three independent ETKDG starting structures")
    # Select diverse starting structures by heavy-atom RMS to the first conformer.
    first = ids[0]
    ranked = sorted(ids[1:], key=lambda cid: AllChem.GetConformerRMS(mol, first, cid), reverse=True)
    selected = [first, ranked[0], ranked[len(ranked) // 2]]
    rows = []
    for repeat, conf_id in enumerate(selected, 1):
        input_path = raw / f"s1_start_{repeat}.mop"
        write_mop(input_path, mol, conf_id, f"S1 independent PM7 repeat {repeat}")
        process = subprocess.run([str(executable), str(input_path)], cwd=raw, capture_output=True, timeout=600)
        (raw / f"s1_start_{repeat}.stdout.bin").write_bytes(process.stdout)
        (raw / f"s1_start_{repeat}.stderr.bin").write_bytes(process.stderr)
        if process.returncode:
            raise RuntimeError(f"MOPAC repeat {repeat} returned {process.returncode}")
        heat, gradient, charges = parse_mopac(input_path.with_suffix(".out"), mol.GetNumAtoms())
        rows.append({
            "repeat": repeat,
            "etkdg_conformer_id": conf_id,
            "starting_heavy_atom_rms_A": AllChem.GetConformerRMS(mol, first, conf_id),
            "heat_of_formation_kcal_mol": heat,
            "gradient_norm": gradient,
            "charge_alpha_C_e": charges[alpha_c],
            "charge_carbonyl_C_e": charges[carbonyl_c],
            "charge_carbonyl_O_e": charges[oxygen],
            "charge_amide_N_e": charges[amide_n],
            "charge_leaving_Cl_e": charges[chlorine],
        })
    output = HERE / "pm7_repeats.csv"
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    heats = np.array([row["heat_of_formation_kcal_mol"] for row in rows])
    alpha = np.array([row["charge_alpha_C_e"] for row in rows])
    return {
        "method": "PM7 PRECISE GNORM=0.5 CHARGE=0",
        "independent_initial_structures": 3,
        "all_jobs_ended_normally": True,
        "starting_heavy_atom_rms_A": [row["starting_heavy_atom_rms_A"] for row in rows],
        "heat_of_formation_mean_kcal_mol": float(heats.mean()),
        "heat_of_formation_range_kcal_mol": [float(heats.min()), float(heats.max())],
        "alpha_C_charge_mean_e": float(alpha.mean()),
        "alpha_C_charge_range_e": [float(alpha.min()), float(alpha.max())],
        "mopac_executable_sha256": digest(executable),
        "csv_sha256": digest(output),
        "interpretation_ko": "서로 다른 ETKDG 초기 구조 세 개에서 PM7 최적화를 반복해 종료 상태와 반응 중심 전하의 초기 구조 민감도를 확인했다. 생성열과 부분전하는 모델 내부 재현성 지표이며 반응 장벽은 아니다.",
    }


def pure_phase(temp: float, melting: float, boiling: float) -> str:
    return "solid" if temp < melting else "liquid" if temp < boiling else "gas"


def epi_matrix() -> dict:
    with EPI_SOURCE.open(encoding="utf-8-sig", newline="") as handle:
        compounds = list(csv.DictReader(handle))
    with CONDITIONS.open(encoding="utf-8-sig", newline="") as handle:
        conditions = list(csv.DictReader(handle))
    temperatures = []
    for row in conditions:
        temperatures.extend([
            (row["step_id"], "ASKCOS v2 FP", float(row["v2_fp_C"])),
            (row["step_id"], "ASKCOS v2 Graph", float(row["v2_graph_C"])),
        ])
    rows = []
    counts = {"solid": 0, "liquid": 0, "gas": 0}
    for step_id, model, temperature in temperatures:
        for compound in compounds:
            melting = float(compound["melting_point_c"])
            boiling = float(compound["boiling_point_c"])
            phase = pure_phase(temperature, melting, boiling)
            counts[phase] += 1
            rows.append({
                "step_id": step_id, "condition_model": model, "temperature_c": temperature,
                "compound_id": compound["id"], "compound_name": compound["name"],
                "pure_phase": phase,
                "margin_above_melting_c": temperature - melting,
                "margin_below_boiling_c": boiling - temperature,
                "melting_point_type": compound["melting_point_type"],
                "boiling_point_type": compound["boiling_point_type"],
            })
    output = HERE / "epi_temperature_matrix.csv"
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)
    return {
        "compounds": len(compounds), "temperature_scenarios": len(temperatures),
        "matrix_rows": len(rows), "phase_counts": counts,
        "source_summary_sha256": digest(EPI_SOURCE), "condition_source_sha256": digest(CONDITIONS),
        "csv_sha256": digest(output),
        "interpretation_ko": "7개 순물질을 일곱 반응의 ASKCOS FP·Graph 온도 14개와 교차해 98개 상 상태 및 녹는점·끓는점 여유를 계산했다. 혼합물 조성, 압력, 용해도는 반영하지 않은 순물질 기준이다.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mopac", required=True, type=Path)
    args = parser.parse_args()
    if not args.mopac.is_file():
        raise FileNotFoundError(args.mopac)
    summary_path = HERE / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["pm7_repeated_initial_structures"] = pm7_repeats(args.mopac.resolve())
    summary["epi_temperature_matrix"] = epi_matrix()
    with (HERE / "pm7_repeats.csv").open(encoding="utf-8", newline="") as handle:
        pm7_rows = list(csv.DictReader(handle))
    phase_counts = summary["epi_temperature_matrix"]["phase_counts"]
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.5), constrained_layout=True)
    repeats = [int(row["repeat"]) for row in pm7_rows]
    heats = [float(row["heat_of_formation_kcal_mol"]) for row in pm7_rows]
    axes[0].plot(repeats, heats, "o-", color="#2563eb", linewidth=1.5)
    axes[0].set(xticks=repeats, xlabel="독립 초기 구조 반복", ylabel="PM7 생성열 (kcal/mol)")
    axes[0].grid(alpha=.2)
    labels = ["고체", "액체", "기체"]
    values = [phase_counts["solid"], phase_counts["liquid"], phase_counts["gas"]]
    axes[1].bar(labels, values, color=["#64748b", "#0ea5e9", "#f97316"])
    axes[1].bar_label(axes[1].containers[0])
    axes[1].set(ylabel="7물질 × 14온도 판정 수")
    axes[1].grid(axis="y", alpha=.2)
    fig.suptitle("PM7 반복 계산과 EPI Suite 온도 행렬", fontsize=14, fontweight="bold")
    extended_figure = HERE / "extended.png"
    fig.savefig(extended_figure, dpi=300, bbox_inches="tight")
    plt.close(fig)
    summary["extended_figure_sha256"] = digest(extended_figure)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"pm7": summary["pm7_repeated_initial_structures"], "epi": summary["epi_temperature_matrix"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
