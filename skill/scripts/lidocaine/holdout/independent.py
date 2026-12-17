"""Optional retraining from original public data. No dependence on any project outside skill."""
import csv,hashlib,json,sys,statistics
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import numpy as np
from rdkit import Chem,DataStructs,rdBase
from rdkit.Chem import rdFingerprintGenerator
import sklearn
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import r2_score,mean_absolute_error
here=(Path(__file__).resolve().parents[3] / 'references/lidocaine/holdout')
src=here.parent/'inputs'
gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=1024)
@lru_cache(None)
def canon(s):
    m=Chem.MolFromSmiles(s)
    if not m:raise ValueError(s)
    for a in m.GetAtoms():a.SetAtomMapNum(0)
    return Chem.MolToSmiles(m)
def vector(r):
    a,b=r.split('>>')
    return np.concatenate([gen.GetFingerprintAsNumPy(Chem.MolFromSmiles(s)) for s in (a,b)])
def norm(r):
    a,x,b=r.strip().split('>')
    return '.'.join(sorted(canon(s) for s in (a+('.'+x if x else '')).split('.')))+'>>'+canon(b)
def main(folder):
    obs=defaultdict(list)
    hashes=json.loads((src/'drfp_yield/metrics.json').read_text('utf8'))['source_sha256']
    for name,digest in hashes.items():
        p=folder/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError(name)
        with p.open() as f:
            for row in csv.DictReader(f):
                y=float(row['yield'])
                if 0<=y<=100:obs[row['rxn']].append(y)
    sample=sorted(obs,key=lambda s:hashlib.sha256(s.encode()).digest())[:16000]
    steps=json.loads((src/'steps.json').read_text('utf8'))
    targets={canon(x['reaction'].split('>>')[1]) for x in steps}
    clean=defaultdict(list);rejected=excluded=0
    for s in sample:
        try:r=norm(s)
        except ValueError:
            rejected+=1;continue
        if targets.intersection(r.split('>>')[1].split('.')):
            excluded+=1;continue
        clean[r].extend(obs[s])
    groups=np.array([r.split('>>')[1] for r in clean])
    X=np.array([vector(r) for r in clean]);y=np.array([statistics.median(v) for v in clean.values()])
    train,test=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(X,y,groups))
    if set(groups[train]) & set(groups[test]):raise ValueError('Leakage')
    reg=ExtraTreesRegressor(n_estimators=80,min_samples_leaf=4,max_depth=32,max_features=.15,n_jobs=4,random_state=42).fit(X[train],y[train])
    pred=reg.predict(X[test]);reactions=list(clean)
    with (here/'evaluation.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['reaction','observed_pct','predicted_pct'])
        w.writerows((reactions[i],y[i],z) for i,z in zip(test,pred))
    with (src/'drfp_yield/evaluation.csv').open() as f:orig={r['reaction'] for r in csv.DictReader(f)}
    result=dict(algorithm='Morgan reactants + products (1024 bits each, radius 2), ExtraTrees 80, max_depth 32, min_samples_leaf 4, max_features 0.15, seed 42, grouped product split',seed=42,rdkit=rdBase.rdkitVersion,sklearn=sklearn.__version__,source_sha256=hashes,sample=len(sample),rejected=rejected,target_product_rows_excluded=excluded,train=len(train),training_median_pct=float(np.median(y[train])),test=len(test),shared_test_reactions=len(orig.intersection(reactions[i] for i in test)),mae_pp=mean_absolute_error(y[test],pred),r2=r2_score(y[test],pred),predictions=dict(zip([r['id'] for r in steps],reg.predict([vector(norm(r['reaction'])) for r in steps]).tolist())))
    (here/'summary.json').write_text(json.dumps(result,indent=2),'utf8');print(result)
if __name__=='__main__':main(Path(sys.argv[1]))
