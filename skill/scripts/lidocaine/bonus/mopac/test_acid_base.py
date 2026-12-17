import importlib.util
import unittest
from pathlib import Path

from rdkit import Chem


SCRIPT = Path(__file__).with_name("acid_base.py")
RESULTS = SCRIPT.parents[4] / "references/lidocaine/bonus/mopac/acid_base"
SPEC = importlib.util.spec_from_file_location("acid_base", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AcidBaseTests(unittest.TestCase):
    def test_u1_has_two_distinct_hydroxyl_sites(self):
        mol = Chem.AddHs(Chem.MolFromSmiles(MODULE.MOLECULES["u1_acid"]))
        self.assertEqual(
            set(MODULE.hydroxyl_sites(mol).values()),
            {"carboxylic_OH", "benzylic_alcohol_OH"},
        )

    def test_formal_charges_match_smiles(self):
        for name, smiles in MODULE.MOLECULES.items():
            with self.subTest(name=name):
                mol = Chem.MolFromSmiles(smiles)
                charge = sum(atom.GetFormalCharge() for atom in mol.GetAtoms())
                self.assertEqual(charge, MODULE.EXPECTED_CHARGE[name])

    def test_frozen_result_has_both_sites_and_charge_states(self):
        import json

        summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["route_step"], "U1")
        self.assertEqual(
            {row["site"] for row in summary["mopac_oh_pka"]},
            {"carboxylic_OH", "benzylic_alcohol_OH"},
        )
        self.assertEqual(
            {row["molecule"]: row["mopac_charge"] for row in summary["formal_charge_checks"]},
            MODULE.EXPECTED_CHARGE,
        )

    def test_generated_artifacts_match_manifest(self):
        import hashlib
        import json

        manifest = json.loads((RESULTS / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "pass")
        for name, expected in manifest["artifacts_sha256"].items():
            actual = hashlib.sha256((RESULTS / name).read_bytes()).hexdigest()
            self.assertEqual(actual, expected, name)


if __name__ == "__main__":
    unittest.main()
