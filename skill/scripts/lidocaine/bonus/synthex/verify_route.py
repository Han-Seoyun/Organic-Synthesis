"""Replay SynthEx operations, then compare the unseeded output to the frozen forward steps."""
import hashlib
import json
import sys
from pathlib import Path

base=(Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/synthex')
repo=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(repo/'src'),str(repo/'.venv/Lib/site-packages')]
from rdkit import Chem
from synthex.routejson import Route, render_plan

def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def canonical(side):
    result=[]
    for text in side.split('.'):
        m=Chem.MolFromSmiles(text)
        if not m:
            raise ValueError('Invalid component')
        for atom in m.GetAtoms():
            atom.SetAtomMapNum(0)
        result.append(Chem.MolToSmiles(m))
    return '.'.join(sorted(result))

def forward(rxn):
    a,b=rxn.split('>>')
    return canonical(a)+'>>'+canonical(b)

src=Path(sys.argv[2])
manifest=read(src/'manifest.json')
for entry in manifest['artifacts'].values():
    if hashlib.sha256((src/entry['path']).read_bytes()).hexdigest()!=entry['sha256']:
        raise ValueError(entry['path'])
assert read(src/'strategies.json')['origin']=='generated'
assert not manifest['config']['completion']['enabled']
assert manifest['constraint'] is None
reference={forward(s['reaction']):s['id'] for s in read(base.parents[1]/'inputs/steps.json')}
items=[]
excluded=[]
for index,r in enumerate(read(src/'routes.json'),1):
    if r['status']!='ok':
        excluded.append(dict(index=index,reason=r['status']))
        continue
    route=Route.model_validate(r['route'])
    assert canonical(route.target)==canonical(manifest['target'])
    rendered=render_plan(route.to_op_plan())
    steps=[]
    for step in reversed(rendered['route']):
        product,reactants=step['smiles'].split('>>')
        rxn=forward(reactants+'>>'+product)
        steps.append(dict(retro_id=step['id'],reaction=rxn,matched_forward_id=reference.get(rxn)))
    if not steps:
        excluded.append(dict(index=index,reason='empty route'))
        continue
    assert steps[-1]['reaction'].split('>>')[1]==canonical(manifest['target'])
    items.append(dict(index=index,termination=r['termination'],forward_steps=steps))
result=dict(run=manifest['run_id'],model=manifest['config']['llm']['model'],status=manifest['status'],
            origin='generated',completion_enabled=False,routes=items,excluded=excluded)
(base/(manifest['run_id']+'-comparison.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
if not items: sys.exit('No nonempty route')
