"""Draw at final Word size. Keep the physical print scale in each PNG."""
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.text import Text
from PIL import Image

WIDTH_CM = 17.0
DPI = 300
TITLE_PT = 11
MAX_HEIGHT = dict(target=5.8, route=10.4, alternatives=12, mechanism=10.5,
                  stock=7.2, conditions=9.7, yields=9.6, domain=8,
                  literature_yield=6.8, properties=8.8, access=6.9,
                  distance=8, ensemble=7)


def panel(name, height_cm, title):
    if not 0 < height_cm <= MAX_HEIGHT[name]:
        raise ValueError(f"{name} height {height_cm} cm outside print budget")
    mpl.rcParams.update({
        "font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 9,
        "axes.titlesize": 10, "axes.labelsize": 9, "axes.titleweight": "bold",
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "text.color": "#183347", "axes.labelcolor": "#183347",
        "xtick.color": "#284252", "ytick.color": "#284252",
        "savefig.bbox": None, "axes.unicode_minus": False,
    })
    fig = plt.figure(figsize=(WIDTH_CM/2.54, height_cm/2.54), dpi=DPI)
    fig.suptitle(title, fontsize=TITLE_PT, weight="bold", color="#153451",
                 y=1-.065/height_cm, va="top")
    return fig


def save_panel(fig, dest, name):
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        sizes = set()
        labels = []
        for text in fig.findobj(Text):
            if not text.get_visible() or not text.get_text().strip():
                continue
            if text.axes is not None and not text.axes.get_visible():
                continue
            size = text.get_fontsize()
            if text is not fig._suptitle:
                sizes.add(size)
                labels.append(text.get_text())
            box = text.get_window_extent(renderer)
            if (box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.width + 1
                    or box.y1 > fig.bbox.height + 1):
                raise ValueError(f"{name} clipped text {text.get_text()!r} at {box.bounds}")
        spec = dict(name=name, title=fig._suptitle.get_text(),
                    title_pt=fig._suptitle.get_fontsize(), body_pt=sorted(sizes),
                    labels=list(dict.fromkeys(labels)),
                    width_cm=round(fig.get_figwidth()*2.54, 3),
                    height_cm=round(fig.get_figheight()*2.54, 3))
        path = Path(dest) / (name + ".png")
        fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches=None,
                    metadata={"PrintLayout": json.dumps(spec, ensure_ascii=False)})
        inspect_panel(path)
    finally:
        plt.close(fig)


def inspect_panel(path):
    with Image.open(path) as image:
        spec = json.loads(image.info.get("PrintLayout", "{}"))
        name = path.stem
        if (spec.get("name") != name or not spec.get("title", "").strip()
                or spec.get("title_pt") != TITLE_PT or spec.get("width_cm") != WIDTH_CM
                or not 0 < spec["height_cm"] <= MAX_HEIGHT[name]
                or not spec["body_pt"] or not all(8 <= n < TITLE_PT for n in spec["body_pt"])
                or any(abs(px - cm*DPI/2.54) > 1.1 for px, cm in
                       zip(image.size, (WIDTH_CM, spec["height_cm"])))):
            raise ValueError(f"{name}: invalid print scale or typography {spec}")
        return spec
