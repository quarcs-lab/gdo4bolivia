"""Draw the Insights section's card images: an AI-drawn picture plus an official map drawn by this script.

    uv run python scripts/insight_images.py --generate   # draw missing pictures with the Codex CLI, then compose
    uv run python scripts/insight_images.py --all        # redraw every picture, then compose
    uv run python scripts/insight_images.py              # compose from the pictures already drawn
    uv run python scripts/insight_images.py --prompts    # print the prompts (to draw them by hand in ChatGPT)

The pictures are drawn by OpenAI's image model through the Codex CLI (``codex exec``, signed in with the
maintainer's ChatGPT subscription) from the prompts in PROMPTS, and kept as site/.cache/insights/<id>.png
(not committed; by hand, save them there). Rules for the pictures: Bolivian places and themes only; no
maps, country outlines, borders, globes or other countries; no text, logos or flags. The map on each card
(MAPS) is drawn by this script from the website's boundaries (site/data/map343.geojson, SDSN Bolivia 2025),
echoing a key figure of the paper with the observatory's data; the item's imageAlt says what it shows.
Output: images/insights/<id>.webp (1600 x 900).
"""

from __future__ import annotations

import io
import math
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images" / "insights"
ORIGINALS = ROOT / "site" / ".cache" / "insights"
CODEX_IMAGES = Path.home() / ".codex" / "generated_images"
ASK = ("Use your image generation tool to create exactly one image from this description, then stop. "
       "Do not write any code or files yourself. Description: ")
SIZE = (1600, 900)

RULES = (
    " Cinematic, editorial and minimal, photographic with soft painterly light. Palette: deep teal-black "
    "(#071417, #0b1e22), glowing turquoise (#5ad6c6), flamingo pink and rose (#ff8597, #d1405a), soft salt-white. "
    "Keep the right 40% of the picture dark and calm (sky or shadowed plateau), for a map to be laid over it. "
    "Strict rules: NO maps, NO country outlines, NO borders or boundary lines, NO globe, NO grids, NO other "
    "countries; no text, letters, numbers, labels, logos, flags or watermarks; people small and seen from behind "
    "or far away, no recognisable faces."
)
PROMPTS = {
    "human-capital-paper": "16:9. Dawn on the Bolivian Altiplano: on the left, a small adobe rural school with a "
    "tin roof in a highland Quechua village, a few children with backpacks walking towards it along a dirt path, "
    "seen from behind; an aguayo textile with woven stripes in rose, flamingo and turquoise hangs on the school's "
    "wall; terraced fields and a snow-capped Andean peak behind; long rose light from the rising sun; the right "
    "part of the picture is a deep teal pre-dawn sky over a dark, empty plateau." + RULES,
}


# --------------------------------------------------------------------------- maps
def pc1_lisa():
    """Hot and cold spots of the first principal component of the paper's five human capital constraints,
    from their counterparts in the SDG Atlas 2026, ~2012 period (Mendez & Gonzales 2021, Figure 2)."""
    import numpy as np
    import geo4bolivia as geo

    v = ["sdg2_2_dcn", "sdg10_2_esp", "sdg10_4_gin", "sdg4_1_asm", "sdg4_1_ash"]
    panel = geo.combine({"sdg02": "sdg2_2_dcn", "sdg10": ["sdg10_2_esp", "sdg10_4_gin"],
                         "sdg04": ["sdg4_1_asm", "sdg4_1_ash"]}, scale="map343")
    d = panel[panel["year"] == 2012].dropna(subset=v).copy()
    z = (d[v] - d[v].mean()) / d[v].std()
    vals, vecs = np.linalg.eigh(np.corrcoef(z.T.values))
    pc1 = z.values @ vecs[:, vals.argmax()]
    if np.corrcoef(pc1, d["sdg2_2_dcn"])[0, 1] < 0:   # high PC1 = more constrained, as in the paper
        pc1 = -pc1
    d["pc1"] = pc1
    res = geo.lisa(d[["geo_id", "year", "pc1"]], "pc1", year=2012, map="map343")
    df = res.df
    # significance at 0.01, as in the paper
    return dict(zip(df["geo_id"], df["quadrant"].where(df["p_sim"] <= 0.01, "ns")))


