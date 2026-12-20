"""Validate visible Korean and report model identity at the Solar boundary."""
import re,json
from solar_profile import MODEL

PANELS = dict(target=3,route=4,alternatives=5,conditions=3,yields=3,access=4,properties=3)

EXTRA_FIGURES = {'distance':'bonus/discovery/distance.png','paired':'holdout/paired.png','extended':'ensemble/extended.png','domain':'quant/domain.png','literature_yield':'quant/literature_yield.png',
                 'mechanism':'chemistry/mechanism.png','ensemble':'ensemble/ensemble.png','stock':'stock/stock.png'}

def original_response(out,stage):
    def read(suffix):
        return json.loads((out/(stage+suffix+'.json')).read_text('utf-8-sig'))
    raw,req=read('.response'),read('.request')
    if req.get('model')!=MODEL or raw.get('model')!=MODEL:
        raise ValueError('Upstage Solar Mini 4.5 required')
    if req.get('reasoning_effort')!='max' or raw.get('reasoning_verified') is not True:
        raise ValueError('Verified max reasoning required')
    choice=raw['choices'][0]
    data=json.loads(choice['message']['content'])
    if choice.get('finish_reason')!='stop' or data!=read(''):
        raise ValueError('Incomplete or edited response: '+stage)
    return data


def verified(out,stage):
    data=original_response(out,stage)
    if stage!='audit':
        validate(stage,data)
    return data

def korean(value):
    if not isinstance(value,str) or not re.search('[가-힣]',value):
        raise ValueError('Korean text required: '+str(value)[:50])

_NUMBER=re.compile(r'^(그림|표)\s*(\d+)\s*[.:：](?!\d)\s*')


def caption_text(block,number,referenced=False):
    """Render only the sequence marker. Do not mutate the signed Solar response."""
    tag='그림' if block['kind']=='figure' else '표'
    text=block['caption'].strip()
    match=_NUMBER.match(text)
    if match:
        if match[1]!=tag:
            raise ValueError(f'{tag} 캡션 종류 오류. 번호와 접두어를 생략한다.')
        if referenced and int(match[2])!=number:
            raise ValueError(f'{tag} {match[2]}의 실제 위치는 {tag} {number}. 본문 참조와 일치하도록 재작성한다.')
        text=text[match.end():].strip()
    if not text or re.match(r'^(?:그림|표)\s*\d+',text):
        raise ValueError(f'{tag} {number} 캡션에 번호 없이 설명만 한 번 작성한다.')
    return f'{tag} {number}. {text}'


def validate(stage,data):
    if stage=='labels4':
        for key,n in PANELS.items():
            if not isinstance(data[key],list) or len(data[key])!=n:
                raise ValueError(key)
            for label in data[key]:
                label_text(label)
        print_check(data)
        return
    if stage!='manuscript':
        raise ValueError(stage)
    for key in ('title','running','refheading'):
        korean(data[key])
    ids=set()
    counts={'figure':0,'table':0}
    visible=[]
    references=set()
    for b in data['blocks']:
        text=b.get('text','')+' '+_NUMBER.sub('',b.get('caption','').strip())
        references.update(re.findall(r'(?<![가-힣])(그림|표)\s*\d+',text))
    for index,b in enumerate(data['blocks']):
        kind=b['kind']
        visible.append({k:v for k,v in b.items() if k not in ('id','kind','name')})
        if kind in ('heading','paragraph'):
            (korean if kind=='paragraph' else label_text)(b['text'])
            if kind=='heading':
                if not isinstance(b['id'],str) or not b['id'].strip() or b['id'] in ids:
                    raise ValueError('Invalid heading ID')
                ids.add(b['id'])
        elif kind in counts:
            counts[kind]+=1
            prefix='그림' if kind=='figure' else '표'
            try:
                caption_text(b,counts[kind],prefix in references)
            except ValueError as exc:
                raise ValueError(f'blocks[{index}].caption {exc}') from exc
            if kind=='figure':
                if b['name'] not in PANELS.keys() | EXTRA_FIGURES.keys():
                    raise ValueError('Unknown figure')
            else:
                if 'rows' not in b:
                    if not b.get('name'):
                        raise ValueError('Missing table name')
                    continue  # Evidence guard resolves and verifies named references.
                rows=b['rows']
                if not rows or not rows[0] or any(not isinstance(row,list) or len(row)!=len(rows[0]) or not all(isinstance(v,str) for v in row) for row in rows):
                    raise ValueError('Invalid table')
                for v in rows[0]:
                    label_text(v)
        else:
            raise ValueError(kind)
    if not any(b['kind']=='paragraph' for b in data['blocks']):
        raise ValueError('Missing body')
    for label,url in data['refs']:
        if not label or not re.fullmatch(r'https://\S+',url):
            raise ValueError('Invalid reference')
    for group in re.findall(r'\[([0-9, ]+)\]',str(visible)):
        if not all(1<=int(i)<=len(data['refs']) for i in group.split(',')):
            raise ValueError('Invalid citation')
    # Word choice is advisory. Publication checks operate on quantities and conclusions.


