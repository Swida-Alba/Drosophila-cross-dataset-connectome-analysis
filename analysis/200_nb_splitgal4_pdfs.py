#!/usr/bin/env python
"""200 — split-GAL4 top-30 per-type PDF summaries, up to 12 images per line.

Question
    The split-GAL4-only CSV table is in place; the user also wants the per-type
    PDF summaries as before, with up to 12 images per line. This pass downloads
    FlyLight MIPs for the top 30 split-GAL4 lines of each clock type, builds the
    PDF contact sheet, and deletes the working image folders after the PDF is
    safe.

Method
    For each type, read the top-30 split lines from
    `data/NB_clock-lines/clock_type_split_lines_top30.csv`, call
    `NeuronBridgeFinder._download_flylight_images_with_category` with
    `category=['SplitGAL4']`, `image_types=['mip']`, `max_files=12`, non-simple,
    then `_generate_image_summaries` (3×2, landscape, black) and move the PDF to
    `data/NB_clock-lines/<type>.pdf`. The working image folder is removed after
    a successful move. No all-library lines are included.

Inputs
    data/NB_clock-lines/clock_type_split_lines_top30.csv
    FlyLight S3/CDN via DROCAT `src/flylight_downloader.py`
    NeuronBridgeFinder via DROCAT `src/neuronbridge_finder.py`

Outputs
    data/NB_clock-lines/<type>.pdf              (32)
    data/NB_clock-lines/pdf_manifest.csv        (pages, bytes, images, missing)
    working, deleted after each PDF:
        data/processed/clock_driver_lines/nb_splitgal4_pdfs/<type>/

Run
    python analysis/200_nb_splitgal4_pdfs.py --workers 4
    python analysis/200_nb_splitgal4_pdfs.py --types l-LNv --keep-runs
"""
from __future__ import annotations

import argparse
import contextlib
import json
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

BASE = be.PROCESSED / "clock_driver_lines" / "nb_splitgal4_pdfs"
OUT = be.PROJECT / "data" / "NB_clock-lines"
TOP = OUT / "clock_type_split_lines_top30.csv"
MAX_IMAGES = 12


def _run_one(type32: str, keep_runs: bool) -> dict:
    dst = OUT / f"{type32}.pdf"
    if dst.exists():
        info = subprocess.check_output(["pdfinfo", str(dst)],
                                       stderr=subprocess.DEVNULL).decode()
        pages = int([l for l in info.splitlines() if l.startswith("Pages")][0].split()[-1])
        old = pd.DataFrame()
        if (OUT / "pdf_manifest.csv").exists():
            old = pd.read_csv(OUT / "pdf_manifest.csv")
        o = old[old.type == type32]
        return {"type": type32, "status": "cached", "pdf": dst.name,
                "pages": pages, "bytes": dst.stat().st_size,
                "bytes_raw": o.bytes_raw.iloc[0] if len(o) and "bytes_raw" in o else None,
                "compressed": True, "max_images_per_line": MAX_IMAGES,
                "images": int(o.images.iloc[0]) if len(o) and "images" in o else None,
                "lines_with_images": int(o.lines_with_images.iloc[0]) if len(o) and "lines_with_images" in o else None,
                "missing_lines": o.missing_lines.iloc[0] if len(o) and "missing_lines" in o else "",
                "elapsed_s": 0}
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
                category=["SplitGAL4"], organize_by_region=False,
                simple_mode=False, verbose=False,
            )
            nbf._generate_image_summaries(
                images_dir=str(out / "images"), output_path=str(out),
                download_lines=lines, summary_format=["pdf"],
                pdf_images_per_page=(3, 2), pdf_landscape=True,
                summary_background_color="black",
            )
        pdf = out / "images_summary.pdf"
        if not pdf.exists():
            return {"type": type32, "status": "no PDF", "images": len(files),
                    "missing": missing}
        dst = OUT / f"{type32}.pdf"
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
        rec = {
            "type": type32, "status": "ok", "pdf": dst.name, "pages": pages,
            "bytes": dst.stat().st_size, "bytes_raw": raw_bytes,
            "compressed": compressed, "max_images_per_line": MAX_IMAGES,
            "images": len(files),
            "lines_with_images": len(subdirs),
            "missing_lines": ";".join(sorted(missing)),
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--keep-runs", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TOP)
    types = [x.strip() for x in args.types.split(",") if x.strip()] or \
        t.clock_type.drop_duplicates().tolist()
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, ty, args.keep_runs): ty for ty in types}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            rows.append(rec)
            print(f"[200] {i}/{len(types)} {rec.get('type')}: {rec.get('status')} "
                  f"images={rec.get('images','—')} lines={rec.get('lines_with_images','—')} "
                  f"pages={rec.get('pages','—')}", flush=True)
            pd.DataFrame(rows).to_csv(OUT / "pdf_manifest.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT / "pdf_manifest.csv", index=False)
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "parameters": {"collection": "SplitGAL4", "image_types": ["mip"],
                       "max_images_per_line": MAX_IMAGES, "top_n": 30,
                       "pdf_images_per_page": [3, 2], "background": "black"},
        "source": str(TOP),
        "types": types,
    }
    (OUT / "pdf_provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[200] wrote {OUT / 'pdf_manifest.csv'}")


if __name__ == "__main__":
    main()
