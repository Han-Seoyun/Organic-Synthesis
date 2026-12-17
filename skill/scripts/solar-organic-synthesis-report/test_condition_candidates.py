import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from condition_candidates import all_candidates, condition_rows


class ConditionCandidatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = all_candidates()
        cls.table = condition_rows()

    def test_complete_top_three_inventory(self):
        self.assertEqual(len(self.all), 7 * 4 * 3)
        keys = {(r["step_id"], r["model"], r["rank"]) for r in self.all}
        self.assertEqual(len(keys), len(self.all))
        self.assertEqual({r["rank"] for r in self.all}, {1, 2, 3})

    def test_selected_conditions_are_preserved_fp_rank_one(self):
        selected = [r for r in self.all if r["selected_condition"]]
        self.assertEqual([(r["step_id"], r["model"], r["rank"]) for r in selected],
                         [(s, "v2_fp", 1) for s in ("S1", "S2", "U1", "A2", "A3", "A4", "A5")])

    def test_temperature_units_and_missing_parrot_temperature(self):
        fp = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S2", "v2_fp", 1))
        graph = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S2", "v2_graph", 1))
        parrot = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S2", "parrot", 1))
        self.assertEqual((fp["temperature_unit"], fp["temperature_c"]), ("K", 60.61))
        self.assertEqual((graph["temperature_unit"], graph["temperature_c"]), ("K", 3.43))
        self.assertIsNone(parrot["temperature_c"])

    def test_main_route_table_is_compact_and_complete(self):
        self.assertEqual(len(self.table), 19)
        self.assertEqual(self.table[0], ["단계", "모델·순위", "조건 성분", "온도 (°C)", "점수", "화학 검토"])
        self.assertTrue(all(len(row) == 6 for row in self.table))
        self.assertLessEqual(max(len(cell) for row in self.table for cell in row), 42)
        self.assertEqual(sum(row[0] == "1단계" for row in self.table[1:]), 9)
        self.assertEqual(sum(row[0] == "2단계" for row in self.table[1:]), 9)

    def test_known_course_screening_is_explicit(self):
        fp_s1_3 = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S1", "v2_fp", 3))
        fp_s2_1 = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S2", "v2_fp", 1))
        graph_s2_1 = next(r for r in self.all if (r["step_id"], r["model"], r["rank"]) == ("S2", "v2_graph", 1))
        self.assertIn("water_with_acid_chloride", fp_s1_3["screening"]["codes"])
        self.assertIn("above_diethylamine_normal_bp", fp_s2_1["screening"]["codes"])
        self.assertIn("below_diethylamine_normal_bp", graph_s2_1["screening"]["codes"])


if __name__ == "__main__":
    unittest.main()