def label_text(value):
    if not isinstance(value,str) or not re.search('[가-힣A-Za-z]',value):
        raise ValueError('A Korean label or original term is required')


class WordingError(ValueError):
    """An authoring defect that Solar can address in a fresh response."""


RULES = {
    '내부 코드': r'(?<![A-Za-z0-9])(?:S[12]|U1|A[1-5])(?![A-Za-z0-9])',
    '작업 문구': (r'한국어 기말 보고서|nonempty|skill/|마크다운 울타리|&#x20;|generate_report'
              r'|과거\s*16항목[^.]{0,18}섞지\s*않는다|사용자\s*(?:대화|프롬프트)[^.!?。\n]{0,35}(?:싣지|포함하지)\s*않는다'
              r'|검증\s*규칙을?\s*(?:원고|본문|보고서)에|작업\s*지시(?:문)?을?\s*(?:원고|본문|보고서)에'
              r'|캡션에서\s*\*[^.!?。\n]{0,35}밝힌다'),
    '모호한 표현': r'재고 해결|정성적 투영|수출한 경로|경로를? 수출|보유 외|세 가지 변종|가용 판정|몇\s*%p|클로로아세트일|유의미한 결과|일정 수준의 성과|어느 정도의 가능성',
    '영어 원어': r'파롯\s*모델|파로트\s*모델|아이진스파인더|일드[ -]?버트|디스커버리 스튜디오',
}

_LIMIT_ENDING = re.compile(
    r'(?:아니다|않는다|없다|못한다|불가능하다|의미하지 않는다|입증하지 않는다|'
    r'검증하지 않는다|단정하지 않는다)\s*[.!?。]?$'
)
_GENERIC_CAPTION_ENDING = re.compile(r'(?:보여\s*준다|정리한다|표시한다)\s*[.!?。]?$')
_SENTENCE = re.compile(r'.+?(?:[.!?。](?=\s|$)|$)',re.M)


def _manuscript_parts(manuscript):
    """Return visible prose and captions without changing the signed response."""
    paragraphs=[]
    captions=[]
    for block in manuscript.get('blocks',[]):
        if not isinstance(block,dict):
            continue
        if block.get('kind')=='paragraph' and isinstance(block.get('text'),str):
            paragraphs.append(block['text'].strip())
        elif block.get('kind') in ('figure','table') and isinstance(block.get('caption'),str):
            captions.append(_NUMBER.sub('',block['caption'].strip()).strip())
    return paragraphs,captions


def figure_notes(manuscript):
    """Flag likely scope errors for review. Never reject a draft by keyword."""
    notes=[]
    scopes={
        'domain':(r'Morgan|모건|두\s*지문','DRFP와 중앙값 기준, 학습 유사도 구간을 비교한다.'),
        'literature_yield':(r'검증\s*(?:오차|MAE)|부트스트랩','문헌 전체 수율과 단계별 추정치를 구별한다.'),
        'alternatives':(r'다섯\s*(?:개|가지|경로)|5\s*(?:개|종)','표시한 대안은 네 가지다.'),
        'distance':(r'질소(?:까지|와의)\s*거리|질소\s*위치','거리는 C–Cl 반대쪽 가상점에서 잰다.'),
    }
    for i, block in enumerate(manuscript.get('blocks',[])):
        if not isinstance(block,dict) or block.get('kind') not in ('paragraph','figure','table'):
            continue
        text=block.get('caption') if block.get('kind')!='paragraph' else block.get('text')
        if not isinstance(text,str):
            continue
        if block.get('kind')=='figure' and block.get('name') in scopes:
            expr,advice=scopes[block['name']]
            if re.search(expr,text,re.I):
                notes.append(f'blocks[{i}] 캡션 범위 확인. '+advice)
        for sentence in re.split(r'(?<=[.!?。])\s+',text):
            refs={int(n) for group in re.findall(r'\[([\d, ]+)\]',sentence) for n in re.findall(r'\d+',group)}
            for ref,topic,supported,source in (
                (6,r'Discovery Studio|가상\s*접근점|EPI Suite',r'ASKCOS|\bFP|Graph|예측\s*온도','ASKCOS'),
                (8,r'DRFP|ExtraTrees',r'BERT','Yield-BERT'),
                (11,r'PM7',r'PM6|pKa|O[–-]H','PM6 O–H pKa'),
                (9,r'포스필드|MMFF|콘포머|원뿔',r'DRFP|지문','DRFP'),
                (10,r'포스필드|MMFF|콘포머|원뿔',r'DRFP|지문','DRFP')):
                if ref in refs and re.search(topic,sentence,re.I) and not re.search(supported,sentence,re.I):
                    notes.append(f'blocks[{i}] 인용 [{ref}]의 근거 범위는 {source}다. 자체 계산과 구별한다.')
    return list(dict.fromkeys(notes))


