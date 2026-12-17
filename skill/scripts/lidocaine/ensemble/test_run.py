import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = (Path(__file__).resolve().parents[3] / 'references/lidocaine/ensemble')


class EnsembleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "-B", str(Path(__file__).with_name('run.py'))], check=True, cwd=ROOT)

    def test_outputs_and_range(self):
        data = json.loads((ROOT / "summary.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(data["method"]["converged_conformers"], 10)
        result = data["results"]
        self.assertLessEqual(result["all_min_clearance_A"], result["all_median_clearance_A"])
        self.assertLessEqual(result["all_median_clearance_A"], result["all_max_clearance_A"])
        self.assertTrue((ROOT / "ensemble.png").is_file())
        with (ROOT / "conformers.csv").open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), data["method"]["converged_conformers"])
        self.assertGreater(result["cone_open_fraction_median_pct"], 0)

    def test_mopac_outputs_match_csv(self):
        import extended as x
        mol=x.Chem.AddHs(x.Chem.MolFromSmiles(x.S1))
        idx=mol.GetSubstructMatch(x.Chem.MolFromSmarts('Cl[CH2]C(=O)N'))[1]
        with (ROOT/'pm7_repeats.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),3)
        for row in rows:
            path=ROOT/'pm7_raw'/('s1_start_'+row['repeat']+'.out')
            heat,gradient,charges=x.parse_mopac(path,mol.GetNumAtoms())
            self.assertEqual(heat,float(row['heat_of_formation_kcal_mol']))
            self.assertEqual(gradient,float(row['gradient_norm']))
            self.assertEqual(charges[idx],float(row['charge_alpha_C_e']))

    def test_pure_phase_margins(self):
        import extended as x
        with (ROOT/'epi_temperature_matrix.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        with (ROOT.parent/'bonus/epi/summary.csv').open(encoding='utf-8-sig') as f:
            compounds={r['id']:r for r in csv.DictReader(f)}
        self.assertEqual(len({(r['step_id'],r['condition_model'],r['compound_id']) for r in rows}),98)
        for r in rows:
            c=compounds[r['compound_id']]
            t,m,b=float(r['temperature_c']),float(c['melting_point_c']),float(c['boiling_point_c'])
            self.assertAlmostEqual(t-m,float(r['margin_above_melting_c']))
            self.assertAlmostEqual(b-t,float(r['margin_below_boiling_c']))
            self.assertEqual(x.pure_phase(t,m,b),r['pure_phase'])

    def test_extended_experiment_is_integrated(self):
        data = json.loads((ROOT / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(data["pm7_repeated_initial_structures"]["independent_initial_structures"], 3)
        self.assertTrue(data["pm7_repeated_initial_structures"]["all_jobs_ended_normally"])
        self.assertEqual(data["epi_temperature_matrix"]["matrix_rows"], 98)


if __name__ == "__main__":
    unittest.main()
