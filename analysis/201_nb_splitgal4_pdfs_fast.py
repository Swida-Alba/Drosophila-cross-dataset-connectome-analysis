#!/usr/bin/env python
"""201 — ABANDONED fast split-GAL4 top-30 per-type PDFs. Do not run.

Collection-prioritised prefix guessing silently dropped lines, so the PDFs were
incomplete (e.g. `LNd_CRY-.pdf` carried 1 of its 30 lines). `200`, which goes
through DROCAT's own FlyLight downloader one type at a time, produced the 32
delivered PDFs. This file is kept only as the record of the failed approach; it
has no skip-existing guard and would overwrite those PDFs.

The generic FlyLightDownloader scans every collection for every line; with 960
split-GAL4 type-line rows that is several hours. This pass uses the same public
S3 bucket with a direct `collection/<line>/` prefix: the line's `library` from
the split table picks the likely collections (Omnibus Broad / Aso 2021 / Nern
etc.), with an all-collection fallback. It downloads up to 12 MIPs per line,
builds the DROCAT PDF contact sheet, compresses it with Ghostscript, and deletes
the working images.

Inputs
    data/NB_clock-lines/clock_type_split_lines_top30.csv
    FlyLight S3 `janelia-flylight-imagery` (unsigned)
    DROCAT `src/neuronbridge_finder.py` for the PDF contact sheet

Outputs
    data/NB_clock-lines/<type>.pdf              (32, compressed)
    data/NB_clock-lines/pdf_manifest.csv
    data/NB_clock-lines/pdf_provenance.json
    working, deleted after each PDF:
        data/processed/clock_driver_lines/nb_splitgal4_pdfs_fast/<type>/

Run
    (abandoned — use `analysis/200_nb_splitgal4_pdfs.py --workers 1`)
"""
from __future__ import annotations

import argparse
import contextlib
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

import boto3
import pandas as pd
from botocore import UNSIGNED
from botocore.config import Config

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

BUCKET = "janelia-flylight-imagery"
BASE = be.PROCESSED / "clock_driver_lines" / "nb_splitgal4_pdfs_fast"
OUT = be.PROJECT / "data" / "NB_clock-lines"
TOP = OUT / "clock_type_split_lines_top30.csv"
MAX_IMAGES = 12
MAIN = ["Split-GAL4 Omnibus Broad", "Split-GAL4 Omnibus Rescreen",
        "Aso 2021", "Rubin & Aso 2023", "Rubin et al 2025",
        "Nern et al 2023", "Nern et al 2024"]
ALL_COLLECTIONS = None


def _s3():
    return boto3.client("s3", config=Config(signature_version=UNSIGNED))


def _all_collections() -> list[str]:
    global ALL_COLLECTIONS
    if ALL_COLLECTIONS is not None:
        return ALL_COLLECTIONS
    s3 = _s3()
    r = s3.list_objects_v2(Bucket=BUCKET, Delimiter="/", MaxKeys=1000)
    ALL_COLLECTIONS = [p["Prefix"].rstrip("/") for p in r.get("CommonPrefixes", [])]
    return ALL_COLLECTIONS


def _list_prefix(s3, prefix: str) -> list[dict]:
    out = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=BUCKET, Prefix=prefix, MaxKeys=1000):
        out.extend(page.get("Contents", []))
    return out


def _mip_keys(s3, line: str, library: str) -> tuple[list[str], str]:
    lib = str(library or "")
    if "Omnibus Broad" in lib:
        order = ["Split-GAL4 Omnibus Broad", "Split-GAL4 Omnibus Rescreen"]
    else:
        order = MAIN
    for coll in order:
        keys = [o["Key"] for o in _list_prefix(s3, f"{coll}/{line}/")]
        mips = [k for k in keys
                if k.endswith("multichannel_mip.png") or k.endswith("signals_mip.png")]
        if mips:
            return mips, coll
    for coll in _all_collections():
        if coll in order:
            continue
        keys = [o["Key"] for o in _list_prefix(s3, f"{coll}/{line}/")]
        mips = [k for k in keys
                if k.endswith("multichannel_mip.png") or k.endswith("signals_mip.png")]
        if mips:
            return mips, coll
    return [], ""


