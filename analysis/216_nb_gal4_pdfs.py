#!/usr/bin/env python
"""216 — per-type GAL4 (Gen1 R/VT) contact-sheet PDFs for a subset of clock types.

Question
    The split-GAL4 sheets (`200`) cover the SS lines. Which plain GAL4 enhancer
    trap lines light up these clock types, and what do their FlyLight images
    look like? One PDF per clock type, so the user can inspect by image.

Method
    For each type, read the top 30 non-split lines from
    `data/NB_clock-lines-gal4/clock_type_gal4_lines_top30.csv`, download with
    `NeuronBridgeFinder._download_flylight_images_with_category`
    (`category=['GAL4/LEXA']`, `formats=['png']`, `image_types=['mip']`,
    `max_files=12`, non-simple), then **reduce every line to one projection
    kind** so the whole sheet reads the same way: the multichannel/signals MIP
    pair where FlyLight has it, otherwise the VT `_total.jpg` projections (the
    same GFP + nc82 look, older scans), otherwise CDM, otherwise the aligned
    stack. DROCAT's `mip` pattern admits all of those at once, which is what
    made the first generation's VT cells look unlike the R-line cells. A line
    with nothing usable is dropped and listed in `pdf_manifest.csv →
    dropped_lines`; the per-line tier is in `image_kinds.csv`. Then build
    `_generate_image_summaries` (3×2/page, landscape, black), compress with
    Ghostscript, unhide, and delete the working images.

    Sequential by default: an existing PDF is skipped and one type finishes
    before the next starts, so an interruption never loses a completed type.

Inputs
    data/NB_clock-lines-gal4/clock_type_gal4_lines_top30.csv

Outputs
    data/NB_clock-lines-gal4/<type>.pdf
    data/NB_clock-lines-gal4/pdf_manifest.csv
    data/NB_clock-lines-gal4/pdf_provenance.json
    working, deleted after each PDF:
        data/processed/clock_driver_lines/nb_gal4_pdfs/<type>/

Run
    python analysis/216_nb_gal4_pdfs.py --workers 1
    python analysis/216_nb_gal4_pdfs.py --types DN1pE --keep-runs
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

BASE = be.PROCESSED / "clock_driver_lines" / "nb_gal4_pdfs"
OUT = be.PROJECT / "data" / "NB_clock-lines-gal4"
TOP = OUT / "clock_type_gal4_lines_top30.csv"
MAX_IMAGES = 12
CATEGORY = ["GAL4/LEXA"]
# Every cell must be a whole-mount projection showing the GAL4 signal against
# the neuropil counterstain. FlyLight ships that in two generations of file
# names, so each line keeps the first tier it has and the rest is deleted:
#   mip        *_multichannel_mip.png / *_signals_mip.png   (newer scans)
#   vt_total   *_total.jpg / *_ch2_total.jpg                (2013-era VT scans)
#   cdm        *-CDM_n.png                                  (single-slice CDM)
#   aligned    *-aligned_stack.png                          (JRC2018-warped)
# A line with none of these is dropped and recorded, never silently blank.
KIND_TIERS = [
    ("mip", re.compile(r"(signals_mip|multichannel_mip)\.png$")),
    ("vt_total", re.compile(r"_(ch2_)?total\.jpg$")),
    ("cdm", re.compile(r"-CDM_\d+\.png$")),
    ("aligned", re.compile(r"-aligned_stack\.png$")),
]


def _keep_projections(images_dir: Path) -> tuple[int, list[str], list[tuple]]:
    """Reduce each line's download to its best available projection kind.

    Returns (kept images, lines with nothing usable, per-line tier rows).
    """
    kept = 0
    empty: list[str] = []
    tiers: list[tuple] = []
    for line_dir in sorted(p for p in images_dir.iterdir() if p.is_dir()):
        files = [f for f in line_dir.iterdir() if f.is_file()]
        for tier, pattern in KIND_TIERS:
            keep = [f for f in files if pattern.search(f.name)]
            if keep:
                break
        else:
            tier, keep = "", []
        for f in files:
            if f not in keep:
                f.unlink()
        kept += len(keep)
        if keep:
            tiers.append((line_dir.name, tier, len(keep)))
        else:
            empty.append(line_dir.name)
            shutil.rmtree(line_dir)
    return kept, empty, tiers


def _embedded_images(pdf: Path) -> int:
    out = subprocess.run(["pdfimages", "-list", str(pdf)],
                         capture_output=True, text=True).stdout
    return len([l for l in out.splitlines()[2:] if l.strip()])


def _run_one(type32: str, keep_runs: bool) -> dict:
    dst = OUT / f"{type32}.pdf"
    if dst.exists():
        n = _embedded_images(dst)
        if n == 0:
            # A 0-image sheet is not a deliverable; rebuild instead of letting
            # skip-existing treat the corrupt file as finished.
            dst.unlink()
        else:
            info = subprocess.check_output(["pdfinfo", str(dst)],
                                           stderr=subprocess.DEVNULL).decode()
            pages = int([l for l in info.splitlines() if l.startswith("Pages")][0].split()[-1])
            return {"type": type32, "status": "cached", "pdf": dst.name,
                    "pages": pages, "bytes": dst.stat().st_size,
                    "images": n, "compressed": True,
                    "max_images_per_line": MAX_IMAGES, "elapsed_s": 0}
    out = BASE / type32
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TOP)
    lines = t[t.clock_type == type32].line.tolist()
    if not lines:
        return {"type": type32, "status": "no top-30 lines"}
    log = out / "run.log"
    t0 = time.time()
    try:
        from neuronbridge_finder import NeuronBridgeFinder
        nbf = NeuronBridgeFinder(verbose=False, region="Brain", max_workers=8)
        with open(log, "w") as fh, contextlib.redirect_stdout(fh), \
                contextlib.redirect_stderr(fh):
            files, missing = nbf._download_flylight_images_with_category(
                lines=lines, output_dir=str(out / "images"),
                formats=["png"], image_types=["mip"], max_files=MAX_IMAGES,
                category=CATEGORY, organize_by_region=False,
                simple_mode=False, verbose=False,
            )
            kept, no_img, tiers = _keep_projections(out / "images")
            drawn = [l for l in lines if l not in no_img]
            if not drawn:
                return {"type": type32, "status": "no projection images",
                        "no_mip_lines": ";".join(no_img)}
            nbf._generate_image_summaries(
                images_dir=str(out / "images"), output_path=str(out),
                download_lines=drawn, summary_format=["pdf"],
                pdf_images_per_page=(3, 2), pdf_landscape=True,
                summary_background_color="black",
            )
        pdf = out / "images_summary.pdf"
        if not pdf.exists():
            return {"type": type32, "status": "no PDF", "images": kept,
                    "lines_with_images": len(drawn),
                    "image_kinds": ";".join(
                        f"{k}:{v}" for k, v in
                        collections.Counter(t for _, t, _ in tiers).items())}
        embedded = subprocess.run(["pdfimages", "-list", str(pdf)],
                                  capture_output=True, text=True).stdout
        n_embedded = len([l for l in embedded.splitlines()[2:] if l.strip()])
        if n_embedded == 0:
            # A sheet with no images is a build failure, not a deliverable:
            # leaving it would let skip-existing treat it as done.
            return {"type": type32, "status": "empty PDF", "images": kept,
                    "lines_with_images": len(drawn)}
        raw_bytes = pdf.stat().st_size
        shutil.move(str(pdf), str(dst))
        compressed = False
        try:
            comp = OUT / f"{type32}.compressed.tmp.pdf"
            subprocess.run(
                ["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5",
                 "-dPDFSETTINGS=/ebook", "-dJPEGQ=90", "-dNOPAUSE",
                 "-dQUIET", "-dBATCH", f"-sOutputFile={comp}", str(dst)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            comp.replace(dst)
            subprocess.run(["chflags", "nohidden", str(dst)], check=False)
            compressed = True
        except Exception:
            pass
        info = subprocess.check_output(["pdfinfo", str(dst)],
                                       stderr=subprocess.DEVNULL).decode()
        pages = int([l for l in info.splitlines() if l.startswith("Pages")][0].split()[-1])
        subdirs = [p for p in (out / "images").iterdir() if p.is_dir()]
        kind_counts = collections.Counter(tier for _, tier, _ in tiers)
        rec = {
            "type": type32, "status": "ok", "pdf": dst.name, "pages": pages,
            "bytes": dst.stat().st_size, "bytes_raw": raw_bytes,
            "compressed": compressed, "max_images_per_line": MAX_IMAGES,
            "images": kept, "lines_with_images": len(subdirs),
            "missing_lines": ";".join(sorted(set(missing) | set(no_img))),
            "dropped_lines": ";".join(sorted(no_img)),
            "image_kinds": ";".join(f"{k}:{v}" for k, v in kind_counts.items()),
            "tiers": tiers,
            "elapsed_s": round(time.time() - t0, 1),
        }
        if not keep_runs:
            shutil.rmtree(out)
        return rec
    except Exception as exc:
        log.write_text(traceback.format_exc())
        return {"type": type32, "status": "error",
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.time() - t0, 1)}


def _write_manifest(rows: list[dict]) -> None:
    """Write this pass's rows over the existing manifest, one row per type.

    A pass that rebuilds two types must not drop the other five rows.
    """
    path = OUT / "pdf_manifest.csv"
    new = pd.DataFrame(rows)
    if path.exists():
        old = pd.read_csv(path)
        keep = old[~old.type.isin({r.get("type") for r in rows})]
        new = pd.concat([keep, new], ignore_index=True)
    new.to_csv(path, index=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--keep-runs", action="store_true")
    args = ap.parse_args()
    # A second live pass writes the same working folders and PDFs, and its
    # sheets land in this run's manifest as stale "cached" rows.
    others = [p for p in subprocess.run(["pgrep", "-f", "216_nb_gal4_pdfs.py"],
                                        capture_output=True,
                                        text=True).stdout.split()
              if p != str(os.getpid())]
    if others:
        raise SystemExit(f"[216] another 216 run is alive ({others}); "
                         "stop it before starting a new pass")
    BASE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TOP)
    types = [x.strip() for x in args.types.split(",") if x.strip()] or \
        t.clock_type.drop_duplicates().tolist()
    print(f"[216] {len(types)} types, category {CATEGORY}, max "
          f"{MAX_IMAGES} images/line, kinds {[k for k, _ in KIND_TIERS]}",
          flush=True)
    rows = []
    kind_rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, ty, args.keep_runs): ty for ty in types}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            rows.append(rec)
            for line, tier, n in rec.pop("tiers", []):
                kind_rows.append({"type": rec.get("type"), "line": line,
                                  "image_kind": tier, "files": n})
            if kind_rows:
                path = OUT / "image_kinds.csv"
                frame = pd.DataFrame(kind_rows)
                if path.exists():
                    # A pass rebuilds only the types it was given, so keep the
                    # other types' rows instead of truncating the census.
                    old = pd.read_csv(path)
                    frame = pd.concat(
                        [old[~old.type.isin({r["type"] for r in kind_rows})],
                         frame], ignore_index=True)
                frame.sort_values(["type", "line"]).to_csv(path, index=False)
            print(f"[216] {i}/{len(types)} {rec.get('type')}: {rec.get('status')} "
                  f"images={rec.get('images','—')} lines={rec.get('lines_with_images','—')} "
                  f"pages={rec.get('pages','—')} kinds={rec.get('image_kinds','—')} "
                  f"dropped={rec.get('dropped_lines','') or '-'}", flush=True)
            _write_manifest(rows)
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "parameters": {"collection": CATEGORY, "image_types": ["mip"],
                       "image_kind_tiers": [k for k, _ in KIND_TIERS],
                       "max_images_per_line": MAX_IMAGES, "top_n": 30,
                       "pdf_images_per_page": [3, 2], "background": "black"},
        "source": str(TOP),
        "types": types,
    }
    (OUT / "pdf_provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[216] wrote {OUT / 'pdf_manifest.csv'}")


if __name__ == "__main__":
    main()
