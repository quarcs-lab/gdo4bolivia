"""Render a dataset's headline map for its indicator page on the website.

    uv run python scripts/indicator_map.py <dataset> [--variable V] [--year Y | --period P] [--scale S] [--name N] [--log]

Maps one variable in one year, or one month of monthly data (``--period 2024-12``; by default the
dataset's ``geo:map`` in its datapackage) in three
natural-break classes (Fisher-Jenks: Low, Middle, High) plus "No data", over a keyless basemap
whose labels are drawn above the units. Title, legend with the class ranges, data source and
basemap attribution are part of the image. Writes two WebP images:

- ``images/indicators/<name>-map.webp``: the indicator page's map (1600 x 1000)
- ``images/indicators/<name>.webp``: the indicator card (1600 x 900)

With ``"panels": [first, last]`` in ``geo:map`` (and no --year), the page's map shows the
variable in each of those years side by side, classified on the pooled values of both so the
panels compare, and the legend counts the units of each year; the card shows ``year`` alone,
in the same classes. A year is labelled by the field's ``geo:reference_years`` when it has them, a
month as "Dec 2024". ``"classify": "log"`` finds the breaks on the logarithm of a skewed variable;
zeros, which have no logarithm, fall in the lowest class.

The units are drawn on the website's boundaries, ``site/data/<scale>.geojson``
(scripts/web_boundaries.py), when they exist, else on the package's boundaries.

``<name>`` defaults to the dataset id. Basemap tiles and colours come from the ``site`` block
of project.yaml (defaults below). Tiles are downloaded once per run, never by the website.
"""

from __future__ import annotations

import argparse
import io
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

import geo4bolivia as geo
from geo4bolivia import metadata

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images/indicators"
DEFAULTS = {
    "basemap": {
        "base": "https://services.arcgisonline.com/arcgis/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        "labels": "https://services.arcgisonline.com/arcgis/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        "attribution": "Basemap: Esri, HERE, Garmin, © OpenStreetMap contributors, and the GIS user community",
    },
    "colors": {"background": "#071417", "text": "#e6efee", "muted": "#a9bebb", "accent": "#5ad6c6",
               "no_data": "#5c6b6a", "classes": ["#1f8a80", "#ec8f99", "#ffd9de"]},
}
CLASSES = ["Low", "Middle", "High"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def split(period) -> tuple[int, int | None]:
    """A period as (year, month): 2024 -> (2024, None), "2024-12" -> (2024, 12)."""
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(period))
    return (int(m[1]), int(m[2])) if m else (int(period), None)


def key(period) -> str:
    """A period as a column suffix: "2024", "2024m12"."""
    y, m = split(period)
    return str(y) if m is None else f"{y}m{m:02d}"


def settings() -> dict:
    site = geo.config().get("site", {})
    return {key: {**DEFAULTS[key], **site.get(key, {})} for key in DEFAULTS}


def map_boundaries(sid: str):
    """The units to draw: the web boundaries of scripts/web_boundaries.py
    (site/data/<scale>.geojson) when they exist, else the package's boundaries."""
    import geopandas as gpd
    web = ROOT / f"site/data/{sid}.geojson"
    return gpd.read_file(web) if web.exists() else geo.boundaries(sid)


def boundary_credit(sid: str) -> str:
    """The credit of a scale's boundaries: ``site.boundary_credit`` in project.yaml, one text or one per scale."""
    credit = geo.config().get("site", {}).get("boundary_credit", "see geo/boundaries/")
    if isinstance(credit, dict):
        credit = credit.get(sid, credit.get("default", "see geo/boundaries/"))
    return f"Boundaries: {credit}"


def number(lo: float, hi: float):
    """A formatter with as many decimals as the range of the data needs."""
    span = max(abs(lo), abs(hi))
    decimals = 0 if span >= 1000 else 1 if span >= 10 else 2 if span >= 1 else 3
    return lambda v: f"{v:,.{decimals}f}".replace("-", "−")


def significant(v: float) -> str:
    """Two significant digits, for the classes of a log scale (0.0034 – 0.12, 0.12 – 32)."""
    if v == 0:
        return "0"
    decimals = max(0, 1 - math.floor(math.log10(abs(v))))
    return f"{v:,.{decimals}f}".replace("-", "−")


