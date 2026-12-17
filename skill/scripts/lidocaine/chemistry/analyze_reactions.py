"""Audit the seven frozen lidocaine reactions and draw the two core mechanisms."""
from __future__ import annotations

import csv
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib
import numpy as np
from matplotlib.patches import FancyArrowPatch,FancyBboxPatch
import rdkit
from rdkit import Chem
from rdkit.Chem import Draw, rdMolDescriptors

HERE = (Path(__file__).resolve().parents[3] / 'references/lidocaine/chemistry')
STEPS = HERE.parent / "inputs" / "steps.json"
OUT_JSON = HERE / "summary.json"
OUT_CSV = HERE / "reaction_audit.csv"
OUT_PNG = HERE / "mechanism.png"
OUT_MANIFEST = HERE / "run_manifest.json"

CLASSIFICATION = {
    "S1": {
        "name_ko": "친핵성 아실 치환에 의한 아마이드 형성",
        "bond_change": "2,6-dimethylaniline의 N과 chloroacetyl chloride의 carbonyl C 사이 C–N 결합 형성",
        "mechanism": "아닐린 N의 비공유 전자쌍이 carbonyl C를 공격하고 C=O π 전자가 O로 이동한다. 사면체 중간체가 붕괴하면서 O의 전자가 C=O를 재형성하고 Cl−가 이탈한다. 염기가 N–H의 양성자를 제거한다.",
        "formal_charge": "공격 직후 N은 양전하, O는 음전하를 띨 수 있으며 탈양성자화와 C=O 재형성 뒤 중성 amide가 된다.",
        "roles": {"2,6-dimethylaniline": "친핵체", "chloroacetyl chloride": "acyl electrophile", "base": "생성 HCl 포착 및 N 탈양성자화", "DCM": "비친핵성 반응 매질"},
        "encoding_scope": "주생성물 중심. HCl 또는 염의 생성은 Reaction SMILES에 생략됨",
    },
    "S2": {
        "name_ko": "디에틸아민의 SN2 치환",
        "bond_change": "diethylamine N과 chloroacetamide의 CH2 사이 C–N 결합 형성 및 C–Cl 결합 절단",
        "mechanism": "디에틸아민 N의 비공유 전자쌍이 C–Cl 결합의 반대쪽에서 CH2 탄소를 공격한다. 동시에 C–Cl 결합 전자쌍이 Cl로 이동한다. 이어서 염기가 ammonium 중간체의 N–H를 제거한다.",
        "formal_charge": "결합 형성 직후 치환 생성물 N은 양전하를 띠고 Cl−가 생성될 수 있으며 탈양성자화 뒤 중성 tertiary amine이 된다.",
        "roles": {"diethylamine": "친핵체이며 과량 사용 시 염기", "chloroacetamide": "primary alkyl chloride electrophile", "EtOH": "극성 양성자성 반응 매질"},
        "encoding_scope": "주생성물 중심. ammonium chloride 또는 proton-transfer 산물은 생략됨",
    },
    "U1": {
        "name_ko": "4성분 Ugi 반응과 희생성 산의 고리화",
        "bond_change": "isocyanide, diethylamine, formaldehyde가 리도카인 골격을 형성하고 2-(hydroxymethyl)benzoic acid는 phthalide로 전환",
        "mechanism": "amine과 formaldehyde가 iminium을 만들고 isocyanide가 첨가된다. 2-(hydroxymethyl)benzoic acid가 nitrilium을 포착한 뒤 Mumm rearrangement와 분자내 고리화를 거쳐 lidocaine과 phthalide를 준다.",
        "formal_charge": "Reaction SMILES의 [N+]#[C-]는 isocyanide의 전하분리 공명 표현이다. 이 형식전하는 별도 염을 뜻하지 않는다.",
        "roles": {"2,6-dimethylphenyl isocyanide": "isocyanide component", "diethylamine": "amine component", "formaldehyde": "carbonyl component", "2-(hydroxymethyl)benzoic acid": "재생 가능한 희생성 acid component"},
        "encoding_scope": "현재 생성물 쪽에는 lidocaine만 기록되어 phthalide와 H2O가 생략됨. 수율·조건 모델 입력은 main-product-only 반응 표현으로 표시해야 함",
    },
    "A2": {
        "name_ko": "한 반응식으로 표현된 아실화–치환 결합",
        "bond_change": "S1과 S2의 순변화를 세 반응물에서 표적으로 직접 연결",
        "mechanism": "단일 elementary step으로 해석하지 않는다. amide 형성과 SN2 치환의 순차 과정 또는 telescoped operation의 총괄 표현이다.",
        "formal_charge": "중간체와 산·염 부산물이 생략되어 총괄식만으로 단계별 형식전하를 배정할 수 없다.",
        "roles": {"chloroacetyl chloride": "두 결합 형성을 잇는 bifunctional electrophile", "aniline": "acyl nucleophile", "diethylamine": "alkyl nucleophile"},
        "encoding_scope": "3성분 총괄식이며 U1의 4성분 Ugi 반응과 별개",
    },
    "A3": {
        "name_ko": "에스터 aminolysis에 의한 아마이드 형성",
        "bond_change": "2,6-dimethylaniline N과 ester carbonyl C 사이 C–N 결합 형성 및 ethoxy group 치환",
        "mechanism": "aniline의 acyl substitution 후보로 분류한다. 반응성 낮은 ester와 입체장애 aniline 조합이므로 활성화 조건과 실제 수율 검증이 필요하다.",
        "formal_charge": "사면체 중간체의 N+/O− 전하분리를 거쳐 ethanol 또는 ethoxide 유도체가 이탈하는 것으로 표현할 수 있다.",
        "roles": {"2,6-dimethylaniline": "친핵체", "ethyl ester": "acyl donor"},
        "encoding_scope": "주생성물만 기록되어 ethanol 관련 부산물이 생략됨",
    },
    "A4": {
        "name_ko": "디에틸아민의 SN2 bromide 치환",
        "bond_change": "S2의 leaving group을 Cl에서 Br로 바꾼 C–N 결합 형성",
        "mechanism": "diethylamine이 primary C–Br 탄소를 backside attack하고 Br−가 이탈한다.",
        "formal_charge": "ammonium–bromide ion pair 형성 뒤 탈양성자화가 필요하다.",
        "roles": {"diethylamine": "친핵체", "bromoacetamide": "alkyl bromide electrophile"},
        "encoding_scope": "주생성물 중심. bromide와 proton-transfer 산물이 생략됨",
    },
    "A5": {
        "name_ko": "선택적 amide reduction으로 N-ethyl기 형성",
        "bond_change": "tertiary acetamide의 N–C(=O) 결합을 N–CH2 결합으로 환원하고 aryl amide는 보존",
        "mechanism": "carbonyl deoxygenation을 동반하는 amide-to-amine reduction 후보이다. 두 amide carbonyl 중 aliphatic tertiary amide만 환원되어야 하므로 chemoselectivity 검증이 핵심이다.",
        "formal_charge": "환원제와 work-up에 따라 iminium 또는 metal-bound 중간체가 가능하며 현재 총괄 Reaction SMILES만으로 단일 전자이동 경로를 확정하지 않는다.",
        "roles": {"reductant/catalyst": "tertiary amide carbonyl의 선택적 환원", "substrate": "두 amide carbonyl을 가진 전구체"},
        "encoding_scope": "이 반응은 N-deacetylation이 아님. 산소를 포함한 환원 부산물과 환원제는 생략됨",
    },
}


