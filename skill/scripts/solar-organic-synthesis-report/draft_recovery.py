"""Recover this run's Solar output without issuing an approval or changing the response."""
import json
import re
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from korean_check import original_response
from evidence_guard import digest, check_images, POLICY
from figure_style import WIDTH_CM
from solar_profile import MODEL, EFFORT, REPORT_TITLE


def latest(out):
    """Ignore interrupted or changed attempts. Never combine drafts."""
    log = out/'solar_run.jsonl'
    records = []
    if log.exists():
        for line in log.read_text('utf-8-sig').splitlines():
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
    folders = [p for p in (out/'attempts').glob('manuscript-*')
               if re.fullmatch(r'manuscript-\d+',p.name)]
    for folder in [out, *sorted(folders,key=lambda p:int(p.name.split('-')[1]), reverse=True)]:
        try:
            data = original_response(folder,'manuscript')
            if not isinstance(data,dict) or not isinstance(data.get('blocks'),list) or not data['blocks']:
                continue
            hashes = {k+'_sha256':digest(folder/f'manuscript.{k}.json') for k in ('request','response')}
            if any(r.get('stage')=='manuscript' and r.get('model')==MODEL and
                   r.get('reasoning_effort')==EFFORT and r.get('reasoning_verified') is True and
                   all(r.get(k)==v for k,v in hashes.items()) for r in records):
                return folder, data
        except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError):
            continue
    return None, None


def partial(out, data, figures):
    """Best-effort rendering for incomplete blocks or an evidence-only interruption."""
    from course_tables import report_tables, tables
    from typeset import TABLE_FONT_PT
    from evidence_data import load_facts
    doc = Document()
    doc.sections[0].page_width,doc.sections[0].page_height = Cm(21),Cm(29.7)
    doc.sections[0].left_margin=doc.sections[0].right_margin=Cm(2)
    doc.styles['Normal'].font.size=Pt(11)
    doc.add_heading(REPORT_TITLE,0)
    doc.core_properties.title=REPORT_TITLE
    source = report_tables(tables(load_facts()))
    shown = set()
    blocks = data['blocks'] if data else []
    if not data:
        blocks = [dict(kind='figure',name=n) for n in POLICY['figures'] if figures]
        blocks += [dict(kind='table',name=n) for n in source]
    for b in blocks:
        if not isinstance(b,dict):
            continue
        name,kind = b.get('name'),b.get('kind')
        text = b.get('text')
        if kind in ('heading','paragraph') and isinstance(text,str):
            if kind=='heading':
                doc.add_heading(text,1)
            else:
                doc.add_paragraph(text)
        elif kind=='figure' and figures and isinstance(name,str) and name in POLICY['figures']:
            doc.add_picture(str(out/'figures'/(name+'.png')),width=Cm(WIDTH_CM))
            if b.get('caption'):
                doc.add_paragraph(style='Caption').add_run(str(b['caption'])).font.size=Pt(11)
        elif kind=='table' and isinstance(name,str) and name in source and name not in shown:
            shown.add(name)
            rows = source[name]
            table = doc.add_table(rows=len(rows),cols=len(rows[0]),style='Table Grid')
            for r,cells in zip(rows,table.rows):
                for v,cell in zip(r,cells.cells):
                    cell.paragraphs[0].add_run(str(v)).font.size=Pt(TABLE_FONT_PT)
            if b.get('caption'):
                doc.add_paragraph(str(b['caption']),'Caption')
    if data and isinstance(data.get('refs'),list):
        doc.add_heading('참고문헌',1)
        for i,ref in enumerate(data['refs'],1):
            if isinstance(ref,list) and len(ref)==2:
                doc.add_paragraph(f'[{i}] {ref[0]}  {ref[1]}')
    return doc


def recover(out,stage):
    folder,data = latest(out)
    try:
        check_images(out)
        figures=True
    except (OSError, ValueError):
        figures=False
    mode='partial' if data else 'evidence'
    doc=None
    if data and figures:
        try:
            from typeset import compose
            doc=compose(out,dict(data,title=REPORT_TITLE),{})
            mode='manuscript'
        except Exception as exc:
            print('Partial layout:',type(exc).__name__,flush=True)
    if doc is None:
        doc=partial(out,data,figures)
    status='미승인 재현본' if data else '미승인 자료본 · 원고 생성 전 중단'
    for section in doc.sections:
        header=section.header.paragraphs[0]
        header.text=''
        label=header.add_run(status+'  |  '+stage)
        label.bold=True
        label.font.size=Pt(10)
        label.font.color.rgb=RGBColor.from_string('932B1D')
    doc.core_properties.content_status='Unapproved'
    target=out/'unapproved.docx'
    doc.save(target)
    record=dict(approved=False,stage=stage,mode=mode,figures=figures,
                source=folder.relative_to(out).as_posix() if folder else None,sha256=digest(target))
    (out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    return target
