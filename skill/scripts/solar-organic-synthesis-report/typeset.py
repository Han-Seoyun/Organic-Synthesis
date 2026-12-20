"""Typeset the Solar response without rewriting it. Run from the exam project root."""
import json, sys, re, shutil, subprocess, tempfile
from pathlib import Path
from docx import Document
from korean_check import caption_text, validate, verified, PANELS, EXTRA_FIGURES
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_TAB_ALIGNMENT

from figure_style import WIDTH_CM

TABLE_FONT_PT = 11

def column_sizes(rows):
    """Measure 11 pt text at 4x resolution and distribute the printable 171 mm."""
    from PIL import ImageFont
    from matplotlib.font_manager import findfont,FontProperties
    def face(family,bold):
        prop=FontProperties(family=family,weight='bold' if bold else 'normal')
        return ImageFont.truetype(findfont(prop),TABLE_FONT_PT*4)
    fonts=[(face('Malgun Gothic',b),face('Calibri',b)) for b in (False,True)]
    def width(text,bold):
        kr,en=fonts[bold]
        parts=re.findall(r'[가-힣]+|[^가-힣]+',text)
        return sum((kr if '가'<=v[0]<='힣' else en).getlength(v) for v in parts)*2.54/288+.48
    minimum,ideal=[],[]
    for col in zip(*rows):
        ideal.append(max(width(v,i==0) for i,v in enumerate(col)))
        minimum.append(max(1.25,max(width(word,i==0) for i,v in enumerate(col)
                                    for word in (v.split() or ['']))))
    total=sum(ideal)
    if total<=17.1:
        return [v+(17.1-total)/len(ideal) for v in ideal]
    floor=sum(minimum)
    if floor>=17.1:
        return [v*17.1/floor for v in minimum]
    return [m+(v-m)*(17.1-floor)/(total-floor) for v,m in zip(ideal,minimum)]


def highlights(rows):
    from evidence_guard import HEADERS
    head=rows[0]
    body=list(enumerate(rows[1:],1))
    if not body:return set()
    if head==HEADERS['conditions']:
        gaps={i:abs(float(r[2])-float(r[4])) for i,r in body}
        return {(i,j) for i,g in gaps.items() if g and g==max(gaps.values()) for j in (2,4)}
    if head==HEADERS['yields']:
        values={i:float(r[2]) for i,r in body}
        low,high=min(values.values()),max(values.values())
        return {(i,2) for i,v in values.items() if low!=high and v in (low,high)}
    if head==HEADERS['harness']:
        return {(i,1) for i,r in body if int(r[1].split('/')[0])<int(r[1].split('/')[1])}
    return set()


