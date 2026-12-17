import tempfile
import unittest
from pathlib import Path

from PIL import Image

import distance


class DistanceAnalysisTest(unittest.TestCase):
    def test_w13_primary_measurement(self):
        result = distance.analyse()
        self.assertEqual(result["method"]["excluded_indices_0based"], [9, 11, 12, 23, 24])
        self.assertEqual(result["result"]["nearby_atom_count"], 3)
        self.assertEqual(result["result"]["nearest_index_0based"], 10)
        self.assertEqual(result["result"]["nearest_element"], "O")
        self.assertAlmostEqual(result["result"]["nearest_distance_A"], 2.325657, places=6)
        inside = [(row["index_0based"], row["element"]) for row in result["atoms"] if row["within_3_5_A"]]
        self.assertEqual(inside, [(10, "O"), (13, "H"), (14, "H")])

    def test_sensitivity_is_explicit(self):
        rows = distance.analyse()["sensitivity"]
        counts = {(row["approach_offset_A"], row["count_radius_A"]): row["nearby_atom_count"] for row in rows}
        self.assertEqual(counts, {
            (2.5, 3.0): 2, (2.5, 3.5): 3, (2.5, 4.0): 5,
            (3.0, 3.0): 2, (3.0, 3.5): 3, (3.0, 4.0): 5,
            (3.5, 3.0): 1, (3.5, 3.5): 3, (3.5, 4.0): 4,
        })

    def test_artifacts_are_created(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            result = distance.analyse()
            distance.write_csv(out / "distance_atoms.csv", result["atoms"])
            distance.write_csv(out / "distance_sensitivity.csv", result["sensitivity"])
            distance.plot(result, out / "distance.png")
            self.assertGreater((out / "distance_atoms.csv").stat().st_size, 100)
            self.assertGreater((out / "distance_sensitivity.csv").stat().st_size, 100)
            with Image.open(out / "distance.png") as image:
                self.assertGreaterEqual(image.width, 2500)
                self.assertGreaterEqual(image.height, 1000)


if __name__ == "__main__":
    unittest.main()