def headline(dataset: str, variable: str | None, year, scale: str | None, log: bool | None = None):
    """The units of the scale with the variable in each period to draw, their shared classes, and the metadata.

    Returns ``(gdf, field, sid, years, legend, missing, log)``: ``gdf`` holds ``_class_<period>``
    (-1 = no data) for each period (a year, or a month "2024-12" of monthly data), ``years`` the periods
    to draw (the page's panels; the last one is the card's), ``legend`` (name, range, {period: n}) from
    High to Low and ``missing`` {period: n}.
    """
    import mapclassify
    spec = metadata.package(dataset).get("geo:map", {})
    panels = spec.get("panels") if year is None else None
    variable, year = variable or spec.get("variable"), year or spec.get("year")
    if not (variable and year):
        raise SystemExit(f"{dataset}: give --variable and --year, or set geo:map in its datapackage")
    years = [str(y) for y in panels] if panels else [str(year)]
    if str(year) not in years:
        raise SystemExit(f"{dataset}: geo:map year {year} is not one of its panels {years}")
    years = [y for y in years if y != str(year)] + [str(year)]          # the card's period last
    res = metadata.resource(dataset, scale or spec.get("scale"))
    sid = res["geo:scale"]
    field = next(f for f in res["schema"]["fields"] if f["name"] == variable)
    monthly = any(split(y)[1] for y in years)
    data = (geo.load(dataset, scale=sid, periods=years, variables=[variable]) if monthly
            else geo.load(dataset, scale=sid, years=[int(y) for y in years], variables=[variable]))
    values = data[variable].dropna()
    if values.nunique() < 3:
        raise SystemExit(f"{dataset}: {variable} has fewer than 3 distinct values in {years}")
    # "classify": "log" finds the breaks on the logarithm of a skewed variable; zeros fall in the lowest class
    log = spec.get("classify") == "log" if log is None else log
    if log and (values < 0).any():
        raise SystemExit(f"{dataset}: {variable} has negative values, so it cannot be classified on a log scale")

    def scaled(v):
        if not log:
            return v
        with np.errstate(divide="ignore"):
            return np.log(v)                       # log(0) = -inf: the lowest class
    fj = mapclassify.FisherJenks(scaled(values[values > 0].to_numpy() if log else values.to_numpy()), k=3)
    gdf = map_boundaries(sid)
    counts, missing = {k: {} for k in range(3)}, {}
    for y in years:
        yr, mo = split(y)
        rows = data["year"] == yr if mo is None else (data["year"] == yr) & (data["month"] == mo)
        v = gdf[["geo_id"]].merge(data.loc[rows, ["geo_id", variable]], on="geo_id", how="left")[variable]
        cls = np.where(v.isna(), -1, np.minimum(np.searchsorted(fj.bins, scaled(v.fillna(1).to_numpy())), 2))
        gdf[f"_class_{key(y)}"] = cls
        gdf[f"_value_{key(y)}"] = v.to_numpy()
        for k in range(3):
            counts[k][y] = int((cls == k).sum())
        missing[y] = int(v.isna().sum())
    edges = [values.min(), *(np.exp(fj.bins) if log else fj.bins)]
    fmt = significant if log else number(values.min(), values.max())
    legend = [(CLASSES[k], f"{fmt(edges[k])} – {fmt(edges[k + 1])}", counts[k]) for k in range(3)]
    return gdf.to_crs(3857), field, sid, years, legend[::-1], missing, log


def year_label(field: dict, year) -> str:
    """A period's label: the field's reference years for a nominal year, else the year, or "Dec 2024"."""
    y, m = split(year)
    if m is not None:
        return f"{MONTHS[m - 1]} {y}"
    return field.get("geo:reference_years", {}).get(str(y), str(y))


def tiles(url: str, extent, zoom: int):
    import contextily as cx
    img, ext = cx.bounds2img(*extent, zoom=zoom, source=url, ll=False)
    return img, ext


def readable(labels: np.ndarray, halo: str) -> np.ndarray:
    """Basemap labels in light text on a soft dark halo, so they read on top of any class colour."""
    from PIL import ImageFilter
    im = Image.fromarray(labels).convert("RGBA")
    alpha = im.getchannel("A")
    glow = alpha.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", im.size, halo)
    out.putalpha(glow.point(lambda v: int(v * 0.8)))
    text = Image.new("RGBA", im.size, "#f4f1e8")
    text.putalpha(alpha.point(lambda v: min(255, int(v * 1.4))))
    out.alpha_composite(text)
    return np.asarray(out)


