"""Production authoring and review only. Archived harness trials retain their original model."""
import json
from pathlib import Path

REPORT_TITLE = '리도카인 유리염기의 합성 경로 예측과 반응 조건·수율 분석'

PROFILE = Path(__file__).resolve().parents[2] / 'assets/solar-profile.json'
SETTINGS = json.loads(PROFILE.read_bytes())
MODEL = SETTINGS['model']
AUTHOR = SETTINGS['author']
EFFORT = SETTINGS['reasoning_effort']
if (MODEL, AUTHOR, EFFORT, SETTINGS['context'], SETTINGS['context_window'], SETTINGS['max_output']) != (
        'solar-mini-4-5-261203', 'Upstage Solar Mini 4.5', 'max', 'provider_maximum', '512K', '128K'):
    raise ValueError('Unsupported report profile. Solar Mini 4.5 MAX required.')


def request_body(messages):
    # The provider manages context. No truncation, arbitrary context field or smaller output ceiling.
    return dict(model=MODEL, messages=messages, reasoning_effort=EFFORT, temperature=0.15,
                response_format={'type':'json_object'})


def validate_config(config):
    if config['model'] != 'upstage/' + MODEL + '#max':
        raise ValueError('Expected Solar Mini 4.5 MAX in opencode.json')
    provider = config['providers']['upstage']
    if provider['settings'] != {'baseURL':'https://api.upstage.ai/v1'} or provider['env'] != ['UPSTAGE_API_KEY']:
        raise ValueError('Unexpected Upstage endpoint or credentials')
    model = provider['models'][MODEL]
    if (model.get('limit') != {'context':512*1024,'output':128*1024}
            or model['body'] != {'reasoning_effort': EFFORT}
            or model['variants'] != [{'id':'max','body':model['body']}]):
        raise ValueError('Check maximum context, output and reasoning settings')


def course_rules(*, labels=False):
    """Share the project rubric without forwarding host commands or recovery instructions."""
    guide = (PROFILE.parents[1] / 'SKILL.md').read_text(encoding='utf-8-sig')
    start = '## 경로 선정과 과학 모델 검토'
    visual = '## 원고·그림·인용과 가독성'
    end = '## 실패 복구와 제출 직전 확인'
    if any(guide.count(title) != 1 for title in (start, visual, end)):
        raise ValueError('Missing or duplicate course rubric heading in skill/SKILL.md')
    if not guide.index(start) < guide.index(visual) < guide.index(end):
        raise ValueError('Invalid course rubric order')
    return guide[guide.index(visual if labels else start):guide.index(end)].strip()
