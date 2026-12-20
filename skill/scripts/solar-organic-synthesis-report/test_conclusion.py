"""Offline boundary tests. Manufactured fragments never enter a live prompt."""
import unittest
from pathlib import Path
from evidence_guard import EvidenceError, audit_prompt, load_facts
from korean_check import style_notes
from result_checks import publication_checks
from solar_profile import course_rules
from test_evidence_guard import sample


class ConclusionTest(unittest.TestCase):
    def test_summary_copy_does_not_count_as_a_decision(self):
        doc = sample()
        doc['blocks'][-3]['text'] = doc['blocks'][1]['text'].rstrip('.') + ' [2].'
        with self.assertRaisesRegex(EvidenceError, '요약'):
            publication_checks(doc)

    def test_only_closing_paragraphs_reach_the_audit(self):
        doc = sample()
        doc['blocks'][-1]['text'] += ' Discovery Studio와 EPI Suite, MOPAC을 후속 점검했다.'
        trace = publication_checks(doc)['conclusion_review']
        self.assertEqual(trace['paragraphs'], 1)
        self.assertTrue(trace['notes'])
        self.assertTrue(any('후속' in note for note in trace['notes']))
        doc['blocks'].insert(-2, dict(kind='paragraph', text='검증 MAE 20.51%p, R² 0.078과 기준 MAE 21.60%p를 대조했다.'))
        self.assertEqual(publication_checks(doc)['conclusion_review']['paragraphs'], 2)
        self.assertFalse(any('마지막 두 절의 수치' in note for note in style_notes(doc)))

    def test_author_and_reviewer_share_decision_scope(self):
        guide = course_rules()
        task = (Path(__file__).resolve().parents[2]/'assets/manuscript.txt').read_text('utf8')
        review = audit_prompt(sample(), {}, load_facts()).split('검사 항목')[0]
        for text in (guide, task):
            self.assertIn('5~7', text)
            self.assertNotIn('두세 문장으로 종합', text)
        self.assertNotIn('실험 판단을 위한 결론', course_rules(labels=True))
        for term in ('AiZynthFinder','SynthEx','ASKCOS','Parrot','DRFP','Yield-BERT',
                     'EPI Suite','MOPAC','Discovery Studio','하네스','우선 검증'):
            self.assertIn(term, guide)
            self.assertIn(term, review)


    def test_spacing_retry_skips_other_failures_and_existing_reports(self):
        import json
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from retry_spacing import reflow
        with TemporaryDirectory() as tmp, patch('retry_spacing.verified') as verify:
            out = Path(tmp)
            review = out/'review.json'
            gap = '본문 페이지에 260pt를 넘는 과도한 하단 공백이 있다.'
            for errors in (['그림 누락'], [gap,'표 오류'], []):
                review.write_text(json.dumps({'automatic_review': {'errors': errors}}),encoding='utf8')
                reflow(out)
            review.write_text(json.dumps({'automatic_review': {'errors':[gap]}}),encoding='utf8')
            (out/'report.docx').touch()
            reflow(out)
            verify.assert_not_called()