def side_formula(smiles: str) -> tuple[Counter, int]:
    atoms: Counter[str] = Counter()
    charge = 0
    for part in filter(None, smiles.split(".")):
        mol = Chem.MolFromSmiles(part)
        if mol is None:
            raise ValueError(f"invalid SMILES: {part}")
        formula = rdMolDescriptors.CalcMolFormula(mol)
        import re
        for element, count in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
            atoms[element] += int(count or 1)
        charge += Chem.GetFormalCharge(mol)
    return atoms, charge


def diff_text(left: Counter, right: Counter) -> str:
    delta = {k: right[k] - left[k] for k in sorted(set(left) | set(right)) if right[k] != left[k]}
    return ", ".join(f"{k}{v:+d}" for k, v in delta.items()) or "원자수 일치"


def audit() -> list[dict]:
    steps = json.loads(STEPS.read_text(encoding="utf-8"))
    rows = []
    for step in steps:
        reactants, products = step["reaction"].split(">>")
        left, left_charge = side_formula(reactants)
        right, right_charge = side_formula(products)
        item = {"step_id": step["id"], "reaction": step["reaction"], **CLASSIFICATION[step["id"]]}
        item.update({
            "reactant_atom_counts": dict(sorted(left.items())),
            "encoded_product_atom_counts": dict(sorted(right.items())),
            "encoded_atom_balance": diff_text(left, right),
            "reactant_formal_charge": left_charge,
            "encoded_product_formal_charge": right_charge,
            "main_product_only": left != right,
        })
        if step["id"] == "U1":
            full, full_charge = side_formula(products + ".O=C1OCc2ccccc21.O")
            item["reconstructed_coproducts"] = ["phthalide", "H2O"]
            item["reconstructed_atom_balance"] = diff_text(left, full)
            item["reconstructed_product_formal_charge"] = full_charge
        rows.append(item)
    return rows


def mol_image(smiles: str):
    mol = Chem.MolFromSmiles(smiles)
    return Draw.MolToImage(mol, size=(760, 230), kekulize=True)