def conclusion_review(blocks):
    """Only literal copies are deterministic. Solar evaluates the scientific argument."""
    parts={'summary':[], 'conclusion':[]}
    section=None
    for b in blocks:
        if not isinstance(b,dict):
            continue
        if b.get('kind')=='heading':
            section=b.get('id')
        elif section in parts and b.get('kind')=='paragraph' and isinstance(b.get('text'),str):
            parts[section].append(b['text'].strip())
    summary=' '.join(parts['summary'])
    paragraphs=parts['conclusion']
    text=' '.join(paragraphs)
    def clean(value):
        return re.sub(r'\[[\d, ]+\]|[\s.!?。]+','',value)
    copied=bool(clean(summary)) and clean(summary)==clean(text)
    notes=[]
    if text:
        if len(paragraphs)<5 or len(text)<800:
            notes.append('결론에서 요약에 없던 비교 근거와 실험 판단을 살핀다. 5~7개 짧은 문단, 약 800~1,200자를 권장한다.')
        if any(clean(p) in clean(summary) for p in paragraphs if len(clean(p))>35):
            notes.append('요약의 문단을 반복하지 말고 판단을 바꾼 근거를 쓴다.')
        if not re.search(r'\[\d+(?:\s*,\s*\d+)*\]',text):
            notes.append('결론에서 경로·문헌 수율의 해당 출처를 문장에 인용한다.')
        if not re.search(r'확인|검증|측정|비교할|평가할|관찰|재검토',paragraphs[-1]):
            notes.append('결론 마지막에 후속 실험의 우선 검증 대상과 판단을 바꿀 관찰을 명시한다.')
    return dict(paragraphs=len(paragraphs),characters=len(text),summary_copy=copied,notes=notes)


