"""Retry only malformed verdicts. Never manufacture checks or overwrite prior evidence."""
import json
from pathlib import Path

from evidence_guard import CHECKS, check_review


class IncompleteOutput(RuntimeError):
    pass


def complete_verdict(value):
    if not isinstance(value, dict) or not isinstance(value.get('issues'), list):
        return False
    checks = value.get('checks')
    return (isinstance(checks, dict) and set(checks) == set(CHECKS)
            and all(type(v) is bool for v in checks.values())
            and all(isinstance(issue, str) for issue in value['issues']))


def review_once_valid(call, prompt, folder, record_root):
    """Only a complete verdict can accept a draft or supply substantive corrections."""
    for i in range(3):
        try:
            result = call('audit', prompt, folder)
        except (json.JSONDecodeError, IncompleteOutput):
            result = None
        if complete_verdict(result):
            check_review(result)
            return
        # Preserve the original raw answer separately. Reuse the exact same target and evidence.
        saved = Path(record_root) / 'invalid-verdicts' / folder.name / str(i+1)
        saved.mkdir(parents=True, exist_ok=False)
        for path in folder.glob('audit*.json'):
            path.rename(saved/path.name)
    raise RuntimeError('Incomplete Solar audit after three attempts. Original manuscript retained at '+str(folder))
