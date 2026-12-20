"""Project-specific publication checks. Do not infer chemistry from word proximity."""
import re
from decimal import Decimal, InvalidOperation
from collections import Counter
from solar_profile import REPORT_TITLE
from korean_check import conclusion_review

from evidence_guard import POLICY, REFERENCES, EvidenceError, contract, load_facts, report_sections

# Structural numbers (citations, version strings, SN2, 2,6-dimethylaniline,
# figure numbers) are not reported measurements.
NUMBER = re.compile(
    r'(?<![a-zA-Z0-9.])(?P<num>[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
    r'(?:(?:[eE]|[×x]\s*10\^?)[+-]?\d+)?)(?!\d|\.\d)'
    r'(?P<unit>\s*(?:%[pP]?|°C|℃|°|도(?=\s*원뿔)|방향|Å|kcal|초|건|회|행|종|개|항목|토큰|[De](?![A-Za-z])))?')
SUPERSCRIPT = str.maketrans('⁻⁰¹²³⁴⁵⁶⁷⁸⁹−','-0123456789-')


def measurements(text):
    text=re.sub(r'\[[\d, ]+\]','',text)
    text=re.sub(r'(?<=\d)[–~](?=[+-]?\d)',' ',text)
    text=re.sub(r'(?<=\d)\s*[×x]\s*10\s*\^?\s*','e',text)
    text=re.sub(r'(?<=\d)-(?=\d)',' ',text)
    text=re.sub(r'\d+(?:\.\d+){2,}', ' ',text)
    text=re.sub(r'(?:Solar\s+(?:Mini|Pro)\s*|Gemini[- ]?)\d+(?:\.\d+)?','',text,flags=re.I)
    for m in NUMBER.finditer(text.translate(SUPERSCRIPT)):
        raw=m['num'].replace(',','')
        if not (m['unit'] or '.' in raw or 'e' in raw.lower()):
            continue
        yield m.group().strip(), Decimal(raw)


def evidence_values(packet):
    """Index the frozen result fields in evidence.json, never author text or citations."""
    def walk(value,path):
        if isinstance(value,dict):
            for k,v in value.items():
                if k not in ('versions','files','inputs','source','citations','citation',
                             'product_of_step_point_estimates_pct'):
                    yield from walk(v,path+'/'+k)
        elif isinstance(value,list):
            for i,v in enumerate(value):
                yield from walk(v,path+'/'+str(i))
        elif type(value) in (float,int) or (
                isinstance(value,str) and re.fullmatch(r'[+-]?\d+(?:\.\d+)?\*?',value)):
            yield Decimal(str(value).rstrip('*')),path
        elif isinstance(value,str) and (path.startswith(('/tables/', '/source_tables/')) or path.endswith(('/conditions','/scope'))):
            for _,number in measurements(value):
                yield number,path

    for key in ('paired','studies','evidence','tables','source_tables','drfp_changes_pp'):
        yield from walk(packet[key],'/'+key)

    tables=packet['tables']
    full=packet['source_tables']
    fp,graph=map(Decimal,(full['conditions'][2][2],full['conditions'][2][4]))
    bp=Decimal(str(packet['evidence']['epi']['diethylamine_bp_C']))
    yield fp-graph,'/source_tables/conditions/2/2 - /source_tables/conditions/2/4'
    yield fp-bp,'/source_tables/conditions/2/2 - /evidence/epi/diethylamine_bp_C'
    targets=packet['studies']['quant']['target_applicability']
    yield abs(Decimal(str(targets[1]['predicted_yield_pct']))-Decimal(str(targets[0]['predicted_yield_pct']))),(
        'abs(/studies/quant/target_applicability/1/predicted_yield_pct - /studies/quant/target_applicability/0/predicted_yield_pct)')
    for group in ('tables','source_tables'):
        for name,rows in packet[group].items():
            yield Decimal(len(rows)-1),f'rows(/{group}/{name})'
    alternatives=3*(len(full['alternative_candidates'])-1)
    yield Decimal(alternatives),'3 * rows(/source_tables/alternative_candidates)'
    yield Decimal(alternatives+len(tables['condition_candidates'])-1),'3 * rows(/source_tables/alternative_candidates) + rows(/tables/condition_candidates)'
    yield Decimal(4*3*len(targets)),'4 models * 3 candidates * count(/studies/quant/target_applicability)'
    ensemble=packet['studies']['ensemble']['results']
    yield (Decimal(str(ensemble['all_max_clearance_A']))-Decimal(str(ensemble['all_min_clearance_A'])),
           '/studies/ensemble/results/all_max_clearance_A - all_min_clearance_A')
    yield Decimal(95),'confidence level /paired/percentile95_pp'
    yield Decimal(1),'one run /evidence/harness_scope'


def matches(value, raw):
    if not value.is_finite() or not raw.is_finite():
        return False
    if value==raw:
        return True
    if value==0 or value.as_tuple().exponent>=0:
        return False
    try:
        return raw.quantize(value)==value
    except InvalidOperation:
        return False


