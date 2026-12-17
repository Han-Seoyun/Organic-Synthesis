"""Recompute offline in a disposable copy. Never rewrite frozen inputs."""
import hashlib,json,shutil,subprocess,sys,tempfile,csv
from pathlib import Path
from evidence_guard import LID,study_json
from route_study import study
from paper_trial import score_trial

def require(ok,msg):
    if not ok:raise ValueError(msg)

def check():
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)/'references/lidocaine'
        code=Path(d)/'scripts/lidocaine'
        shutil.copytree(Path(__file__).resolve().parents[1]/'lidocaine',code)
        shutil.copytree(LID,tmp)
        for sub in ('chemistry','quant','ensemble'):
            subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(code/sub)],cwd=code/sub,check=True)
        study(tmp/'stock')
        for name in ('summary.json','similarity.csv'):
            require((tmp/'stock'/name).read_text('utf8')==(LID/'stock'/name).read_text('utf8'),name)
        for sub,key in [('quant','evaluation'),('ensemble','results')]:
            new=json.loads((tmp/sub/'summary.json').read_text('utf8'))[key]
            old=study_json(sub+'/summary.json')[key]
            require(new==old,sub+' result drift')
        score_trial(tmp/'paper')
        results=json.loads((tmp/'paper/comparison.json').read_text('utf8'))
        require(results==study_json('paper/summary.json')['rows']==study_json('paper/comparison.json'),'paper score drift')
        h=hashlib.sha256((tmp/'paper/input.txt').read_text('utf8').encode()).hexdigest()
        for row in results:
            require(row['verified'] and row['complete'] and row['input_sha256']==h,'paper provenance')
        with (LID/'inputs/yields/summary.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        require((len(rows),len({r['reaction'] for r in rows}))==(20,17),'yield denominator')
    import statistics, math
    def read_rows(path):
        with path.open(encoding='utf-8-sig') as f:
            return {r['reaction']:(float(r['observed_pct']),float(r['predicted_pct'])) for r in csv.DictReader(f)}
    a=read_rows(LID/'inputs/drfp_yield/evaluation.csv')
    b=read_rows(LID/'holdout/evaluation.csv')
    require(len(a)==3199 and a.keys()==b.keys() and all(a[k][0]==b[k][0] for k in a),'shared holdout changed')
    h=study_json('holdout/summary.json')
    avg=statistics.mean(x for x,y in b.values())
    require(math.isclose(statistics.mean(abs(x-y) for x,y in b.values()),h['mae_pp']),'Morgan MAE')
    require(math.isclose(1-sum((x-y)**2 for x,y in b.values())/sum((x-avg)**2 for x,y in b.values()),h['r2']),'Morgan R2')
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lidocaine/holdout'))
    from paired import calculate
    fresh,saved=calculate(),study_json('holdout/paired.json')
    for k in ('mae_drfp_minus_morgan_pp','percentile95_pp'):
        x,y=fresh.pop(k),saved.pop(k)
        if isinstance(x,list):
            require(len(x)==len(y)==2 and all(math.isclose(i,j,abs_tol=1e-12,rel_tol=0) for i,j in zip(x,y)),k)
        else:
            require(math.isclose(x,y,abs_tol=1e-12,rel_tol=0),k)
    require(fresh==saved,'paired bootstrap mismatch')
    print('Independent study checks passed')
if __name__=='__main__':check()
