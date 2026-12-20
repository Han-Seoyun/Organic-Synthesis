"""Check locally by default. Only --generate or explicit --resume can invoke Upstage."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parent
SCRIPTS = SKILL / 'scripts/solar-organic-synthesis-report'


def run(*args):
    subprocess.run([sys.executable, '-B', *args], cwd=ROOT, check=True)


def check():
    if os.name == 'nt':
        from windows_tools import configure
        configure()
    if not (shutil.which('soffice') or shutil.which('libreoffice') or
            Path('C:/Program Files/LibreOffice/program/soffice.com').is_file()):
        raise SystemExit('Install LibreOffice or add soffice to PATH')
    if not all(shutil.which(tool) for tool in ('pdfinfo','pdftotext','pdftoppm','pdfimages','pdftohtml')):
        raise SystemExit('Add Poppler pdfinfo, pdftotext, pdftoppm pdfimages and pdftohtml to PATH')
    from matplotlib.font_manager import findfont
    findfont('Malgun Gothic', fallback_to_default=False)
    run('-m', 'unittest', 'discover', '-s', SKILL / 'scripts/solar-report')
    run(SCRIPTS / 'solar_draft.py', '--check')
    run(SKILL / 'scripts/check_package.py')
    run('-m', 'unittest', 'discover', '-s', SCRIPTS)
    run(SCRIPTS / 'check_studies.py')
    bonus = SKILL / 'scripts/lidocaine/bonus'
    for folder in ('mopac', 'discovery'):
        run('-m', 'unittest', 'discover', '-s', bonus / folder)
    run(bonus / 'harness/same_skill.py')
    print('Local checks passed. No API call or research report created.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--check', action='store_true')
    modes.add_argument('--generate', action='store_true')
    modes.add_argument('--recover-draft',type=Path,metavar='RUN',help='Export an unapproved DOCX from an interrupted run')
    modes.add_argument('--resume', type=Path, metavar='RUN', help='Continue a rejected manuscript in the same Mini run')
    modes.add_argument('--export-evidence', action='store_true',help='Write only verified tables and data into results')
    args = parser.parse_args()
    if args.export_evidence:
        run(SCRIPTS / 'solar_draft.py', '--check')
        run(SKILL / 'scripts/check_package.py')
        sys.path.insert(0,str(SCRIPTS))
        from course_tables import export_evidence
        from evidence_data import load_facts
        parent=ROOT/'results'
        parent.mkdir(parents=True,exist_ok=True)
        out=Path(tempfile.mkdtemp(prefix='evidence-',dir=parent))
        export_evidence(out,load_facts())
        print('Offline evidence:',out/'tables')
    elif args.recover_draft is not None:
        folder=args.recover_draft.resolve(strict=True)
        if (folder.parent!=(ROOT/'results').resolve() or
                not folder.name.startswith('reproduction-') or (folder/'report.docx').exists()):
            parser.error('Expected one interrupted run in results')
        publish_draft(folder,'이전 실행 중단')
    elif args.resume is not None:
        generate(resume=args.resume)
    elif args.generate:
        generate()
    else:
        check()


def rejected_run(folder, parent):
    folder = folder.resolve(strict=True)
    if folder.parent != parent.resolve() or not folder.name.startswith('reproduction-'):
        raise ValueError('Expected an existing results/reproduction-* directory')
    if any((folder/name).exists() for name in ('manuscript.json','audit.json','report.docx','report_draft.docx')):
        raise ValueError('Already finalized or typeset. Do not repeat authoring.')
    if not all((folder/name).is_file() for name in ('sources.json','evidence.json','labels4.json','figures.sha256.json')):
        raise ValueError('Incomplete evidence or figures')
    attempts = folder/'attempts'
    n = 1
    while (attempts/f'manuscript-{n}').is_dir():
        n += 1
    last = attempts/f'manuscript-{n-1}'
    if not all((last/name).is_file() for name in ('rejection.json','manuscript.json','manuscript.request.json','manuscript.response.json')):
        raise ValueError('No completed rejected manuscript. Inspect this run before retrying.')
    return folder


def generate(*, resume=None):
    """Run one explicitly requested reproduction and return the published DOCX path."""
    results = ROOT / 'results'
    results.mkdir(parents=True, exist_ok=True)
    out = (Path(tempfile.mkdtemp(prefix='reproduction-', dir=results)) if resume is None
           else rejected_run(resume, results))
    print(out, flush=True)
    stage='사전 검사'
    try:
        if not os.environ.get('UPSTAGE_API_KEY', '').strip():
            raise SystemExit('Upstage credentials unavailable in this environment')
        check()
        if resume is None:
            stage='그림 생성'
            run(SCRIPTS / 'solar_draft.py', out, 'labels4')
            run(SCRIPTS / 'draft_figures.py', out)
        stage='원고 작성·심사'
        run(SCRIPTS / 'solar_draft.py', out, 'manuscript', *(['--resume'] if resume is not None else []))
        stage='조판 검사'
        run(SCRIPTS / 'typeset.py', out)
        final=out/'report.docx'
        if not final.is_file() and (out/'review.json').is_file():
            # Retry only the measured bottom-gap case. The same layout checks decide.
            run(SCRIPTS / 'retry_spacing.py', out)
        if not final.is_file():
            raise SystemExit(f'Layout review failed. See {out / "failed_items.md"}')
    except (Exception,SystemExit):
        publish_draft(out,stage)
        raise  # preserve the failure status even with a usable draft
    return publish(out,final,approved=True)


def publish_draft(out,stage):
    sys.path.insert(0,str(SCRIPTS))
    from draft_recovery import recover
    return publish(out,recover(out,stage),approved=False)


def publish(out,final,*,approved):
    import datetime, re
    report=ROOT/'report'
    report.mkdir(exist_ok=True)
    seq=1+max((int(m[1]) for p in report.glob('*.docx') if (m:=re.match(r'^(\d+)_',p.name))),default=0)
    suffix='' if approved else '_미승인'
    dest=report/f'{seq:02d}_{datetime.date.today()}{suffix}.docx'
    with final.open('rb') as src, dest.open('xb') as dst:
        shutil.copyfileobj(src,dst)
    if approved:
        print('Report:',dest,'Review rendered pages before submission:',out/'rendered_pages')
    else:
        print('Draft:',dest,'Unapproved. See',out/'recovery.json',flush=True)
    return dest


if __name__ == '__main__':
    main()
