"""Render every report page and perform deterministic, non-human layout checks."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from docx import Document


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normal(text: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text or ""))


def _tokens(text: str) -> list[str]:
    """Return stable visible tokens across DOCX and PDF font substitutions."""
    return re.findall(r"[0-9A-Za-z가-힣]+", unicodedata.normalize("NFKC", text or "").casefold())


def _cell_present(expected: str, visible: str) -> bool:
    """Match a table cell after PDF line wrapping without ignoring missing content."""
    expected_normal, visible_normal = _normal(expected).casefold(), _normal(visible).casefold()
    if expected_normal and expected_normal in visible_normal:
        return True
    expected_tokens = _tokens(expected)
    if not expected_tokens:
        return bool(expected_normal and expected_normal in visible_normal)
    visible_tokens = set(_tokens(visible))
    # PDF extraction can detach punctuation and subscripts, but it preserves the
    # words and numbers. Every meaningful cell token must remain in its column.
    hits=[token in visible_tokens or token in visible_normal for token in expected_tokens]
    if len(expected_tokens)<=3:
        return all(hits)
    # Wrapped rows can split one Korean word around a neighbouring line. Long
    # cells still need nearly all tokens, including hashes and numeric values.
    matched=sum(len(token) for token,ok in zip(expected_tokens,hits) if ok)
    return sum(hits)>=len(hits)-2 and matched/sum(map(len,expected_tokens))>=.82


def _page_text(pdf: Path) -> list[str]:
    raw = subprocess.check_output(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
        timeout=60,
    ).decode("utf-8", errors="replace")
    return raw.split("\f")[:-1]


def _image_pages(pdf: Path) -> Counter:
    """Return the number of raster images on each one-based PDF page."""
    raw = subprocess.check_output(["pdfimages", "-list", str(pdf)], timeout=60).decode(
        "utf-8", errors="replace"
    )
    pages = Counter()
    for line in raw.splitlines():
        match = re.match(r"^\s*(\d+)\s+\d+\s+(?:image|stencil)\b", line)
        if match:
            pages[int(match.group(1))] += 1
    return pages


def _figure_fit_evidence(xml: bytes, pdf_height: float, gaps: list[dict]) -> list[dict]:
    """Prove that the next page's complete figure and first caption line cannot fit."""
    pages = ET.fromstring(xml).findall("page")
    evidence = []
    for item in gaps:
        page_number = item["page"]
        if page_number >= len(pages):
            continue
        page = pages[page_number]
        scale = float(page.get("height")) / pdf_height
        figures = sorted(page.findall("image"), key=lambda node: float(node.get("top")))
        if not figures:
            continue
        figure = figures[0]
        top = float(figure.get("top"))
        bottom = top + float(figure.get("height"))
        captions = []
        for node in page.findall("text"):
            text = "".join(node.itertext()).strip()
            node_top = float(node.get("top"))
            if node_top >= bottom - 2 and text.startswith("그림"):
                captions.append(node)
        if not captions:
            continue
        caption = min(captions, key=lambda node: float(node.get("top")))
        required = (float(caption.get("top")) + float(caption.get("height")) - top) / scale
        available = float(item["bottom_gap_pt"])
        evidence.append({
            "page": page_number,
            "next_page": page_number + 1,
            "available_gap_pt": round(available, 1),
            "next_figure_and_caption_pt": round(required, 1),
            "cannot_fit": required > available,
        })
    return evidence


def _unavoidable_figure_gaps(pdf: Path, gaps: list[dict]) -> list[dict]:
    """Measure the following figure instead of assuming image-page gaps are harmless."""
    if not gaps:
        return []
    info = subprocess.check_output(["pdfinfo", str(pdf)], timeout=30).decode(
        "utf-8", errors="replace"
    )
    size = re.search(r"(?m)^Page size:\s+[\d.]+ x ([\d.]+) pts", info)
    if not size:
        return []
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
            # pdftohtml writes extracted images beside its input even with stdout.
            # Work from a disposable PDF copy so review never mutates the run.
            local_pdf = Path(directory) / "layout.pdf"
            shutil.copyfile(pdf, local_pdf)
            xml = subprocess.check_output(
                ["pdftohtml", "-xml", "-stdout", "-hidden", "-nodrm", "-noframes",
                 local_pdf.name],
                cwd=directory,
                timeout=90,
            )
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        # Missing proof must never downgrade a severe gap, but it also must not
        # abort the rest of the established layout review.
        return []
    return _figure_fit_evidence(xml, float(size.group(1)), gaps)


