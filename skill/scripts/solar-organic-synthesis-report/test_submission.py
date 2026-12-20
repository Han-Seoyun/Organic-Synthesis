"""Offline submission safeguards. No model or rendering process is needed."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import json
from docx import Document
from draft_recovery import latest, recover
from evidence_guard import digest
from solar_profile import MODEL

from evidence_guard import CHECKS, EvidenceError
from solar_profile import request_body
from solar_review import review_once_valid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reproduce import rejected_run


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run_dir = self.root / 'reproduction-example'
        self.folder = self.run_dir / 'attempts/manuscript-1'
        self.folder.mkdir(parents=True)
        (self.folder / 'manuscript.json').write_bytes(b'{}')
        self.checks = dict.fromkeys(CHECKS, True)

    def test_author_profile(self):
        messages = [{'role':'user', 'content':'data'}]
        body = request_body(messages)
        self.assertEqual(body['model'], 'solar-mini-4-5-261203')
        self.assertEqual(body['reasoning_effort'], 'max')
        self.assertEqual(body['messages'], messages)
        for key in ('context', 'max_tokens', 'max_completion_tokens'):
            self.assertNotIn(key, body)

    def test_incomplete_verdict_only_retries_audit(self):
        (self.folder / 'audit.response.json').write_bytes(b'first')
        call = Mock(side_effect=[dict(self.checks, issues=[]), dict(checks=self.checks, issues=[])])
        review_once_valid(call, 'same prompt', self.folder, self.run_dir)
        self.assertEqual(call.call_count, 2)
        for args in call.call_args_list:
            self.assertEqual(args.args, ('audit', 'same prompt', self.folder))
        saved = self.run_dir / 'invalid-verdicts/manuscript-1/1/audit.response.json'
        self.assertEqual(saved.read_bytes(), b'first')
        self.assertEqual((self.folder / 'manuscript.json').read_bytes(), b'{}')

    def test_invalid_verdict_never_approves(self):
        call = Mock(return_value={'checks':{}, 'issues':[]})
        with self.assertRaisesRegex(RuntimeError, 'Incomplete Solar audit'):
            review_once_valid(call, 'test', self.folder, self.run_dir)
        self.assertEqual(call.call_count, 3)

    def test_negative_verdict_never_revotes(self):
        self.checks['numbers'] = False
        call = Mock(return_value=dict(checks=self.checks, issues=['wrong structure']))
        with self.assertRaises(EvidenceError):
            review_once_valid(call, 'test', self.folder, self.run_dir)
        self.assertEqual(call.call_count, 1)

    def test_resume_only_completed_rejection_in_results(self):
        for name in ('sources', 'evidence', 'labels4', 'figures.sha256'):
            (self.run_dir / (name+'.json')).touch()
        with self.assertRaises(ValueError):
            rejected_run(self.run_dir, self.root)
        for name in ('rejection', 'manuscript.request', 'manuscript.response'):
            (self.folder / (name+'.json')).touch()
        self.assertEqual(rejected_run(self.run_dir, self.root), self.run_dir.resolve())
        with self.assertRaises(ValueError):
            rejected_run(self.run_dir, self.root/'other')
        (self.run_dir / 'report.docx').touch()
        with self.assertRaises(ValueError):
            rejected_run(self.run_dir, self.root)

    def test_recover_original_and_reject_changed_response(self):
        body={'blocks':[{'kind':'paragraph','text':'시험 문장이다.'}]}
        req=request_body([])
        raw=dict(model=MODEL,reasoning_verified=True,
                 choices=[dict(finish_reason='stop',message={'content':json.dumps(body)})])
        for suffix,record in [('',body),('.request',req),('.response',raw)]:
            (self.folder/f'manuscript{suffix}.json').write_text(json.dumps(record),encoding='utf8')
        row=dict(stage='manuscript',model=MODEL,reasoning_verified=True,reasoning_effort='max',
                 request_sha256=digest(self.folder/'manuscript.request.json'),
                 response_sha256=digest(self.folder/'manuscript.response.json'))
        (self.run_dir/'solar_run.jsonl').write_text(json.dumps(row),encoding='utf8')
        (self.folder.parent/'manuscript-2').mkdir()
        self.assertEqual(latest(self.run_dir),(self.folder,body))
        draft=recover(self.run_dir,'심사')
        doc=Document(draft)
        self.assertIn('미승인',doc.sections[0].header.paragraphs[0].text)
        self.assertIn('시험 문장이다.',[p.text for p in doc.paragraphs])
        self.assertFalse((self.run_dir/'report.docx').exists())
        (self.folder/'manuscript.json').write_text('{}',encoding='utf8')
        self.assertEqual(latest(self.run_dir),(None,None))

    def test_interrupted_generation_still_exports_evidence_without_approval(self):
        import reproduce
        report=self.root/'report'
        report.mkdir()
        original=report/'09_previous.docx'
        original.write_bytes(b'prior')
        with patch('sys.stdout'), patch.object(reproduce,'ROOT',self.root), patch.object(reproduce,'check',side_effect=SystemExit('test')):
            with self.assertRaises(SystemExit):
                reproduce.generate()
        self.assertEqual(original.read_bytes(),b'prior')
        draft,=report.glob('10_*_미승인.docx')
        doc=Document(draft)
        self.assertEqual(len(doc.tables),7)
        for t in doc.tables:
            self.assertTrue(all(r.xpath("./w:rPr/w:sz/@w:val")==["22"] for r in t._tbl.xpath(".//w:r[w:t]")))
        self.assertFalse(list(self.root.rglob('report.docx')))
