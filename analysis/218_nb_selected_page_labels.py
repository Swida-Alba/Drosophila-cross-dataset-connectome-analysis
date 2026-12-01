#!/usr/bin/env python
"""218 — stamp the clock type beside the line name on every selected sheet page.

Question
    `217`'s sheets label each page with only the driver line, so a page taken out
    of its file does not say which clock type it belongs to. Add the type to
    every page, beside the existing line label.

Method
    Read each page's existing label span with PyMuPDF (`get_text('dict')`) to get
    its exact position, font size and baseline, then right-align the clock type
    to end just left of that label in the same Helvetica-Bold size and white.
    Nothing is re-rendered and nothing is moved: the images and the line label
    stay byte-identical in layout, only a text overlay is added.

    Additive by construction — the 27 source sheets in
    `data/NB_clock-lines/selected/` are read, never written. Output goes to the
    new `data/NB_clock-lines/selected/labeled/` folder, and the combined sheet is
    rebuilt from the labeled pages in workbook row order.

Inputs
    data/NB_clock-lines/selected/<type>.pdf
    data/NB_clock-lines/selected/selected_lines.csv   (type order)

Outputs
    data/NB_clock-lines/selected/labeled/<type>.pdf
    data/NB_clock-lines/selected/labeled/all_selected_lines.pdf
    data/NB_clock-lines/selected/labeled/label_manifest.csv
    data/NB_clock-lines/selected/labeled/provenance.json

Run
    python analysis/218_nb_selected_page_labels.py
    python analysis/218_nb_selected_page_labels.py --gap 16 --suffix " ·"
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import fitz
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SRC = be.PROJECT / "data" / "NB_clock-lines" / "selected"
OUT = SRC / "labeled"
SEL = SRC / "selected_lines.csv"
COMBINED = "all_selected_lines.pdf"
LABEL_FONT = "hebo"          # Helvetica-Bold, the font DROCAT labels with


def label_span(page: fitz.Page) -> dict | None:
    """The page's line-name label: the topmost text span."""
    best = None
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if not span["text"].strip():
                    continue
                if best is None or span["bbox"][1] < best["bbox"][1]:
                    best = span
    return best


def stamp(pdf: Path, type32: str, gap: float, suffix: str) -> dict:
    dst = OUT / pdf.name
    doc = fitz.open(pdf)
    placed = 0
    sizes = set()
    for page in doc:
        span = label_span(page)
        if span is None:
            continue
        x0, y0, x1, y1 = span["bbox"]
        size = round(span["size"], 2)
        baseline = span["origin"][1] if span.get("origin") else y1 - 0.2 * size
        text = f"{type32}{suffix}"
        width = fitz.get_text_length(text, fontname=LABEL_FONT, fontsize=size)
        page.insert_text((max(gap, x0 - gap - width), baseline), text,
                         fontname=LABEL_FONT, fontsize=size,
                         color=(1, 1, 1))
        sizes.add(size)
        placed += 1
    doc.save(dst, garbage=3, deflate=True)
    doc.close()
    out = fitz.open(dst)
    n_pages = out.page_count
    read_ok = sum(1 for page in out
                  if type32 in page.get_text())
    out.close()
    return {"pdf": dst.name, "type": type32, "pages": n_pages,
            "stamped": placed, "label_pt": ",".join(str(s) for s in sorted(sizes)),
            "pages_with_type": read_ok, "bytes": dst.stat().st_size,
            "source_bytes": pdf.stat().st_size}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gap", type=float, default=12.0,
                    help="pt between the type label and the line label")
    ap.add_argument("--suffix", default="", help="separator after the type")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    order = pd.read_csv(SEL).clock_type.drop_duplicates().tolist()
    rows = []
    for type32 in order:
        pdf = SRC / f"{type32}.pdf"
        if not pdf.exists():
            print(f"[218] {type32}: no source sheet, skipped")
            continue
        rec = stamp(pdf, type32, args.gap, args.suffix)
        rows.append(rec)
        flag = "" if rec["pages_with_type"] == rec["pages"] else "  <-- NOT on every page"
        print(f"[218] {type32}: {rec['stamped']}/{rec['pages']} pages stamped, "
              f"{rec['label_pt']} pt, {rec['bytes'] / 1e6:.2f} MB{flag}", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "label_manifest.csv", index=False)

    parts = [OUT / r["pdf"] for r in rows]
    subprocess.run(["pdfunite", *[str(p) for p in parts], str(OUT / COMBINED)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["chflags", "nohidden", str(OUT / COMBINED)], check=False)
    info = subprocess.check_output(["pdfinfo", str(OUT / COMBINED)],
                                   stderr=subprocess.DEVNULL).decode()
    pages = int([l for l in info.splitlines()
                 if l.startswith("Pages")][0].split()[-1])
    prov = {
        "sources": str(SRC), "types": len(rows),
        "pages_stamped": sum(r["stamped"] for r in rows),
        "combined": COMBINED, "combined_pages": pages,
        "combined_bytes": (OUT / COMBINED).stat().st_size,
        "gap_pt": args.gap, "suffix": args.suffix, "font": LABEL_FONT,
        "note": "source sheets in the parent folder are read-only; nothing "
                "outside labeled/ was written",
    }
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[218] {len(rows)} sheets, {prov['pages_stamped']} pages stamped; "
          f"{COMBINED} = {pages} pages, {prov['combined_bytes'] / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
