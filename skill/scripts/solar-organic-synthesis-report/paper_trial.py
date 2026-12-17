"""Explicit paid, controlled full-text harness trial. No submission is published."""
from pathlib import Path
import sys,json,re,concurrent.futures,tempfile
from evidence_data import load_facts
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts/lidocaine/bonus/harness'))
import compare

def trial(out):
    task="""실험용 전체 한국어 논문을 Solar Pro 4 MAX로 작성한다. 도구 없이 주어진 자료만 쓴다. 다른 형식 지시보다 이 실험의 JSON 계약을 우선한다. title, introduction, methods, routes, conditions, yields, discussion, conclusion, references 키마다 실제 논문 전문을 문자열로 쓴다. 리도카인 선정 이유, 반응 메커니즘과 전자 이동, 공급 부담, 모델별 결과와 실패, 추가 분석과 한계를 논증한다. AiZynthFinder 3성분 경로와 문헌 Ugi 4성분을 구별한다. Ugi 문헌 분리수율 69% (10.1039/D2RE00454B Scheme 5)와 기준 예측 66.09%는 조건이 다르다. 아마이드 환원의 위치 선택성도 논의한다. 치환의 FP·Graph 온도와 차이, 검증 MAE 및 R²를 포함하고 결론에서 문헌 및 SynthEx가 공통으로 지지하는 경로와 이유를 명시한다. JSON 외 내용 금지."""
    content='\n'.join([(root/'references'/p).read_text('utf-8-sig') for p in ('solar-report/SKILL.md','solar-organic-synthesis-report/SKILL.md')]+[json.dumps(load_facts(),ensure_ascii=False),task])
    (out/'input.txt').write_text(content,'utf8')
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda n:compare.run(n,content,out,True,paper=True),compare.NAMES))
    score_trial(out)

def score_trial(out):
    rows=[]
    for n in compare.NAMES:
        meta=json.loads((out/(n+'.meta.json')).read_text('utf-8-sig'))
        row=dict(harness=n,transport=meta['ok'],seconds=meta.get('seconds'),tokens=(meta.get('usage') or {}).get('total_tokens'),verified=meta.get('verified',False),input_sha256=meta['input_sha256'])
        try:
            raw=(out/(n+'.json')).read_text('utf8').strip()
            row['strict_json']=not raw.startswith('```')
            d=json.loads(re.sub(r'^```(?:json)?|```$','',raw).strip())
            fields='title introduction methods routes conditions yields discussion conclusion references'.split()
            body=' '.join(d[k] for k in fields)
            row['complete']=all(d[k].strip() for k in fields)
            row['coverage']={s:s in body for s in ['60.61','3.43','57.18','20.51','0.078','66.09','69','아마이드','치환','Ugi']}
            row['conclusion_terms']=all(k in d['conclusion'] for k in ['아마이드','치환','SynthEx','문헌'])
            row['wrong_label']='탈아세틸' in body
        except (ValueError,KeyError,TypeError,OSError):row['complete']=False
        rows.append(row)
    compare.save(out/'comparison.json',rows)
if __name__=='__main__':
    if sys.argv[1:]!=['--live']:raise SystemExit('Explicit --live required')
    (root.parent/'results/lidocaine').mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='harness-paper-',dir=root.parent/'results/lidocaine'))
    print(out,flush=True)
    trial(out)
