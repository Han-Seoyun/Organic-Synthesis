"""Render the four structure-heavy report figures from frozen evidence.

The caller owns label validation.  This module owns only target.png,
route.png, alternatives.png, and mechanism.png in the requested directory.
"""
from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Draw import rdMolDraw2D

from figure_style import panel, save_panel


INK = "#16324A"
MUTED = "#5F6B76"
ORANGE = (0.99, 0.69, 0.35)
TEAL = (0.31, 0.79, 0.74)
RED = "#B43B31"
BLUE = "#1266A3"
TARGET = "CCN(CC)CC(=O)Nc1c(C)cccc1C"
EXPECTED = {"S1", "S2", "U1", "A2", "A3", "A4", "A5"}


def _mol(smiles: str) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid frozen SMILES: {smiles}")
    return mol


def _steps(lid: Path) -> dict[str, str]:
    raw = json.loads((lid / "inputs/steps.json").read_text(encoding="utf-8-sig"))
    steps = {row["id"]: row["reaction"] for row in raw}
    if set(steps) != EXPECTED:
        raise ValueError("Unexpected frozen reaction inventory")
    product = Chem.MolToSmiles(_mol(TARGET))
    if any(Chem.MolToSmiles(_mol(steps[key].split(">>")[1])) != product
           for key in EXPECTED - {"S1"}):
        raise ValueError("A reaction does not produce the frozen lidocaine target")
    if Chem.MolToSmiles(_mol(steps["S1"].split(">>")[1])) != Chem.MolToSmiles(
            _mol("Cc1cccc(C)c1NC(=O)CCl")):
        raise ValueError("S1 does not produce the frozen chloroacetamide intermediate")
    return steps


def _check_labels(labels: dict) -> None:
    lengths = {"target": 3, "route": 4, "alternatives": 5}
    for key, length in lengths.items():
        value = labels.get(key)
        if not isinstance(value, list) or len(value) != length or not all(
                isinstance(item, str) and item.strip() for item in value):
            raise ValueError(f"Invalid {key} labels")


def _mol_image(smiles: str, width: int, height: int):
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    drawer.drawOptions().padding = 0.07
    drawer.drawOptions().bondLineWidth = 2.8
    drawer.drawOptions().fixedFontSize = round(8.2 * 300 / 72)
    if smiles == 'C=O':
        drawer.drawOptions().atomLabels[0] = 'H<sub>2</sub>C'
    drawer.DrawMolecule(_mol(smiles))
    drawer.FinishDrawing()
    return plt.imread(BytesIO(drawer.GetDrawingText()), format="png")


def _put_mol(fig, box: tuple[float, float, float, float], smiles: str) -> None:
    width = max(180, round(box[2] * fig.get_figwidth() * fig.dpi))
    height = max(120, round(box[3] * fig.get_figheight() * fig.dpi))
    ax = fig.add_axes(box)
    ax.imshow(_mol_image(smiles, width, height), interpolation="lanczos")
    ax.axis("off")


def _weight(smiles: str) -> float:
    # The square root keeps formaldehyde readable without starving lidocaine.
    return max(1.15, rdMolDescriptors.CalcNumHeavyAtoms(_mol(smiles)) ** 0.5)


def _put_reaction(fig, reaction: str, y0: float, height: float) -> None:
    left, right = reaction.split(">>")
    reactants = left.split(".")
    products = right.split(".")
    if len(products) != 1:
        raise ValueError("Report structure panels expect one encoded main product")
    items = reactants + products
    symbols = ["+"] * (len(reactants) - 1) + ["⟶"]
    gap = 0.025
    left_edge, right_edge = 0.035, 0.965
    available = right_edge - left_edge - len(symbols) * gap
    weights = [_weight(smiles) for smiles in items]
    widths = [available * weight / sum(weights) for weight in weights]
    x = left_edge
    for index, (smiles, width) in enumerate(zip(items, widths, strict=True)):
        _put_mol(fig, (x, y0, width, height), smiles)
        x += width
        if index < len(symbols):
            fig.text(x + gap / 2, y0 + height / 2, symbols[index], fontsize=9.5,
                     color=RED if symbols[index] == "⟶" else INK,
                     ha="center", va="center", weight="bold")
            x += gap


