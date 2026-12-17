"""W13-style MOPAC charge and O-H pKa checks for the U1 lidocaine route.

This analysis is deliberately limited to the U1 reactant that actually has
hydroxyl hydrogens.  MOPAC's pKa keyword does not report N-H pKa values, so
diethylammonium is used for charge-state verification only.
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
from rdkit.Chem import AllChem


SEED = 20261217
MOLECULES = {
    "s1_dimethylaniline": "Cc1cccc(C)c1N",
    "s1_chloroacetyl_chloride": "O=C(Cl)CCl",
    "s1_intermediate": "Cc1cccc(C)c1NC(=O)CCl",
    "triethylamine": "CCN(CC)CC",
    "triethylammonium": "CC[NH+](CC)CC",
    "lidocaine": "CCN(CC)CC(=O)Nc1c(C)cccc1C",
    "lidocaine_conjugate_acid": "CC[NH+](CC)CC(=O)Nc1c(C)cccc1C",
    "u1_dimethylphenyl_isocyanide": "Cc1cccc(C)c1[N+]#[C-]",
    "u1_formaldehyde": "C=O",
    "u1_acid": "O=C(O)c1ccccc1CO",
    "u1_carboxylate": "O=C([O-])c1ccccc1CO",
    "u1_alcoholate": "O=C(O)c1ccccc1C[O-]",
    "diethylamine": "CCNCC",
    "diethylammonium": "CC[NH2+]CC",
}
EXPECTED_CHARGE = {
    "s1_dimethylaniline": 0,
    "s1_chloroacetyl_chloride": 0,
    "s1_intermediate": 0,
    "triethylamine": 0,
    "triethylammonium": 1,
    "lidocaine": 0,
    "lidocaine_conjugate_acid": 1,
    "u1_dimethylphenyl_isocyanide": 0,
    "u1_formaldehyde": 0,
    "u1_acid": 0,
    "u1_carboxylate": -1,
    "u1_alcoholate": -1,
    "diethylamine": 0,
    "diethylammonium": 1,
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(name: str, smiles: str) -> Chem.Mol:
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    params = AllChem.ETKDGv3()
    params.randomSeed = SEED
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise RuntimeError(f"RDKit embedding failed for {name}")
    if AllChem.MMFFHasAllMoleculeParams(mol):
        result = AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    else:
        result = AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    if result != 0:
        raise RuntimeError(f"Force-field optimization did not converge for {name}")
    return mol


def write_mop(path: Path, mol: Chem.Mol, keyword: str, name: str) -> None:
    conf = mol.GetConformer()
    lines = [keyword, name, "RDKit ETKDGv3/MMFF94 starting geometry"]
    for atom in mol.GetAtoms():
        point = conf.GetAtomPosition(atom.GetIdx())
        lines.append(
            f"{atom.GetSymbol():<2} {point.x: .10f} 1 {point.y: .10f} 1 {point.z: .10f} 1"
        )
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def run_mopac(executable: Path, input_path: Path) -> Path:
    result = subprocess.run(
        [str(executable), str(input_path)], capture_output=True, timeout=300
    )
    input_path.with_suffix(".stdout.bin").write_bytes(result.stdout)
    input_path.with_suffix(".stderr.bin").write_bytes(result.stderr)
    output = input_path.with_suffix(".out")
    if result.returncode != 0 or not output.is_file():
        raise RuntimeError(f"MOPAC failed for {input_path.name}: {result.returncode}")
    return output


def parse_charge(path: Path) -> tuple[int, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "JOB STOPPED HERE BECAUSE KEYWORD \"CHARGES\" WAS USED" not in text:
        raise RuntimeError(f"CHARGES job did not finish as expected: {path}")
    computed = re.search(r"COMPUTED CHARGE ON SYSTEM:\s*([-+]?\d+)", text)
    if computed:
        return int(computed.group(1)), "charged atoms printed"
    if "NO CHARGES FOUND" in text:
        return 0, "NO CHARGES FOUND"
    raise RuntimeError(f"No formal-charge result in {path}")


def hydroxyl_sites(mol: Chem.Mol) -> dict[int, str]:
    sites: dict[int, str] = {}
    for oxygen in mol.GetAtoms():
        if oxygen.GetSymbol() != "O":
            continue
        hydrogens = [n for n in oxygen.GetNeighbors() if n.GetSymbol() == "H"]
        if not hydrogens:
            continue
        heavy = next(n for n in oxygen.GetNeighbors() if n.GetSymbol() != "H")
        label = "carboxylic_OH" if heavy.GetSymbol() == "C" and any(
            bond.GetBondTypeAsDouble() == 2 and bond.GetOtherAtom(heavy).GetSymbol() == "O"
            for bond in heavy.GetBonds()
        ) else "benzylic_alcohol_OH"
        sites[hydrogens[0].GetIdx() + 1] = label
    return sites


def parse_pka(path: Path, sites: dict[int, str]) -> list[dict[str, object]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "pKa for hydroxyl hydrogens" not in text or "JOB ENDED NORMALLY" not in text:
        raise RuntimeError(f"pKa job did not finish normally: {path}")
    block = text.split("Sorted by pKa", 1)[1].split("GRADIENT NORM", 1)[0]
    pairs = re.findall(r"^\s*(\d+)\s+([-+]?\d+\.\d+)\s+\d+\s+[-+]?\d+\.\d+", block, re.M)
    rows = []
    for atom, value in pairs:
        number = int(atom)
        if number not in sites:
            raise RuntimeError(f"Unexpected hydroxyl hydrogen {number}")
        rows.append({"atom_number": number, "site": sites[number], "mopac_pka": float(value)})
    if set(row["site"] for row in rows) != set(sites.values()):
        raise RuntimeError("MOPAC did not return both expected U1 O-H sites")
    return rows


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mopac", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    executable, out = args.mopac.resolve(), args.out.resolve()
    if not executable.is_file():
        parser.error(f"Missing MOPAC executable: {executable}")
    out.mkdir(parents=True, exist_ok=False)
    raw = out / "raw"
    raw.mkdir()

    molecules = {name: prepare(name, smiles) for name, smiles in MOLECULES.items()}
    charge_rows = []
    for name, mol in molecules.items():
        path = raw / f"{name}_charges.mop"
        write_mop(path, mol, "CHARGES", name)
        charge, message = parse_charge(run_mopac(executable, path))
        expected = EXPECTED_CHARGE[name]
        if charge != expected:
            raise RuntimeError(f"{name}: expected charge {expected}, got {charge}")
        charge_rows.append(
            {"molecule": name, "smiles": MOLECULES[name], "expected_charge": expected,
             "mopac_charge": charge, "mopac_message": message}
        )

    acid = molecules["u1_acid"]
    pka_input = raw / "u1_acid_pka.mop"
    write_mop(pka_input, acid, "PM6 pKa CHARGE=0", "U1 2-(hydroxymethyl)benzoic acid")
    pka_rows = parse_pka(run_mopac(executable, pka_input), hydroxyl_sites(acid))
    write_csv(out / "formal_charges.csv", charge_rows)
    write_csv(out / "u1_oh_pka.csv", pka_rows)

    interpretation = {
        "route_step": "U1",
        "reaction_source": "references/lidocaine/inputs/steps.json",
        "condition_source": "references/lidocaine/inputs/comparison.csv",
        "acid_smiles": MOLECULES["u1_acid"],
        "acid_role": "Ugi carboxylic-acid reactant; it also contains a benzylic alcohol",
        "base_candidate": "diethylamine is another U1 reactant and a proton acceptor, not a separately recommended base",
        "u1_other_charge_checks": ["u1_dimethylphenyl_isocyanide", "u1_formaldehyde"],
        "route_charge_context": {
            "S1": {
                "neutral_reactants_and_product": ["s1_dimethylaniline", "s1_chloroacetyl_chloride", "s1_intermediate"],
                "v1_condition_candidate": "triethylamine",
                "candidate_conjugate_acid": "triethylammonium",
                "scope": "Triethylamine occurs in the retained v1 condition output, whereas the selected v2 FP condition contains no separate base.",
            },
            "S2": {
                "neutral_reactants_and_product": ["diethylamine", "s1_intermediate", "lidocaine"],
                "possible_protonated_product": "lidocaine_conjugate_acid",
                "scope": "Formal charges verify input states; they do not establish the salt composition of an isolated product.",
            },
        },
        "formal_charge_checks": charge_rows,
        "mopac_oh_pka": pka_rows,
        "conclusion_scope": [
            "MOPAC pKa is reported for the two O-H sites only.",
            "MOPAC pKa does not provide the N-H pKa of diethylammonium, so this run alone cannot calculate a U1 proton-transfer equilibrium.",
            "U1 is a multicomponent coupling, not a demonstrated pre-deprotonation step; acid-base speciation can affect amine nucleophilicity.",
            "These predictions do not establish reaction yield, kinetics, or experimental feasibility.",
        ],
    }
    (out / "summary.json").write_text(
        json.dumps(interpretation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    artifacts = {
        path.relative_to(out).as_posix(): sha256(path)
        for path in sorted(out.rglob("*")) if path.is_file() and path.name != "manifest.json"
    }
    manifest = {
        "status": "pass",
        "analysis_script_sha256": sha256(Path(__file__)),
        "mopac_executable_sha256": sha256(executable),
        "mopac_release": "23.2.6",
        "methods": ["CHARGES", "PM6 pKa CHARGE=0"],
        "rdkit": rdBase.rdkitVersion,
        "seed": SEED,
        "artifacts_sha256": artifacts,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(interpretation, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
