"""Offline tests only. Synthetic strings, no network or DOCX output."""
import json
import io
from contextlib import redirect_stdout
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

from korean_check import PANELS, print_check, style_notes, validate, verified
from solar_profile import MODEL, course_rules

SCRIPT = Path(__file__).with_name('solar_draft.py')


class WordingTests(unittest.TestCase):
    def test_forbidden(self):
        for value in ('(S1)', 'A5의', 'U1', '재고 해결', '정성적 투영', '한국어 기말 보고서',
                      '유의미한 결과', '파롯 모델',
                      '사용자 대화나 프롬프트는 보고서에 싣지 않는다.',
                      '검증 규칙을 원고에 설명한다.', '캡션에서 *는 추정값이라고 밝힌다.'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                print_check({'blocks':[{'rows':[['항목',value]]}]})

    def test_preserve_scientific_wording(self):
        print_check({'text':'ASKCOS와 Parrot의 추천 용매가 달랐다. 실험 수율을 뜻하지 않는다. 원인은 미확인 상태다. CYP3A4'})
        validate('labels4',{k:['그림 제목']+['Yield-BERT']*(n-1) for k,n in PANELS.items()})

    def test_decimal_sentences_and_short_paragraphs(self):
        from korean_check import _SENTENCE
        self.assertEqual(len(_SENTENCE.findall('오차는 20.51%p다. 예측 차이는 3.86%p다.')),2)
        notes=style_notes({'blocks':[dict(kind='paragraph',text='가'*241)]})
        self.assertTrue(any('긴 본문 문단' in note for note in notes))

    def test_style_notes_are_advisory_and_targeted(self):
        limitations=' '.join(f'분석 {i}의 범위에는 해당하지 않는다.' for i in range(8))
        long_sentence='이 문장은 관찰값과 방법과 여러 해석을 한꺼번에 연결하므로 읽는 사람이 결과와 판단을 구별하기 어렵고, 각 근거가 어떤 결론을 지지하는지 다시 찾아야 하며, 비교의 핵심도 문장 끝까지 드러나지 않아 두 문장 이상으로 나누는 편이 좋다.'
        manuscript={'blocks':[
            {'kind':'paragraph','text':limitations+' '+long_sentence},
            *[{'kind':'figure','caption':f'그림 {i}. 조건을 보여 준다.'} for i in range(1,8)],
        ]}
        print_check(manuscript)  # Repetitive caveats are editing advice, not factual rejection.
        notes=style_notes(manuscript)
        self.assertTrue(any('부정형 한계 종결' in note for note in notes))
        self.assertTrue(any('긴 문장' in note for note in notes))
        self.assertTrue(any('캡션 종결' in note for note in notes))
        self.assertEqual(style_notes({'blocks':[{'kind':'paragraph','text':'두 조건의 온도 차이가 경로 선택에 영향을 주었다.'}]}),[])

    def test_scope_and_section_notes_are_advisory(self):
        note="이 값은 반응 장벽이나 수율을 뜻하지 않는다."
        paragraph=dict(kind='paragraph',text=note)
        fig=dict(kind='figure',name='distance',caption=note)
        heading=dict(kind='heading',id='other',text='별도 분석')
        self.assertEqual(style_notes(dict(blocks=[heading,paragraph,heading,fig])),[])
        self.assertTrue(any('같은 한계형' in n for n in style_notes(dict(blocks=[heading,paragraph,fig]))))
        for name,text in [('domain','Morgan과 DRFP 오차'),('literature_yield','검증 MAE'),
                          ('properties','PM7 부분전하 [11]'),('distance','Discovery Studio [6]'),
                          ('ensemble','MMFF94 원뿔 [9, 10]'),('yields','DRFP 결과 [8, 9]')]:
            self.assertTrue(style_notes(dict(blocks=[dict(kind='figure',name=name,caption=text)])))
        self.assertFalse(style_notes(dict(blocks=[None,dict(kind='paragraph',
            text='PM6 O–H pKa [11]와 PM7 부분전하. Yield-BERT [8]와 DRFP [9, 10].')])))

    def test_display_numbers_are_layout_metadata(self):
        from korean_check import caption_text
        from test_evidence_guard import sample
        a=sample()
        b=next(b for b in a['blocks'] if b['kind']=='figure')
        b['caption']='그림 10. 구조 비교'
        validate('manuscript',a)
        self.assertEqual(caption_text(b,1),'그림 1. 구조 비교')
        self.assertEqual(b['caption'],'그림 10. 구조 비교')
        a['blocks'][3]['text']+=' 그림 1에서 확인한다.'
        with self.assertRaisesRegex(ValueError,'blocks'):
            validate('manuscript',a)
        for label in ('표 1. 구조 비교','그림 1.','그림 1. 그림 2. 중복'):
            with self.assertRaises(ValueError):
                caption_text(dict(b,caption=label),1)

    def test_verified_rejects_previous_author_model(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)
            value={'x':'한국어'}
            request={'model':'solar-pro4-260806','reasoning_effort':'max'}
            response={'model':'solar-pro4-260806','reasoning_verified':True,
                      'choices':[{'finish_reason':'stop','message':{'content':json.dumps(value)}}]}
            (out/'audit.json').write_text(json.dumps(value),encoding='utf8')
            (out/'audit.request.json').write_text(json.dumps(request),encoding='utf8')
            (out/'audit.response.json').write_text(json.dumps(response),encoding='utf8')
            with self.assertRaisesRegex(ValueError,'Solar Mini 4.5'):
                verified(out,'audit')

    def test_first_request_and_recovery(self):
        labels={'target':['표적','아마이드','아민'],'route':['경로','아마이드','치환','Ugi'],
                'alternatives':['대안','세 성분','에스터','브로민','환원'],
                'conditions':['비교','온도','추천 조건 성분'],
                'yields':['예측','수율','관측'],'access':['접근','측면','반대','염소'],
                'properties':['물성','녹는점','전하']}
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,UPSTAGE_API_KEY='offline-no-key'), \
                patch('requests.post') as post:
            def reply(value):
                item={'finish_reason':'stop','message':{'reasoning':'test','content':json.dumps(value)}}
                return Mock(ok=True,json=lambda:dict(model=MODEL,choices=[item],
                                                      usage={'total_tokens':0},id='test'))
            def invoke(stage):
                with redirect_stdout(io.StringIO()), patch.object(sys,'argv',[str(SCRIPT),folder,stage]):
                    runpy.run_path(str(SCRIPT))
            post.return_value=reply(labels)
            invoke('labels4')
            from test_evidence_guard import sample
            from evidence_guard import CHECKS, image_record, verify_audit
            out=Path(folder)
            from draft_figures import render_all
            render_all(out)
            record=image_record(out)
            self.assertEqual(len(record['figures']),13)
            self.assertEqual(set(record['figures']),set(record['print_layout']))
            for spec in record['print_layout'].values():
                self.assertEqual((spec['width_cm'],spec['title_pt']),(17,11))
                self.assertTrue(all(8 <= x < 11 for x in spec['body_pt']))
            good=sample()
            from typeset import compose
            from layout_review import check_print_sizes
            from docx.shared import Cm, Pt
            document=compose(out,good,{})
            errors=[]
            self.assertEqual(len(check_print_sizes(document,record,errors)),13)
            self.assertEqual(errors,[])
            document.inline_shapes[0].width=Cm(15)
            next(p for p in document.paragraphs if p.style.name=="Caption").runs[0].font.size=Pt(9)
            check_print_sizes(document,record,errors)
            self.assertTrue(any('인쇄 크기' in x for x in errors))
            self.assertTrue(any('그림 캡션' in x for x in errors))
            failure=sample()
            failure['blocks'][3]['text']+=' 오차 차이 중앙값은 0.266%p다.'
            negative=dict(checks=dict(numbers=False,conclusion=True),issues=['blocks[3] 0.266%p는 DRFP MAE에서 Morgan MAE를 뺀 값이다.'])
            passed=dict(checks={k:True for k in CHECKS},issues=[])
            post.side_effect=[reply(failure),reply(negative),reply(good),reply(passed)]
            invoke('manuscript')
            self.assertEqual(verified(out,'manuscript'),good)
            verify_audit(out,good)
            from evidence_guard import EvidenceError
            source_path=out/'visual_sources.json'
            original=source_path.read_bytes()
            index=json.loads(original)
            order=index['display_order']
            self.assertEqual([src['caption'] for src in order],
                             [p.text for p in document.paragraphs if p.style.name=='Caption'])
            for kind,total in [('figure',13),('table',7)]:
                entries=[s for s in order if s['kind']==kind]
                self.assertEqual([src['number'] for src in entries],list(range(1,total+1)))
                self.assertEqual([src['name'] for src in entries],
                                 [b['name'] for b in good['blocks'] if b['kind']==kind])
            from layout_review import check_visual_order
            rows=json.loads((out/'evidence.json').read_bytes())['tables']
            sizes=check_print_sizes(document,record,[])
            issues=[]
            check_visual_order(document,sizes,order,rows,issues)
            self.assertEqual(issues,[])
            document.tables[0].cell(1,1).text='changed'
            check_visual_order(document,dict(reversed(list(sizes.items()))),order,rows,issues)
            self.assertTrue(any('그림 순서' in issue for issue in issues))
            self.assertTrue(any('셀 또는 순서' in issue for issue in issues))
            order[0]['sources']=[]
            source_path.write_text(json.dumps(index),encoding='utf-8')
            with self.assertRaisesRegex(EvidenceError,'근거 목록 불일치'):
                verify_audit(out,good)
            source_path.write_bytes(original)
            self.assertEqual(post.call_count,5)
            self.assertTrue((out/'result_checks.json').is_file())
            calls=[c.kwargs['json']['messages'] for c in post.call_args_list]
            self.assertIn(course_rules(labels=True),calls[0][-1]['content'])
            initial=calls[1][-1]['content'].split('END OF SOURCES\n',1)[1]
            for i in (1,3):
                self.assertIn(course_rules(),calls[i][-1]['content'])
                self.assertIn(initial,calls[i][-1]['content'])
                self.assertIn('생성물 군집 재표본추출',calls[i][-1]['content'])
                prompt=calls[i][-1]['content']
                self.assertIn('본문 표 7종',prompt)
                for term in ('그림·표 통합 근거 목록','scatter_band','2-(디에틸아미노)아세틸',
                             '240자','Parrot [7]','Ugi O–H','체류 66분','큰 검증 오차',
                             '실험 판단을 위한 결론','5~7개 별도 paragraph','판단을 바꿀 관찰'):
                    self.assertIn(term,prompt)
                self.assertNotIn('Pi는 치환에 앞 단계 값 대입',prompt)
                self.assertIn('11pt로 고정',prompt)
                self.assertNotIn('다음 10개 표',prompt)
                self.assertNotIn('거리 표의 수소',prompt)
                packet,_=json.JSONDecoder().raw_decode(prompt.split('확정 표·참고문헌 URL·검증 자료\n',1)[1])
                self.assertEqual(set(packet['tables']),{'electron_flow','condition_candidates',
                    'yields','model_settings','harness','phase','acid_base'})
                self.assertTrue({'conditions','alternative_candidates','neighbors'}<=packet['source_tables'].keys())
            for i in (1,2,3,4):
                prompt=calls[i][-1]['content']
                for field in ('figure_evidence','table_evidence','execution_origin','failure_review'):
                    self.assertIn(field,prompt)
                self.assertIn('title_pt',prompt)
                for spec in record['print_layout'].values():
                    self.assertIn(spec['title'],prompt)
            for i in (2,4):
                self.assertNotIn(course_rules(),calls[i][0]['content'])
                self.assertNotIn('우선 교정할 위치',calls[i][-1]['content'])
            for pair in calls:
                for term in ('--generate','--resume','UPSTAGE_API_KEY','offline-no-key'):
                    self.assertNotIn(term,str(pair))
            correction=post.call_args_list[3].kwargs['json']['messages'][-1]['content']
            self.assertIn('우선 교정할 위치와 근거',correction)
            self.assertIn('DRFP MAE에서 Morgan MAE',correction)
            self.assertIn('번호 없이',correction)
            self.assertNotIn('캡션은 그림 1., 표 1. 형식으로 시작한다',str(post.call_args_list))
            with self.assertRaises(ValueError):
                verify_audit(out,dict(good,title='다른 초안'))
            (out/'figures/route.png').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                verify_audit(out,good)
            for call in post.call_args_list:
                req=call.kwargs['json']
                self.assertEqual((req['model'],req['reasoning_effort']),(MODEL,'max'))
                content=req['messages'][-1]['content']
                if 'END OF SOURCES' not in content:
                    self.assertIn('독립 학술 심사',content)
                    continue
                self.assertNotIn('It did not make an independent Gemini planning prediction',content)
                prompt=content.split('END OF SOURCES')[-1]
                for marker in ['정성적 투영','S1','영어 원어','한계는 해당 결과','표의 셀']:
                    self.assertIn(marker,prompt)


if __name__=='__main__':
    unittest.main()