def _target(dest: Path, labels: dict) -> None:
    fig = panel("target", 5.5, labels["target"][0])
    ax = fig.add_axes((0.025, 0.18, 0.95, 0.68))
    mol = _mol(TARGET)
    match = mol.GetSubstructMatch(Chem.MolFromSmarts("[NH]-[C](=[O])-[CH2]-[N;X3]"))
    if len(match) != 5:
        raise ValueError("Lidocaine reaction-center match failed")
    n, carbonyl, _, methylene, amine = match
    pairs = [(n, carbonyl), (methylene, amine)]
    colors = [ORANGE, TEAL]
    bond_colors = {mol.GetBondBetweenAtoms(i, j).GetIdx(): color
                   for (i, j), color in zip(pairs, colors, strict=True)}
    drawer = rdMolDraw2D.MolDraw2DCairo(1950, 570)
    drawer.drawOptions().padding = 0.06
    drawer.drawOptions().bondLineWidth = 4
    drawer.drawOptions().minFontSize = 28
    drawer.drawOptions().maxFontSize = 46
    drawer.DrawMolecule(mol, highlightAtoms=[], highlightBonds=list(bond_colors),
                        highlightBondColors=bond_colors)
    drawer.FinishDrawing()
    ax.imshow(plt.imread(BytesIO(drawer.GetDrawingText()), format="png"))
    ax.axis("off")
    ax.text(0.55, 0.50, "①", color="#C45312", weight="bold", fontsize=10,
            transform=ax.transAxes)
    ax.text(0.41, 0.56, "②", color="#087F78", weight="bold", fontsize=10,
            transform=ax.transAxes)
    fig.legend([Line2D([], [], lw=6, color=color) for color in colors],
               [f"① {labels['target'][1]}", f"② {labels['target'][2]}"],
               loc="lower center", ncol=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.015))
    save_panel(fig, dest, "target")


def _rows(fig, reactions: list[str], headings: list[str], notes: list[str],
          top: float = 0.865, bottom: float = 0.035) -> None:
    count = len(reactions)
    height = (top - bottom) / count
    for index, (reaction, heading, note) in enumerate(zip(reactions, headings, notes, strict=True)):
        y0 = top - (index + 1) * height
        _put_reaction(fig, reaction, y0 + 0.22 * height, 0.52 * height)
        fig.text(0.035, y0 + 0.91 * height, heading, fontsize=9.5, weight="bold",
                 color=INK, va="top")
        fig.text(0.5, y0 + 0.075 * height, note, fontsize=8.2, color=MUTED,
                 ha="center", va="bottom")


def _route(dest: Path, labels: dict, steps: dict[str, str]) -> None:
    fig = panel("route", 10.2, labels["route"][0])
    _rows(
        fig,
        [steps[key] for key in ("S1", "S2", "U1")],
        [f"1단계  {labels['route'][1]}", f"2단계  {labels['route'][2]}",
         f"비교 경로  {labels['route'][3]}"],
        ["2,6-디메틸아닐린 + chloroacetyl chloride → 클로로아마이드 중간체",
         "디에틸아민 SN2 치환 → 리도카인 유리염기",
         "네 성분의 주생성물 표시 · 원자수지 계산에서는 phthalide와 H₂O를 가정"],
    )
    save_panel(fig, dest, "route")


