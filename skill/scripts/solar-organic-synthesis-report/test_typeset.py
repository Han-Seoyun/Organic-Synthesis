"""Offline layout regression tests. No research data, API requests or published files."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from docx.shared import Pt
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from typeset import compose, save_checked
from layout_review import review_layout


def fixture(sections, paragraphs):
    blocks=[]
    for i in range(sections):
        blocks.append(dict(kind='heading',id=str(i),text=f'시험 구역 {i}'))
        for j in range(paragraphs):
            blocks.append(dict(kind='paragraph',text=f'시험 문단 {i} {j}. '+('줄 바꿈 시험 문구입니다. '*10)))
    return dict(title='조판 시험',running='시험',blocks=blocks,refheading='참고 자료',refs=[])


class LayoutTest(unittest.TestCase):
    def test_flow(self):
        a=fixture(9,5)
        a['blocks'].append(dict(kind='table',caption='표 1. 시험',rows=[['가','나'],['1','2']]))
        doc=compose(Path('.'),a,{})
        paras=[p for p in doc.paragraphs if p.style.name=='Normal']
        self.assertEqual([p.text for p in paras],[b['text'] for b in a['blocks'] if b['kind']=='paragraph'])
        self.assertGreater(sum(len(p.text.split()) for p in paras),900)
        self.assertTrue(all(p.runs[0].font.size==Pt(11) for p in paras))
        self.assertEqual(len(doc.tables[0].columns),2)

    def test_layout_rules_preserve_text_and_avoid_orphans(self):
        a=fixture(1,1)
        a['title']='조건과 수율 분석을 위한 조판 시험 제목'
        a['blocks'].append(dict(kind='table',caption='표 1. 시험',
                                rows=[['항목','값'],['첫째','1'],['둘째','2'],['셋째','3']]))
        a['refs']=[[f'시험 출처 {i}',f'https://example.com/{i}'] for i in range(12)]
        doc=compose(Path('.'),a,{})
        self.assertEqual(doc.core_properties.title,a['title'])
        title=next(p for p in doc.paragraphs if p.style.name=='Title')
        self.assertEqual(title.text,a['title'])
        self.assertEqual(title.runs[0].font.size,Pt(22))
        self.assertEqual(doc.paragraphs[1].text,a['blocks'][0]['text'])
        self.assertFalse(any('20251261' in p.text for p in doc.paragraphs))
        section=doc.sections[0]
        header=section.header.paragraphs[0]
        self.assertEqual(header.text,a['running']+'\t20251261 한서윤')
        self.assertEqual(header.runs[-1].font.size,Pt(9))
        tab,=header.paragraph_format.tab_stops
        self.assertEqual(tab.alignment,WD_TAB_ALIGNMENT.RIGHT)
        self.assertEqual(tab.position,section.page_width-section.left_margin-section.right_margin)
        from solar_profile import course_rules
        for labels in (True,False):
            self.assertNotIn('20251261',course_rules(labels=labels))
        spacing=title.runs[0]._r.rPr.find(qn('w:spacing'))
        self.assertEqual(spacing.get(qn('w:val')),'-2')
        table=doc.tables[0]
        for row in table.rows[:2]:
            self.assertTrue(all(c.paragraphs[0].paragraph_format.keep_with_next
                                for c in row.cells))
        self.assertTrue(all(not p.paragraph_format.keep_together
                            for p in doc.paragraphs if p.text.startswith('[')))
        self.assertTrue(all(p.paragraph_format.line_spacing==Pt(12)
                            for p in doc.paragraphs if p.text.startswith('[')))

    def test_title_layout_rejects_punctuation_start_and_prefers_balance(self):
        from typeset import layout_metrics
        import json
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            data=fixture(1,1)
            data['title']='리도카인 유리염기의 합성 경로 예측과 반응 조건·수율 분석'
            save_checked(compose(out,data,{}),out,optimize=True)
            trace=json.loads((out/'layout_checks.json').read_text('utf8'))
            chosen=trace['candidates'][trace['selected']]
            self.assertFalse(chosen['title_midword'])
            self.assertFalse(chosen['title_punctuation_start'])
            self.assertLessEqual(chosen['title_line_imbalance'],12)

    def test_figure_gap_is_downgraded_only_with_measured_nonfit(self):
        from layout_review import _figure_fit_evidence
        xml='''<pdf2xml><page number="1" height="1260" width="890" />
        <page number="2" height="1260" width="890">
          <image top="79" left="97" width="723" height="497" />
          <text top="579" left="86" width="477" height="21">그림 3. 시험</text>
        </page></pdf2xml>'''.encode()
        measured=_figure_fit_evidence(xml,840,[{'page':1,'bottom_gap_pt':344.9}])
        self.assertEqual(len(measured),1)
        self.assertEqual(measured[0]['next_figure_and_caption_pt'],347.3)
        self.assertTrue(measured[0]['cannot_fit'])
        fits=_figure_fit_evidence(xml,840,[{'page':1,'bottom_gap_pt':350.0}])
        self.assertFalse(fits[0]['cannot_fit'])

    def test_known_tables_use_readable_widths_and_long_table_can_split(self):
        a=fixture(1,1)
        rows=[['반응','입력','DRFP (%)','Yield-BERT (raw)']]
        rows.extend([[f'시험 반응 {i}','시험 입력','60.00','0.100'] for i in range(20)])
        a['blocks'].append(dict(kind='table',caption='표 1. 수율 시험',rows=rows))
        doc=compose(Path('.'),a,{})
        table=doc.tables[0]
        self.assertEqual(len(table.rows),21)
        widths=[round(col.width.cm,1) for col in table.columns]
        self.assertAlmostEqual(sum(c.width.cm for c in table.columns),17.1,places=2)
        rows[1][1]='반응 조건과 용매를 포함한 입력'
        wider=compose(Path('.'),a,{}).tables[0]
        self.assertGreater(wider.columns[1].width,table.columns[1].width)
        self.assertTrue(table.rows[-1].cells[0].paragraphs[0].paragraph_format.keep_with_next)
        self.assertFalse(table.rows[2].cells[0].paragraphs[0].paragraph_format.keep_with_next)

    def test_caption_order_and_highlights(self):
        from evidence_guard import load_facts
        from course_tables import report_tables,tables
        from PIL import Image
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'figures').mkdir()
            Image.new('RGB',(400,100),'white').save(root/'figures/target.png')
            a=fixture(1,1)
            a['blocks'].append(dict(kind='figure',name='target',caption='그림 1. 구조'))
            data=report_tables(tables(load_facts()))
            for i,name in enumerate(('condition_candidates','yields','harness'),1):
                a['blocks'].append(dict(kind='table',name=name,caption=f'표 {i}. 결과',rows=data[name]))
            doc=compose(root,a,{})
            captions=[p for p in doc.paragraphs if p.style.name=='Caption']
            self.assertEqual(len(captions),4)
            for i,p in enumerate(captions):
                self.assertEqual(p.alignment,1)
                self.assertEqual(p.runs[0].font.size,Pt(10 if i else 11))
                if i:self.assertEqual(p._p.getprevious().tag,qn('w:tbl'))
                else:self.assertTrue(p._p.getprevious().xpath('.//w:drawing'))
            for t,b in zip(doc.tables,a['blocks'][-3:]):
                self.assertEqual([[c.text for c in row.cells] for row in t.rows],b['rows'])
                red=[r.text for row in t.rows for c in row.cells for r in c.paragraphs[0].runs if str(r.font.color.rgb)=='B32025' and r.bold]
                self.assertEqual(red,{'condition_candidates':[],'yields':[],'harness':['14/17','13/17','16/17']}[b['name']])

    def test_short_references_trigger_layout_retry(self):
        import json
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            data=fixture(1,1)
            data['blocks'].append(dict(kind='table',caption='표 1. 시험',
                rows=[['항목','값']]+[[str(i),'시험'] for i in range(19)]))
            data['refs']=[[f'시험 기록 {i}',f'https://example.com/{i}'] for i in range(9)]
            doc=compose(out,data,{})
            pages=save_checked(doc,out,optimize=True)
            trace=json.loads((out/'layout_checks.json').read_text('utf8'))
            self.assertTrue(trace['candidates']['layout-0']['short_references'])
            self.assertFalse(trace['candidates'][trace['selected']]['short_references'])
            self.assertEqual(pages,1)
            self.assertTrue((out/'review.json').is_file())
            self.assertTrue((out/'failed_items.md').is_file())
            self.assertTrue(list((out/'rendered_pages').glob('page-*.png')))
            self.assertEqual(trace['human_visual_review'],'not_performed')

    def test_wrapped_cells_share_the_caption_page(self):
        import json
        from layout_review import _cell_present,_wrapped_last_row
        self.assertTrue(_cell_present('DCM · Et₃N','DCM Et3N'))
        self.assertTrue(_cell_present('MAE 20.51%p · R² 0.078','MAE 20.51 %p R2 0.078'))
        self.assertFalse(_cell_present('DIPEA','DCM Et3N'))
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            data=fixture(1,1)
            rows=[["첫 열","둘째 열","마지막 열"],["기호","자료","근거"],
                  ["한 줄","한 문단에서 두 줄 이상으로 이어지는 긴 자료의 시험 내용",
                   "다른 열에서 같은 높이로 시작한 긴 문구가 여러 줄에 걸쳐 보인다."]]
            data["blocks"].append(dict(kind="table",caption="긴 셀 줄바꿈 시험",rows=rows))
            doc=compose(out,data,{})
            self.assertEqual(save_checked(doc,out),1)
            table=doc.tables[0]
            pdf=out/"report_rendered.pdf"
            cap="표 1. 긴 셀 줄바꿈 시험"
            self.assertTrue(_wrapped_last_row(pdf,1,table,cap))
            review=json.loads((out/"review.json").read_bytes())
            self.assertEqual(review["automatic_review"]["errors"],[])
            table.rows[-1].cells[-1].text="누락된 셀"
            self.assertFalse(_wrapped_last_row(pdf,1,table,cap))

    def test_mini_author_metadata_and_large_analysis_figures(self):
        from PIL import Image
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            (out/'figures').mkdir()
            Image.new('RGB',(100,100),'white').save(out/'figures/ensemble.png')
            data=fixture(1,1)
            data['blocks'].append(dict(kind='figure',name='ensemble',caption='앙상블 시험'))
            doc=compose(out,data,{})
            self.assertEqual(doc.core_properties.author,'Upstage Solar Mini 4.5')
            from typeset import tune
            for variant in range(4):
                tune(doc,variant)
                self.assertAlmostEqual(doc.inline_shapes[0].width.cm,17,places=2)
            with self.assertRaisesRegex(ValueError, '17 cm'):
                compose(out,data,{'width_cm':{'ensemble':14.4}})

    def test_render_boundary(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            def render(n):
                layout={'break_before':[str(i) for i in range(1,n)]}
                return save_checked(compose(out,fixture(n,1),layout),out)
            self.assertEqual(render(20),20)
            draft=out/'report_draft.docx'
            before=draft.read_bytes()
            with self.assertRaisesRegex(ValueError,'21 pages exceeds 20'):
                render(21)
            self.assertEqual(before,draft.read_bytes())

    def test_automatic_review_is_distinct_from_human_review(self):
        import json
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            save_checked(compose(out,fixture(1,2),{}),out)
            review=json.loads((out/'review.json').read_text('utf8'))
            self.assertIn(review['automatic_review']['status'],('pass','fail'))
            self.assertEqual(review['human_visual_review']['status'],'not_performed')
            self.assertTrue(review['human_visual_review']['required_before_submission'])
            if review['automatic_review']['status']=='pass':
                self.assertTrue((out/'report.docx').is_file())


if __name__=='__main__':
    unittest.main()
