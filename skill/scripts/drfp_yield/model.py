"""Train and apply a reaction-level USPTO yield model."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from drfp import DrfpEncoder
from rdkit import Chem, DataStructs
from rdkit.DataStructs.cDataStructs import CreateFromBinaryText
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit

HERE = Path(__file__).resolve().parents[2] / "references/lidocaine/inputs/drfp_yield"
MODEL = HERE / "model.joblib"
ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"


@lru_cache(maxsize=50000)
def canonical(s):
    m = Chem.MolFromSmiles(s)
    if m is None or not m.GetNumAtoms():
        raise ValueError("Invalid SMILES: " + s)
    for atom in m.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToSmiles(m)


def normalize(r):
    left, agents, right = r.strip().split(">")
    if not left or not right:
        raise ValueError("Expected reactants>agents>products")
    parts = sorted(canonical(s) for s in (left + ("." + agents if agents else "")).split("."))
    return ".".join(parts) + ">>" + canonical(right)


def fingerprint(r):
    x = DrfpEncoder.encode([r], n_folded_length=2048, radius=3)[0]
    if not x.any():
        raise ValueError("No reaction difference detected")
    return x.astype(np.uint8)


def bitvector(x):
    return CreateFromBinaryText(np.packbits(x, bitorder="little").tobytes())


def similarity(x, refs):
    return max(DataStructs.BulkTanimotoSimilarity(bitvector(x), refs))


def train(data_dir):
    files = sorted(data_dir.glob("uspto_yields_*.csv"))
    if len(files) != 2:
        raise ValueError("Expected both USPTO yield files")
    observed = defaultdict(list)
    total = 0
    for path in files:
        with path.open() as f:
            for row in csv.DictReader(f):
                total += 1
                y = float(row["yield"])
                if 0 <= y <= 100:
                    observed[row["rxn"]].append(y)
    # Stable uniform sample over distinct input strings, independent of yield.
    selected = sorted(observed, key=lambda r: hashlib.sha256(r.encode()).digest())[:16000]
    normalized = defaultdict(list)
    rejected = 0
    for raw in selected:
        try:
            r = normalize(raw)
        except ValueError:
            rejected += 1
            continue
        if ASPIRIN not in r.split(">>")[1].split("."):
            normalized[r].extend(observed[raw])
    features, labels, groups, reactions = [], [], [], []
    for r, values in normalized.items():
        try:
            x = fingerprint(r)
        except (ValueError, RuntimeError):
            rejected += 1
            continue
        features.append(x)
        labels.append(np.median(values))
        groups.append(r.split(">>")[1])
        reactions.append(r)
    X, y = np.asarray(features), np.asarray(labels)
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42).split(X, y, groups))
    forest = ExtraTreesRegressor(n_estimators=80, max_features=.15, min_samples_leaf=4,
                                 max_depth=32, random_state=42, n_jobs=4).fit(X[tr], y[tr])
    pred = forest.predict(X[te])
    refs = [bitvector(x) for x in X[tr]]
    sims = np.array([similarity(x, refs) for x in X[te]])
    with (HERE / "evaluation.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["reaction", "observed_pct", "predicted_pct", "max_train_tanimoto"])
        w.writerows(zip(np.array(reactions)[te], y[te], pred, sims))
    results = dict(raw_rows=total, unique_raw=len(observed), sampled=len(selected), rejected=rejected,
                   train=len(tr), test=len(te), train_products=len(set(np.array(groups)[tr])),
                   test_products=len(set(np.array(groups)[te])), MAE_pp=mean_absolute_error(y[te], pred),
                   baseline_median_MAE_pp=mean_absolute_error(y[te], np.full(len(te),np.median(y[tr]))),
                   RMSE_pp=np.sqrt(mean_squared_error(y[te], pred)), R2=r2_score(y[te],pred),
                   similarity_bins={}, source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                   versions={p:version(p) for p in ["drfp","scikit-learn","numpy","rdkit","joblib"]})
    for lo, hi in [(0,.3),(.3,.5),(.5,.7),(.7,1.01)]:
        mask = (sims >= lo) & (sims < hi)
        results["similarity_bins"][str(lo)] = dict(n=int(mask.sum()), MAE_pp=float(np.abs(y[te]-pred)[mask].mean()) if mask.any() else None)
    joblib.dump((forest,np.packbits(X[tr],axis=1)),MODEL,compress=3)
    (HERE / "metrics.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(results))


def predict(raw):
    forest, packed = joblib.load(MODEL)
    r = normalize(raw)
    x = fingerprint(r)
    refs = [bitvector(row) for row in np.unpackbits(packed,axis=1)]
    sim = similarity(x,refs)
    metrics = json.loads((HERE / "metrics.json").read_text())
    band = max((key for key in metrics["similarity_bins"] if float(key) <= sim), key=float)
    print(json.dumps(dict(reaction=r, predicted_yield_pct=float(forest.predict([x])[0]),
                          max_train_tanimoto=sim, similar_test_bin=metrics["similarity_bins"][band])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--train", action="store_true")
    group.add_argument("--reaction")
    parser.add_argument("--data-dir", type=Path, default=HERE.parents[5] / "drfp/data")
    args = parser.parse_args()
    if args.train:
        train(args.data_dir)
    else:
        predict(args.reaction)