def lines(text: str, size: float, width_px: float) -> str:
    """Wrap text to the panel width (DejaVu Sans averages about 0.6 em per character)."""
    import textwrap
    return textwrap.fill(text, max(12, int(width_px / (0.6 * size * 100 / 72))), break_on_hyphens=False)


def basemap_zoom(width_m: float) -> int:
    """The zoom at which the units span about 600 tile pixels: country-scale labels (cities,
    regions), drawn large enough to read once the image is scaled down on a page."""
    return max(1, min(16, round(math.log2(600 * 156543.03 / width_m))))


def fit_extent(gdf, box_aspect: float, pad: float = 0.08):
    """The units' bounds plus a margin, widened or heightened to the map box's shape."""
    x0, y0, x1, y1 = gdf.total_bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half_w, half_h = (x1 - x0) * (0.5 + pad), (y1 - y0) * (0.5 + pad)
    if half_w / half_h < box_aspect:
        half_w = half_h * box_aspect
    else:
        half_h = half_w / box_aspect
    return cx - half_w, cy - half_h, cx + half_w, cy + half_h


def draw_map(ax, gdf, extent, cfg, year: int) -> None:
    """Basemap, the classes of ``year``, and the basemap's labels on top."""
    col = cfg["colors"]
    ax.set_axis_off()
    x0, _, x1, _ = gdf.total_bounds
    zoom = basemap_zoom(x1 - x0)
    base, ext = tiles(cfg["basemap"]["base"], extent, zoom)
    ax.imshow(base, extent=ext, interpolation="lanczos", zorder=0)
    klass = gdf[f"_class_{key(year)}"]
    nodata = gdf[klass < 0]
    if len(nodata):
        nodata.plot(ax=ax, facecolor="none", edgecolor=col["no_data"], hatch="////", linewidth=0.3, zorder=1)
    for k in range(3):
        gdf[klass == k].plot(ax=ax, color=col["classes"][k], alpha=0.8, edgecolor=col["background"],
                                     linewidth=0.25, zorder=2)
    labels, ext = tiles(cfg["basemap"]["labels"], extent, zoom)
    ax.imshow(readable(labels, col["background"]), extent=ext, interpolation="lanczos", zorder=3)
    ax.set_xlim(extent[0], extent[2])
    ax.set_ylim(extent[1], extent[3])


def legend_handles(legend, missing, cfg, years):
    """One entry per class with its range and the number of units in each year drawn."""
    from matplotlib.patches import Patch
    col = cfg["colors"]
    n = lambda counts: " · ".join(str(counts[y]) for y in years)   # noqa: E731
    handles = [Patch(facecolor=col["classes"][2 - i], edgecolor="none", label=f"{name}   {rng}   (n = {n(c)})")
               for i, (name, rng, c) in enumerate(legend)]
    if any(missing[y] for y in years):
        handles.append(Patch(facecolor="none", edgecolor=col["no_data"], hatch="////",
                             label=f"No data   (n = {n(missing)})"))
    return handles


def style_legend(leg, cfg, has_title: bool) -> None:
    for t in leg.get_texts():
        t.set_color(cfg["colors"]["text"])
    if has_title:
        leg.get_title().set_color(cfg["colors"]["muted"])


def texts(field, dataset, sid, years, cfg):
    scale_label = geo.scales().loc[sid, "label"]
    source = field.get("geo:source")
    return {
        "code": f'geo.load("{dataset}")',
        "title": f"{field.get('title', field['name'])}, " + " and ".join(year_label(field, y) for y in years),
        "subtitle": metadata.package(dataset)["title"],
        "units": f"units: {scale_label}",
        "method": "Fisher–Jenks natural breaks" + (", log scale" if cfg.get("log") else ""),
        "zeros": cfg.get("zeros", False),
        "source": f"Data: {source}" if source else "",
        "credit": f"{boundary_credit(sid)}. {cfg['basemap']['attribution']}",
        "site": f"{geo.config()['short_name']} · {geo.config().get('website', '')}",
        "unit": field.get("geo:unit") or None,
    }


