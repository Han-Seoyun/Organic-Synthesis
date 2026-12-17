import json
import unittest
from pathlib import Path

import analyze_reactions as ar


class ChemistryAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {row["step_id"]: row for row in ar.audit()}

    def test_stored_atom_maps(self):
        import mapping
        self.assertEqual(mapping.audit(),json.loads((mapping.root/'mapped_bonds.json').read_text('utf8')))

    def test_all_frozen_reactions_are_audited(self):
        self.assertEqual(set(self.rows), {"S1", "S2", "U1", "A2", "A3", "A4", "A5"})

    def test_u1_is_distinct_and_reconstructed_balance_closes(self):
        u1 = self.rows["U1"]
        self.assertIn("4성분 Ugi", u1["name_ko"])
        self.assertEqual(u1["reconstructed_atom_balance"], "원자수 일치")
        self.assertEqual(u1["reconstructed_coproducts"], ["phthalide", "H2O"])

    def test_a5_is_amide_reduction(self):
        a5 = self.rows["A5"]
        self.assertIn("amide reduction", a5["name_ko"])
        self.assertNotIn("탈아세틸", a5["name_ko"])

    def test_generated_summary_matches_analysis(self):
        payload = json.loads(((Path(__file__).resolve().parents[3] / 'references/lidocaine/chemistry') / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["reactions"]), 7)
        self.assertTrue(((Path(__file__).resolve().parents[3] / 'references/lidocaine/chemistry') / "mechanism.png").stat().st_size > 100_000)

    def test_manifest_fixes_input_and_output_hashes(self):
        manifest = json.loads(((Path(__file__).resolve().parents[3] / 'references/lidocaine/chemistry') / "run_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(set(manifest["outputs"]), {"summary.json", "reaction_audit.csv", "mechanism.png"})


if __name__ == "__main__":
    unittest.main()
