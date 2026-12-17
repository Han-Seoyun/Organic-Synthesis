"""Build a fixed, explicit-H S1 intermediate from the frozen forward step."""
import json
from pathlib import Path
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem

root = (Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/discovery')
rxn = json.loads((root.parents[1]/'inputs/steps.json').read_text())[0]['reaction']
m = Chem.AddHs(Chem.MolFromSmiles(rxn.split('>>')[1]))
params = AllChem.ETKDGv3()
params.randomSeed = 3676
params.numThreads = 1
AllChem.EmbedMultipleConfs(m, numConfs=24, params=params)
scores = AllChem.MMFFOptimizeMoleculeConfs(m, numThreads=1, maxIters=1000)
energy, index = min((e,i) for i,(status,e) in enumerate(scores) if status==0)
conf = m.GetConformer(index)
p = conf.GetPositions()
cl,c,co,o,n = m.GetSubstructMatch(Chem.MolFromSmarts('Cl[CH2]C(=O)N'))
def unit(v):
    return v / np.linalg.norm(v)
z = unit(p[c]-p[cl])
y = unit(np.cross(z,p[co]-p[c]))
x = np.cross(y,z)
q = (p-p[c]) @ np.stack([x,y,z],axis=1)
for i, point in enumerate(q):
    conf.SetAtomPosition(i, point)
m.SetProp('_Name','S1 intermediate | C-Cl axis | explicit hydrogen')
(root/'intermediate.mol').write_text(Chem.MolToMolBlock(m,confId=index),encoding='ascii')
print(energy,index,cl,c,co,o,n,len(q))

(root/'intermediate.pdb').write_text(Chem.MolToPDBBlock(m,confId=index),encoding='ascii')
