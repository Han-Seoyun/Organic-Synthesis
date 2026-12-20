"""Offline regression tests. Fragments are test vectors, never a source for Solar."""
import copy
from pathlib import Path
import unittest

from evidence_guard import (REFERENCES, URLS, CHECKS, EvidenceError, load_facts,
                            validate_manuscript, check_review, check_claims)


def sample():
    facts=load_facts()
    blocks=[
        dict(kind='heading',id='summary',text='요약'),
        dict(kind='paragraph',text='아마이드 형성 후 치환의 조건과 수율 비교.'),
        dict(kind='heading',id='selection',text='선정 근거'),
        {'kind':'paragraph','text':'리도카인 유리염기 선정 근거, 두 질소의 결합 차이 [1].'},
        {'kind':'paragraph','text':'문헌 [2]과 네 성분 Ugi [3]. 세 성분 총괄식은 별도다. 전자쌍 형식전하 환원 원고 Tanimoto 1.08%p. 69% 및 66.09% 차이 2.91%p. 차이 57.18°C. AiZynthFinder [4] 첫 결과는 최종 치환 단계만 일치. 100회, 49개, 재고 23개, 추출 5개.'},
        {'kind':'paragraph','text':'SynthEx [5] 독립 예측, 두 번째 전략이 두 단계와 일치. 세 번째 시간 초과.'},
        {'kind':'paragraph','text':'ASKCOS [6] FP 60.61°C와 Graph 3.43°C, Parrot [7] 용매. 상위 3개, 3위 가수분해와 산 포착, 혼합물과 휘발성 5.11°C 검토. 과거 기록.'},
        {'kind':'paragraph','text':'Yield-BERT [8] 원시값, USPTO 역변환, Buchwald–Hartwig, DRFP [9, 10] ExtraTrees 검증 3,199건 MAE 20.51%p, R² 0.078.'},
        {'kind':'paragraph','text':'MOPAC PM7 전하, EPI Suite 순물질 고체, Discovery Studio Visualizer 접근 방향.'},
        {'kind':'paragraph','text':'동일 스킬 각 1회 정보 추출 및 검토. OpenCode, Pi, Feynman. Ugi PM6 pKa 3.487, 12.336 [11]. 디에틸암모늄 10.98 [12], 리도카인 7.86 [13]. 차이 3.12, 7.493, −1.356. 접근점 3.5 Å 이내 3개, 산소 2.326 Å.'},
    ]
    for i,(name,caption) in enumerate(zip(
            ('target','route','alternatives','conditions','yields','properties','access'),
            ('리도카인','문헌','대안','Parrot 용매','예측 수율','물성','입체 구조')),1):
        blocks.append(dict(kind='figure',name=name,caption=f'그림 {i}. {caption}'))
    for i,name in enumerate(['domain','mechanism','literature_yield','ensemble','stock','distance'],8):
        blocks.append(dict(kind='figure',name=name,caption=f'그림 {i}. 자료'))
    from course_tables import tables, report_tables
    for i,(name,rows) in enumerate(report_tables(tables(facts)).items(),1):
        blocks.append(dict(kind='table',name=name,caption=f'표 {i}. 자료'+(' (* 추정값)' if name=='phase' else ''),rows=rows))
    blocks.extend([dict(kind='heading',id='conclusion',text='결론'),
                   dict(kind='paragraph',text='문헌과 SynthEx가 지지한 아마이드 형성 후 치환을 우선 검토. 전구체 부담, 수율 오차, 휘발성.')])
    blocks.extend([dict(kind='heading',id='failure_review',text='실패·배제·개선 결과'),
                   dict(kind='paragraph',text='SynthEx 시간 초과 전략 제외. 조건 후보의 가수분해 점검. 수율 원시값은 비교에서 제외.')])
    return dict(title='리도카인 유리염기의 합성 경로 예측과 반응 조건·수율 분석',running='시험',blocks=blocks,refheading='참고문헌',
                refs=copy.deepcopy(REFERENCES))


