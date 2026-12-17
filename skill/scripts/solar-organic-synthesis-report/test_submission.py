"""Offline submission safeguards. No model or rendering process is needed."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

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
        self.checks['chemistry'] = False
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
