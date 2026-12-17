"""Reproduce PM7 optimizations for lidocaine and its S1 chloroacetamide.

The script generates deterministic RDKit starting conformers, invokes the
official MOPAC executable, parses the optimized geometry and Mulliken charges,
and writes machine-readable summaries. It is an analysis utility, not a report.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, rdMolTransforms


MOLECULES = {
    "lidocaine": "CCN(CC)CC(=O)Nc1c(C)cccc1C",
    "s1_intermediate": "Cc1cccc(C)c1NC(=O)CCl",
}
SEED = 20261215


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(name: str, smiles: str) -> Chem.Mol:
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    params.useRandomCoords = False
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise RuntimeError(f"RDKit embedding failed for {name}")
    if AllChem.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    else:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    mol.SetProp("_Name", name)
    mol.SetProp("SMILES", smiles)
    return mol


def atom_roles(mol: Chem.Mol, name: str) -> dict[str, int]:
    pattern = Chem.MolFromSmarts("[NX3][CX3](=[OX1])[CH2][Cl]") if name == "s1_intermediate" else Chem.MolFromSmarts("[NX3][CX3](=[OX1])[CH2][NX3]")
    matches = mol.GetSubstructMatches(pattern)
    if len(matches) != 1:
        raise RuntimeError(f"Expected one reactive-center match for {name}, got {len(matches)}")
    n_amide, c_carbonyl, o_carbonyl, c_alpha, terminus = matches[0]
    roles = {
        "amide_N": n_amide,
        "carbonyl_C": c_carbonyl,
        "carbonyl_O": o_carbonyl,
        "alpha_C": c_alpha,
        "leaving_Cl" if name == "s1_intermediate" else "tertiary_N": terminus,
    }
    aromatic = [a.GetIdx() for a in mol.GetAtomWithIdx(n_amide).GetNeighbors() if a.GetIsAromatic()]
    if len(aromatic) != 1:
        raise RuntimeError(f"Expected one amide-attached aromatic atom for {name}")
    roles["aryl_ipso_C"] = aromatic[0]
    return roles


def write_mop(path: Path, mol: Chem.Mol, name: str) -> None:
    conf = mol.GetConformer()
    lines = ["PM7 PRECISE GNORM=0.5 CHARGE=0", name, "RDKit ETKDGv3/MMFF starting geometry"]
    for atom in mol.GetAtoms():
        p = conf.GetAtomPosition(atom.GetIdx())
        lines.append(f"{atom.GetSymbol():<2} {p.x: .10f} 1 {p.y: .10f} 1 {p.z: .10f} 1")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def parse_output(path: Path, expected_atoms: int) -> tuple[list[tuple[str, float, float, float]], list[float], dict[str, float]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "SCF FIELD WAS ACHIEVED" not in text or "JOB ENDED NORMALLY" not in text:
        raise RuntimeError(f"MOPAC did not converge: {path}")
    blocks = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "CARTESIAN COORDINATES":
            block = []
            for row in lines[i + 1 :]:
                m = re.match(r"\s*\d+\s+([A-Za-z]+)\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)\s*$", row)
                if m:
                    block.append((m.group(1), *map(float, m.groups()[1:])))
                elif block:
                    break
            if len(block) == expected_atoms:
                blocks.append(block)
    if not blocks:
        raise RuntimeError(f"No complete optimized coordinate block: {path}")

    charges = []
    start = next(i for i, line in enumerate(lines) if "NET ATOMIC CHARGES AND DIPOLE" in line)
    for row in lines[start + 1 :]:
        m = re.match(r"\s*\d+\s+[A-Za-z]+\s+([-+0-9.Ee]+)\s+", row)
        if m:
            charges.append(float(m.group(1)))
        elif charges:
            break
    if len(charges) != expected_atoms:
        raise RuntimeError(f"Expected {expected_atoms} charges, got {len(charges)}")

    def value(pattern: str) -> float:
        found = re.search(pattern, text)
        if not found:
            raise RuntimeError(f"Missing output field {pattern}")
        return float(found.group(1))

    fields = {
        "heat_of_formation_kcal_mol": value(r"FINAL HEAT OF FORMATION\s*=\s*([-+0-9.]+)"),
        "gradient_norm": value(r"GRADIENT NORM\s*=\s*([-+0-9.]+)"),
        "ionization_potential_eV": value(r"IONIZATION POTENTIAL\s*=\s*([-+0-9.]+)"),
        "homo_eV": value(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*([-+0-9.]+)"),
        "lumo_eV": value(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*[-+0-9.]+\s+([-+0-9.]+)"),
    }
    dipole = re.search(r"\n\s*SUM\s+[-+0-9.]+\s+[-+0-9.]+\s+[-+0-9.]+\s+([-+0-9.]+)", text)
    fields["dipole_D"] = float(dipole.group(1)) if dipole else float("nan")
    return blocks[-1], charges, fields


def update_geometry(mol: Chem.Mol, coords: list[tuple[str, float, float, float]], charges: list[float]) -> None:
    conf = mol.GetConformer()
    for idx, (symbol, x, y, z) in enumerate(coords):
        if mol.GetAtomWithIdx(idx).GetSymbol().upper() != symbol.upper():
            raise RuntimeError(f"Atom order changed at {idx}")
        conf.SetAtomPosition(idx, (x, y, z))
        mol.GetAtomWithIdx(idx).SetDoubleProp("MOPAC_PM7_MULLIKEN_CHARGE", charges[idx])


def write_sdf(path: Path, mol: Chem.Mol) -> None:
    """Write through an ASCII temporary path because this RDKit build rejects Unicode paths."""
    Chem.CreateAtomDoublePropertyList(mol, "MOPAC_PM7_MULLIKEN_CHARGE")
    with tempfile.TemporaryDirectory(prefix="lidocaine-mopac-sdf-") as directory:
        temporary = Path(directory) / "molecule.sdf"
        writer = Chem.SDWriter(str(temporary))
        writer.write(mol)
        writer.close()
        path.write_bytes(temporary.read_bytes())


def geometry_rows(name: str, mol: Chem.Mol, roles: dict[str, int], charges: list[float]) -> list[dict[str, object]]:
    conf = mol.GetConformer()
    pairs = [
        ("carbonyl_C=O", "carbonyl_C", "carbonyl_O"),
        ("amide_C-N", "carbonyl_C", "amide_N"),
        ("carbonyl_C-alpha_C", "carbonyl_C", "alpha_C"),
        ("alpha_C-terminus", "alpha_C", "leaving_Cl" if name == "s1_intermediate" else "tertiary_N"),
    ]
    rows = []
    for descriptor, left, right in pairs:
        rows.append({"molecule": name, "descriptor": descriptor, "value": rdMolTransforms.GetBondLength(conf, roles[left], roles[right]), "unit": "angstrom"})
    rows.append({"molecule": name, "descriptor": "O=C-N_angle", "value": rdMolTransforms.GetAngleDeg(conf, roles["carbonyl_O"], roles["carbonyl_C"], roles["amide_N"]), "unit": "degree"})
    rows.append({"molecule": name, "descriptor": "O=C-N-aryl_dihedral", "value": rdMolTransforms.GetDihedralDeg(conf, roles["carbonyl_O"], roles["carbonyl_C"], roles["amide_N"], roles["aryl_ipso_C"]), "unit": "degree"})
    for role, idx in roles.items():
        rows.append({"molecule": name, "descriptor": f"charge_{role}", "value": charges[idx], "unit": "electron"})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mopac", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=(Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/mopac') / "results")
    args = parser.parse_args()
    exe = args.mopac.resolve()
    if not exe.is_file():
        raise FileNotFoundError(exe)
    out = args.out.resolve()
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    descriptor_rows = []
    molecule_rows = []
    roles_json = {}
    for name, smiles in MOLECULES.items():
        mol = prepare(name, smiles)
        roles = atom_roles(mol, name)
        roles_json[name] = {role: index + 1 for role, index in roles.items()}
        mop = raw / f"{name}.mop"
        write_mop(mop, mol, name)
        process = subprocess.run([str(exe), str(mop)], cwd=raw, capture_output=True, timeout=1800)
        (raw / f"{name}.stdout.bin").write_bytes(process.stdout)
        (raw / f"{name}.stderr.bin").write_bytes(process.stderr)
        if process.returncode != 0:
            raise RuntimeError(f"MOPAC failed for {name}: {process.returncode}")
        output = raw / f"{name}.out"
        coords, charges, fields = parse_output(output, mol.GetNumAtoms())
        update_geometry(mol, coords, charges)
        write_sdf(out / f"{name}_pm7.sdf", mol)
        descriptor_rows.extend(geometry_rows(name, mol, roles, charges))
        molecule_rows.append({"molecule": name, "smiles": smiles, **fields})

    def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    write_csv(out / "molecule_summary.csv", molecule_rows)
    write_csv(out / "reactive_center.csv", descriptor_rows)
    (out / "atom_roles.json").write_text(json.dumps(roles_json, indent=2), encoding="utf-8")
    artifacts = {
        path.relative_to(out).as_posix(): sha256(path)
        for path in sorted(out.rglob("*"))
        if path.is_file() and path.name != "verification.json"
    }
    verification = {
        "status": "pass",
        "analysis_script_sha256": sha256(Path(__file__)),
        "input_smiles": MOLECULES,
        "mopac_executable": str(exe),
        "mopac_executable_sha256": sha256(exe),
        "mopac_release": "23.2.6",
        "method": "PM7 PRECISE GNORM=0.5 CHARGE=0",
        "rdkit": rdBase.rdkitVersion,
        "seed": SEED,
        "molecules": list(MOLECULES),
        "artifacts_sha256": artifacts,
    }
    (out / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
    print(json.dumps(verification, indent=2))


if __name__ == "__main__":
    main()