class PublicationTests(unittest.TestCase):
    def test_reproduction_sources_and_body_citations(self):
        from result_checks import publication_checks
        from evidence_guard import contract
        packet=contract(load_facts())
        self.assertFalse(any(k.startswith('legacy_harness') for k in packet['evidence']))
        self.assertNotIn('앞 단계 값',packet['evidence']['interpretation'])
        route=packet['pathway_reactions']['synthex_independent'][0]['forward_steps'][0]
        self.assertIn('CCN(CC)CC(=O)Cl',route['reaction'])
        band=packet['studies']['quant']['scatter_band']
        self.assertEqual((band['n'],band['observed_pct_count'],band['predicted_pct_count']),(3199,407,1721))
        data=sample()
        trace=publication_checks(data)
        self.assertEqual(set(map(int,trace['body_citations'])),set(range(1,14)))
        for b in data['blocks']:
            if b['kind']=='paragraph':
                b['text']=b['text'].replace('[5]','').replace('[7]','')
        with self.assertRaisesRegex(EvidenceError,r'본문.*\[5\].*\[7\]'):
            publication_checks(data)

    def test_unambiguous_inversions_only(self):
        from result_checks import body_checks
        for claim in ('DRFP 검증 오차가 작아 순위를 정하기 어렵다.',
                      '마지막에 아마이드 C–N을 만들려면 2,6-디메틸아닐린과 chloroacetyl chloride가 필요하다.',
                      '아마이드 질소는 카보닐 쪽으로 전자를 끌어당겨 비공유쌍이 덜 드러난다.',
                      'Pi의 치환에는 앞 단계 값이 대입되었다.'):
            errors=[]
            body_checks(sample()['blocks']+[dict(kind='paragraph',text=claim)],errors)
            self.assertEqual(len(errors),1,claim)
        errors=[]
        body_checks(sample()['blocks']+[dict(kind='paragraph',text=(
            'DRFP 검증 오차가 작지 않다. 검증 오차의 차이가 작아 순위를 보류했다. '
            '첫 단계에는 chloroacetyl chloride가 필요하다.'))],errors)
        self.assertFalse(errors)

    def test_trace_and_scope(self):
        from result_checks import publication_checks
        d=sample()
        d['blocks'][3]['text']+=' 중앙값 기준 21.60%p와 DRFP MAE 20.51%p, Graph 3.43°C. PM7 전하 −0.555 e.'
        trace=publication_checks(d)
        self.assertTrue(all(row['candidates'] for row in trace['measurements']))
        self.assertIn('21.60%p',[row['printed'] for row in trace['measurements']])
        for value in ('91.8765°C','−0.555142 e','3,188건'):
            with self.subTest(value=value),self.assertRaises(EvidenceError):
                publication_checks(d,labels={'test':[value]})

    def test_changes_use_unrounded_yield_predictions(self):
        from result_checks import publication_checks
        from evidence_guard import contract
        changes=contract(load_facts())["drfp_changes_pp"]
        self.assertEqual(len(changes),13)
        self.assertNotIn("U1/askcos_fp_selected",changes)
        self.assertEqual(round(changes["A4/askcos_fp_selected"],2),2.04)
        d=sample()
        d["blocks"][3]["text"]+=" 브로민화물 치환의 FP 성분 추가 변화는 +2.04%p다."
        trace=publication_checks(d)
        self.assertTrue(any('/drfp_changes_pp/A4/askcos_fp_selected' in row['candidates']
                            for row in trace['measurements'] if row['printed']=='+2.04%p'))

    def test_cone_and_axis_are_distinct(self):
        import csv
        from evidence_guard import contract, LID, audit_prompt
        from result_checks import publication_checks
        facts=load_facts()
        ensemble=contract(facts)['studies']['ensemble']
        method=ensemble['method']
        n=method['cone']['directions']
        self.assertEqual((method['sample_count'],n),(61,1+4*len(range(0,360,15))))
        with (LID/'ensemble/conformers.csv').open(encoding='utf-8-sig',newline='') as f:
            values=[float(row['cone_open_fraction'])*n for row in csv.DictReader(f)]
        self.assertEqual(len(values),method['converged_conformers'])
        self.assertTrue(all(abs(x-round(x))<1e-8 for x in values))
        d=sample()
        d['blocks'][3]['text']+=' 축 61개와 40도 원뿔 97방향.'
        trace=publication_checks(d)
        self.assertIn('40도',[t['printed'] for t in trace['measurements']])
        self.assertIn('/studies/ensemble/method/cone/directions',
                      next(t['candidates'] for t in trace['measurements'] if t['printed']=='97방향'))
        self.assertIn('"directions":97',audit_prompt(d,{},facts).split('검사 대상')[0])
        d['blocks'][3]['text']+=' 원뿔 938방향.'
        with self.assertRaises(EvidenceError):
            publication_checks(d)

    def test_structure_and_priority(self):
        from result_checks import publication_checks
        for kind in ('table','figure'):
            d=sample()
            d['blocks'].remove(next(b for b in d['blocks'] if b['kind']==kind))
            with self.assertRaises(EvidenceError):
                publication_checks(d)
        d=sample()
        d['blocks'][-3]['text']='Ugi를 우선한다.'
        with self.assertRaises(EvidenceError):
            publication_checks(d)


    def test_failure_review_does_not_replace_the_conclusion(self):
        from result_checks import publication_checks
        document=sample()
        starts=publication_checks(document)['section_starts']
        self.assertLess(starts['conclusion'],starts['failure_review'])
        for case in ('missing','empty','order','echo','conditions','yield','synthex'):
            data=copy.deepcopy(document)
            blocks=data['blocks']
            if case=='missing': del blocks[-2:]
            if case=='empty': blocks.pop()
            if case=='order': blocks[-4:]=blocks[-2:]+blocks[-4:-2]
            if case=='echo':
                blocks[-1]['text']+=blocks[-3]['text']
                blocks[-3]['text']='다른 경로를 우선 검토한다.'
            if case=='conditions': blocks[-1]['text']='SynthEx 실행 실패. 수율 해석 보류.'
            if case=='yield': blocks[-1]['text']='SynthEx 시간 초과. 조건 후보 보류.'
            if case=='synthex': blocks[-1]['text']='조건 후보와 수율 검토.'
            with self.subTest(case=case), self.assertRaises(EvidenceError):
                publication_checks(data)