def _alternatives(dest: Path, labels: dict, steps: dict[str, str]) -> None:
    fig = panel("alternatives", 11.7, labels["alternatives"][0])
    _rows(
        fig,
        [steps[key] for key in ("A2", "A3", "A4", "A5")],
        labels["alternatives"][1:],
        ["아마이드 형성·SN2를 합친 총괄 표현",
         "입체장애 아닐린과 에스터 · 활성화 근거 확인 필요",
         "1차 C–Br 치환 · 브로민화 중간체 확보 필요",
         "두 아마이드 중 지방족 3차 아마이드만 환원되어야 함"],
    )
    save_panel(fig, dest, "alternatives")


def _mechanism(dest: Path, steps: dict[str, str]) -> None:
    fig = panel("mechanism", 10.4, "주경로의 결합 형성과 전자 이동")
    rows = [
        {
            "title": "1단계  친핵성 아실 치환",
            "left": steps["S1"].split(">>")[0],
            "middle": "Cc1cccc(C)c1[NH2+]C([O-])(Cl)CCl",
            "right": steps["S1"].split(">>")[1],
            "arrow1": "N 비공유쌍 → 아실 C\nC=O π 전자쌍 → O",
            "arrow2": "O 비공유쌍 → C=O,  C–Cl 전자쌍 → Cl⁻\n염기 비공유쌍 → H,  N–H 전자쌍 → N",
            "charge": "사면체 중간체  N⁺ / O⁻",
        },
        {
            "title": "2단계  디에틸아민의 SN2 치환",
            "left": steps["S2"].split(">>")[0],
            "middle": "CC[NH+](CC)CC(=O)Nc1c(C)cccc1C.[Cl-]",
            "right": steps["S2"].split(">>")[1],
            "arrow1": "N 비공유쌍 → CH₂,  C–Cl 전자쌍 → Cl⁻\n동시에 일어나는 후면 공격",
            "arrow2": "염기 비공유쌍 → H,  N–H 전자쌍 → N",
            "charge": "치환 직후  암모늄 이온 / Cl⁻",
        },
    ]
    for index, row in enumerate(rows):
        y0 = 0.47 if index == 0 else 0.035
        fig.text(0.035, y0 + 0.385, row["title"], fontsize=9.5, weight="bold",
                 color=INK, va="top")
        boxes = [(0.025, y0 + 0.175, 0.26, 0.16), (0.385, y0 + 0.175, 0.23, 0.16),
                 (0.715, y0 + 0.175, 0.26, 0.16)]
        for box, smiles in zip(boxes, [row["left"], row["middle"], row["right"]], strict=True):
            if smiles == row["left"]:
                first, second = smiles.split(".")
                x, y, width, height = box
                _put_mol(fig, (x, y, width*.43, height), first)
                fig.text(x+width*.47, y+height*.5, "+", ha="center", va="center", fontsize=9)
                _put_mol(fig, (x+width*.51, y, width*.49, height), second)
            else:
                _put_mol(fig, box, smiles)
        fig.text(0.335, y0 + 0.25, "⟶", fontsize=10, color=RED, ha="center", va="center",
                 weight="bold")
        fig.text(0.665, y0 + 0.25, "⟶", fontsize=10, color=RED, ha="center", va="center",
                 weight="bold")
        fig.text(0.265, y0 + 0.075, row["arrow1"], fontsize=8.2, color=INK,
                 ha="center", va="center")
        fig.text(0.735, y0 + 0.075, row["arrow2"], fontsize=8.2, color=INK,
                 ha="center", va="center")
        fig.text(0.5, y0 + 0.355, row["charge"], fontsize=8.5, color=BLUE,
                 ha="center", va="center", weight="bold")
    save_panel(fig, dest, "mechanism")


def render(lid: Path, dest: Path, labels: dict) -> None:
    """Write exactly four structure figures from ``inputs/steps.json``."""
    lid, dest = Path(lid), Path(dest)
    _check_labels(labels)
    steps = _steps(lid)
    dest.mkdir(parents=True, exist_ok=True)
    _target(dest, labels)
    _route(dest, labels, steps)
    _alternatives(dest, labels, steps)
    _mechanism(dest, steps)

