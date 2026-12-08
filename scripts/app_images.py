"""The cards of NTL4Bolivia's Earth Engine apps: a screenshot of each live app.

    uv run python scripts/app_images.py [app ...]      # all seven when none is named

Each app opens in headless Google Chrome at 1600 x 970 px. Chrome waits a fixed time for the app to load
(`--virtual-time-budget`): the map's tiles and the chart of the place it opens on, which Earth Engine
computes then. The script crops Earth Engine's 70 px header and saves
images/tools/ntl4bolivia-<app>.webp at 1600 x 900. The site makes the smaller copies its cards load.
Look at every picture before committing it: a slow app can be captured before its chart or tiles arrive,
and then needs a longer budget (`BUDGET`).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images" / "tools"
APP_URL = "https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-{app}"
APPS = [
    "viirs-like-original",
    "viirs-like-reharmonized",
    "dmsp-like-original",
    "dmsp-like-reharmonized",
    "viirs-like-monthly-original",
    "viirs-like-monthly-reharmonized",
    "black-marble-daily",
]
# Milliseconds of page time Chrome allows each app before the screenshot
BUDGET = {"viirs-like-monthly-reharmonized": 90_000, "black-marble-daily": 90_000}
DEFAULT_BUDGET = 60_000
HEADER = 70           # Earth Engine Apps' own header bar, cropped
WIDTH, HEIGHT = 1600, 900


def chrome() -> str:
    for path in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
    ):
        if path and Path(path).exists():
            return path
    sys.exit("Google Chrome was not found")


def shoot(app: str) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "shot.png"
        subprocess.run(
            [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
             f"--window-size={WIDTH},{HEIGHT + HEADER}",
             f"--virtual-time-budget={BUDGET.get(app, DEFAULT_BUDGET)}",
             f"--timeout={BUDGET.get(app, DEFAULT_BUDGET) + 60_000}",     # Chrome gives up and shoots
             f"--screenshot={png}", APP_URL.format(app=app)],
            check=True, capture_output=True, timeout=900,
        )
        img = Image.open(png).convert("RGB").crop((0, HEADER, WIDTH, HEADER + HEIGHT))
        out = OUT / f"ntl4bolivia-{app}.webp"
        img.save(out, "WEBP", quality=82, method=6)
    return out


def main(apps: list[str]) -> None:
    unknown = set(apps) - set(APPS)
    if unknown:
        sys.exit(f"Unknown apps: {', '.join(sorted(unknown))} (known: {', '.join(APPS)})")
    with ThreadPoolExecutor(max_workers=1) as pool:      # one Chrome at a time: several at once can hang
        for out in pool.map(shoot, apps or APPS):
            print(out.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