def compose(out,a,layout):
    validate('manuscript',a)
    if any(b['kind']=='table' and b.get('name') for b in a['blocks']):
        from course_tables import materialize,report_tables,tables
        from evidence_data import load_facts
        a=materialize(a,report_tables(tables(load_facts())))
    if set(layout) - {'break_before', 'width_cm'}:
        raise ValueError('Unsupported layout setting')
    breaks = set(layout.get('break_before', []))
    widths = layout.get('width_cm', {})
    if not breaks <= {b['id'] for b in a['blocks'] if b['kind']=='heading'}:
        raise ValueError('Invalid section break')
    if set(widths)-PANELS.keys()-EXTRA_FIGURES.keys():
        raise ValueError('Unknown figure')
    d = Document()
    d.core_properties.author = 'Upstage Solar Mini 4.5'
    d.core_properties.title = a['title']
    d.core_properties.comments = ''
    s = d.sections[0]
    s.orientation = WD_ORIENT.PORTRAIT
    s._sectPr.find(qn('w:cols')).set(qn('w:num'), '1')
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin=s.right_margin=Cm(1.95)
    s.top_margin=s.bottom_margin=Cm(1.87)
    s.header_distance=s.footer_distance=Cm(.85)
    navy='153451'
    teal='146864'
    def style(r,size=11,color='192A36',bold=False,font='Malgun Gothic'):
        r.font.name=font
        r._r.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '맑은 고딕')
        r.font.size=Pt(size)
        r.font.color.rgb=RGBColor.from_string(color)
        r.bold=bold
        return r
    base=d.styles['Normal']
    base.font.name='Malgun Gothic'
    base.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), '맑은 고딕')
    base.font.size=Pt(11)
    base.paragraph_format.line_spacing=Pt(15)
    base.paragraph_format.space_before=Pt(3)
    base.paragraph_format.space_after=Pt(6)
    def fmt(p,line=14,before=0,after=5):
        f=p.paragraph_format
        f.line_spacing=Pt(line)
        f.space_before=Pt(before)
        f.space_after=Pt(after)
        return p
    def elem(tag,**kw):
        node=OxmlElement('w:'+tag)
        for k,v in kw.items():node.set(qn('w:'+k),str(v))
        return node
    for part,key,edge in [(s.header,'running','bottom'),(s.footer,'version','top')]:
        p=fmt(part.paragraphs[0],12,0,0)
        if key=='running':
            # Use only the right tab, without the Header style's inherited center tab.
            p.style='Normal'
            width=s.page_width-s.left_margin-s.right_margin
            p.paragraph_format.tab_stops.add_tab_stop(width,WD_TAB_ALIGNMENT.RIGHT)
            style(p.add_run(a[key]),9,teal,True,'Calibri')
            style(p.add_run('\t20251261 한서윤'),9,teal,True,'Calibri')
        border=elem('pBdr')
        border.append(elem(edge,val='single',sz=6,space=4,color='A9C7CA'))
        p._p.get_or_add_pPr().append(border)
        if key=='version':
            p.alignment=1
            p._p.append(elem('fldSimple',instr='PAGE'))
    def head(text,key=None,title=False):
        p=fmt(d.add_paragraph(style='Title' if title else 'Heading 1'),31 if title else 23,5,6)
        p.paragraph_format.page_break_before=key in breaks
        p.paragraph_format.keep_with_next=True
        p.paragraph_format.keep_together=True
        r=style(p.add_run(text),22 if title else 16,navy,True,'Calibri')
        # Korean syllables may wrap in the middle of a word. A small amount of
        # title-only character tightening keeps the supplied wording intact and
        # avoids isolated final syllables without reducing the required 22 pt.
        if title:
            r._r.get_or_add_rPr().append(elem('spacing',val=-2))

    def caption(text,with_interpretation=False,*,figure=False):
        p=fmt(d.add_paragraph(style='Caption'),15 if figure else 13,2,6)
        style(p.add_run(text),11 if figure else 10,'364F62').italic=False
        p.paragraph_format.keep_together=True
        p.alignment=1
        p.paragraph_format.keep_with_next=with_interpretation

    def fig(name,text,with_interpretation=False):
        p=d.add_paragraph()
        p.alignment=1
        f=p.paragraph_format
        f.line_spacing=1.0
        f.space_before=f.space_after=Pt(0)
        f.keep_with_next=True
        cm=widths.get(name,WIDTH_CM)
        if cm != WIDTH_CM:
            raise ValueError("Figure width must be 17 cm to preserve 11 pt titles")
        pic=p.add_run().add_picture(str(out/'figures'/(name+'.png')),width=Cm(cm))
        pic._inline.docPr.set('descr',text)
        caption(text,with_interpretation=with_interpretation,figure=True)

    def table(rows,name=None):
        t=d.add_table(rows=len(rows),cols=len(rows[0]))
        t.autofit=False
        t.alignment=1
        widths_cm={
            'electron_flow':[2.15,3.55,4.55,3.05,3.8],
            'condition_candidates':[1.6,2.6,3.1,2.05,2.25,5.5],
            'model_settings':[1.4,2.6,4.36,5.0,3.74],
            'phase':[1.4,4.9,3.65,3.3,3.85],
            'yields':[3.85,3.25,2.5,2.5,2.5,2.5],
        }
        column_widths=widths_cm.get(name) or column_sizes(rows)
        if len(column_widths)!=len(rows[0]) or abs(sum(column_widths)-17.1)>0.01:
            raise ValueError('Unexpected table width')
        accents=highlights(rows)
        for col,w in zip(t.columns,column_widths):
            col.width=Cm(w)
        for i,row in enumerate(t.rows):
            row._tr.get_or_add_trPr().append(elem('cantSplit'))
            for j,c in enumerate(row.cells):
                w=column_widths[j]
                c.width=Cm(w)
                c._tc.get_or_add_tcPr().append(elem('shd',fill=navy if not i else ('E7F1F3' if i%2 else 'F5F8FA')))
                pad=3 if name in widths_cm or name=='yields' else 6
                p=fmt(c.paragraphs[0],14,pad,pad)
                c.vertical_alignment=1
                # Join the first two data rows to the header and the last two to the caption.
                p.paragraph_format.keep_with_next=(i<2 or i>=len(rows)-2)
                p.alignment=1 if j or not i else 0
                mark=(i,j) in accents
                ink='FFFFFF' if not i else ('B32025' if mark else navy)
                if i and ((name in ('electron_flow','model_settings') and j>=1)
                          or (name=='condition_candidates' and j in (2,5))):
                    p.alignment=0
                r=style(p.add_run(rows[i][j]),TABLE_FONT_PT,ink,not i or mark,'Calibri')
                if name=='model_settings' and i and j==2:
                    from model_settings import REPOS
                    link=elem('hyperlink')
                    link.set(qn('r:id'),p.part.relate_to(REPOS[rows[i][1]],RT.HYPERLINK,is_external=True))
                    r.font.color.rgb=RGBColor.from_string(teal)
                    r.underline=True
                    link.append(r._r)
                    p._p.append(link)
        t.rows[0]._tr.get_or_add_trPr().append(elem('tblHeader'))

    head(a['title'],title=True)
    sequence={'figure':0,'table':0}
    for index,b in enumerate(a['blocks']):
        if b['kind'] in sequence:
            kind=b['kind']
            sequence[kind]+=1
            legend=caption_text(b,sequence[kind])
        if b['kind']=='heading':
            head(b['text'],b['id'])
        elif b['kind']=='paragraph':
            for line in b['text'].splitlines():
                if line.strip():
                    p=fmt(d.add_paragraph(),15,3,6)
                    p.paragraph_format.keep_together=False
                    p.paragraph_format.widow_control=True
                    style(p.add_run(line),11)
        elif b['kind']=='figure':
            follows_with_interpretation=(index+1 < len(a['blocks']) and
                                         a['blocks'][index+1]['kind']=='paragraph')
            fig(b['name'],legend,follows_with_interpretation)
        elif b['kind']=='table':
            table(b['rows'],b.get('name'))
            caption(legend)
    if a['refs']:
        head(a['refheading'])
    for i,(label,url) in enumerate(a['refs'],1):
        assert url.startswith('https://') and ' ' not in url,url
        # Compact references use the available space at the end of the report.
        # The 10 pt citation text remains unchanged and can flow naturally.
        p=fmt(d.add_paragraph(),12,0,1)
        p.paragraph_format.keep_together=False
        style(p.add_run(f'[{i}]  '),10,navy,True)
        link=elem('hyperlink')
        link.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
        r=style(p.add_run(label),10,teal)
        r.underline=True
        link.append(r._r)
        p._p.append(link)
    return d


