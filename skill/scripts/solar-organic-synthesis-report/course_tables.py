"""Tables linked to frozen records. Prose and captions always come from Solar."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from condition_candidates import all_candidates, condition_rows, alternative_rows
from model_settings import REPOS, model_rows, model_sources

LID = Path(__file__).resolve().parents[2]/"references/lidocaine"
HEADERS = {
    "conditions":["반응","FP 용매","FP (°C)","Graph 용매","Graph (°C)","Parrot 용매"],
    "yields":["반응","입력","DRFP (%)","Yield-BERT (raw)"],
    "harness":["하네스","일치 수","총 토큰","시간 (초)"],
}


def read(name):
    return json.loads((LID/name).read_bytes())


def csv_rows(name):
    with (LID/name).open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def yield_deltas(rows):
    """Percentage-point changes from the unrounded predictions used in the plot."""
    from decimal import Decimal
    values = {(r["step_id"], r["condition_source"]): Decimal(r["drfp_predicted_yield_pct"])
              for r in rows}
    if len(values) != len(rows):
        raise ValueError("Duplicate yield input")
    return {f"{step}/{source}": float(value - values[step, "baseline"])
            for (step, source), value in values.items() if source != "baseline"}


def electron_rows():
    """W9-2. Compact atom/arrow notation keyed to the verified main route."""
    main = read("inputs/run_manifest.json")["route_map"]["traditional"]
    steps = {r["id"]: r["reaction"] for r in read("inputs/steps.json")}
    records = {r["step_id"]: r for r in read("chemistry/summary.json")["reactions"]}
    if main != ["S1","S2"] or any(records[k]["reaction"] != steps[k] for k in steps):
        raise ValueError("Recheck electron allocation for the revised route")
    for key,roles in (("S1",{"2,6-dimethylaniline","chloroacetyl chloride","base","DCM"}),
                      ("S2",{"diethylamine","chloroacetamide","EtOH"})):
        rec = records[key]
        if set(rec["roles"]) != roles or not all(rec.get(k) for k in ("bond_change","mechanism","formal_charge")):
            raise ValueError("Incomplete electron-transfer evidence for "+key)
    if not all(r.get("mechanism") and r.get("roles") and r.get("formal_charge") for r in records.values()):
        raise ValueError("Missing alternative mechanism evidence")
    return [
        ["단계","작용기·결합 변화","전자쌍의 출발 → 도착","형식전하 변화","시약·용매 역할"],
        ["1단계\n아실 치환","산 염화물\n→ 아마이드\n아실 C–N 형성\n아실 C–Cl 절단",
         "아닐린 N 비공유쌍\n→ 카보닐 C\nC=O π → O\nO 비공유쌍 → C=O\n아실 C–Cl → Cl\n염기 비공유쌍 → H\nN–H → N",
         "사면체 N⁺/O⁻\n→ O 중성화\n및 Cl⁻ 이탈\n→ N 중성화\n염기 양성자화",
         "아닐린계 친핵체\n산 염화물은\n친전자체\nDCM은 매질 후보\n산 포착 염기는\n별도 검토"],
        ["2단계\nSN2","알킬 염화물\n→ 3차 아민\nCH₂–N 형성\nCH₂–Cl 절단",
         "디에틸아민 N 비공유쌍\n→ CH₂ 후면\n동시에 C–Cl → Cl\n염기 비공유쌍 → H\nN–H → N",
         "암모늄 N⁺, Cl⁻\n→ 양성자 전달\n아민 중성화\n염기 양성자화",
         "디에틸아민은\n친핵체, 과량이면\n염기 후보\nEtOH는 양성자성\n매질 후보"],
        ["Ugi","이미늄 형성 후 C–C 결합 형성, 아마이드 생성",
         "아민 N → 알데하이드 C\n이소시아나이드 C → 이미늄 C\n카복실레이트 O → 니트릴륨 C",
         "이소시아나이드 N⁺/C⁻는 공명 표기. 이미늄·니트릴륨은 추정 중간체",
         "산 성분은 포착과 재배열에 관여. 원자수지에 phthalide와 물을 가정. FP 용매 미기재"],
        ["세 성분","두 C–N 형성 및 두 C–Cl 절단의 순변화",
         "아닐린 N → 아실 C, 디에틸아민 N → CH₂는 순차 반응 가설",
         "총괄식에서 개별 단계의 전하 순서는 미확정",
         "친핵체 두 종류와 이중 친전자체. 톨루엔은 FP 매질 후보"],
        ["에스터","에스터 → 아마이드\n아실 C–N 형성, C–OEt 절단",
         "아닐린 N → 아실 C\nC=O π → O\nO → C=O, C–OEt → O",
         "사면체 N⁺/O⁻ 형성 후 양성자 전달 가능",
         "에스터는 아실 공여체. FP 톨루엔 조건의 활성화 근거 부족"],
        ["브로민 치환","CH₂–N 형성, CH₂–Br 절단",
         "디에틸아민 N → CH₂ 후면, 동시에 C–Br → Br",
         "암모늄 N⁺ 및 Br⁻ 형성 후 탈양성자화",
         "브로모아마이드는 친전자체, 아민은 친핵체. 톨루엔은 FP 매질 후보"],
        ["아마이드 환원","지방족 아마이드 C=O → CH₂. C–N 보존",
         "환원 등가체 → 카보닐 C, π → O는 가능한 첫 변화. 세부 경로 미확정",
         "이미늄 등 전하 상태는 환원제와 처리 방법에 의존",
         "FP EtOH는 매질 후보. 환원제 미기재. 다른 아마이드의 보존 필요"],
    ]


def phase_rows():
    compounds = {r["id"]:r for r in csv_rows("bonus/epi/summary.csv")}
    names = {"dimethylaniline":"2,6-디메틸아닐린","chloroacetyl_chloride":"Chloroacetyl chloride",
             "dcm":"DCM","s1_intermediate":"클로로아마이드 중간체","diethylamine":"디에틸아민",
             "lidocaine":"리도카인 유리염기","ethanol":"EtOH"}
    rows = [["단계·모델","물질","CAS","녹는점 (°C)","끓는점 (°C)","온도 (°C)","순물질"]]
    def value(c,kind):
        suffix = {"ESTIMATED":"*", "EVIDENCE":""}[c[kind+"_type"]]
        return f"{float(c[kind+'_c']):.2f}"+suffix
    # Include the product and both model temperatures even when absent from the
    # older 11-row EPI handout. Filter the matrix to the actual route components.
    original={(r["step_id"],r["condition_model"],r["compound_id"]):r
              for r in csv_rows("bonus/epi/condition_assessment.csv")}
    for r in csv_rows("ensemble/epi_temperature_matrix.csv"):
        step,model,key=(r[k] for k in ("step_id","condition_model","compound_id"))
        if step not in ("S1","S2"):
            continue
        role_set=({"dimethylaniline","chloroacetyl_chloride","s1_intermediate","dcm"} if step=="S1" else
                  {"s1_intermediate","diethylamine","lidocaine","ethanol" if model.endswith(" FP") else "dcm"})
        if key not in role_set:
            continue
        old=original.pop((step,model,key),None)
        if old and (old["pure_phase_at_temperature"]!=r["pure_phase"] or
                    float(old["temperature_c"])!=float(r["temperature_c"])):
            raise ValueError("EPI source conflict: "+key)
        c = compounds[key]
        temp = float(r["temperature_c"])
        phase = ("solid" if temp < float(c["melting_point_c"]) else
                 "gas" if temp >= float(c["boiling_point_c"]) else "liquid")
        if phase != r["pure_phase"]:
            raise ValueError("EPI phase mismatch: "+key)
        rows.append([r["step_id"][1]+" "+r["condition_model"].split()[-1], names[key],
                     c["resolved_cas"],value(c,"melting_point"),value(c,"boiling_point"),
                     f"{temp:.2f}",{"solid":"고체","liquid":"액체","gas":"기체"}[phase]])
    if original or len(rows)!=17:
        raise ValueError("Incomplete phase comparison")
    return rows


def tables(facts):
    bundle = {name:[head]+facts[name] for name,head in HEADERS.items()}
    w13 = facts["w13"]
    values = w13["pm6"]["amine_pKa_literature"]
    base = values["diethylammonium"]
    sites = {r["site"]:r["mopac_pka"] for r in w13["pm6"]["sites"]}
    acidity = [["비교 대상","산의 pKa","근거","디에틸암모늄\npKa [12]","ΔpKa"]]
    for site,acid,method in [
        ("양성자화 리도카인",values["protonated_lidocaine"],"문헌 [13]"),
        ("Ugi 카복실산 O–H",sites["carboxylic_OH"],"PM6 [11]"),
        ("Ugi 알코올 O–H",sites["benzylic_alcohol_OH"],"PM6 [11]")]:
        acidity.append([site,str(acid),method,str(base),f"{base-acid:+.3f}".rstrip("0")])
    neighbors = [["원자","접근점 거리 (Å)","계수 반경 (Å)"]]
    for atom in w13["distance"]["neighbors"]:
        neighbors.append([atom["element"]+str(atom["atom_1based"]),
                          f"{atom['distance_to_approach_A']:.3f}","3.5"])
    from evidence_data import DISPLAY
    candidates=all_candidates()
    bundle.update(electron_flow=electron_rows(),condition_candidates=condition_rows(candidates),
                  alternative_candidates=alternative_rows(DISPLAY,candidates),
                  model_settings=model_rows(),phase=phase_rows(),acid_base=acidity,
                  neighbors=neighbors)
    for step,_,_,_,_,temp,_ in bundle["phase"][1:]:
        number,model=step.split()
        if temp!=facts["conditions"][int(number)-1][{"FP":2,"Graph":4}[model]]:
            raise ValueError("EPI comparison temperature differs from condition prediction")
    return bundle


def _report_yields(rows):
    """Keep the two chosen steps and the Ugi comparison, merging identical inputs only."""
    from evidence_data import DISPLAY, YIELD_SOURCES
    by_input = {(r["step_id"], r["condition_source"]): r["reaction"]
                for r in csv_rows("inputs/yields/summary.csv")}
    by_label = {(r[0],r[1]):r for r in rows[1:]}
    selected = [["반응","추가 성분 출처","DRFP (%)\n기본","DRFP (%)\n성분 추가",
                 "BERT 원시\n기본","BERT 원시\n성분 추가"]]
    for step in ("S1","S2","U1"):
        name = DISPLAY[step]
        baseline = by_label[name,YIELD_SOURCES["baseline"][0]]
        parrot = by_label[name,YIELD_SOURCES["parrot_top1"][0]]
        if step != "U1":
            fp = by_label[name,YIELD_SOURCES["askcos_fp_selected"][0]]
            if (by_input[step,"parrot_top1"] != by_input[step,"askcos_fp_selected"]
                    or parrot[2:] != fp[2:]):
                raise ValueError("Cannot merge distinct condition inputs or predictions: "+step)
        selected.append([name,"Parrot" if step == "U1" else "Parrot · FP",
                         baseline[2],parrot[2],baseline[3],parrot[3]])
    return selected


def _report_phases(rows):
    """Pair FP/Graph for a given step and substance, retaining solid or gas flags."""
    paired = {}
    for tag,name,cas,mp,bp,temp,phase in rows[1:]:
        step,model = tag.split()
        paired.setdefault((step,name,cas,mp,bp),{})[model]=(temp,phase)
    selected = [["단계","물질","판단 기준 (°C)","FP 순물질 상","Graph 순물질 상"]]
    for (step,name,_,mp,bp),values in paired.items():
        if all(phase=="액체" for _,phase in values.values()):
            continue
        phases = [values[m][1] for m in ("FP","Graph")]
        thresholds = []
        if "고체" in phases:
            thresholds.append("녹는점 "+mp)
        if "기체" in phases:
            thresholds.append("끓는점 "+bp)
        selected.append([step,name," / ".join(thresholds),*phases])
    return selected


def report_tables(source):
    """The DOCX selection is independent of the full ten-table evidence export."""
    return {
        "electron_flow":source["electron_flow"][:3],
        "condition_candidates":source["condition_candidates"],
        "yields":_report_yields(source["yields"]),
        "model_settings":source["model_settings"],
        "harness":source["harness"],
        "phase":_report_phases(source["phase"]),
        "acid_base":source["acid_base"],
    }


def materialize(data,source):
    """Resolve named table references on a copy for audit and typesetting alike."""
    blocks = []
    for b in data["blocks"]:
        if b["kind"] == "table":
            name = b["name"]
            if name not in source or ("rows" in b and b["rows"] != source[name]):
                raise ValueError(f"Unverified table: {name}")
            b = dict(b,rows=source[name])
        blocks.append(b)
    return dict(data,blocks=blocks)


def export_evidence(out,facts):
    """Produce only machine-readable evidence, never a report or a model call."""
    folder = Path(out)/"tables"
    folder.mkdir(parents=True,exist_ok=False)
    def save(name,record):
        (folder/name).write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    for name,rows in tables(facts).items():
        with (folder/(name+".csv")).open("w",encoding="utf-8-sig",newline="") as stream:
            csv.writer(stream).writerows(rows)
    candidates = all_candidates()
    save("all_candidates.json",candidates)
    with (folder/"all_candidates.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["반응","모델","순위","추가 성분","원온도","원단위","온도 (°C)","점수","수율 입력 사용","검토","원본"])
        for r in candidates:
            writer.writerow([r["step_id"],r["model_display"],r["rank"],
                             " · ".join(i["display"] for i in r["condition_components"]),
                             r["temperature_raw"],r["temperature_unit"],r["temperature_c"],r["score"],
                             r["used_for_yield_comparison"],r["screening"]["summary"],r["source"]])
    save("route_reactions.json",read("inputs/steps.json"))
    save("model_sources.json",{"repositories":REPOS,"files":model_sources(),
                               "drfp_replay_code":"skill/scripts/drfp_yield/model.py",
                               "initial_records":read("inputs/run_manifest.json")["models"],
                               "independent_synthex":facts["synthex"]["latest_independent_run"]})
    save("yield_applicability.json",{
        "model_scope":facts["yield_scope"],
        "rows":[{"step":r["step_id"],"input":r["condition_source"],
                 "yieldbert_raw":float(r["yieldbert_raw_output"]),
                 "yieldbert_applicable_as_yield_prediction":False,
                 "drfp_extratrees_estimate_pct":float(r["drfp_predicted_yield_pct"]),
                 "measured_yield_pct":None} for r in csv_rows("inputs/yields/summary.csv")]})
    from report_sources import catalogue
    save("visual_sources.json",catalogue())
    save("manifest.json",{"target":facts["target"],"mode":"offline evidence replay",
          "source_root":"skill/references/lidocaine","candidate_records":len(candidates),
          "files":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(folder.iterdir())}})
