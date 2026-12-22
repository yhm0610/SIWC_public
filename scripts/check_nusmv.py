#!/usr/bin/env python3
"""Re-run NuSMV on the models in verification/ and compare with the stored verdicts.

Usage (from the repository root):
    python scripts/check_nusmv.py                  # public V4, industrial V5, priority inversions
    python scripts/check_nusmv.py --industrial all # also the industrial V4 models and the BMC properties
    python scripts/check_nusmv.py --program water_control_water_control

NuSMV: set the environment variable NUSMV to the executable, or have `NuSMV` on PATH
(tested with NuSMV 2.7.1, https://nusmv.fbk.eu/). Python standard library only.

Every property is checked as recorded: `NuSMV -dynamic -coi -n <i> <file>` (BDD); when the stored
engine is BMC, the script `go_bmc; check_invar_bmc -a een-sorensson -k <k> -n <i>` is used instead.
By default the industrial V4 models and the priority-inversion properties that BDD did not decide within
600 s (field `bdd`) are skipped; `--industrial all` checks them. `--industrial none` skips every model of
the first workcell.
Exit code 0 when every checked verdict matches.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULT = re.compile(r"^-- (?:specification|invariant) (.*) is (true|false)\s*$")
BMC_NONE = re.compile(r"^-- no (?:proof or )?counterexample found with bound (\d+)")


def nusmv() -> str:
    exe = os.environ.get("NUSMV") or shutil.which("NuSMV") or shutil.which("nusmv")
    if not exe:
        sys.exit("NuSMV not found: set NUSMV or put NuSMV on PATH")
    return exe


def verdicts(out: str) -> list[str]:
    res: list[str] = []
    last_bmc = None
    for line in out.splitlines():
        m = RESULT.match(line)
        if m:
            res.append(m.group(2))
            last_bmc = None
            continue
        b = BMC_NONE.match(line)
        if b:
            last_bmc = int(b.group(1))
    if not res and last_bmc is not None:
        res.append(f"no counterexample up to {last_bmc}")
    return res


def run(cmd: list[str], timeout: float) -> str:
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return cp.stdout + cp.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def same(stored: str, got: str) -> bool:
    if stored == got:
        return True
    return stored.startswith("true") and got == "true"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--industrial", choices=("default", "v5", "all", "none"), default="default")
    ap.add_argument("--program", default=None)
    a = ap.parse_args()
    exe = nusmv()
    man = json.loads((ROOT / "verification" / "manifest.json").read_text(encoding="utf-8"))
    checked = bad = skipped = 0
    for m in man:
        if a.program and m["program"] != a.program:
            continue
        f = ROOT / "verification" / m["file"]
        industrial = m["program"] == "line3_packcell_a"
        if industrial and (a.industrial == "none" or (a.industrial != "all" and m["property"].startswith("V4"))):
            skipped += len(m["properties"])
            continue
        for p in m["properties"]:
            if p["verdict"].startswith("not r") or (industrial and a.industrial != "all" and p.get("bdd")):
                skipped += 1
                continue
            if p["engine"].startswith("BMC"):
                with tempfile.NamedTemporaryFile("w", suffix=".cmd", delete=False) as fh:
                    fh.write(f"go_bmc\ncheck_invar_bmc -a een-sorensson -k {p.get('bmc_k', 30)} -n {p['index']}\nquit\n")
                out = run([exe, "-source", fh.name, str(f)], 3600 if industrial else 900)
                os.unlink(fh.name)
            else:
                out = run([exe, "-dynamic", "-coi", "-n", str(p["index"]), str(f)], 3600 if industrial else 900)
            got = (verdicts(out) or ["timeout" if out == "TIMEOUT" else "error"])[0]
            checked += 1
            ok = same(p["verdict"], got)
            bad += not ok
            if industrial or not ok:
                print(f"{'ok      ' if ok else 'MISMATCH'} {m['file']} {p['name']}: stored {p['verdict']}, got {got}")
    print(f"checked {checked}, mismatches {bad}, skipped {skipped}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