def _caption_pages(docx: Path, pages: list[str], prefix="그림"):
    document = Document(docx)
    captions = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.style.name == "Caption" and paragraph.text.strip().startswith(prefix)
    ]
    normalized_pages = [_normal(page) for page in pages]
    located = []
    for caption in captions:
        # Use a stable prefix because PDF line wrapping does not preserve DOCX runs.
        key = _normal(caption)[:32]
        matches = [index + 1 for index, page in enumerate(normalized_pages) if key in page]
        located.append({"caption": caption, "pages": matches})
    return located


def _wrapped_last_row(pdf, page_number, table, caption):
    """Read each cell by horizontal position when wrapped columns are interleaved."""
    import xml.etree.ElementTree as ET
    page=str(page_number)
    raw=subprocess.check_output(["pdftotext","-f",page,"-l",page,"-bbox",str(pdf),"-"],timeout=60)
    tree=ET.fromstring(raw).find(".//{*}page")
    if tree is None:
        return False
    # Korean and Latin runs share a baseline but their top edges differ by ~4 pt.
    # Sort within each line by x so a wrapped word such as 탈양성자/화로 stays whole.
    lines=[]
    for word in sorted(tree.findall(".//{*}word"),key=lambda w:float(w.get("yMax"))):
        if not lines or float(word.get("yMax"))-float(lines[-1][0].get("yMax"))>1.5:
            lines.append([])
        lines[-1].append(word)
    words=[word for line in lines for word in sorted(line,key=lambda w:float(w.get("xMin")))]
    stream=""
    offsets=[]
    for w in words:
        part=_normal(w.text)
        stream+=part
        offsets.extend([float(w.get("yMin"))]*len(part))
    idx=stream.find(_normal(caption)[:32])
    if idx<0:
        return False
    top=offsets[idx]
    widths=[col.width.pt for col in table.columns]
    left=(float(tree.get("width"))-sum(widths))/2
    for cell,width in zip(table.rows[-1].cells,widths):
        text=" ".join(w.text or "" for w in words if float(w.get("yMin"))<top-2
                      and left-1<=(float(w.get("xMin"))+float(w.get("xMax")))/2<left+width+1)
        if not _cell_present(cell.text,text):
            return False
        left+=width
    return True


def check_print_sizes(document, record, errors):
    """Bind each Word picture to its rendered bytes and verify physical scale."""
    sizes = {}
    by_hash = {digest: name for name, digest in record["figures"].items()}
    for shape in document.inline_shapes:
        embed = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
        blob = document.part.related_parts[embed].blob
        name = by_hash.get(hashlib.sha256(blob).hexdigest())
        if not name or name in sizes:
            errors.append("문서에 미등록 또는 중복 그림이 있다.")
            continue
        spec = record["print_layout"][name]
        sizes[name] = dict(width_cm=round(shape.width.cm, 3), height_cm=round(shape.height.cm, 3),
                           title_pt=spec["title_pt"], body_pt=spec["body_pt"])
        if (abs(shape.width.cm - 17) > .005 or abs(shape.height.cm - spec["height_cm"]) > .02
                or spec["width_cm"] != 17 or spec["title_pt"] != 11
                or not spec["body_pt"] or not all(8 <= pt < 11 for pt in spec["body_pt"])):
            errors.append("인쇄 크기 또는 글꼴 확인 " + name)
    if sizes.keys() != record["figures"].keys():
        errors.append("그림 인벤토리와 문서의 그림이 일치하지 않는다.")
    for para in document.paragraphs:
        if para.style.name == "Caption" and para.text.strip().startswith("그림"):
            if any(run.text and (run.font.size is None or run.font.size.pt != 11) for run in para.runs):
                errors.append("그림 캡션 11pt 확인 " + para.text[:18])
    return sizes


