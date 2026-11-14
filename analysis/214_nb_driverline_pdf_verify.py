#!/usr/bin/env python
"""214 — verify a per-type driver-line PDF folder and finalize its manifest.

Question: does every clock type's PDF hold the images its top-30 lines returned,
and is the file visible and intact?

The working image folders are deleted after each PDF is built (`200` split-GAL4,
`216` GAL4), so the PDF itself is the only remaining evidence of its content.
Counts are therefore measured from the delivered files: `pdfinfo` for pages,
`pdfimages -list` for the embedded images, `pdftotext` for the line labels DROCAT
writes above each cell.

Inputs : data/<folder>/<type>.pdf and the folder's top-30 line table
Outputs: data/<folder>/pdf_manifest.csv (counts replaced by measurements)
Versions: DROCAT NeuronBridge v3_10_0, flywire_FAFB_v783 queries.

Run
    python analysis/214_nb_driverline_pdf_verify.py
    python analysis/214_nb_driverline_pdf_verify.py --folder NB_clock-lines-gal4 \
        --top clock_type_gal4_lines_top30.csv
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

MAX_IMAGES = 12


def measure(pdf: Path) -> dict:
    pages = int(_first(_run(["pdfinfo", str(pdf)]), "Pages"))
    images = len([l for l in _run(["pdfimages", "-list", str(pdf)]).splitlines()[2:]
                  if l.strip()])
    return {"pages": pages, "images": images, "bytes": pdf.stat().st_size}


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True,
                          check=True).stdout


def _first(text: str, key: str) -> str:
    return next(l for l in text.splitlines() if l.startswith(key)).split()[-1]


def lines_in_pdf(pdf: Path, lines: list[str]) -> list[str]:
    text = _run(["pdftotext", str(pdf), "-"])
    return [l for l in lines if l in text]


def is_hidden(pdf: Path) -> bool:
    flags = subprocess.run(["ls", "-lO", str(pdf)], capture_output=True,
                           text=True).stdout.split()[4]
    return flags == "hidden"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder", default="NB_clock-lines",
                    help="data/<folder> to verify (NB_clock-lines or "
                         "NB_clock-lines-gal4)")
    ap.add_argument("--top", default="clock_type_split_lines_top30.csv",
                    help="top-30 line table inside that folder")
    args = ap.parse_args()
    out = be.PROJECT / "data" / args.folder
    manifest = out / "pdf_manifest.csv"
    top = pd.read_csv(out / args.top)
    types = top.clock_type.drop_duplicates().tolist()
    print(f"[214] verifying {len(types)} types in {out.name}, max "
          f"{MAX_IMAGES} images/line, from {args.top}")

    rows = []
    for type32 in types:
        pdf = out / f"{type32}.pdf"
        lines = top[top.clock_type == type32].line.tolist()
        if not pdf.exists():
            rows.append({"type": type32, "status": "missing pdf"})
            continue
        m = measure(pdf)
        present = lines_in_pdf(pdf, lines)
        m["compressed"] = True
        m["max_images_per_line"] = MAX_IMAGES
        m["lines_with_images"] = len(present)
        m["missing_lines"] = ";".join(sorted(set(lines) - set(present)))
        m["hidden_flag"] = is_hidden(pdf)
        m["status"] = "ok" if len(present) == len(lines) else "lines missing"
        m["type"] = type32
        m["pdf"] = pdf.name
        rows.append(m)
        print(f"  {type32}: {m['images']} images, "
              f"{m['lines_with_images']}/{len(lines)} lines, {m['pages']} pages")

    order = ["type", "status", "pdf", "pages", "images", "lines_with_images",
             "missing_lines", "bytes", "compressed", "max_images_per_line",
             "hidden_flag"]
    new = pd.DataFrame(rows)[[c for c in order if c in rows[0]]] if rows else pd.DataFrame(rows)

    if manifest.exists() and len(new):
        old = pd.read_csv(manifest)
        extra = [c for c in old.columns if c not in new.columns]
        new = new.merge(old[["type"] + extra], on="type", how="left")

    if not len(new):
        print("[214] nothing to write — no PDFs found")
        return
    new.to_csv(manifest, index=False)
    print(f"[214] wrote {manifest}")
    print(f"[214] total {int(new.images.sum())} images across "
          f"{(new.status == 'ok').sum()}/{len(new)} clean PDFs; "
          f"{int(new.bytes.sum()) / 1e6:.1f} MB")
    bad = new[(new.status != "ok") | new.hidden_flag.fillna(False)]
    if len(bad):
        print("[214] PROBLEMS:\n" + bad.to_string(index=False))


if __name__ == "__main__":
    main()