def _pick(keys: list[str], limit: int = MAX_IMAGES) -> list[str]:
    by_sample: dict[str, dict[str, str]] = {}
    for k in keys:
        name = k.rsplit("/", 1)[-1]
        m = re.match(r"^[^-]+-(.+?)-[fm]-", name)
        sample = m.group(1) if m else name
        pref = "multichannel" if "multichannel_mip" in name else "signals"
        by_sample.setdefault(sample, {})[pref] = k
    samples = sorted(by_sample)
    out = []
    for s in samples:
        out.append(by_sample[s].get("multichannel") or by_sample[s]["signals"])
        if len(out) >= limit:
            break
    return out


def _run_one(type32: str, keep: bool) -> dict:
    out = BASE / type32
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TOP)
    rows = t[t.clock_type == type32].sort_values("rank_split")
    if rows.empty:
        return {"type": type32, "status": "no top-30 rows"}
    t0 = time.time()
    try:
        s3 = _s3()
        jobs = []
        missing = []
        for r in rows.itertuples(index=False):
            keys, coll = _mip_keys(s3, r.line, r.library)
            picked = _pick(keys)
            if not picked:
                missing.append(r.line)
                continue
            for k in picked:
                jobs.append((r.line, k))
        # Download in parallel within the type.
        def dl(job):
            line, key = job
            dst = out / "images" / line / key.rsplit("/", 1)[-1]
            dst.parent.mkdir(parents=True, exist_ok=True)
            s3.download_file(BUCKET, key, str(dst))
            return dst
        with ThreadPoolExecutor(max_workers=8) as ex:
            files = list(ex.map(dl, jobs))
        from neuronbridge_finder import NeuronBridgeFinder
        nbf = NeuronBridgeFinder(verbose=False, region="Brain", max_workers=4)
        with open(out / "run.log", "w") as fh, contextlib.redirect_stdout(fh), \
                contextlib.redirect_stderr(fh):
            nbf._generate_image_summaries(
                images_dir=str(out / "images"), output_path=str(out),
                download_lines=rows.line.tolist(), summary_format=["pdf"],
                pdf_images_per_page=(3, 2), pdf_landscape=True,
                summary_background_color="black",
            )
        pdf = out / "images_summary.pdf"
        if not pdf.exists():
            return {"type": type32, "status": "no PDF", "images": len(files),
                    "missing": ";".join(missing)}
        dst = OUT / f"{type32}.pdf"
        raw = pdf.stat().st_size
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
        rec = {"type": type32, "status": "ok", "pdf": dst.name, "pages": pages,
               "bytes": dst.stat().st_size, "bytes_raw": raw,
               "compressed": compressed, "images": len(files),
               "lines_with_images": len(subdirs),
               "missing_lines": ";".join(sorted(missing)),
               "elapsed_s": round(time.time() - t0, 1)}
        if not keep:
            shutil.rmtree(out)
        return rec
    except Exception as exc:
        (out / "run.log").write_text(traceback.format_exc())
        return {"type": type32, "status": "error",
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.time() - t0, 1)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="")
    ap.add_argument("--workers", type=int, default=4)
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
            print(f"[201] {i}/{len(types)} {rec.get('type')}: {rec.get('status')} "
                  f"images={rec.get('images','—')} lines={rec.get('lines_with_images','—')} "
                  f"pages={rec.get('pages','—')} missing={rec.get('missing_lines','')}",
                  flush=True)
            pd.DataFrame(rows).to_csv(OUT / "pdf_manifest.csv", index=False)
    pd.DataFrame(rows).to_csv(OUT / "pdf_manifest.csv", index=False)
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "parameters": {"collection": "Split-GAL4", "image_types": ["mip"],
                       "max_images_per_line": MAX_IMAGES, "top_n": 30,
                       "pdf_images_per_page": [3, 2], "compression": "gs /ebook JPEGQ90"},
        "s3": "janelia-flylight-imagery, unsigned, direct collection/line prefixes",
        "source": str(TOP),
        "types": types,
    }
    (OUT / "pdf_provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[201] wrote {OUT / 'pdf_manifest.csv'}")


if __name__ == "__main__":
    main()
