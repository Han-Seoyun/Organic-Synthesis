"""Recalculate fixed-run results from the retained harness outputs."""
import csv
import hashlib
import json
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import score
from compare import packet

root = (Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/harness')
folder = root/'live-20261215T072500481165Z'
names = ['OpenCode','Pi','Feynman']
expected = dict(score.flatten(score.load_json(root/'expected.json')))
digest = hashlib.sha256(packet().encode()).hexdigest()
rows=[]
for name in names:
    stem = name.lower()
    meta = score.load_json(folder/(stem+'.meta.json'))
    assert meta['live'] and meta['ok'] and meta['packet_present']
    assert meta['input_sha256']==digest and meta['returned_model']=='solar-pro4-260806'
    path = folder/(stem+'.json')
    actual = dict(score.flatten(score.load_json(path)))
    assert actual.keys()==expected.keys()
    failed=[k for k,v in expected.items() if not score.same(k,actual[k],v)]
    wrong=[k for k in failed if not k.startswith('required_limitations')]
    rows.append(dict(harness=name,model=meta['returned_model'],input_sha256=digest,
                     facts_correct=16-len(wrong),wrong_facts='|'.join(wrong),
                     keyword_rubric_of_19=19-len(failed),markdown_fence=path.read_text('utf8').startswith('```'),
                     input_tokens=meta['usage']['prompt_tokens'],output_tokens=meta['usage']['completion_tokens'],
                     total_tokens=meta['usage']['total_tokens'],elapsed_s=meta['seconds']))
with (folder/'comparison.csv').open('w',newline='',encoding='utf8') as stream:
    w=csv.DictWriter(stream,fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
with (folder/'comparison.csv').open(encoding='utf8') as stream:
    data=list(csv.DictReader(stream))
with mpl.rc_context({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'text.color':'#16324A'}):
    fig,axes=plt.subplots(1,3,figsize=(11,3.7))
    fig.subplots_adjust(left=.12,right=.97,top=.69,bottom=.24,wspace=.32)
    fig.suptitle('Solar Pro 4 across three harnesses',fontsize=18,weight='bold',y=.97)
    for j,(key,label,limit) in enumerate([('facts_correct','Matching fields',16),
        ('total_tokens','Total tokens',50000),('elapsed_s','Elapsed time (s)',15)]):
        ax=axes[j]
        ax.set_title(label,fontsize=12,weight='bold',pad=10)
        ax.set_xlim(0,limit)
        ax.set_ylim(2.5,-.5)
        ax.set_yticks(range(3),names if j==0 else ['']*3)
        ax.tick_params(axis='y',length=0)
        ax.set_xticks([0,limit/2,limit])
        for i,row in enumerate(data):
            v=float(row[key])
            ax.barh(i,v,color='#1266A3' if j or v==16 else '#AB4615',height=.62)
            text=[f'{v:.0f} / 16',f'{v:,.0f}',f'{v:.2f}'][j]
            ax.text(v-.03*limit,i,text,ha='right',va='center',color='white',weight='bold',fontsize=10)
    fig.text(.5,.04,'One request per harness   •   Identical evidence   •   Time includes CLI startup and network latency',
             ha='center',fontsize=10)
    fig.savefig(folder/'comparison.png',dpi=300)
    plt.close(fig)
print([(r['harness'],r['facts_correct'],r['total_tokens']) for r in rows])
