"""Regression checks for the four compact bonus-analysis figures."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from bonus_panels import render
from figure_style import inspect_panel


HERE = Path(__file__).resolve().parent
LID = HERE.parents[1] / "references/lidocaine"
LABELS = {
    "access": ["치환 중심 입체 구조", "측면", "염소 반대편", "염소 방향"],
    "properties": ["물성과 전하", "녹는점과 끓는점", "PM7 원자별 부분 전하"],
}


class BonusPanels(unittest.TestCase):
    def test_four_panels_have_fixed_print_scale(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)
            render(LID, out, LABELS)
            self.assertEqual({p.name for p in out.iterdir()}, {
                "properties.png", "access.png", "distance.png", "ensemble.png"
            })
            for name in ("properties", "access", "distance", "ensemble"):
                spec = inspect_panel(out / f"{name}.png")
                self.assertEqual(spec["title_pt"], 11)
                self.assertTrue(all(8 <= value < 11 for value in spec["body_pt"]))
                with Image.open(out / f"{name}.png") as image:
                    embedded = json.loads(image.info["PrintLayout"])
                self.assertEqual(embedded["width_cm"], 17.0)

    def test_rejects_unverified_label_shapes(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                render(LID, Path(folder), {"access": ["짧음"], "properties": ["짧음"]})


if __name__ == "__main__":
    unittest.main()

