"""Rebuild all thirteen print panels from the current run's evidence."""
import json
from pathlib import Path
import sys

from evidence_guard import LID, POLICY, image_record, validate_panels
from figure_style import MAX_HEIGHT
from korean_check import verified


def render_all(out):
    import structure_panels
    import model_panels
    import bonus_panels

    labels = verified(out, "labels4")
    validate_panels(labels)
    dest = out / "figures"
    dest.mkdir(exist_ok=True)
    if set(MAX_HEIGHT) != set(POLICY["figures"]):
        raise ValueError("Unknown print size or missing panel")
    for group in (structure_panels, model_panels, bonus_panels):
        group.render(LID, dest, labels)
    record = image_record(out)
    (out / "figures.sha256.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    render_all(Path(sys.argv[1]).resolve())
