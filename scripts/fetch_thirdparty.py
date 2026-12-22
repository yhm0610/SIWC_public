#!/usr/bin/env python3
"""Download the original benchmark sources listed in inputs/sources.lock and check their SHA-256.

Usage (from the repository root):
    python scripts/fetch_thirdparty.py [--dest third_party] [--corpus "ESBMC-PLC benchmark suite"]

The originals are not part of this repository. Each pinned archive (a GitHub commit or a Zenodo
record) is downloaded once into <dest>/archives/, and every listed file is extracted to
<dest>/<corpus>/<path in archive> and compared with its SHA-256. A source without a licence
(`"redistributable": false` in sources.lock) is listed but not downloaded. Python standard
library only. Exit code 0 when every downloaded file matches.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def archive_url(origin: str, pinned: str) -> tuple[str, str]:
    sha = re.match(r"([0-9a-f]{40})", pinned)
    if origin.startswith("https://github.com/") and sha:
        repo = origin.rstrip("/").split("github.com/")[1]
        return f"https://github.com/{repo}/archive/{sha.group(1)}.zip", f"{repo.replace('/', '_')}_{sha.group(1)[:12]}.zip"
    rec = re.search(r"zenodo\.(\d+)", origin)
    name = re.search(r"\(([^)]+\.zip)\)", pinned)
    if rec and name:
        return f"https://zenodo.org/records/{rec.group(1)}/files/{name.group(1)}?download=1", name.group(1)
    raise ValueError(f"no download rule for {origin} / {pinned}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", type=Path, default=ROOT / "third_party")
    ap.add_argument("--corpus", default=None)
    a = ap.parse_args()
    lock = json.loads((ROOT / "inputs" / "sources.lock").read_text(encoding="utf-8"))
    files = [f for f in lock["files"] if a.corpus in (None, f["corpus"])]
    for f in files:
        if f.get("redistributable") is False:
            print(f"skip {f['path_in_archive']} ({f['corpus']}): no licence file, not downloaded")
    files = [f for f in files if f.get("redistributable") is not False]
    (a.dest / "archives").mkdir(parents=True, exist_ok=True)
    ok = bad = 0
    for (origin, pinned), group in _group(files).items():
        url, name = archive_url(origin, pinned)
        zpath = a.dest / "archives" / name
        if not zpath.exists():
            print(f"download {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "sta-siwc-data-fetch"})
            with urllib.request.urlopen(req, timeout=300) as r, open(zpath, "wb") as fh:
                fh.write(r.read())
        with zipfile.ZipFile(zpath) as z:
            names = z.namelist()
            by_hash: dict[str, str] | None = None
            for f in group:
                tail = f["path_in_archive"].split("/", 1)[1]
                hit = [n for n in names if n.split("/", 1)[-1] == tail]
                data = z.read(hit[0]) if hit else b""
                digest = hashlib.sha256(data).hexdigest() if hit else ""
                if digest != f["sha256"]:
                    # the listed path is wrong or inferred: look the file up by its SHA-256
                    if by_hash is None:
                        by_hash = {hashlib.sha256(z.read(n)).hexdigest(): n for n in names if not n.endswith("/")}
                    if f["sha256"] in by_hash:
                        print(f"found {f['path_in_archive']} by SHA-256 at {by_hash[f['sha256']]}")
                        data, digest = z.read(by_hash[f["sha256"]]), f["sha256"]
                if not hit and digest != f["sha256"]:
                    print(f"MISSING {f['path_in_archive']} in {name}")
                    bad += 1
                    continue
                dst = a.dest / f["corpus"] / f["path_in_archive"]
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
                if digest == f["sha256"]:
                    ok += 1
                else:
                    bad += 1
                    print(f"HASH MISMATCH {f['path_in_archive']}: {digest} != {f['sha256']}")
    print(f"files ok {ok}, problems {bad}")
    return 1 if bad else 0


def _group(files: list[dict]) -> dict[tuple[str, str], list[dict]]:
    out: dict[tuple[str, str], list[dict]] = {}
    for f in files:
        out.setdefault((f["origin"], f["pinned_ref"]), []).append(f)
    return out


if __name__ == "__main__":
    sys.exit(main())
