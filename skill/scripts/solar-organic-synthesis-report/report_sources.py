"""One evidence catalogue for the skill, the offline export and the displayed captions."""
from pathlib import Path
import hashlib
import json

from korean_check import caption_text
from model_settings import ROOT, model_sources, execution_origin

ASSETS = ROOT.parents[1] / "assets"
MAP_FILES = [ASSETS / (kind + "-evidence.json") for kind in ("figure", "table")]
FIGURE_MAP, TABLE_MAP = [json.loads(p.read_bytes()) for p in MAP_FILES]
MAPS = {"figure": FIGURE_MAP, "table": TABLE_MAP}
INDEX_FILE = ROOT.parent / "visual-sources.md"


def checked_paths():
    refs = json.loads((ROOT / "references.json").read_bytes())
    if set(TABLE_MAP["model_settings"]["sources"]) != {p for paths in model_sources().values() for p in paths}:
        raise ValueError("Model evidence and setting table sources disagree")
    files = set()
    for kind, items in MAPS.items():
        for name, spec in items.items():
            paths = spec["sources"]
            if (not spec["scope"] or not spec["title"] or not paths or len(set(paths)) != len(paths)
                    or not all(1 <= idx <= len(refs) for idx in spec["related_refs"])):
                raise ValueError(f"Invalid {kind} evidence for {name}")
            files.update(paths)
    for group in execution_origin().values():
        files.update(group.get("sources", []))
    root = ROOT.resolve()
    for relative in sorted(files):
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.relative_to(root).as_posix() != relative:
            raise ValueError("Invalid study source: " + relative)
        yield path


def catalogue():
    return {"source_root": "skill/references/lidocaine", "items": MAPS,
            "execution_origin": execution_origin(),
            "sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in checked_paths()}}


def displayed_index(blocks, packet, images):
    """Bind each caption to the displayed data, even with a different Solar ordering."""
    numbers = {"figure": 0, "table": 0}
    entries = []
    for i, block in enumerate(blocks):
        kind = block["kind"]
        if kind not in numbers:
            continue
        name = block["name"]
        numbers[kind] += 1
        entry = dict(kind=kind, name=name, number=numbers[kind], block_index=i,
                     caption=caption_text(block, numbers[kind]), **MAPS[kind][name])
        if kind == "figure":
            entry.update(displayed=f"figures/{name}.png", png_sha256=images[name])
        else:
            rows = packet["tables"][name]
            entry.update(displayed=f"evidence.json#/tables/{name}", data_rows=len(rows)-1)
        entries.append(entry)
    return {"catalogue": "tables/visual_sources.json", "source_root": "skill/references/lidocaine",
            "display_order": entries}


def reference_guide():
    """Materialize a readable, relative-link index for a clone without results/."""
    lines = ["# 그림과 표의 통합 근거 목록", "",
             "그림 13종과 표 7종의 근거를 자료 이름별로 찾는다. 그림과 표가 같은 이름을 써도 서로 다른 자료다.",
             "새 실행의 visual_sources.json에서 실제 번호와 캡션을 찾고, tables/visual_sources.json에서 각 파일의 SHA-256을 확인한다.",
             "경로는 이 문서 기준 상대 링크다. [문헌 번호](lidocaine/references.json)는 방법이나 문헌값의 출처다. 자체 계산은 연결한 실행 파일에서 확인한다.",
             "표의 전체 원자료와 발행용 행은 구별한다. 실제 인쇄한 행은 해당 실행의 evidence.json 안에 있는 tables에서 확인한다.", ""]
    for kind, title in (("figure", "그림"), ("table", "표")):
        lines.extend(["## " + title, ""])
        for name, spec in MAPS[kind].items():
            lines.extend([f"### {spec['title']} ({name})", "", spec["scope"], ""])
            if spec["related_refs"]:
                lines.append("- 관련 문헌 " + ", ".join(str(n) for n in spec["related_refs"]))
            for path in spec["sources"]:
                lines.append(f"- [{path}](lidocaine/{path})")
            if name == "model_settings":
                lines.append("- [DRFP 회귀 설정](../scripts/drfp_yield/model.py)")
            lines.append("")
    return "\n".join(lines)