def layout_metrics(pdf, title):
    """Measure actual line breaks and unused space, excluding running header/footer."""
    import xml.etree.ElementTree as ET
    raw=subprocess.check_output(['pdftotext','-bbox-layout','-enc','UTF-8',str(pdf),'-'], timeout=45)
    pages=ET.fromstring(raw).findall('.//{*}page')
    if not pages:
        raise ValueError('No PDF layout data')
    gaps=[]
    title_lines=[]
    last_lines=[]
    for i,page in enumerate(pages):
        height=float(page.get('height'))
        lines=[]
        for line in page.findall('.//{*}line'):
            top,bottom=float(line.get('yMin')),float(line.get('yMax'))
            if top < 40 or bottom > height-39:
                continue
            value=''.join(w.text or '' for w in line.findall('{*}word'))
            lines.append((top,bottom,value))
        lines.sort()
        gaps.append(round(max(0,height-53-max((y for _,y,_ in lines),default=53)),1))
        if not i:
            title_lines=[v for y,z,v in lines if z-y>21 and y<120]
        last_lines=[v for _,_,v in lines]
    # Title height can vary across renderers. Only classify identifiable title breaks.
    key=''.join(title.split())
    split=False
    punctuation_start=False
    balance=0
    if len(title_lines)>1 and key.startswith(title_lines[0]):
        boundary=len(title_lines[0])
        split=boundary not in {len(''.join(title.split()[:i])) for i in range(1,len(title.split())+1)}
        punctuation_start=any(line.startswith(('·', '•', ',', '.', '、', '。')) for line in title_lines[1:])
        balance=max(map(len,title_lines))-min(map(len,title_lines))
    tail=len(pages)>1 and gaps[-1]>440 and any(re.match(r'^\[\d+\]',s) for s in last_lines)
    return dict(pages=len(pages),bottom_gap_pt=gaps,title_midword=split,
                title_punctuation_start=punctuation_start,title_line_imbalance=balance,
                short_references=tail)


