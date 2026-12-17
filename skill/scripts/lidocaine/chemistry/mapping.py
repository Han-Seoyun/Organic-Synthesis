"""Check changed bonds from the five stored AiZynthFinder atom maps."""
from pathlib import Path
import json
from rdkit import Chem
root=(Path(__file__).resolve().parents[3] / 'references/lidocaine/chemistry')
def parse(s):
    mol=Chem.MolFromSmiles(s)
    elements={a.GetAtomMapNum():a.GetSymbol() for a in mol.GetAtoms()}
    if 0 in elements or len(elements)!=mol.GetNumAtoms():raise ValueError('nonunique mapping')
    edges={tuple(sorted((b.GetBeginAtom().GetAtomMapNum(),b.GetEndAtom().GetAtomMapNum()))):b.GetBondTypeAsDouble() for b in mol.GetBonds()}
    for atom in mol.GetAtoms():atom.SetAtomMapNum(0)
    return elements,edges,sorted(Chem.MolToSmiles(mol).split('.'))
def audit():
    routes=json.loads((root.parent/'inputs/routes.json').read_text('utf8'))
    rows=[]
    for route in routes:
        rx=route['children'][0]
        product,source=rx['metadata']['mapped_reaction_smiles'].split('>>')
        e,a,smiles=parse(source)
        f,b,target=parse(product)
        if smiles!=sorted(Chem.MolToSmiles(Chem.MolFromSmiles(x['smiles'])) for x in rx['children']) or target!=[route['smiles']]:
            raise ValueError('mapping mismatch')
        if any(e.get(i)!=v for i,v in f.items()):raise ValueError('unmapped product atom')
        changes=[dict(atoms=list(k),elements=[e[i] for i in k],before=a.get(k,0),after=b.get(k,0)) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
        rows.append(dict(template=rx['metadata']['template_code'],changes=changes,omitted_atoms={str(i):e[i] for i in sorted(e.keys()-f.keys())}))
    last=rows[-1]
    if last['omitted_atoms']!={'18':'O'} or last['changes']!=[dict(atoms=[2,18],elements=['C','O'],before=2,after=0)]:
        raise ValueError('Reduction must retain C2 bonded to N3 and C1, omitting only O18')
    return rows
if __name__=='__main__':
    (root/'mapped_bonds.json').write_text(json.dumps(audit(),indent=2),'utf8')
