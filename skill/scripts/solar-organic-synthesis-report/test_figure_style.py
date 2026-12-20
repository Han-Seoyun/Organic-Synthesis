"""Regression checks for final-size artwork and typography."""
import unittest
import tempfile
from pathlib import Path

from figure_style import panel, save_panel, inspect_panel


class ArtworkTests(unittest.TestCase):
    def test_print_dimensions_and_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            fig = panel("stock", 6, "전구체 유사도와 재고")
            fig.text(.2, .4, "재고 제외", fontsize=9)
            save_panel(fig, dest, "stock")
            spec = inspect_panel(dest / "stock.png")
            self.assertEqual(spec["title_pt"], 11)
            self.assertEqual(spec["body_pt"], [9])
            self.assertEqual(spec["width_cm"], 17)
            self.assertLessEqual(spec["height_cm"], 7.2)

    def test_invalid_artwork(self):
        with tempfile.TemporaryDirectory() as directory:
            for x, size in ((.5, 11), (.5, 6), (1.2, 9)):
                fig = panel("stock", 6, "유사도")
                fig.text(x, .45, "재고", fontsize=size)
                with self.assertRaises(ValueError):
                    save_panel(fig, Path(directory), "stock")

    def test_scope_sources_exist(self):
        from evidence_guard import FIGURE_MAP, POLICY, REFERENCES, LID
        self.assertEqual(set(FIGURE_MAP),set(POLICY["figures"]))
        self.assertEqual(len(FIGURE_MAP),13)
        for name,spec in FIGURE_MAP.items():
            with self.subTest(figure=name):
                self.assertTrue(spec["scope"] and spec["sources"])
                for source in spec["sources"]:
                    self.assertTrue((LID/source).is_file(),source)
                self.assertTrue(all(1 <= n <= len(REFERENCES) for n in spec["related_refs"]))

    def test_oversize(self):
        with self.assertRaises(ValueError):
            panel("stock", 15, "유사도")