class GuardTests(unittest.TestCase):
    def test_charge_precision(self):
        check_claims('아마이드 질소 -0.555141 e, 반올림값 -0.555 e, 중간체 알파 탄소 -0.2916 e')
        with self.assertRaises(EvidenceError):
            check_claims('아마이드 질소 -0.555142 e')

    def test_metric_attribution(self):
        check_claims('Morgan MAE는 20.25%p, R²는 0.105였다. DRFP 평균절대오차(MAE)는 20.51%p, 결정계수(R²)는 0.078이다.')
        for text in ('Morgan MAE는 20.51%p','Morgan R² 0.078','Morgan과 DRFP MAE 20.25%p','DRFP 결정계수(R²)는 0.105'):
            with self.subTest(text=text), self.assertRaises(EvidenceError):
                check_claims(text)

    def test_completed_median_comparison_does_not_own_the_next_metric(self):
        for text in (
            '중앙값 기준 오차 21.60%p와 MAE 20.51%p는 서로 다른 기준이다.',
            '중앙값 기준 모델의 MAE는 21.6%p이고 DRFP 평균절대오차(MAE)는 20.51%p다.',
            'DRFP MAE 20.51%p, 중앙값 기준 오차는 21.60%p, 결정계수 0.078.',
            'Morgan은 중앙값 기준 오차 21.60%p 대비 MAE 20.25%p, R² 0.105였다.',
            '중앙값 MAE 21.60%p와 평균 절대 오차 20.51%p를 비교했다.',
        ):
            with self.subTest(text=text):
                check_claims(text)

    def test_median_and_model_errors_are_checked_separately(self):
        for text in (
            '중앙값 기준 오차 20.51%p와 DRFP MAE 20.51%p',
            '중앙값 기준 오차 21.60%p와 MAE 21.60%p',
            '중앙값 기준 오차 20.51%p와 MAE 21.60%p',
            'DRFP MAE 21.60%p와 중앙값 기준 모델의 MAE 20.51%p',
            '중앙값 기준 오차는 21.60%p, Morgan MAE 20.51%p',
            '중앙값 MAE 20.51%p',
        ):
            with self.subTest(text=text), self.assertRaises(EvidenceError):
                check_claims(text)

    def test_graph_rank_contrast_is_not_identity(self):
        for text in (
            'Graph 2·3위의 Et3N·DIPEA는 디에틸아민과 다른 물질이고 역할은 미지정이다.',
            'Graph 2·3위의 Et3N과 DIPEA는 2단계 친핵체인 디에틸아민과 구별된다.',
            'Graph 2위와 3위는 디에틸아민이 아니다.',
        ):
            with self.subTest(text=text):
                check_claims(text)
        for text in (
            'Graph 2·3위는 디에틸아민이다.',
            'Graph 2·3위에 디에틸아민과 다른 염기가 포함된다.',
            'Graph 2위와 3위의 Et3N과 DIPEA는 디에틸아민과 같다.',
        ):
            with self.subTest(text=text), self.assertRaises(EvidenceError):
                check_claims(text)

    def test_known_errors(self):
        for s in ('N-탈아세틸화','세 성분 결합 반응은 Ugi 총괄 반응식','Ugi 반응은 세 성분이다','DRFP 69%', 'AiZynthFinder의 첫 경로는 문헌의 두 단계 서열과 동일하다.',
                  'SynthEx는 검증 전용이다.', 'SynthEx는 독립적인 Gemini 계획 예측을 새로 수행하지는 않았다.',
                  'Ugi 반응은 글리신 유래 성분을 사용한다.', 'Graph 3.43°C는 상온에 가깝다.',
                  '에스터 아마이드화 반응은 테트라하이드로푸란 용매 예측이 일관된다.',
                  'FP 3.43°C', 'Graph 60.61°C', 'Graph의 용매는 에탄올이다.', '쌍극자 8.914 D', '전하 0.311 e', '60.62°C', '예측 수율 98.87%',
                  '치환 단계 수율 63.30%', 'MAE 21.51%p', 'R² 0.087', '통계적으로 유의한 차이',
                  'Parrot은 이 그림에서 시약 정보만 제공한다.'):
            with self.subTest(s=s), self.assertRaises(EvidenceError):
                check_claims(s)

    def test_review_discovered_chemistry_and_attribution_errors(self):
        bad=(
            '3차 아민 질소는 두 개의 에틸기와 벤질기에 연결된다.',
            '문헌의 Ugi 반응과 SynthEx가 공통으로 지지한 아마이드 형성 후 치환 경로다.',
            'Graph 2위와 3위는 디에틸아민을 염기로 포함한다.',
            '대안 다섯 반응은 AiZynthFinder가 추출한 구조다.',
            '리도카인 양이온의 문헌 짝산 pKa는 10.98이다.',
        )
        for text in bad:
            with self.subTest(text=text),self.assertRaises(EvidenceError):
                check_claims(text)
        for text in (
            '3차 아민 질소는 두 에틸기와 카보닐 옆 메틸렌 탄소에 연결된다.',
            '전통 2단계 문헌 [2]과 Ugi 문헌 [3]은 별도 경로다.',
            'Graph 2위는 Et3N, 3위는 DIPEA를 포함하지만 역할은 미지정이다.',
            'AiZynthFinder가 추출한 다섯 경로와 문헌 Ugi를 별도로 비교한다.',
            '양성자화 리도카인의 pKa는 7.86이고 디에틸암모늄은 10.98이다.',
        ):
            check_claims(text)

    def test_review_discovered_statistics_and_method_errors(self):
        bad=(
            'MAE 20.51%p는 단계별 예측 수율 차이가 작지 않음을 보여준다.',
            '128개 초기 구조를 요청해 61개를 샘플링하고 27개 구조가 수렴했다.',
            'PM7 ETKDG 초기 구조 3개에서 중간체와 리도카인의 부분전하를 비교했다.',
            '17항목에서 Feynman은 코드 블록 제거 오류가 있었다.',
        )
        for text in bad:
            with self.subTest(text=text),self.assertRaises(EvidenceError):
                check_claims(text)
        for text in (
            'MAE 20.51%p는 단계별 예측 수율의 작은 차이를 신뢰하기 어렵게 한다.',
            '128개 콘포머를 요청해 27개가 수렴했고 각 콘포머의 접근축을 61개 지점에서 표본화했다.',
            'S1 중간체의 서로 다른 초기 구조 3개를 PM7로 계산했다. 별도로 중간체와 리도카인의 전하를 비교했다.',
            '17항목 검토에서 Feynman은 Ugi 반응물 O-H 개수를 틀렸다.',
        ):
            check_claims(text)

    def test_mopac_reference_scope(self):
        base=sample()
        validate_manuscript(base)
        wrong=copy.deepcopy(base)
        wrong['blocks'][8]['text']='MOPAC PM7 부분전하와 생성열을 계산했다 [11].'
        with self.assertRaisesRegex(EvidenceError,'PM7'):
            validate_manuscript(wrong)
        missing=copy.deepcopy(base)
        missing['blocks'][9]['text']=missing['blocks'][9]['text'].replace(' [11]','')
        with self.assertRaisesRegex(EvidenceError,'PM6 pKa'):
            validate_manuscript(missing)

    def test_alternative_caption_scope(self):
        data=sample()
        b=next(b for b in data['blocks'] if b.get('name')=='alternatives')
        b['caption']='추출한 다섯 경로 중 네 대안의 구조'
        validate_manuscript(data)
        b['caption']='다섯 경로의 구조'
        with self.assertRaisesRegex(EvidenceError,'alternatives'):
            validate_manuscript(data)

    def test_contract(self):
        base=sample()
        validate_manuscript(base)
        for block in base['blocks']:
            if block['kind']!='table':
                continue
            name=block['name']
            for col in range(len(block['rows'][0])):
                data=copy.deepcopy(base)
                row=next(b for b in data['blocks'] if b['kind']=='table' and b.get('name')==name)['rows'][1]
                row[col]='잘못된 값'
                with self.subTest(name=name,col=col), self.assertRaises(EvidenceError):
                    validate_manuscript(data)
        for failure in ['caption','conclusion','orphan','source','contradiction','repeat','label']:
            data=copy.deepcopy(base)
            blocks=data['blocks']
            if failure=='caption':
                next(b for b in blocks if b.get('name')=='alternatives')['caption']='그림 3. 다섯 경로의 구조'
            if failure=='conclusion': blocks[-3]['text']='아마이드 환원를 우선한다.'
            if failure=='orphan': blocks[3]['text']=blocks[3]['text'].replace('[1]','')
            if failure=='source': data['refs'][0][1]='https://example.org'
            if failure=='contradiction': blocks[-1]['text']+=' AiZynthFinder도 두 단계 모두 일치한다.'
            if failure=='repeat': blocks.append(blocks[3])
            if failure=='label': blocks[6]['text']='FP 3.43°C Graph 60.61°C [6, 7]'
            with self.subTest(failure=failure), self.assertRaises(EvidenceError):
                validate_manuscript(data)

    def test_valid_numbers_with_korean_particles(self):
        check_claims('MAE 20.51%p와 결정계수 0.078을 얻었다. PM7 전하는 −0.292 e에서 −0.197 e로 변했다.')
        check_claims('치환 단계의 FP 60.61°C와 Graph 3.43°C는 57.18°C 차이다.')
        check_claims('조건 없는 S2와 S1의 차이는 3.86%p이고 FP 입력의 차이는 3.67%p다. 생성물 군집 부트스트랩 95% 구간이다.')
        with self.assertRaises(EvidenceError):
            check_claims('문헌 전체 수율은 95%다.')

    def test_mopac_reference_accepts_combined_citations_and_decimals(self):
        data=sample()
        data['blocks'][9]['text']=data['blocks'][9]['text'].replace(
            'Ugi PM6 pKa 3.487, 12.336 [11]. 디에틸암모늄 10.98 [12]',
            'Ugi O-H의 PM6 pKa는 3.487과 12.336이다 [11, 12]. 디에틸암모늄은 10.98 [12]')
        validate_manuscript(data)

    def test_mopac_reference_can_share_sentence_when_scope_is_explicit(self):
        data=sample()
        data['blocks'][8]['text']=(
            'MOPAC PM7 부분전하는 자체 계산했다. EPI Suite 순물질 고체와 '
            'Discovery Studio Visualizer 접근 방향도 검토했다.')
        data['blocks'][9]['text']=data['blocks'][9]['text'].replace(
            'Ugi PM6 pKa 3.487, 12.336 [11].',
            'PM7 생성열은 자체 계산값이며, Ugi O-H의 PM6 pKa 3.487과 12.336은 [11]을 따른다.')
        validate_manuscript(data)

    def test_scientific_corrections_are_not_false_conflicts(self):
        for text in (
            '리도카인 양이온의 pKa는 10.98이 아니라 7.86이다.',
            '61개 구조를 샘플링한 것이 아니라 각 콘포머의 접근축을 61개 지점에서 표본화했다.',
            '이 결과만으로 통계적 유의성을 주장하지 않는다.',
            'MAE 차이가 통계적으로 유의하지는 않았다.',
        ):
            with self.subTest(text=text):
                check_claims(text)
        for text in ('두 모델 차이는 통계적으로 유의하다.', '통계적 유의성이 있다.'):
            with self.subTest(text=text), self.assertRaises(EvidenceError):
                check_claims(text)

    def test_scientific_negation_and_scope(self):
        for text in ('이는 N-탈아세틸화가 아니다.', 'Graph의 3.43°C는 상온으로 분류하지 않는다.',
                     '3.43°C는 실온이 아니다.', '3.43°C는 상온 조건에 해당하지 않는다.', '첫 전략에 다른 경로의 수율을 전용하지 않는다.',
                     'FP와 Graph는 온도와 용매를, Parrot은 용매를 추천했다.',
                     '두 모델의 MAE 차이는 0.266%p다.'):
            check_claims(text)
        for text in ('아마이드 환원은 N-탈아세틸화이다.', '3.43°C는 상온에 가깝다.',
                     '3.43°C는 상온이 아니다. 3.43°C는 상온이다.',
                     'Parrot이 추천한 용매와 온도를 비교했다.',
                     '절대오차 차이 중앙값은 0.266%p다.'):
            with self.subTest(text=text),self.assertRaises(EvidenceError):
                check_claims(text)

    def test_distinct_findings_are_not_repeated_disclaimers(self):
        a=sample()
        a['blocks'][3]['text']+=' 별도 염을 뜻하지 않는다. 온도는 입력에 포함하지 않는다. 오차는 단조롭게 감소하지 않는다.'
        validate_manuscript(a)
        a['blocks'][3]['text']+=' 온도는 입력에 포함하지 않는다.'
        with self.assertRaisesRegex(EvidenceError,'blocks'):
            validate_manuscript(a)

    def test_review_must_be_complete(self):
        checks={key:True for key in CHECKS}
        check_review(dict(checks=checks,issues=[]))
        for bad in ({}, dict(checks={},issues=[]),dict(checks=checks,issues=['오류']),
                    dict(checks=dict(checks,conclusion=False),issues=[])):
            with self.assertRaises(EvidenceError):
                check_review(bad)


if __name__=='__main__':
    unittest.main()
