"""Offline fixtures for article evidence, without generating a manuscript or saving a DOCX."""
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from docx.oxml.ns import qn

from course_tables import export_evidence, materialize, tables, report_tables
from evidence_guard import audit_prompt, check_claims, EvidenceError, load_facts, validate_manuscript
from model_settings import REPOS
from test_evidence_guard import sample
from test_typeset import fixture
from typeset import compose


class CourseTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts=load_facts()
        cls.raw=tables(cls.facts)
        cls.rows=report_tables(cls.raw)

    def test_w9_evidence_and_alternatives(self):
        r=self.raw
        self.assertEqual({k:len(v)-1 for k,v in r.items()},dict(
            electron_flow=7, conditions=7, yields=20, harness=3, condition_candidates=18,
            alternative_candidates=15, model_settings=6, phase=16, acid_base=3, neighbors=3))
        self.assertIn("C=O π → O",r["electron_flow"][1][2])
        self.assertIn("동시에",r["electron_flow"][2][2])
        self.assertIn("미확정",r["electron_flow"][4][3])
        self.assertIn("환원제 미기재",r["electron_flow"][-1][-1])
        self.assertEqual([x[-1] for x in r["acid_base"][1:]],["+3.12","+7.493","-1.356"])
        self.assertEqual([x[1] for x in r["neighbors"][1:]],["2.326","2.931","3.234"])
        self.assertEqual([x[-1] for x in r["phase"] if x[1]=="디에틸아민"],["기체","액체"])
        self.assertIn("추가 성분 없음",r["alternative_candidates"][1][2])
        self.assertIn("촉매 [Pd]",r["alternative_candidates"][-1][3])
        self.assertEqual(self.facts["yield_scope"]["input_count"],17)

    def test_seven_report_tables_from_complete_evidence(self):
        from evidence_guard import contract
        from result_checks import publication_checks
        packet=contract(self.facts)
        self.assertEqual(packet["tables"],self.rows)
        self.assertEqual({**self.rows,**packet["source_tables"]},self.raw)
        self.assertEqual({k:len(v)-1 for k,v in self.rows.items()},dict(
            electron_flow=2,condition_candidates=18,yields=3,model_settings=6,
            harness=3,phase=5,acid_base=3))
        self.assertEqual(self.rows["electron_flow"],self.raw["electron_flow"][:3])
        self.assertEqual([r[2:4] for r in self.rows["yields"][1:]],
                         [["63.33","63.30"],["67.19","66.97"],["66.09","66.42"]])
        self.assertEqual([r[4:] for r in self.rows["yields"][1:]],
                         [["0.424","0.280"],["0.380","0.224"],["-0.361","-0.341"]])
        self.assertEqual(sum("FP" in row[1] for row in self.rows["yields"]),2)
        self.assertEqual(next(row[2:] for row in self.rows["phase"] if row[1]=="디에틸아민"),
                         ["끓는점 55.50","기체","액체"])
        self.assertTrue(any('*' in row[2] for row in self.rows['phase']))
        draft=sample()
        draft["blocks"][3]["text"]+=" 조건 63개 중 대안 45개. 수율 원자료 20행과 물성 16행. 거리 2.931 Å."
        trace=publication_checks(draft,self.facts)
        self.assertEqual(len(trace["tables"]),7)
        self.assertIn("conditions",trace["figures"])
        self.assertIn("distance",trace["figures"])
        for excluded in ("conditions","alternative_candidates","neighbors"):
            extra=deepcopy(draft)
            extra["blocks"].append(dict(kind="table",name=excluded,caption="시험"))
            with self.assertRaises(EvidenceError):
                publication_checks(extra,self.facts)
            with self.assertRaisesRegex(ValueError,"Unverified"):
                materialize(extra,self.rows)

    def test_do_not_combine_different_yields(self):
        full=deepcopy(self.raw)
        full["yields"][15][2]="61.00"
        with self.assertRaises(ValueError):
            report_tables(full)

    def test_require_exactly_one_source_per_table(self):
        draft=sample()
        for key in self.rows:
            copy=deepcopy(draft)
            b=next(b for b in copy["blocks"] if b["kind"]=="table" and b["name"]==key)
            copy["blocks"].remove(b)
            with self.subTest(missing=key),self.assertRaisesRegex(EvidenceError,"필수 표"):
                validate_manuscript(copy,self.facts)
        b=next(b for b in draft["blocks"] if b.get("name")=="electron_flow")
        b["rows"]=[["수정"]]
        with self.assertRaisesRegex(EvidenceError,"원자료"):
            validate_manuscript(draft,self.facts)
        with self.assertRaisesRegex(ValueError,"Unverified"):
            materialize(draft,self.rows)
        del b["rows"]
        draft["blocks"].append(b)
        with self.assertRaisesRegex(EvidenceError,"필수 표"):
            validate_manuscript(draft,self.facts)

    def test_audit_and_layout_receive_the_same_rows(self):
        original=sample()
        before=deepcopy(original)
        shown=json.loads(audit_prompt(original,{},self.facts).rsplit("\n검사 대상\n",1)[-1])
        self.assertEqual(original,before)
        self.assertEqual({b["name"]:b["rows"] for b in shown["blocks"] if b["kind"]=="table"},self.rows)
        a=fixture(1,1)
        a["blocks"].extend({k:v for k,v in b.items() if k!="rows"}
                           for b in original["blocks"] if b["kind"]=="table")
        doc=compose(Path("."),a,{})
        self.assertEqual(len(doc.tables),len(self.rows))
        for table in doc.tables:
            text_runs=table._tbl.xpath(".//w:r[w:t]")
            self.assertTrue(text_runs)
            self.assertTrue(all(r.xpath("./w:rPr/w:sz/@w:val")==["22"] for r in text_runs))
            self.assertAlmostEqual(sum(c.width.cm for c in table.columns),17.1,places=2)
            self.assertTrue(table._tbl.xpath(".//w:tblHeader"))
            self.assertEqual(len(table.rows),len(table._tbl.xpath(".//w:cantSplit")))
        linked=[doc.part.rels[node.get(qn('r:id'))].target_ref
                for node in doc._element.xpath(".//w:tbl//w:hyperlink")]
        self.assertEqual(linked,list(REPOS.values()))
        self.assertEqual(original,before)

    def test_render_selected_tables_at_eleven_points(self):
        from typeset import save_checked
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            article=fixture(1,1)
            for i,name in enumerate(self.rows,1):
                article["blocks"].append(dict(kind="table",name=name,caption=f"서식 시험 {i}번"))
            save_checked(compose(out,article,{}),out)
            review=json.loads((out/"review.json").read_bytes())
            self.assertEqual(review["automatic_review"]["errors"],[])
            self.assertEqual(len(review["checks"]["table_captions"]),7)
            self.assertTrue((out/"report.docx").is_file())

    def test_scientific_scope(self):
        for msg in ("학습 범위와 가까운 반응일수록 예측 오차가 작아지는 경향이 있다.",
                    "유사도가 높을수록 오차가 줄어든다.",
                    "60.61°C에서 중간체의 녹는점보다 높다.",
                    "모든 모델을 동일 환경에서 새로 실행했다.",
                    "이번 Yield-BERT는 Buchwald–Hartwig로 학습되었다."):
            with self.subTest(msg=msg),self.assertRaises(EvidenceError):
                check_claims(msg,self.facts)
        check_claims("FP 3위는 −8.76°C, 대안 Graph는 30.80°C였다. Parrot은 온도를 제공하지 않았다.",self.facts)

    def test_offline_export(self):
        with TemporaryDirectory() as tmp:
            export_evidence(tmp,self.facts)
            folder=Path(tmp)/"tables"
            self.assertEqual(len(list(folder.glob("*.csv"))),11)
            self.assertTrue(all(p.suffix in (".csv",".json") for p in folder.iterdir()))
            manifest=json.loads((folder/"manifest.json").read_bytes())
            from report_sources import INDEX_FILE, ROOT, reference_guide
            self.assertIn('visual_sources.json',manifest['files'])
            index=json.loads((folder/'visual_sources.json').read_bytes())
            self.assertEqual(INDEX_FILE.read_text(encoding="utf-8"),reference_guide())
            self.assertEqual(len(index["items"]["figure"]),13)
            self.assertEqual(set(index["items"]["table"]),set(report_tables(tables(self.facts))))
            self.assertNotEqual(index['items']['figure']['yields'],index['items']['table']['yields'])
            for items in index["items"].values():
                for spec in items.values():
                    for relative in spec["sources"]:
                        self.assertIn('(lidocaine/'+relative+')',reference_guide())
                        self.assertEqual(index["sha256"][relative],hashlib.sha256((ROOT/relative).read_bytes()).hexdigest())
            for name,digest in manifest["files"].items():
                self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),digest)
            with (folder/"all_candidates.csv").open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))),84)
            r=json.loads((folder/"all_candidates.json").read_bytes())
            self.assertEqual(sum(x["used_for_yield_comparison"] for x in r),13)
            self.assertFalse(any(x["used_for_yield_comparison"] and x["step_id"]=="U1"
                                 and x["model"]=="v2_fp" for x in r))
            with self.assertRaises(FileExistsError):
                export_evidence(tmp,self.facts)


if __name__=="__main__":
    unittest.main()
