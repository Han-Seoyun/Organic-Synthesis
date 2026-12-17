"""Counterfactual frozen-stock test. Does not rerun MCTS."""
import json,itertools,csv
from pathlib import Path
from rdkit import Chem,DataStructs
from rdkit.Chem import rdFingerprintGenerator
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
home=Path(__file__).resolve().parents[2]/'references/lidocaine'
def read(f):return json.loads((home/'inputs'/f).read_text('utf-8-sig'))
def study(out):
    out.mkdir(exist_ok=True)
    routes=read('routes.json')
    checks=read('forward_checks.json')
    steps={r['id']:r['reaction'] for r in read('steps.json')}
    detail=read('conditions/detail.json')
    gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048)
    ids=[]; stocks=[]; fps=[]; rows=[]
    for tree,c in zip(routes,checks,strict=True):
        rx=tree['children'][0]
        i=c['id']; ids.append(i)
        leaves={a['smiles'] for a in rx['children'] if a['in_stock']}
        if leaves!=set(steps[i].split('>>')[0].split('.')) or tree['smiles'] not in c['products']:raise ValueError(i)
        stocks.append(leaves)
        fps.append(gen.GetFingerprint(Chem.MolFromSmiles('.'.join(sorted(leaves)))))
        rows.append(dict(id=i,template=rx['metadata']['template_code'],score=c['scores']['state score'],precursors=len(leaves),product_candidates=len(c['products'])))
    stock=sorted(set.union(*stocks))
    sensitivity={s:[i for i,g in zip(ids,stocks) if s not in g] for s in stock}
    matrix=np.array([[DataStructs.TanimotoSimilarity(x,y) for y in fps] for x in fps])
    names=['염소 치환','세 성분 결합','에스터 아마이드화','브로민 치환','아마이드 환원']
    if ids!=['S2','A2','A3','A4','A5']:raise ValueError(ids)
    with (out/'similarity.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['reaction',*ids])
        for i,row in zip(ids,matrix):w.writerow([i,*row])
    plt.rcParams.update({'font.family':'Malgun Gothic','axes.unicode_minus':False})
    fig,(ax,b)=plt.subplots(1,2,figsize=(11,4.4),gridspec_kw={'width_ratios':[1.15,1]})
    fig.subplots_adjust(left=.15,bottom=.2,top=.77,wspace=.45,right=.965)
    fig.suptitle('출발물질 구조 유사도와 재고 의존성',fontsize=18,weight='bold',color='#16324A')
    ax.imshow(matrix,cmap='Blues',vmin=0,vmax=1)
    ax.set_xticks(range(5),['염소','세 성분','에스터','브로민','환원']);ax.set_yticks(range(5),names)
    ax.set_title('전구체 집합 간 Morgan 유사도',pad=12)
    for (i,j),v in np.ndenumerate(matrix):ax.text(j,i,f'{v:.2f}',ha='center',va='center',color='white' if v>.6 else '#16324A')
    counts=[sum(len(x)==k for x in sensitivity.values()) for k in range(6)]
    b.bar(range(6),counts,color='#167A78',width=.6)
    b.set(xlabel='남은 재고 충족 경로 수',ylabel='제외 시나리오 수',xticks=range(6),ylim=(0,max(counts)+1))
    b.set_title('전구체 한 종류씩 재고에서 제외',pad=12)
    for k,n in enumerate(counts):
        if n:b.text(k,n+.12,str(n),ha='center')
    b.spines[['right','top']].set_visible(False)
    fig.savefig(out/'stock.png',dpi=300);plt.close(fig)
    result=dict(routes=rows,stock_scenarios=sensitivity,unique_templates=len(set(r['template'] for r in rows)),remaining_counts=counts,
        method='추출 경로 5개 고정, 전구체 한 종씩 제외. 새 탐색 없이 stock 충족 재평가. Morgan radius 2, 2048 bit 전구체 합집합 Tanimoto. 경로 전체 거리와 구별.',
        role_review={'S1':'FP 선택 조합 산 포집 염기 미기재','A3':'FP 선택 조합 활성화 조건 추가 확인','A5':'FP 선택 조합 환원제 미기재. 두 카보닐의 위치 선택성 검증 필요'},
        selected_components={i:x['condition_components'] for i,x in detail.items()})
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':study(home/'stock')