def draw(gdf, field, dataset, sid, years, legend, missing, cfg, w=1600, h=900):
    """The map(s) on the left (one panel per year), title and legend on the right: 1600 x 1000 for
    the indicator page (shown across the page), 1600 x 900 for the card."""
    import matplotlib.pyplot as plt
    col, t = cfg["colors"], texts(field, dataset, sid, years, cfg)
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100, facecolor=col["background"])
    map_w = 0.58 if len(years) == 1 else 0.66
    each = map_w / len(years)
    for i, y in enumerate(years):
        top = 1 if len(years) == 1 else 1 - 70 / h
        ax = fig.add_axes([i * each, 0, each, top])
        draw_map(ax, gdf, fit_extent(gdf, each * w / (top * h)), cfg, y)
        if len(years) > 1:
            fig.text(i * each + each / 2, 1 - 22 / h, year_label(field, y), ha="center", va="top", fontsize=26,
                     color="white", weight="bold")
    x, panel, y = map_w + 0.035, (1 - map_w - 0.07) * w, 1 - 90 / h

    def block(text, size, gap=0.5, **kw):
        nonlocal y
        text = lines(text, size, panel)
        fig.text(x, y, text, fontsize=size, va="top", linespacing=1.25, **kw)
        y -= (text.count("\n") + 1) * 1.25 * size * (100 / 72) / h + gap * size * (100 / 72) / h

    scale = 1 if len(years) == 1 else 0.85
    block(t["code"], 15 * scale, 0.9, color=col["accent"], family="DejaVu Sans Mono")
    block(t["title"], 29 * scale, 0.45, color="white", weight="bold")
    block(t["subtitle"], 18 * scale, 0.7, color=col["muted"])
    block(f"{len(gdf)} {t['units']}", 14 * scale, 0.2, color=col["muted"])
    classes = "Three classes" + (" over both years" if len(years) > 1 and not split(years[0])[1]
                                 else " over both months" if len(years) > 1 else "")
    block(f"{classes}: {t['method']}" + ("; zeros in Low" if t["zeros"] else ""), 14 * scale, 1.4, color=col["muted"])
    title = t["unit"]
    if len(years) > 1:
        title = (f"{title}; " if title else "") + "n in " + " · ".join(year_label(field, yr) for yr in years)
    leg = fig.legend(handles=legend_handles(legend, missing, cfg, years), loc="upper left",
                     bbox_to_anchor=(x - 0.008, y + 0.01), frameon=False, fontsize=17 * scale, handlelength=1.6,
                     handleheight=1.3, labelspacing=0.8, title=lines(title, 14, panel) if title else None,
                     title_fontsize=14 * scale, alignment="left")
    style_legend(leg, cfg, bool(title))
    foot = [lines(s, 11.5 * scale, panel) for s in (t["source"], t["credit"]) if s] + [t["site"]]
    fig.text(x, 0.045, "\n".join(foot), fontsize=11.5 * scale, color=col["muted"], va="bottom", linespacing=1.5)
    return fig


def render(fig) -> Image.Image:
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, dpi=100, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    return Image.open(buf).convert("RGB")


def save_webp(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "WEBP", quality=86, method=6)
    print(f"  wrote {path.relative_to(ROOT)}  {img.size[0]}x{img.size[1]}  {path.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dataset")
    ap.add_argument("--variable")
    ap.add_argument("--year", "--period", dest="year", help="a year, or a month of monthly data (2024-12)")
    ap.add_argument("--scale")
    ap.add_argument("--name", help="image file name (default: the dataset id)")
    ap.add_argument("--log", action="store_true", help="find the breaks on a log scale (skewed variables)")
    args = ap.parse_args()
    cfg = settings()
    gdf, field, sid, years, legend, missing, log = headline(args.dataset, args.variable, args.year, args.scale,
                                                            True if args.log else None)
    cfg["log"] = log
    cfg["zeros"] = bool(log) and any((gdf[f"_value_{key(y)}"] == 0).any() for y in years)
    name = args.name or args.dataset
    import matplotlib
    matplotlib.use("Agg")
    save_webp(render(draw(gdf, field, args.dataset, sid, years, legend, missing, cfg, 1600, 1000)),
              OUT / f"{name}-map.webp")
    card = years[-1:]
    card_legend = [(n, r, {card[0]: c[card[0]]}) for n, r, c in legend]
    save_webp(render(draw(gdf, field, args.dataset, sid, card, card_legend, missing, cfg, 1600, 900)),
              OUT / f"{name}.webp")
    # facts for the image's alt text
    for y in years:
        top = gdf.dropna(subset=[f"_value_{key(y)}"]).nlargest(3, f"_value_{key(y)}")["name"].tolist()
        print(f"  {y}: classes (High→Low): {[(n, r, c[y]) for n, r, c in legend]}; no data: {missing[y]}; "
              f"highest: {', '.join(top)}")


if __name__ == "__main__":
    main()
