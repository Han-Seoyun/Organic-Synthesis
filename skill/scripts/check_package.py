"""Validate the standalone package without contacting a model."""
import hashlib
import json
import sys
from pathlib import Path

scripts = Path(__file__).resolve().parent
skill = scripts.parent
sys.path.insert(0, str(scripts / "lidocaine/bonus"))
sys.path.insert(0, str(scripts / "lidocaine/bonus/harness"))
from lidocaine.figures import load as load_inputs
from plots import verify
from compare import packet

load_inputs()
verify()
digest = hashlib.sha256(packet().encode()).hexdigest()
folder = skill / "references/lidocaine/bonus/harness/live-20261215T072500481165Z"
for name in ("pi", "opencode", "feynman"):
    meta = json.loads((folder / (name + ".meta.json")).read_text("utf-8-sig"))
    if meta["input_sha256"] != digest:
        raise ValueError("Harness input changed: " + name)
for path in scripts.rglob("*.py"):
    compile(path.read_bytes(), str(path), "exec")
print("Verified study figures, harness inputs and Python syntax.")
