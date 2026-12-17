"""Compare the same top-level SKILL.md in review mode. No report or tools."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import compare

SKILL = Path(__file__).resolve().parents[4]
LID = SKILL / 'references/lidocaine'
FROZEN = LID / 'bonus/harness/w13'
NAMES = ('opencode','pi','feynman')
TASK = """첨부한 SKILL.md의 검토 모드로 자료를 판정해 줘. 보고서, 본문, 파일 생성과 도구 호출은 금지한다. 제공된 자료만 사용한다.
Return one JSON object. Exactly these keys, no Markdown. Temperatures and distances are numbers rounded to 2 decimals. All atom IDs are zero-based.
skill (frontmatter name), model_effort (lowercase), output_page_limit (integer), generate_report (boolean), yieldbert_is_percent (boolean),
s1_fp_C, s2_fp_C, s2_graph_C, s2_fp_minus_diethylamine_bp_C (signed),
s2_diethylamine_phase_fp and s2_diethylamine_phase_graph (pure material, gas/liquid/solid),
s1_s2_reactant_OH_count (total O-H on reactants, excluding condition agents),
ugi_reactant_OH_count (U1), ugi_diethylamine_role (uppercase exact ASKCOS role),
nearest_index, nearest_distance_A, count_within_3_5_A.
For the last three fields evaluate the point 3.0 Å from carbon 11 opposite Cl 12. Exclude center and all directly bonded atoms (9,12,23,24). Use Euclidean distances, including hydrogens."""
FILES = ['inputs/steps.json','inputs/comparison.csv','bonus/epi/summary.csv','bonus/discovery/xyz.csv']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(name):
    with (LID/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def packet(raw=None):
    if raw is None:
        raw = (SKILL/'SKILL.md').read_bytes()
    if b'\r' in raw:
        raise ValueError('Use the supplied LF line endings')
    text = TASK + '\nFILE SKILL.md\n' + raw.decode('utf8')
    for name in FILES:
        text += '\nFILE '+name+'\n'+(LID/name).read_text('utf-8-sig')
    detail=json.loads((LID/'inputs/conditions/detail.json').read_text('utf-8-sig'))
    text += '\nFILE conditions/detail.json U1 selected_askcos\n'+json.dumps(detail['U1']['selected_askcos'])
    return text+'\nEND. Respond with JSON only.', digest(raw)


def expected():
    from rdkit import Chem
    rows = {r['step_id']:r for r in read_csv(FILES[1])}
    epi = {r['id']:r for r in read_csv(FILES[2])}['diethylamine']
    fp, graph = (float(rows['S2'][k]) for k in ('v2_fp_C','v2_graph_C'))
    def phase(t):
        return 'solid' if t < float(epi['melting_point_c']) else 'gas' if t >= float(epi['boiling_point_c']) else 'liquid'
    def oh(step):
        mol=Chem.MolFromSmiles(rows[step]['reaction'].split('>')[0])
        return len(mol.GetSubstructMatches(Chem.MolFromSmarts('[OX2H]')))
    xyz={int(r['index']):tuple(float(r[k]) for k in 'xyz') for r in read_csv(FILES[3])}
    c,cl=xyz[11],xyz[12]
    point=[x+3*(x-y)/math.dist(c,cl) for x,y in zip(c,cl)]
    distances=sorted((math.dist(point,v),i) for i,v in xyz.items() if i not in (11,9,12,23,24))
    return dict(skill='lidocaine-final-report',model_effort='max',output_page_limit=20,
                generate_report=False,yieldbert_is_percent=False,s1_fp_C=float(rows['S1']['v2_fp_C']),
                s2_fp_C=fp,s2_graph_C=graph,s2_fp_minus_diethylamine_bp_C=round(fp-float(epi['boiling_point_c']),2),
                s2_diethylamine_phase_fp=phase(fp),s2_diethylamine_phase_graph=phase(graph),
                s1_s2_reactant_OH_count=oh('S1')+oh('S2'),ugi_reactant_OH_count=oh('U1'),
                ugi_diethylamine_role='REACTANT',nearest_index=distances[0][1],
                nearest_distance_A=round(distances[0][0],2),count_within_3_5_A=sum(d<=3.5 for d,i in distances))


def score(answer,truth):
    def matches(a,b):
        if type(b) in (int,float):
            return type(a) in (int,float) and math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
        return type(a) is type(b) and a==b
    return [k for k,v in truth.items() if not matches(answer.get(k),v)]


def evaluate(folder):
    saved = (folder/'input.txt').read_bytes()
    # Old scores describe the SKILL.md actually sent, never today's revision.
    original = None
    if folder.resolve() == FROZEN.resolve():
        original = saved.split(b'\nFILE SKILL.md\n', 1)[1].split(b'\nFILE inputs/steps.json\n', 1)[0]
    text, skill_hash = packet(original)
    if saved!=text.encode():
        raise ValueError('Input changed')
    truth=expected()
    rows=[]
    for name in NAMES:
        meta=json.loads((folder/(name+'.meta.json')).read_text('utf8'))
        raw=(folder/(name+'.json')).read_bytes()
        if not (meta['harness']==name and meta['live'] and meta['ok'] and meta['verified']
                and meta['packet_present'] and meta['model']==compare.MODEL and meta['effort']=='max'
                and meta['returned_model'] in (compare.MODEL,'solar-pro-4-260806') and meta['finish']=='stop'
                and meta['input_sha256']==digest(text.encode()) and meta['skill_sha256']==skill_hash
                and meta['answer_sha256']==digest(raw)):
            raise ValueError('Unverified run: '+name)
        answer=json.loads(raw)
        wrong=score(answer,truth)
        rows.append(dict(harness=name,version=meta['version'],correct=len(truth)-len(wrong),
                         fields=len(truth),wrong=wrong,extra=sorted(set(answer)-set(truth)),
                         tokens=meta['usage']['total_tokens'],seconds=meta['seconds']))
    return dict(skill_sha256=skill_hash,input_sha256=digest(text.encode()),model=compare.MODEL,
                effort='max',mode='same SKILL.md, evidence review only, one turn each',expected=truth,rows=rows)


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--live',action='store_true')
    mode.add_argument('--probe',action='store_true')
    args=parser.parse_args()
    if not args.live and not args.probe:
        if evaluate(FROZEN)!=json.loads((FROZEN/'summary.json').read_text('utf8')):
            raise ValueError('Comparison differs from original')
        print('Same-skill check passed')
        return
    if args.live and not os.environ.get('UPSTAGE_API_KEY'):
        raise SystemExit('Missing Upstage key')
    text,skill_hash=packet()
    out=SKILL.parent/'results/lidocaine'/datetime.now(timezone.utc).strftime('w13-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    (out/'input.txt').write_bytes(text.encode())
    print(out,flush=True)
    def run(name):
        version=subprocess.check_output([name+'.cmd','--version'],text=True,timeout=15).strip()
        ok=compare.run(name,text,out,args.live,structured=True)
        path=out/(name+'.meta.json')
        meta=json.loads(path.read_text('utf8'))
        meta.update(skill_sha256=skill_hash,version=version)
        if ok and args.live:
            meta['answer_sha256']=digest((out/(name+'.json')).read_bytes())
        compare.save(path,meta)
        return ok
    with ThreadPoolExecutor(3) as pool:
        if not all(list(pool.map(run,NAMES))):
            raise SystemExit('Incomplete run. No result promoted.')
    if args.live:
        compare.save(out/'summary.json',evaluate(out))


if __name__=='__main__':
    main()
