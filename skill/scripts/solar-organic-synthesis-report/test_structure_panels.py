import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from structure_panels import render


HERE = Path(__file__).resolve().parent
LID = HERE.parents[1] / "references/lidocaine"
LABELS = {
    "target": ["리도카인 결합", "아마이드 결합", "메틸렌–아민 결합"],
    "route": ["문헌 합성 경로", "아마이드 형성", "친핵성 치환", "Ugi 다성분 반응"],
    "alternatives": ["대안 경로", "세 성분 총괄식", "에스터 아마이드화",
                     "브로민화 중간체 치환", "아마이드 환원"],
}


class StructurePanelTest(unittest.TestCase):
    def test_four_fixed_scale_panels(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            render(LID, out, LABELS)
            self.assertEqual({p.name for p in out.iterdir()}, {
                "target.png", "route.png", "alternatives.png", "mechanism.png"})
            for path in out.iterdir():
                with Image.open(path) as image:
                    metadata = json.loads(image.info["PrintLayout"])
                    self.assertEqual(metadata["title_pt"], 11)
                    self.assertEqual(metadata["width_cm"], 17)
                    self.assertTrue(all(8 <= size < 11 for size in metadata["body_pt"]))


if __name__ == "__main__":
    unittest.main()
