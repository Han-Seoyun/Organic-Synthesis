"""Locate the Windows report toolchain without changing the user's PATH."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PDF = ('pdfinfo', 'pdftotext', 'pdftoppm', 'pdfimages', 'pdftohtml')
OFFICE_ID = 'TheDocumentFoundation.LibreOffice'
PDF_ID = 'oschwartz10612.Poppler'


def paths(*names):
    for key in names:
        for value in os.environ.get(key, '').split(os.pathsep):
            if value.strip('" '):
                yield Path(value.strip('" '))


def office_dir():
    candidates = list(paths('REPORT_OFFICE_BIN'))
    for base in paths('ProgramFiles', 'ProgramW6432', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
        candidates.extend([base/'LibreOffice/program', base/'Programs/LibreOffice/program'])
    candidates.extend(paths('PATH'))
    return next((p for p in candidates if any((p/f'soffice.{ext}').is_file()
                                              for ext in ('com', 'exe'))), None)


def poppler_dir():
    candidates = list(paths('REPORT_POPPLER_BIN'))
    for base in paths('LOCALAPPDATA', 'ProgramFiles'):
        packages = base / 'Microsoft/WinGet/Packages'
        candidates.extend(sorted(packages.glob('oschwartz10612.Poppler*/**/Library/bin'), reverse=True))
        candidates.extend([base/'poppler/Library/bin', base/'poppler/bin'])
    candidates.extend(paths('PATH'))
    return next((p for p in candidates if all((p/f'{cmd}.exe').is_file() for cmd in PDF)), None)


def install(package):
    winget = shutil.which('winget.exe')
    if not winget:
        raise SystemExit(f'Install Windows App Installer or install {package} manually. See README.md.')
    print('Installing', package, flush=True)
    subprocess.run([winget, 'install', '--exact', '--id', package, '--source', 'winget',
                    '--accept-source-agreements', '--accept-package-agreements',
                    '--disable-interactivity'], check=True)


def configure(setup=False):
    if os.name != 'nt':
        return
    found = []
    missing = []
    for find, package, override in [(office_dir, OFFICE_ID, 'REPORT_OFFICE_BIN'),
                                    (poppler_dir, PDF_ID, 'REPORT_POPPLER_BIN')]:
        folder = find()
        if not folder and setup and not os.environ.get(override):
            install(package)
            folder = find()
        if folder:
            print(f'{package} = {folder}', flush=True)
            found.append(str(folder))
        else:
            missing.append(f'{package}: set {override} to the folder containing the executables.')
    if missing:
        raise SystemExit('\n'.join(missing) + '\nRun .\\skill\\scripts\\reproduce.cmd --setup or see README.md.')
    os.environ['PATH'] = os.pathsep.join([*found, os.environ.get('PATH', '')])


def smoke_test():
    """Exercise native DLLs, Korean fonts, DOCX conversion and all five PDF tools."""
    from docx import Document
    from docx.oxml.ns import qn
    from matplotlib.font_manager import findfont
    from PIL import Image
    from rdkit import Chem
    import requests
    import numpy as np

    if Chem.MolFromSmiles('CC') is None or np.arange(2).size != 2 or not requests.__version__:
        raise SystemExit('Python runtime check failed.')
    for family in ('Malgun Gothic', 'Calibri'):
        try:
            print(f'{family} = {findfont(family, fallback_to_default=False)}')
        except ValueError:
            raise SystemExit(f'Missing {family}. See README.md for Windows fonts and cache reset.')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        work = Path(temp).resolve()
        doc = Document()
        run = doc.add_paragraph().add_run('한글 확인')
        run.font.name = 'Malgun Gothic'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Malgun Gothic')
        doc.save(work/'probe.docx')
        office = shutil.which('soffice') or shutil.which('libreoffice')
        subprocess.run([office, '-env:UserInstallation=' + (work/'profile').as_uri(),
                        '--headless', '--convert-to', 'pdf', '--outdir', str(work),
                        str(work/'probe.docx')], check=True, timeout=120, cwd=work)

        def invoke(*args):
            return subprocess.check_output(args, cwd=work, timeout=45)

        invoke('pdfinfo', 'probe.pdf')
        text = invoke('pdftotext', '-enc', 'UTF-8', 'probe.pdf', '-').decode('utf8')
        if '한글' not in text:
            raise SystemExit('PDF Korean text extraction failed. Check Malgun Gothic.')
        invoke('pdfimages', '-list', 'probe.pdf')
        invoke('pdftohtml', '-xml', '-stdout', 'probe.pdf')
        invoke('pdftoppm', '-singlefile', '-scale-to', '128', '-png', 'probe.pdf', 'probe')
        with Image.open(work/'probe.png') as page:
            page.verify()
    print('PASS: DOCX, Korean text, PDF, PNG, RDKit. No model request.')


if __name__ == '__main__':
    if sys.argv[1:] not in (['--setup'], ['--doctor']):
        raise SystemExit('Use .\\skill\\scripts\\reproduce.cmd --setup or --doctor')
    configure(setup=sys.argv[1] == '--setup')
    smoke_test()
