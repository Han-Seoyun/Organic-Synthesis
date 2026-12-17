"""Offline tests for the frozen, source-derived fact packet."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from evidence_data import load_facts


class EvidenceDataTest(unittest.TestCase):
    def test_exact_tables_and_attribution(self):
        facts = load_facts()
        self.assertEqual(len(facts["conditions"]), 7)
        self.assertEqual(facts["conditions"][1],
                         ["디에틸아민 친핵성 치환", "EtOH", "60.61",
                          "DCM", "3.43", "EtOH"])
        self.assertEqual(facts["conditions"][4],
                         ["에스터 아마이드화", "Toluene", "43.12",
                          "DCM", "11.80", "THF"])
        self.assertEqual(len(facts["yields"]), 20)
        self.assertIn(["아마이드 환원", "Parrot", "69.10", "0.574"], facts["yields"])
        self.assertEqual(facts["aizynthfinder"]["first_export_scope"],
                         "디에틸아민 친핵성 치환 한 단계")
        self.assertEqual(facts["synthex"]["historical_run"]["status"], "validation_only")
        self.assertEqual(facts["synthex"]["latest_independent_run"]["origin"], "generated")
        self.assertEqual(facts["harness"], [["OpenCode", "14/17", "10870", "16.5"],
                                            ["Pi", "13/17", "9910", "13.28"],
                                            ["Feynman", "16/17", "16096", "31.7"]])
        self.assertEqual(facts["w13"]["pm6"]["delta_pKa_BH_minus_OH"],
                         {"carboxylic_OH":7.493,"benzylic_alcohol_OH":-1.356})
        self.assertEqual(facts["legacy_harness"], [["OpenCode", "16/16", "44515", "7.0"],
                                            ["Pi", "13/16", "44611", "5.58"],
                                            ["Feynman", "16/16", "47832", "13.2"]])

    def test_ugi_and_physical_facts(self):
        facts = load_facts()
        self.assertEqual(facts["ugi"]["reactants"][0], "2,6-dimethylphenyl isocyanide")
        self.assertEqual(facts["yield_validation"],
                         {"test_n": 3199, "MAE_pp": "20.51", "R2": "0.078",
                          "median_baseline_MAE_pp": "21.60"})
        self.assertEqual(facts["mopac"]["lidocaine_dipole_D"], "4.768")
        self.assertEqual(facts["epi"]["diethylamine_bp_C"], "55.5")

    def test_conflicting_summary_fails_closed(self):
        source = Path(__file__).resolve().parents[2] / "references/lidocaine"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(source, root / "lidocaine")
            path = root / "lidocaine/inputs/yields/summary.csv"
            text = path.read_text(encoding="utf-8-sig")
            path.write_text(text.replace("63.33253353190656", "99.0", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Conflicting evidence"):
                load_facts(root)

    def test_past_run_must_not_replace_current_run(self):
        source = Path(__file__).resolve().parents[2] / "references/lidocaine"
        with TemporaryDirectory() as folder:
            root=Path(folder)
            shutil.copytree(source,root/"lidocaine")
            path=root/"lidocaine/bonus/synthex/7f412cab4f722e71-comparison.json"
            path.write_text(path.read_text(encoding="utf-8-sig").replace('"generated"', '"validation_only"'),encoding='utf8')
            with self.assertRaisesRegex(ValueError,'independent generated run'):
                load_facts(root)

    def test_wrong_model_attribution_fails_closed(self):
        source = Path(__file__).resolve().parents[2] / "references/lidocaine"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(source, root / "lidocaine")
            path = root / "lidocaine/inputs/comparison.csv"
            text = path.read_text(encoding="utf-8-sig")
            path.write_text(text.replace(
                "Cc1ccccc1,316.2716517627239,43.12,ClCCl,284.94738172888754,11.8,C1CCOC1",
                "ClCCl,316.2716517627239,43.12,ClCCl,284.94738172888754,11.8,C1CCOC1", 1),
                encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "ASKCOS agent mismatch"):
                load_facts(root)


if __name__ == "__main__":
    unittest.main()