def style_notes(manuscript):
    """Return non-blocking editing advice for readability and repetitive caveats.

    Scientific qualifications remain valid prose.  These notes only identify
    concentration and repetition for Solar's next editing pass, and therefore
    are deliberately kept out of :func:`validate` and :func:`print_check`.
    """
    paragraphs,captions=_manuscript_parts(manuscript)
    notes=conclusion_review(manuscript.get('blocks',[]))['notes']+figure_notes(manuscript)
    long_paragraphs=[i+1 for i,text in enumerate(paragraphs) if len(text)>240]
    if long_paragraphs:
        notes.append('긴 본문 문단을 논점 전환에서 나눈다: '+', '.join(map(str,long_paragraphs)))
    if (any(b.get('id')=='methods' for b in manuscript.get('blocks',[]) if isinstance(b,dict))
            and not any('그림·표 통합 근거 목록' in text for text in paragraphs)):
        notes.append('연구 방법에 과목 스킬의 그림·표 통합 근거 목록을 한 문장으로 안내한다.')
    long_sentences=[]
    negative_endings=[]
    for paragraph_no,text in enumerate(paragraphs,1):
        for sentence_no,sentence in enumerate(_SENTENCE.findall(text),1):
            sentence=sentence.strip()
            if len(sentence)>115:
                long_sentences.append(f'{paragraph_no}-{sentence_no}')
            if _LIMIT_ENDING.search(sentence):
                negative_endings.append(f'{paragraph_no}-{sentence_no}')
    if long_sentences:
        notes.append('긴 문장을 원인·관찰·판단 단위로 다듬는다: '+', '.join(long_sentences[:12]))
    if len(negative_endings)>7:
        notes.append(
            f'부정형 한계 종결이 {len(negative_endings)}회 반복된다. 한계는 관련 결과에서 한 번만 밝히고 '
            '나머지는 관찰 범위와 선택에 미친 영향으로 통합한다.'
        )
    generic=[i+1 for i,text in enumerate(captions) if _GENERIC_CAPTION_ENDING.search(text)]
    if len(generic)>6:
        notes.append(
            f'일반적인 캡션 종결이 {len(generic)}회 반복된다. 비교 대상, 방향 또는 핵심 차이를 캡션에 직접 쓴다.'
        )
    sections=[[]]
    for block in manuscript.get('blocks',[]):
        if not isinstance(block,dict):
            continue
        if block.get('kind')=='heading':
            sections.append([])
        if block.get('kind') in ('paragraph','figure','table'):
            text=block.get('text',block.get('caption',''))
            if isinstance(text,str):
                sections[-1].extend(re.split(r'(?<=[.!?。])\s+',text))
    for label,expr in {
            '반응 장벽·수율 한계':r'반응\s*장벽[^.!?\n]{0,20}수율|수율[^.!?\n]{0,20}반응\s*장벽',
            '순물질과 혼합물 한계':r'(?:실제\s*)?혼합물\s*상태[^.!?\n]{0,30}(?:뜻하지|확정하지|단정하지|아니)',
            '구조 일치와 실험 성공 한계':r'(?:구조|경로)[^.!?\n]{0,30}일치[^.!?\n]{0,35}(?:실험\s*성공|선택성)[^.!?\n]{0,25}(?:뜻하지|보장하지|아니)',
        }.items():
        for index,sentences in enumerate(sections):
            hits=sum(bool(re.search(expr,s,re.I)) for s in sentences)
            if hits>1:
                notes.append(f'{index}절 같은 한계형 서술 반복 {label} {hits}회. 절 본문 한 곳에서 설명한다.')
    return notes


def author_check():
    return """최우선 자동 검사 규칙. 출력 전에 제목, 본문, 괄호, 인용 주변, 표의 셀, 그림 제목과 패널명, 캡션을 스스로 검사하고 위반을 직접 고친 최종 JSON만 반환한다.
자료 속 S1, S2, U1, A1~A5는 실제 반응명으로 풀어 쓰고 괄호에도 병기하지 않는다. 아래 패턴은 검사 규칙이며 원고에 옮기지 않는다.
한계는 해당 결과의 해석 범위를 바꾸는 곳에서 한 번만 쓴다. ‘아니다’, ‘않는다’, ‘없다’로 끝나는 문장을 연달아 열거하지 말고 실제 비교 대상, 측정값, 오차가 판단에 미친 영향과 누락된 근거를 구체적으로 연결한다. 불확실성과 실패 사실은 보존한다.
영어 원어가 공식 명칭인 모델·도구·알고리즘·데이터셋·전문용어는 대소문자와 기호까지 원문 그대로 쓴다. 전문용어와 모델명은 첫 등장에도 역할 설명을 생략할 수 있다. 설명 없이 모호한 평가를 내리지 않는다.
한 문단에는 하나의 중심 판단을 둔다. 논점이 경로·조건·수율·가산점 분석 사이에서 바뀌면 문단을 나누고 긴 문장은 관찰과 판단으로 분리한다. 캡션은 ‘보여 준다’의 반복 대신 독자가 비교할 대상과 핵심 차이를 짧게 적는다.
검사 규칙, 작성 지시, 사용자 대화와 프롬프트를 원고에 설명하지 않는다.
""" + '\n'.join(f'{name} 금지 패턴 {pattern}' for name,pattern in RULES.items())


def strings(value):
    if isinstance(value,str):
        yield value
    elif isinstance(value,(list,dict)):
        for item in (value.values() if isinstance(value,dict) else value):
            yield from strings(item)


def print_check(data):
    problems=set()
    for key,value in data.items():
        for i,part in enumerate(value if isinstance(value,list) else [value]):
            for text in strings(part):
                for name,pattern in RULES.items():
                    for match in re.finditer(pattern,text):
                        problems.add(f'{key}[{i}] / {name} / {match.group()[:80]}')
    if problems:
        raise WordingError('\n'.join(sorted(problems)))