def check_visual_order(document, print_sizes, order, rows, errors):
    """Compare actual Word captions, image order and displayed table cells with their sources."""
    captions = [p.text for p in document.paragraphs if p.style.name == "Caption"]
    if captions != [item["caption"] for item in order]:
        errors.append("문서의 그림·표 캡션 또는 순서가 통합 근거 목록과 다르다.")
    if list(print_sizes) != [item["name"] for item in order if item["kind"] == "figure"]:
        errors.append("문서의 그림 순서가 통합 근거 목록과 다르다.")
    tables = [item for item in order if item["kind"] == "table"]
    if len(document.tables) != len(tables):
        errors.append("문서의 표 개수가 통합 근거 목록과 다르다.")
    for table, item in zip(document.tables, tables):
        # Include text inside the model repository hyperlinks and retain line breaks.
        cells = [["".join(run.text for run in cell._tc.xpath(".//w:r")) for cell in row.cells]
                 for row in table.rows]
        if cells != rows.get(item["name"]):
            errors.append(f"표 {item['number']}의 셀 또는 순서가 발행용 근거와 다르다.")


def review_layout(docx: Path, pdf: Path, out: Path, metrics: dict) -> dict:
    """Create page PNGs and return an automatic review distinct from human review."""
    out = Path(out)
    page_dir = out / "rendered_pages"
    page_dir.mkdir(parents=True, exist_ok=True)
    for old in page_dir.glob("page-*.png"):
        old.unlink()
    subprocess.run(
        ["pdftoppm", "-r", "144", "-png", str(pdf), str(page_dir / "page")],
        check=True,
        timeout=180,
    )
    page_pngs = sorted(page_dir.glob("page-*.png"))
    texts = _page_text(pdf)
    images = _image_pages(pdf)
    captions = _caption_pages(docx, texts)
    errors = []
    warnings = []
    document=Document(docx)
    manifest=out/"figures.sha256.json"
    print_sizes={}
    if manifest.exists():
        record=json.loads(manifest.read_bytes())
        if "print_layout" in record:
            print_sizes=check_print_sizes(document,record,errors)
    index = out / "visual_sources.json"
    if index.exists():
        order = json.loads(index.read_bytes())["display_order"]
        rows = json.loads((out / "evidence.json").read_bytes())["tables"]
        check_visual_order(document, print_sizes, order, rows, errors)
    tables=_caption_pages(docx,texts,"표")
    if len(tables)!=len(document.tables):
        errors.append("표와 캡션 수가 다르다.")
    for p in document.paragraphs:
        if p.style.name!="Caption":
            continue
        prev=p._p.getprevious()
        is_table=p.text.strip().startswith("표")
        if p.alignment!=1 or prev is None or not (
                prev.tag.endswith("}tbl") if is_table else prev.xpath(".//w:drawing")):
            errors.append("자료 바로 아래 가운데 정렬 캡션 확인 "+p.text[:18])
    for table,item in zip(document.tables,tables):
        if len(item["pages"])!=1:
            errors.append("표 캡션 위치 확인 "+item["caption"][:18])
            continue
        page=_normal(texts[item["pages"][0]-1])
        before=page.split(_normal(item["caption"])[:32],1)[0]
        # A long first-column name can wrap across other cells in PDF reading order.
        if not all(_normal(c.text) in before for c in table.rows[-1].cells) and not _wrapped_last_row(
                pdf,item["pages"][0],table,item["caption"]):
            errors.append("표 마지막 행과 캡션이 다른 쪽에 배치됨 "+item["caption"][:18])

    if len(page_pngs) != metrics["pages"] or len(texts) != metrics["pages"]:
        errors.append("PDF 페이지 수, 추출 텍스트 페이지 수, 렌더링 PNG 수가 일치하지 않는다.")
    if metrics["pages"] > 20:
        errors.append("보고서가 최대 20쪽을 초과한다.")
    if metrics.get("title_midword"):
        errors.append("문서 제목이 단어 중간에서 분리되었다.")
    if metrics.get("title_punctuation_start"):
        errors.append("문서 제목의 둘째 줄이 문장부호로 시작한다.")
    if metrics.get("short_references"):
        errors.append("참고문헌만 남은 정보 밀도가 낮은 마지막 페이지가 생성되었다.")

    large_gaps = [
        {"page": index + 1, "bottom_gap_pt": gap}
        for index, gap in enumerate(metrics.get("bottom_gap_pt", [])[:-1])
        if gap > 190
    ]
    severe = [item for item in large_gaps if item["bottom_gap_pt"] > 260]
    figure_candidates = [item for item in severe if item["page"] in images]
    fit_evidence = _unavoidable_figure_gaps(pdf, figure_candidates)
    unavoidable = {item["page"] for item in fit_evidence if item["cannot_fit"]}
    # Downgrade a scientific-figure gap only after measuring that the next
    # complete figure plus its first caption line exceeds the available space.
    severe_gaps = [item for item in severe if item["page"] not in unavoidable]
    if severe_gaps:
        errors.append("본문 페이지에 260pt를 넘는 과도한 하단 공백이 있다.")
    elif large_gaps:
        warnings.append("본문 페이지에 190pt를 넘는 하단 공백이 있어 사람의 시각 검토가 필요하다.")

    missing_captions = [item["caption"] for item in captions if len(item["pages"]) != 1]
    if missing_captions:
        errors.append("그림 캡션 일부를 PDF의 정확한 한 페이지에서 찾지 못했다.")
    caption_counts = Counter(item["pages"][0] for item in captions if len(item["pages"]) == 1)
    image_caption_mismatch = []
    if len(captions)!=len(document.inline_shapes):
        errors.append("삽입 그림과 캡션 개수가 다르다.")
    for page in sorted(set(images) | set(caption_counts)):
        count=images[page]
        if caption_counts[page]!=count:
            image_caption_mismatch.append({
                "page": page,
                "raster_images": count,
                "figure_captions": caption_counts[page],
            })
    if image_caption_mismatch:
        errors.append("그림과 해당 캡션이 같은 페이지에 존재한다는 조건을 충족하지 못했다.")

    empty_pages = [index + 1 for index, text in enumerate(texts) if len(_normal(text)) < 35]
    if empty_pages:
        errors.append("제목 또는 그림만 배치되었을 가능성이 있는 정보량 부족 페이지가 있다.")

    status = "pass" if not errors else "fail"
    return {
        "schema_version": "1.0",
        "automatic_review": {
            "status": status,
            "method": "PDF text geometry, raster-image inventory, and full-page PNG rendering",
            "errors": errors,
            "warnings": warnings,
        },
        "human_visual_review": {
            "status": "not_performed",
            "required_before_submission": True,
            "scope": "겹침, 잘림, 글자 가독성, 구조식 해상도와 전체 페이지 정보 밀도",
        },
        "checks": {
            "pages": metrics["pages"],
            "bottom_gap_pt": metrics.get("bottom_gap_pt", []),
            "large_bottom_gaps": large_gaps,
            "unavoidable_figure_gaps": fit_evidence,
            "empty_pages": empty_pages,
            "figure_captions": captions,
            "print_sizes": print_sizes,
            "table_captions": tables,
            "raster_images_by_page": dict(sorted(images.items())),
            "image_caption_mismatch": image_caption_mismatch,
        },
        "artifacts": {
            "docx": docx.name,
            "docx_sha256": _sha256(docx),
            "pdf": pdf.name,
            "pdf_sha256": _sha256(pdf),
            "page_pngs": [str(path.relative_to(out)).replace("\\", "/") for path in page_pngs],
        },
    }


def write_review(review: dict, out: Path) -> None:
    out = Path(out)
    (out / "review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    automatic = review["automatic_review"]
    lines = ["# 자동 조판 검토", "", f"- 상태: `{automatic['status']}`", ""]
    if automatic["errors"]:
        lines += ["## 발행 차단 항목", ""] + [f"- {item}" for item in automatic["errors"]] + [""]
    else:
        lines += ["- 발행 차단 항목 없음.", ""]
    if automatic["warnings"]:
        lines += ["## 경고", ""] + [f"- {item}" for item in automatic["warnings"]] + [""]
    lines += [
        "## 사람의 시각 검토",
        "",
        "- 자동 검토와 별개로 제출 전 전체 페이지 PNG를 사람이 확인해야 한다.",
        "",
    ]
    (out / "failed_items.md").write_text("\n".join(lines), encoding="utf-8")