def tune(doc,variant):
    # Keep all text, body metrics and font sizes unchanged.
    if variant==0:
        return
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(3)
    if variant in (2,3,4):
        # Reflow whitespace first. A shrunken bitmap also shrinks its title.
        for p in doc.paragraphs:
            if p.style.name in ("Normal","Caption") and p.text:
                p.paragraph_format.space_after=Pt({2:4,3:3,4:2}[variant])
                if variant in (3,4):
                    p.paragraph_format.space_before=Pt(1)
                if variant==4 and p.style.name=='Normal':
                    p.paragraph_format.line_spacing=Pt(14)
    if variant==4:
        for p in doc.paragraphs:
            if p.text.startswith('['):
                p.paragraph_format.line_spacing=Pt(10.5)
                p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(0)


def save_checked(doc,out,*,optimize=False):
    """Compare rendered alternatives, then commit the best eligible layout atomically."""
    import io
    office=shutil.which('soffice') or shutil.which('libreoffice') or 'C:/Program Files/LibreOffice/program/soffice.com'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        work=Path(name).resolve()
        source=io.BytesIO()
        doc.save(source)
        candidates=[]
        for variant in range(5 if optimize else 1):
            current=Document(io.BytesIO(source.getvalue()))
            tune(current,variant)
            if variant and (candidates[0][2]['title_midword'] or
                            candidates[0][2]['title_punctuation_start'] or
                            candidates[0][2]['title_line_imbalance']>12):
                title=current.paragraphs[0]
                # Adjust only line width, never insert or remove manuscript characters.
                title.paragraph_format.right_indent=Cm(1 if variant==1 else 2.7)
            draft=work/f'layout-{variant}.docx'
            current.save(draft)
            subprocess.run([office,'-env:UserInstallation='+(work/'profile').as_uri(),
                            '--headless','--convert-to','pdf','--outdir',str(work),str(draft)],
                           check=True,timeout=180)
            pdf=draft.with_suffix('.pdf')
            info=subprocess.check_output(['pdfinfo',str(pdf)],timeout=30)
            match=re.search(rb'(?m)^Pages:\s+(\d+)',info)
            if not match or int(match[1])<1:
                raise ValueError('Unable to confirm rendered page count')
            pages=int(match[1])
            stats=layout_metrics(pdf,current.core_properties.title)
            if stats['pages']!=pages:
                raise ValueError('Conflicting PDF page counts')
            excessive=sum(max(0,x-155) for x in stats['bottom_gap_pt'][:-1])
            score=(pages>20, stats['short_references'], stats['title_midword'],
                   stats['title_punctuation_start'], stats['title_line_imbalance'],
                   any(x>260 for x in stats['bottom_gap_pt'][:-1]), excessive, variant)
            candidates.append((score,draft,stats))
            if not any(score[:-1]):
                break
        _,best,stats=min(candidates,key=lambda item:item[0])
        pages=stats['pages']
        if pages>20:
            raise ValueError(f'{pages} pages exceeds 20. Adjust layout or regenerate with Solar Mini 4.5 MAX.')
        with tempfile.TemporaryDirectory(dir=out) as staging:
            target=Path(staging)/'report_draft.docx'
            shutil.copyfile(best,target)
            target.replace(out/target.name)
        rendered=out/'report_rendered.pdf'
        shutil.copyfile(best.with_suffix('.pdf'),rendered)
        from layout_review import review_layout, write_review
        review=review_layout(out/'report_draft.docx',rendered,out,stats)
        write_review(review,out)
        automatic_status=review['automatic_review']['status']
        if automatic_status=='pass':
            with tempfile.TemporaryDirectory(dir=out) as staging:
                approved=Path(staging)/'report.docx'
                shutil.copyfile(out/'report_draft.docx',approved)
                approved.replace(out/approved.name)
        record={'selected':best.stem,'candidates':{f.stem:s for _,f,s in candidates},
                'automatic_visual_review':automatic_status,
                'human_visual_review':'not_performed'}
        (out/'layout_checks.json').write_text(json.dumps(record,indent=2),encoding='utf8')
        return pages

if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    manuscript=verified(out,'manuscript')
    from result_checks import publication_checks
    if publication_checks(manuscript,labels=verified(out,'labels4'))!=json.loads((out/'result_checks.json').read_text('utf8')):
        raise ValueError('Result trace differs from the approved manuscript')
    from evidence_guard import verify_audit
    verify_audit(out,manuscript)
    path=out/'layout.json'
    layout=json.loads(path.read_text('utf-8-sig')) if path.exists() else {}
    print('Rendered pages:',save_checked(compose(out,manuscript,layout),out,optimize=True))
