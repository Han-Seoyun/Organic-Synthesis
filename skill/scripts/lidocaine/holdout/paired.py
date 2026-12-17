"""Compare shared reactions by product-cluster bootstrap, without fitting on the holdout."""
import csv,json
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=(Path(__file__).resolve().parents[3] / 'references/lidocaine/holdout')
def load(path):
    with path.open(encoding='utf-8-sig') as f:
        return {r['reaction']:(float(r['observed_pct']),float(r['predicted_pct'])) for r in csv.DictReader(f)}
def calculate():
    a=load(root.parent/'inputs/drfp_yield/evaluation.csv')
    b=load(root/'evaluation.csv')
    if len(a)!=3199 or a.keys()!=b.keys() or any(a[k][0]!=b[k][0] for k in a):
        raise ValueError('Paired holdout mismatch')
    groups=defaultdict(list)
    for k,(y,p) in a.items():
        groups[k.split('>>')[1]].append(abs(p-y)-abs(b[k][1]-y))
    sizes=np.array([len(g) for g in groups.values()])
    delta=np.array([sum(g) for g in groups.values()])
    rng=np.random.default_rng(3676)
    diffs=[]
    for _ in range(5000):
        idx=rng.integers(0,len(delta),len(delta))
        diffs.append(delta[idx].sum()/sizes[idx].sum())
    return dict(n=len(a),groups=len(groups),seed=3676,replicates=len(diffs),mae_drfp_minus_morgan_pp=delta.sum()/sizes.sum(),percentile95_pp=np.quantile(diffs,[.025,.975]).tolist(),scope='동일 제품군 단위 복원추출, 고정된 두 모델과 검증셋의 오차 차이. 재학습과 실험 변동은 제외.')
if __name__=='__main__':
    r=calculate()
    (root/'paired.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
    print(r)
    plt.rcParams.update({'font.family':'Malgun Gothic','axes.unicode_minus':False})
    fig,(a,b)=plt.subplots(1,2,figsize=(10,3.4))
    fig.subplots_adjust(left=.15,right=.96,bottom=.23,top=.73,wspace=.4)
    fig.suptitle('동일한 검증 반응 3,199건에서의 수율 오차 비교',fontsize=16,weight='bold',color='#16324A')
    metrics=json.loads((root.parent/'inputs/drfp_yield/metrics.json').read_text())
    values=[metrics['baseline_median_MAE_pp'],metrics['MAE_pp'],json.loads((root/'summary.json').read_text())['mae_pp']]
    bars=a.barh(['중앙값 기준','DRFP','Morgan'],values,color=['#a1acb6','#336b9f','#17766f'],height=.6)
    a.bar_label(bars,fmt='%.2f',padding=4)
    a.set(xlim=(0,26),xlabel='평균 절대오차 (%p)',title='예측 방법별 검증 오차')
    a.invert_yaxis()
    lo,hi=r['percentile95_pp'];v=r['mae_drfp_minus_morgan_pp']
    b.axvline(0,color='#888',linestyle='--')
    b.errorbar(v,0,xerr=[[v-lo],[hi-v]],fmt='o',color='#17766f',capsize=6,lw=2)
    b.text(v,.23,f'{v:.3f} %p',ha='center',fontsize=12)
    b.text(v,-.44,f'95% 구간  {lo:.3f} ~ {hi:.3f} %p',ha='center')
    b.set(yticks=[],ylim=(-1,1),xlim=(-.08,.65),title='생성물 기준 군집 부트스트랩',xlabel='DRFP 오차 - Morgan 오차 (%p)')
    for ax in (a,b):ax.spines[['top','right','left']].set_visible(False)
    fig.savefig(root/'paired.png',dpi=300)
