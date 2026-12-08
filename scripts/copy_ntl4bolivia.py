"""Copy NTL4Bolivia's published data, from a pinned release, into raw/ntl4bolivia/.

NTL4Bolivia, the Subnational Nighttime Lights Atlas of Bolivia (https://github.com/quarcs-lab/ntl4bolivia), publishes
six datasets on the 343 units of SDSN Bolivia's 2025 map (the observatory's map343). This script reads each file
from a release tag of a local clone (``git show <ref>:<path>``, so the clone's working tree does not matter), checks
it against the release's SHA256SUMS and writes it to raw/ntl4bolivia/<dataset folder>/, with a manifest:

    raw/ntl4bolivia/MANIFEST.csv   path, source_path, ref, sha256_source, sha256, bytes, transform

The monthly panels are stored gzipped (level 9, no file time, so the bytes repeat). The Stata files and codebooks are
not copied: the observatory writes its own from the panels.

Each dataset folder also gets ``dictionary.json``: the English and Spanish name, plain text and caveat of every
column, from NTL4Bolivia's website dictionary (``site/scripts/build_dictionary.py``, which writes
``site/public/app-data/v3/dict/<dataset>.json``; run NTL4Bolivia's site build first). Its commit is recorded in the
manifest. ``scripts/ntl4bolivia_metadata.py`` reads it to write the observatory's metadata and Spanish texts.

Usage:
    uv run python scripts/copy_ntl4bolivia.py --repo ../ntl4bolivia --ref v2.2    # copy
    uv run python scripts/copy_ntl4bolivia.py --check                            # verify raw/ntl4bolivia/
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "raw" / "ntl4bolivia"
MANIFEST = OUT / "MANIFEST.csv"

# observatory id: NTL4Bolivia's dataset folder
DATASETS = {
    "ntl_viirs": "viirs-like-original",
    "ntl_viirs_rh": "viirs-like-reharmonized",
    "ntl_dmsp": "dmsp-like-original",
    "ntl_dmsp_rh": "dmsp-like-reharmonized",
    "ntl_viirs_m": "viirs-like-monthly-original",
    "ntl_viirs_m_rh": "viirs-like-monthly-reharmonized",
}
MONTHLY = {"viirs-like-monthly-original", "viirs-like-monthly-reharmonized"}
FILES = ("panel.csv", "aggregates.csv", "variables.csv", "links.csv")
# the facts of a column the metadata uses, from the website dictionary
DICT_KEYS = ("v", "g", "role", "stat", "en", "es")
DICT_X = ("family", "kind", "scale", "unit", "view")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def sums(repo: Path, ref: str, folder: str) -> dict[str, str]:
    text = git(repo, "show", f"{ref}:datasets/{folder}/SHA256SUMS").decode()
    return {line.split(None, 1)[1].strip(): line.split()[0] for line in text.splitlines() if line.strip()}


def dictionary(repo: Path, folder: str) -> bytes:
    path = repo / "site" / "public" / "app-data" / "v3" / "dict" / f"{folder}.json"
    if not path.is_file():
        sys.exit(f"{path} is missing: build NTL4Bolivia's website data first (site/scripts/build_data.py)")
    full = json.loads(path.read_text(encoding="utf-8"))
    out = {"dataset": folder, "freq": full.get("freq")}
    for part in ("panel", "aggregates"):
        rows = []
        for col in full[part]:
            row = {k: col[k] for k in DICT_KEYS if k in col}
            if col.get("x"):
                row["x"] = {k: col["x"][k] for k in DICT_X if col["x"].get(k) not in (None, "")}
            rows.append(row)
        out[part] = rows
    return (json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def copy(repo: Path, ref: str) -> None:
    repo = repo.resolve()
    dirty = git(repo, "status", "--porcelain", "--", "site/scripts", "datasets").decode().strip()
    if dirty:
        sys.exit(f"{repo}: uncommitted changes in site/scripts or datasets; the dictionary must match a commit")
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    tagged = git(repo, "rev-parse", f"{ref}^{{commit}}").decode().strip()
    rows = []

    def write(rel: str, data: bytes, source: str, source_sha: str, transform: str, at: str) -> None:
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        rows.append({"path": rel, "source_path": source, "ref": at, "sha256_source": source_sha,
                     "sha256": sha256(data), "bytes": len(data), "transform": transform})
        print(f"  {rel:<52} {len(data) / 1e6:7.1f} MB  ({transform})")

    shared = sums(repo, ref, "_shared")
    for rel in ("units.csv",):
        data = git(repo, "show", f"{ref}:datasets/_shared/{rel}")
        if sha256(data) != shared[rel]:
            sys.exit(f"_shared/{rel}: SHA-256 differs from {ref}'s SHA256SUMS")
        write(f"_shared/{rel}", data, f"datasets/_shared/{rel}", shared[rel], "copy", f"{ref} ({tagged[:7]})")
    geometry = git(repo, "show", f"{ref}:datasets/_shared/boundaries/bolivia343.geojson")
    ours = (ROOT / "geo" / "boundaries" / "map343.geojson").read_bytes()
    if sha256(geometry) != shared["boundaries/bolivia343.geojson"] or sha256(geometry) != sha256(ours):
        sys.exit("NTL4Bolivia's boundaries differ from geo/boundaries/map343.geojson: the maps no longer match")
    rows.append({"path": "", "source_path": "datasets/_shared/boundaries/bolivia343.geojson",
                 "ref": f"{ref} ({tagged[:7]})", "sha256_source": sha256(geometry), "sha256": sha256(ours),
                 "bytes": len(ours), "transform": "not copied: byte-identical to geo/boundaries/map343.geojson"})

    for gdo, folder in DATASETS.items():
        listed = sums(repo, ref, folder)
        for name in FILES:
            src = f"data/{name}"
            if src not in listed:
                continue
            data = git(repo, "show", f"{ref}:datasets/{folder}/{src}")
            if sha256(data) != listed[src]:
                sys.exit(f"{folder}/{src}: SHA-256 differs from {ref}'s SHA256SUMS")
            if name == "panel.csv" and folder in MONTHLY:
                write(f"{folder}/panel.csv.gz", gzip.compress(data, compresslevel=9, mtime=0),
                      f"datasets/{folder}/{src}", listed[src], "gzip -9, no file time", f"{ref} ({tagged[:7]})")
            else:
                write(f"{folder}/{name}", data, f"datasets/{folder}/{src}", listed[src], "copy",
                      f"{ref} ({tagged[:7]})")
        data = dictionary(repo, folder)
        write(f"{folder}/dictionary.json", data, f"site/public/app-data/v3/dict/{folder}.json", "",
              f"build_dictionary.py output, texts only ({gdo})", f"commit {commit[:7]}")

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    MANIFEST.write_text(buf.getvalue(), encoding="utf-8")
    print(f"wrote {MANIFEST.relative_to(ROOT)} ({len(rows)} rows)")


def check() -> list[str]:
    """Problems with raw/ntl4bolivia/ against its manifest (empty = OK)."""
    if not MANIFEST.is_file():
        return [f"{MANIFEST.relative_to(ROOT)} is missing"]
    problems = []
    with MANIFEST.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    listed = set()
    for row in rows:
        if not row["path"]:          # the boundaries: compared with the observatory's own
            ours = sha256((ROOT / "geo" / "boundaries" / "map343.geojson").read_bytes())
            if ours != row["sha256_source"]:
                problems.append("geo/boundaries/map343.geojson no longer equals NTL4Bolivia's boundaries")
            continue
        listed.add(row["path"])
        path = OUT / row["path"]
        if not path.is_file():
            problems.append(f"{row['path']}: missing")
            continue
        data = path.read_bytes()
        if sha256(data) != row["sha256"]:
            problems.append(f"{row['path']}: SHA-256 differs from the manifest")
        if row["path"].endswith(".gz") and sha256(gzip.decompress(data)) != row["sha256_source"]:
            problems.append(f"{row['path']}: its content differs from the source file")
    extra = sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*")
                   if p.is_file() and p != MANIFEST and p.name != "README.md" and str(p.relative_to(OUT)) not in listed)
    problems += [f"{p}: not in the manifest" for p in extra]
    return problems


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, default=ROOT.parent / "ntl4bolivia", help="a clone of quarcs-lab/ntl4bolivia")
    ap.add_argument("--ref", default="v2.2", help="the release tag to copy")
    ap.add_argument("--check", action="store_true", help="only verify raw/ntl4bolivia/ against its manifest")
    args = ap.parse_args()
    if args.check:
        problems = check()
        print("\n".join(problems) or "raw/ntl4bolivia/ matches its manifest")
        sys.exit(1 if problems else 0)
    copy(args.repo, args.ref)
    problems = check()
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    main()
