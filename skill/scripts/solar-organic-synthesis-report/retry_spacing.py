"""One offline reflow for an approved manuscript with a route-figure gap."""
import hashlib
import json
import sys
from pathlib import Path

from docx.shared import Cm, Pt
from evidence_guard import verify_audit
from korean_check import verified
from result_checks import publication_checks
from typeset import compose, save_checked, tune


def route_spacing(manuscript):
    headings = {b['id']: b['text'] for b in manuscript['blocks'] if b['kind']=='heading'}
    return {name: headings[name] for name in ('methods','routes') if name in headings}


def reflow(out):
    if (out/'report.docx').exists() or not (out/'review.json').exists():
        return
    review = json.loads((out/'review.json').read_bytes())['automatic_review']
    if review['errors'] != ['본문 페이지에 260pt를 넘는 과도한 하단 공백이 있다.']:
        return
    manuscript = verified(out, 'manuscript')
    trace = publication_checks(manuscript, labels=verified(out, 'labels4'))
    if trace != json.loads((out/'result_checks.json').read_bytes()):
        raise ValueError('Result trace differs from the reviewed manuscript')
    verify_audit(out, manuscript)
    headings = route_spacing(manuscript)
    if len(headings) != 2:
        return
    config = {'break_before': list(headings)}
    doc = compose(out, manuscript, config)
    tune(doc, 4)
    doc.paragraphs[0].paragraph_format.right_indent = Cm(2.7)
    # Restore normal leading around the tall route diagrams, keeping captions attached.
    routes = False
    for p in doc.paragraphs:
        if p.style.name == 'Heading 1':
            routes = p.text == headings['routes']
        elif routes and p.text and p.style.name in ('Normal','Caption'):
            p.paragraph_format.line_spacing = Pt(15)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
    record = dict(layout=config, prior=review,
                  prior_layout=json.loads((out/'layout_checks.json').read_bytes()),
                  renderer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  manuscript_sha256=hashlib.sha256((out/'manuscript.json').read_bytes()).hexdigest())
    (out/'spacing_retry.json').write_text(json.dumps(record, ensure_ascii=False, indent=2),encoding='utf8')
    print('Offline route spacing, rendered pages:', save_checked(doc, out))


if __name__ == '__main__':
    reflow(Path(sys.argv[1]).resolve())
