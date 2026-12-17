import json,sys,subprocess
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from rdkit.Chem import Draw,rdChemReactions
out=Path(sys.argv[1]).resolve()
lid=Path(__file__).resolve().parents[2]/'references/lidocaine'
from korean_check import verified
labels=verified(out,'labels4')
mpl.rcParams['font.family']=['Malgun Gothic','DejaVu Sans']
dest=out/'figures'
dest.mkdir(exist_ok=True)
for group,script,keys in [('main',Path(__file__).resolve().parents[1]/'lidocaine/figures.py',['route','alternatives','conditions','yields']),('bonus',Path(__file__).resolve().parents[1]/'lidocaine/bonus/plots.py',['access','properties'])]:
    f=out/(group+'.json')
    f.write_text(json.dumps({k:labels[k] for k in keys}),encoding='utf8')
    args=['--labels',str(f),'--out',str(dest)] if group=='main' else [str(f),str(dest)]
    subprocess.run([sys.executable,'-B',str(script),*args],check=True)
r=json.loads((lid/'bonus/synthex/7f412cab4f722e71-comparison.json').read_text('utf8'))['routes'][0]
im=Draw.ReactionToImage(rdChemReactions.ReactionFromSmarts(r['forward_steps'][0]['reaction'],useSmiles=True),subImgSize=(500,300))
fig,ax=plt.subplots(figsize=(10,2.4))
fig.subplots_adjust(top=.72,bottom=.01)
ax.imshow(im)
ax.axis('off')
fig.suptitle(labels['sx'][0],y=.99,fontsize=18,color='#16324A',weight='bold')
ax.set_title(labels['sx'][1],fontsize=12,color='#16324A')
fig.savefig(dest/'sx.png',dpi=300)

# Draw the target from the validated reaction product, preserving its connectivity.
from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
from matplotlib.lines import Line2D
from io import BytesIO
steps=json.loads((lid/'inputs/steps.json').read_text('utf-8-sig'))
mol=Chem.MolFromSmiles(next(x['reaction'] for x in steps if x['id']=='S2').split('>>')[1])
assert Chem.MolToSmiles(mol)==Chem.MolToSmiles(Chem.MolFromSmiles('CCN(CC)CC(=O)Nc1c(C)cccc1C'))
n,c,o,ch2,amine=mol.GetSubstructMatch(Chem.MolFromSmarts('[NH]-[C](=[O])-[CH2]-[N;X3]'))
pairs=[(n,c),(ch2,amine)]
colors=[(.99,.69,.35),(.31,.79,.74)]
bonds={mol.GetBondBetweenAtoms(i,j).GetIdx():color for (i,j),color in zip(pairs,colors)}
drawer=rdMolDraw2D.MolDraw2DCairo(1750,560)
drawer.drawOptions().padding=.08
drawer.drawOptions().bondLineWidth=4
drawer.drawOptions().maxFontSize=70
drawer.DrawMolecule(mol,highlightAtoms=[],highlightBonds=list(bonds),highlightBondColors=bonds)
drawer.FinishDrawing()
fig,ax=plt.subplots(figsize=(10,4.1))
fig.subplots_adjust(left=.015,right=.985,top=.87,bottom=.14)
ax.imshow(plt.imread(BytesIO(drawer.GetDrawingText()),format='png'))
ax.axis('off')
words=labels['target']
fig.suptitle(words[0],fontsize=18,weight='bold',y=.98,color='#16324A')
fig.legend([Line2D([],[],lw=7,color=c) for c in colors],words[-2:],loc='lower center',ncol=2,frameon=False,fontsize=13)
fig.savefig(dest/'target.png',dpi=300)
plt.close('all')

from korean_check import EXTRA_FIGURES
import shutil
for name,rel in EXTRA_FIGURES.items():
    shutil.copyfile(lid/rel,dest/(name+'.png'))

# Re-render plots whose presentation rules evolved after the frozen numerical
# studies. These entry points read the same checked evidence and only write PNGs
# into the current report run.
plotters=[
    (Path(__file__).resolve().parents[1]/'lidocaine/quant/reproduce_quant.py',
     ['--figures-only',str(dest)]),
    (Path(__file__).resolve().parents[1]/'lidocaine/chemistry/analyze_reactions.py',
     ['--figure-only',str(dest/'mechanism.png')]),
    (Path(__file__).resolve().parents[1]/'lidocaine/ensemble/run.py',
     ['--plot-only',str(dest/'ensemble.png')]),
]
for script,args in plotters:
    subprocess.run([sys.executable,'-B',str(script),*args],check=True)
from evidence_guard import image_record
(out/'figures.sha256.json').write_text(json.dumps(image_record(out),indent=2),encoding='utf8')
