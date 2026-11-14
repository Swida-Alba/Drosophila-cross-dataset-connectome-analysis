#!/usr/bin/env python
"""202 — live progress file for the sequential split-GAL4 PDF run.

Writes `data/NB_clock-lines/PROGRESS.md` and appends `progress.csv` every 30 s
while `analysis/200_nb_splitgal4_pdfs.py --workers 1` is running.
"""
from __future__ import annotations

import subprocess
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "NB_clock-lines"
WORK = Path(__file__).resolve().parents[1] / "data" / "processed" / "clock_driver_lines" / "nb_splitgal4_pdfs"
TOP = OUT / "clock_type_split_lines_top30.csv"
types = pd.read_csv(TOP).clock_type.drop_duplicates().tolist()


def alive() -> bool:
    return subprocess.run(["pgrep", "-f", "200_nb_splitgal4_pdfs.py --workers 1"],
                          stdout=subprocess.DEVNULL).returncode == 0


def snapshot() -> dict:
    pdfs = {p.stem: p for p in OUT.glob("*.pdf")}
    done = [t for t in types if t in pdfs]
    current, lines, files = "", 0, 0
    for d in WORK.glob("*"):
        if not d.is_dir():
            continue
        n = len([p for p in (d / "images").glob("*") if p.is_dir()]) if (d / "images").exists() else 0
        f = len([p for p in (d / "images").glob("*/*") if p.is_file()]) if (d / "images").exists() else 0
        if f > files:
            current, lines, files = d.name, n, f
    remaining = [t for t in types if t not in pdfs]
    return {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "done": done, "current": current, "lines": lines, "files": files,
            "remaining": remaining}


def write(s: dict) -> None:
    lines = [
        "# Split-GAL4 PDF progress",
        "",
        f"Updated: {s['time']}",
        f"Complete: **{len(s['done'])}/32**",
        f"Current: **{s['current'] or '—'}** — {s['lines']}/30 lines, {s['files']} images",
        f"Remaining types: {len(s['remaining'])}",
        "",
        "## Complete",
        "",
    ] + [f"- {t}.pdf" for t in s["done"]] + [
        "",
        "## Remaining",
        "",
        ", ".join(s["remaining"]),
        "",
        "PDFs are in `data/NB_clock-lines/<type>.pdf`; each contains all downloaded",
        "images for its 30 split-GAL4 lines. Working images are deleted after the PDF.",
    ]
    (OUT / "PROGRESS.md").write_text("\n".join(lines) + "\n")
    row = {"time": s["time"], "complete": len(s["done"]),
           "current_type": s["current"], "current_lines": s["lines"],
           "current_images": s["files"], "remaining": len(s["remaining"])}
    p = OUT / "progress.csv"
    pd.DataFrame([row]).to_csv(p, mode="a", header=not p.exists(), index=False)


while True:
    s = snapshot()
    write(s)
    if not alive():
        break
    time.sleep(30)