def _electron_flow(ax,steps):
    """Draw explicit electron-pair movements as a readable sequence."""
    ys=np.linspace(.84,.25,len(steps))
    for index,(y,label) in enumerate(zip(ys,steps)):
        box=FancyBboxPatch((.08,y-.055),.84,.11,boxstyle="round,pad=0.016,rounding_size=.018",
                           fc="#EDF5FA",ec="#7EA6C2",lw=1,transform=ax.transAxes)
        ax.add_patch(box)
        ax.text(.5,y,label,ha="center",va="center",fontsize=9.5,color="#174A7E",
                fontweight="bold",transform=ax.transAxes)
        if index<len(steps)-1:
            ax.add_patch(FancyArrowPatch((.5,y-.06),(.5,ys[index+1]+.06),
                         connectionstyle="arc3,rad=.18",arrowstyle="-|>",mutation_scale=13,
                         lw=1.6,color="#C43C35",transform=ax.transAxes))
    ax.text(.5,.08,"전자쌍의 출발 → 도착",ha="center",va="center",fontsize=9,
            color="#C43C35",transform=ax.transAxes)


def draw_mechanism(path=OUT_PNG) -> None:
    plt.rcParams.update({"font.family": "Malgun Gothic", "font.size": 11})
    fig, axes = plt.subplots(2, 3, figsize=(12.4, 7.6), constrained_layout=True,
                            gridspec_kw={"width_ratios": [1.18, 1.0, 1.18]})
    panels = [
        ("(a) 친핵성 아실 치환에 의한 아마이드 형성",
         "Cc1cccc(C)c1N.O=C(Cl)CCl", "Cc1cccc(C)c1NC(=O)CCl",
         ["아닐린 N 비공유쌍 → 카보닐 C","C=O π 전자쌍 → O",
          "O 비공유쌍 → C=O 재형성","C–Cl σ 전자쌍 → Cl$^-$","N–H σ 전자쌍 → N"]),
        ("(b) 디에틸아민의 SN2 치환",
         "CCNCC.Cc1cccc(C)c1NC(=O)CCl", "CCN(CC)CC(=O)Nc1c(C)cccc1C",
         ["디에틸아민 N 비공유쌍 → CH₂","C–Cl σ 전자쌍 → Cl$^-$",
          "암모늄 N–H σ 전자쌍 → N"]),
    ]
    for row, (title, reactants, product, electron_flow) in enumerate(panels):
        for ax in axes[row]:
            ax.axis("off")
        axes[row, 0].imshow(mol_image(reactants))
        axes[row, 0].set_title(title + "\n반응물", loc="left", fontsize=12, fontweight="bold", pad=7)
        _electron_flow(axes[row,1],electron_flow)
        axes[row, 2].imshow(mol_image(product))
        axes[row, 2].set_title("주생성물", fontsize=11, pad=7)
    fig.suptitle("리도카인 문헌 경로의 결합 형성과 전자 이동", fontsize=17, fontweight="bold")
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figure-only',type=Path)
    args=parser.parse_args()
    if args.figure_only:
        args.figure_only.parent.mkdir(parents=True,exist_ok=True)
        draw_mechanism(args.figure_only)
        return
    rows = audit()
    payload = {
        "schema_version": "1.0",
        "target": "lidocaine free base",
        "source": "../inputs/steps.json",
        "course_alignment": ["새 결합과 작용기 변화", "전자쌍의 출발점과 도착점", "형식전하 변화", "시약·촉매·용매의 역할"],
        "critical_findings": [
            "A5는 N-deacetylation이 아니라 선택적 amide reduction 후보이다.",
            "A2의 3성분 총괄식과 U1의 4성분 Ugi 반응은 서로 다른 경로이다.",
            "U1의 main-product-only Reaction SMILES는 phthalide와 H2O를 생략하며 이를 포함하면 원자수가 일치한다.",
        ],
        "reactions": rows,
        "visualization": {"file": "mechanism.png", "dpi": 300, "figure_size_inches": [12.4, 7.6], "font": "Malgun Gothic"},
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["step_id", "name_ko", "bond_change", "encoded_atom_balance", "main_product_only", "encoding_scope"])
        writer.writeheader()
        writer.writerows({key: row[key] for key in writer.fieldnames} for row in rows)
    draw_mechanism()
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "schema_version": "1.0",
        "status": "completed",
        "command": "python analyze_reactions.py",
        "input": {"path": "../inputs/steps.json", "sha256": digest(STEPS)},
        "software": {"python": __import__("sys").version.split()[0], "rdkit": rdkit.__version__, "matplotlib": matplotlib.__version__},
        "outputs": {path.name: {"sha256": digest(path), "bytes": path.stat().st_size} for path in (OUT_JSON, OUT_CSV, OUT_PNG)},
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT_JSON.name}, {OUT_CSV.name}, {OUT_PNG.name}, {OUT_MANIFEST.name}")


if __name__ == "__main__":
    main()