# Restrict hard failures to unambiguous, previously observed inversions.
# Broader scientific judgments belong to the independent Solar review.
KNOWN_INVERSIONS = (
    (r'DRFP(?:의)?\s*검증\s*오차가\s*(?:작아|낮아)(?:서)?\s',
     '검증 MAE는 단계별 예측 차이보다 크다. 오차와 추정치 차이의 방향을 대조한다.'),
    (r'마지막에\s*아마이드.{0,18}만들려면[^.]{0,105}(?:chloroacetyl chloride|클로로아세틸 클로라이드)가\s*필요',
     '마지막 아마이드화에 쓰는 산 염화물은 2-(디에틸아미노)아세틸 클로라이드다. 두 전략의 반응식을 대조한다.'),
    (r'아마이드\s*질소는\s*카보닐\s*쪽으로\s*전자[를을]\s*끌어당',
     '아마이드 질소 비공유 전자쌍과 카보닐 π계의 비편재화를 설명한다.'),
    (r'Pi의?\s*치환에(?:는)?\s*앞\s*단계\s*값(?:이|을)?\s*대입',
     'W13 동일 스킬 검토에서 Pi는 치환 온도를 맞혔다. 다른 실험의 오류를 제외한다.'),
)


def body_checks(blocks, errors):
    citations={}
    for index,block in enumerate(blocks):
        if block['kind']!='paragraph':
            continue
        text=block['text']
        for group in re.findall(r'\[(\d+(?:\s*,\s*\d+)*)\]',text):
            for number in map(int,group.split(',')):
                citations.setdefault(number,[]).append(index)
        for pattern,message in KNOWN_INVERSIONS:
            if re.search(pattern,text,re.I):
                errors.append(f'blocks[{index}] {message}')
    expected=set(range(1,len(REFERENCES)+1))
    if expected-citations.keys():
        errors.append('본문 근거 문장에 누락된 문헌 번호를 붙인다. '+', '.join(
            f'[{n}] {REFERENCES[n-1][0][:45]}' for n in sorted(expected-citations.keys())))
    if citations.keys()-expected:
        errors.append('등록되지 않은 본문 인용 번호 '+str(sorted(citations.keys()-expected)))
    return {str(k):citations[k] for k in sorted(citations)}


def publication_checks(data, facts=None, labels=None):
    """Trace quantities to result fields. Solar separately checks attribution and meaning."""
    packet=contract(load_facts() if facts is None else facts)
    blocks=data['blocks']
    errors=[]
    if data['title'] != REPORT_TITLE:
        errors.append('title을 지정된 문구 그대로 사용한다. '+REPORT_TITLE)
    figures=[b['name'] for b in blocks if b['kind']=='figure']
    tables=[b for b in blocks if b['kind']=='table']
    if Counter(figures)!=Counter(POLICY['figures']):
        errors.append('그림 누락·중복·미등록. 필수 그림 '+', '.join(POLICY['figures']))
    if Counter(b['name'] for b in tables)!=Counter(packet['tables'].keys()):
        errors.append('본문용 표 7종만 각각 한 번 사용한다. '+', '.join(packet['tables']))
    for b in tables:
        if 'rows' in b and b['rows']!=packet['tables'].get(b['name']):
            errors.append('원자료와 표 불일치 '+b['name'])
    if data['refs']!=REFERENCES:
        errors.append('동봉된 참고문헌 배열을 그대로 사용한다.')
    try:
        sections=report_sections(blocks)
    except EvidenceError as error:
        errors.append(str(error))
    else:
        for name in ('summary','conclusion'):
            i,section=sections[name]
            if not re.search(r'아마이드.*?치환',section,re.S):
                errors.append(f'blocks[{i}] 경로 순서 누락. '+POLICY['priority'])
    closing=conclusion_review(blocks)
    if closing['summary_copy']:
        errors.append('결론이 요약과 같다. 대안 비교와 조건·수율·가산점 분석을 근거로 실험의 우선순위를 논증한다.')
    citations=body_checks(blocks,errors)
    inventory=list(evidence_values(packet))
    trace=[]
    fields=[('title',data['title']),('running',data['running'])]
    fields.extend((f'blocks[{i}]',b.get('text',b.get('caption',''))) for i,b in enumerate(blocks))
    for name,group in (labels or {}).items():
        fields.extend((f'labels4.{name}[{i}]',s) for i,s in enumerate(group))
    for where,text in fields:
        for token,val in measurements(text):
            candidates=sorted({path for raw,path in inventory if matches(val,raw)})
            if not candidates:
                errors.append(f'{where} 결과 파일에서 확인할 수 없는 수치 {token}. 원자료를 사용하거나 생략한다.')
            trace.append(dict(location=where,printed=token,candidates=candidates))
    if errors:
        raise EvidenceError('\n'.join(dict.fromkeys(errors)))
    return {'source':'evidence.json','conclusion_review':closing,'measurements':trace,'body_citations':citations,
            'section_starts':{name:start for name,(start,_) in sections.items()},'figures':figures,
            'tables':[t['name'] for t in tables],'priority':POLICY['priority']}
