"""Offline figures from actual Discovery Studio, EPI Suite and MOPAC outputs."""
import csv
import hashlib
import json
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = (Path(__file__).resolve().parents[3] / 'references/lidocaine/bonus')
BLUE, ORANGE, INK = '#1266A3', '#C45312', '#16324A'


def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def verify():
    for folder, filename, key in [('epi','manifest.json','files'),
                                  ('mopac/results','verification.json','artifacts_sha256'),
                                  ('../inputs','hashes.json',None),
                                  ('discovery','hashes.json',None)]:
        data = json.loads((ROOT/folder/filename).read_text(encoding='utf-8-sig'))
        for name, value in (data[key] if key else data).items():
            if hashlib.sha256((ROOT/folder/name).read_bytes()).hexdigest() != value:
                raise ValueError(name)
    xyz = np.loadtxt(ROOT/'discovery/xyz.csv', delimiter=',', skiprows=1)
    pdb = np.array([[float(line[i:i+8]) for i in (30,38,46)] for line in
                    (ROOT/'discovery/intermediate.pdb').read_text().splitlines() if line.startswith('HETATM')])
    if xyz.shape != (25,4) or not np.allclose(xyz[:,1:],pdb,atol=1e-6):
        raise ValueError('Discovery Studio coordinate mismatch')
    if not np.allclose(pdb[11]-pdb[12],[0,0,1.781]):
        raise ValueError('C-Cl orientation')


def access(words):
    fig, axes = plt.subplots(1,3,figsize=(11,4))
    fig.subplots_adjust(left=.01,right=.99,bottom=.16,top=.75,wspace=.06)
    fig.suptitle(words[0], y=.97, weight='bold',fontsize=17)
    for ax,stem,title in zip(axes,['profile','back','front'],words[1:],strict=True):
        img=plt.imread(ROOT/f'discovery/{stem}.png')
        y,x=np.where(img[:,:,3]>.5)
        ax.imshow(img)
        pad=40
        ax.set_xlim(x.min()-pad,x.max()+pad)
        ax.set_ylim(y.max()+pad,y.min()-pad)
        ax.set_title(title,fontsize=12,weight='bold')
        ax.axis('off')
    fig.text(.5,.066,'청록색은 치환 중심, 녹색은 염소를 나타낸다. 염소화 중간체의 MMFF94 배치 한 가지를 사용했다.',
             ha='center',fontsize=11)
    return fig


def properties(words):
    epi={r['id']:r for r in rows('epi/summary.csv')}
    s2=next(r for r in rows('../inputs/comparison.csv') if r['step_id']=='S2')
    q={(r['molecule'],r['descriptor']):float(r['value']) for r in rows('mopac/results/reactive_center.csv')
       if r['unit']=='electron'}
    fig,(a,b)=plt.subplots(1,2,figsize=(11,5.1),width_ratios=[1.25,1])
    fig.subplots_adjust(left=.16,right=.97,top=.76,bottom=.23,wspace=.49)
    fig.suptitle(words[0], y=.97,weight='bold',fontsize=17)
    for ax,title in zip([a,b],words[1:],strict=True):
        ax.set_title(title,weight='bold',fontsize=12,pad=15)
        ax.grid(axis='x',color='#E2E9EE')
        ax.set_axisbelow(True)
    a.axvline(float(s2['v2_fp_C']),ls='--',color=ORANGE,lw=1.4,label='치환 반응 FP')
    a.axvline(float(s2['v2_graph_C']),ls=':',color=BLUE,lw=1.8,label='치환 반응 Graph')
    names=['염소화 중간체','리도카인','디에틸아민','에탄올','디클로로메탄']
    for i,key in enumerate(['s1_intermediate','lidocaine','diethylamine','ethanol','dcm']):
        r=epi[key]
        lo,hi=[float(r[k+'_point_c']) for k in ['melting','boiling']]
        a.plot([lo,hi],[i,i],lw=3,color='#A7CADA')
        for k,v in [('melting',lo),('boiling',hi)]:
            est=r[k+'_point_type']=='ESTIMATED'
            a.scatter(v,i,facecolor='white' if est else INK,edgecolor=INK,s=45,zorder=4)
            a.text(v,i-.17,f'{v:.1f}',ha='center',fontsize=9, bbox=dict(facecolor='white',edgecolor='none',pad=.45))
    a.set(yticks=range(5),yticklabels=names,ylim=(4.5,-.68),xlim=(-150,445),xlabel='순물질 온도 (°C)')
    a.legend(loc='upper center',bbox_to_anchor=(.48,-.15),ncol=2,fontsize=9,frameon=False)
    for i,key in enumerate(['carbonyl_C','carbonyl_O','amide_N','alpha_C']):
        for j,(mol,color,marker,label) in enumerate([('s1_intermediate',BLUE,'o','염소화 중간체'),
                                                    ('lidocaine',ORANGE,'D','리도카인')]):
            v=q[mol,'charge_'+key]
            y=i+(j-.5)*.31
            b.scatter(v,y,color=color,s=48,marker=marker,label=label if not i else None)
            b.text(v+(.06 if v<0 else -.06),y,f'{v:+.3f}',va='center',ha='left' if v<0 else 'right',fontsize=9)
    b.axvline(0,color=INK,lw=.8)
    b.set(yticks=range(4),yticklabels=['카보닐 탄소','카보닐 산소','아마이드 질소','α 탄소'],
          ylim=(3.55,-.55),xlim=(-.72,.72),xlabel='PM7 원자 순전하 (e)')
    b.legend(loc='upper center',bbox_to_anchor=(.5,-.15),ncol=2,fontsize=9,frameon=False)
    fig.text(.355,.018,'채운 기호는 문헌값, 빈 기호는 추정값',ha='center',fontsize=9)
    return fig


if __name__=='__main__':
    import sys
    verify()
    titles=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')) if len(sys.argv)>1 else {
        'access':['S2 기질의 C–Cl 축 주변 구조','측면 구조','염소 반대쪽','염소 쪽'],
        'properties':['물성과 원자별 전하','녹는점과 끓는점','대응 위치의 전하']}
    out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'preview'
    out.mkdir(exist_ok=True,parents=True)
    with mpl.rc_context({'font.family':['Malgun Gothic','DejaVu Sans'],'font.size':10,'text.color':INK,
                         'figure.dpi':300,'axes.spines.top':False,'axes.spines.right':False}):
        for draw in [access,properties]:
            fig=draw(titles[draw.__name__])
            fig.savefig(out/(draw.__name__+'.png'),dpi=300)
            plt.close(fig)

