"""Draw the verified forward steps, preserving candidate order and provenance."""
import json
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from rdkit.Chem import Draw, rdChemReactions

d=(Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/synthex')
routes=json.loads((d/'7f412cab4f722e71-comparison.json').read_text())['routes']
panels=[(route['index'],step) for route in routes for step in route['forward_steps']]
with mpl.rc_context({'font.family':'DejaVu Sans','text.color':'#16324A','figure.dpi':300}):
    fig,axes=plt.subplots(len(panels),figsize=(10,7.1))
    fig.subplots_adjust(top=.85,bottom=.08,hspace=.45)
    fig.suptitle('Independent SynthEx predictions for lidocaine',fontsize=18,weight='bold',y=.97)
    for ax,(index,step) in zip(axes,panels,strict=True):
        image=Draw.ReactionToImage(rdChemReactions.ReactionFromSmarts(step['reaction'],useSmiles=True),
                                   subImgSize=(480,300))
        ax.imshow(image)
        ax.axis('off')
        label=step['matched_forward_id']
        ax.set_title(f'Candidate {index}   |   '+('Matches '+label if label else 'Distinct one-step disconnection'),
                     fontsize=12,weight='bold')
    fig.text(.5,.035,'Gemini 3.1 Flash-Lite   •   Forward order   •   Candidate 3 timed out   •   No experimental validation',
             ha='center',fontsize=10)
    fig.savefig(d/'routes.png',dpi=300)
    plt.close(fig)
