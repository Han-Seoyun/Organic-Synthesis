import json
import math
import subprocess
import sys
import unittest
from pathlib import Path


HERE = (Path(__file__).resolve().parents[3] / 'references/lidocaine/quant')


class QuantitativeAnalysisTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "-B", str(Path(__file__).with_name('reproduce_quant.py'))], check=True)
        cls.result = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))

    def test_metrics_reproduced(self):
        evaluation = self.result["evaluation"]
        self.assertTrue(evaluation["matches_frozen_metrics"])
        self.assertEqual(evaluation["n"], 3199)
        self.assertTrue(math.isclose(evaluation["mae_pp"], 20.512206310662066, abs_tol=1e-12))
        self.assertTrue(math.isclose(evaluation["median_baseline_mae_pp"], 21.596870029001945, abs_tol=1e-12))

    def test_u1_is_not_direct_validation(self):
        ugi = self.result["literature_comparison"]["ugi"]
        self.assertFalse(ugi["direct_model_validation"])
        self.assertTrue(math.isclose(ugi["literature_isolated_yield_pct"], 69.0))
        self.assertLess(next(x for x in self.result["target_applicability"] if x["step_id"] == "U1")["max_train_tanimoto"], 0.2)

    def test_reproducibility_artifacts_exist(self):
        for name in ("domain.csv", "domain.png", "literature_yield.csv", "literature_yield.png", "figure_manifest.json"):
            self.assertGreater((HERE / name).stat().st_size, 100)

    def test_public_chart_data_uses_korean_reaction_names(self):
        text = (HERE / "domain.csv").read_text(encoding="utf-8-sig")
        self.assertIn("아마이드 형성", text)
        for internal_id in ("S1", "S2", "U1", "A2", "A3", "A4", "A5"):
            self.assertNotIn(f",{internal_id},", text)

    def test_uncertain_first_step_yield_is_excluded(self):
        flow = self.result["literature_comparison"]["traditional_flow"]
        self.assertNotIn("reported_first_step_isolated_yield_pct", flow)
        self.assertIn("secondary citation", flow["source_level"])
        self.assertNotIn("87.0", (HERE / "literature_yield.csv").read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