LISA_COLORS = {"HH": "#d1405a", "LL": "#5ad6c6", "HL": "#ff8597", "LH": "#9fe8de", "ns": "#16343a"}
MAPS = {"human-capital-paper": pc1_lisa}


def map_layer(classes: dict, height: int) -> Image.Image:
    """The municipalities on the website's boundaries, coloured by class, on a transparent layer with a glow."""
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    mun = gpd.read_file(ROOT / "site/data/map343.geojson").to_crs(4326)
    mun["c"] = mun["geo_id"].map(classes).fillna("ns")
    fig = plt.figure(figsize=(7, 9), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    mun.plot(color=mun["c"].map(LISA_COLORS), ax=ax, edgecolor=(0.35, 0.84, 0.78, 0.35), linewidth=0.3)
    mun.dissolve().boundary.plot(ax=ax, color=(0.89, 0.93, 0.92, 0.85), linewidth=0.9)
    ax.set_aspect(1 / math.cos(math.radians(16.5)))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    layer = Image.open(buf).convert("RGBA")
    layer = layer.crop(layer.getbbox())
    layer = layer.resize((round(layer.width * height / layer.height), height), Image.LANCZOS)
    # a soft turquoise glow behind the map
    glow = Image.new("RGBA", layer.size, (90, 214, 198, 0))
    glow.putalpha(layer.split()[3].point(lambda a: int(a * 0.45)))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", layer.size)
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out


# --------------------------------------------------------------------------- pictures
def crop_to(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = img.size
    target = size[0] / size[1]
    if w / h > target:
        nw = round(h * target)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w / target)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return img.resize(size, Image.LANCZOS)


def generate(only_missing: bool = True) -> None:
    """Draw the pictures with the Codex CLI's image tool (needs ``codex`` signed in to ChatGPT)."""
    ORIGINALS.mkdir(parents=True, exist_ok=True)
    for key, prompt in PROMPTS.items():
        target = ORIGINALS / f"{key}.png"
        if only_missing and target.exists():
            continue
        started = time.time()
        subprocess.run(["codex", "exec", "--skip-git-repo-check", ASK + prompt], stdin=subprocess.DEVNULL,
                       capture_output=True, cwd=ORIGINALS, check=False)
        new = [p for p in CODEX_IMAGES.glob("*/*.png") if p.stat().st_mtime >= started]
        if not new:
            print(f"{key}: no picture was generated")
            continue
        target.write_bytes(max(new, key=lambda p: p.stat().st_mtime).read_bytes())
        print(f"{target.relative_to(ROOT)}  ({time.time() - started:.0f} s)")


def compose() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for key in PROMPTS:
        src = ORIGINALS / f"{key}.png"
        if not src.exists():
            print(f"skip {key}: {src.relative_to(ROOT)} not found (run with --generate)")
            continue
        img = crop_to(Image.open(src).convert("RGB"), SIZE).convert("RGBA")
        if key in MAPS:
            layer = map_layer(MAPS[key](), height=round(SIZE[1] * 0.88))
            img.alpha_composite(layer, (SIZE[0] - layer.width - 80, (SIZE[1] - layer.height) // 2))
        path = OUT / f"{key}.webp"
        img.convert("RGB").save(path, "WEBP", quality=85, method=6)
        print(f"{path.relative_to(ROOT)}  {SIZE[0]}x{SIZE[1]}")


def main(argv: list[str]) -> int:
    if "--prompts" in argv:
        for key, prompt in PROMPTS.items():
            print(f"\n### {key}.png\n{prompt}")
        return 0
    if "--generate" in argv or "--all" in argv:
        generate(only_missing="--all" not in argv)
    compose()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
