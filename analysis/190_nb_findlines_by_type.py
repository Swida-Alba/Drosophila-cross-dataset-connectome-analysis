#!/usr/bin/env python
"""190 — one NB Find Lines run per validated clock type, with FlyLight images.

Question
    The user asked to run the NeuronBridge Find Lines backend for each of the
    32 validated clock types respectively, with the FlyLight image download
    enabled, so the results can be inspected directly rather than through the
    summary PDFs.

Method
    One `NeuronBridgeFinder.find_lines_batch` call per type. Queries are that
    type's FAFB bodyIds (FlyWire FAFB v783); `match_type='cds'`; region Brain;
    `download_images='flylight'`; top 10 ranked lines; up to 12 MIPs per line
    (`image_types=['mip']`, `max_download_images_per_line=12`, non-simple so
    Gen1/40x lines also yield a MIP); PDF summary. The full `line_summary.csv`
    of every run still contains all matched lines, not only the top 10.
    Types run three at a time; each type folder is independent and a completed
    folder is reused on re-run.

Inputs
    data/clock_validated_32types/FAFB_validated_242_32types.csv
    NeuronBridge v3_10_0 via DROCAT `src/neuronbridge_finder.py`
    FlyLight S3/CDN via DROCAT `src/flylight_downloader.py`

Outputs (git-ignored working data)
    data/processed/clock_driver_lines/nb_findlines_by_type/
        index.csv                     type → run folder, counts, status
        README.md                     how to inspect
        provenance.json               DROCAT sha, parameters, dataset
        <type>/<NB-find-lines_...>/   line_summary.csv, per-bodyId tables,
                                      images/<line>/*.png, images_summary.pdf

Run
    python analysis/190_nb_findlines_by_type.py --top 10 --workers 3
    python analysis/190_nb_findlines_by_type.py --types l-LNv,s-LNv --force
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
BASE = be.PROCESSED / "clock_driver_lines" / "nb_findlines_by_type"
FINAL = TYPE_DIR / "driver_lines" / "clock_32types_driver_lines.csv"
DATASET = "flywire_FAFB_v783"
TOP = 10
WORKERS = 3
IMAGE_TYPES = ["mip"]
IMAGE_FORMATS = ["png"]
MAX_IMAGES = 12
SIMPLE = False


def _types() -> list[str]:
    d = pd.read_csv(FINAL)
    return d.type32.tolist()


def _run_one(type32: str, top: int, force: bool) -> dict:
    out = BASE / type32
    out.mkdir(parents=True, exist_ok=True)
    log = out / "run.log"
    f = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv",
                    dtype={"bodyId": str})
    ids = [int(x) for x in f[f.type32 == type32].bodyId]
    existing = sorted(out.glob("NB-find-lines_*/line_summary.csv"))
    if existing and not force:
        run = existing[-1].parent
        return _record(type32, run, "cached", len(ids))
    if not ids:
        return {"type": type32, "status": "no FAFB cells", "n_queries": 0}
    t0 = time.time()
    try:
        from neuronbridge_finder import NeuronBridgeFinder
        nbf = NeuronBridgeFinder(verbose=False, region="Brain", max_workers=4)
        with open(log, "w") as fh, contextlib.redirect_stdout(fh), \
                contextlib.redirect_stderr(fh):
            nbf.find_lines_batch(
                queries=ids, dataset=DATASET, match_type="cds",
                output_dir=str(out), download_images="flylight",
                download_img_for_top_n_lines=top,
                image_formats=IMAGE_FORMATS, image_types=IMAGE_TYPES,
                max_download_images_per_line=MAX_IMAGES,
                flylight_category=["GAL4/LEXA", "SplitGAL4"],
                simple_mode=SIMPLE, summary_format=["pdf"],
                pdf_images_per_page=(3, 2), summary_background_color="black",
                sort_by="max", keep_per_match_csv=True,
            )
        runs = sorted(out.glob("NB-find-lines_*/line_summary.csv"))
        if not runs:
            return {"type": type32, "status": "no run folder",
                    "n_queries": len(ids), "error": "line_summary missing"}
        rec = _record(type32, runs[-1].parent, "ok", len(ids))
        rec["elapsed_s"] = round(time.time() - t0, 1)
        return rec
    except Exception as exc:
        log.write_text(log.read_text() + "\n" + traceback.format_exc()) \
            if log.exists() else log.write_text(traceback.format_exc())
        return {"type": type32, "status": "error", "n_queries": len(ids),
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.time() - t0, 1)}


def _record(type32: str, run: Path, status: str, n_queries="—") -> dict:
    summary = run / "line_summary.csv"
    d = pd.read_csv(summary) if summary.exists() else pd.DataFrame()
    imgs = list((run / "images").glob("*/*")) if (run / "images").exists() else []
    imgs = [p for p in imgs if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    return {
        "type": type32,
        "status": status,
        "n_queries": n_queries,
        "lines": int(len(d)),
        "top_line": d.line.iloc[0] if len(d) else "",
        "images": len(imgs),
        "pdf": str(run / "images_summary.pdf") if (run / "images_summary.pdf").exists() else "",
        "run_folder": str(run),
    }


def _readme() -> str:
    return """# NB Find Lines by validated clock type

One run per type, FAFB queries, `match_type='cds'`, region Brain,
`download_images='flylight'`, top 10 lines, up to 12 MIPs per line, PDF
summary.

Inspect per type:

- `index.csv` — type, line count, top line, image count, run folder.
- `<type>/<NB-find-lines_...>/line_summary.csv` — **all** matched lines ranked by
  weighted score, with coverage and matched bodyIds.
- `<type>/<NB-find-lines_...>/images/<line>/` — the downloaded FlyLight MIPs
  (up to 12 per line).
- `<type>/<NB-find-lines_...>/images_summary.pdf` — PDF contact sheet ordered by
  line rank.
- `<type>/<NB-find-lines_...>/parameters.json` — the exact backend parameters.

Only the top 10 lines have images; the CSV still lists every line. Re-run one
type with a larger `--top` to download more images.
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="", help="comma-separated subset")
    ap.add_argument("--top", type=int, default=TOP)
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    BASE.mkdir(parents=True, exist_ok=True)
    types = [t.strip() for t in args.types.split(",") if t.strip()] or _types()
    (BASE / "README.md").write_text(_readme())
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, t, args.top, args.force): t for t in types}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            rows.append(rec)
            print(f"[190] {i}/{len(types)} {rec.get('type')}: {rec.get('status')} "
                  f"lines={rec.get('lines','—')} images={rec.get('images','—')} "
                  f"top={rec.get('top_line','—')}", flush=True)
            pd.DataFrame(rows).to_csv(BASE / "index.csv", index=False)
    pd.DataFrame(rows).to_csv(BASE / "index.csv", index=False)
    prov = {
        "drocat_sha": __import__("subprocess").check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(__import__("subprocess").check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "dataset": DATASET,
        "parameters": {"match_type": "cds", "region": "Brain",
                       "download_images": "flylight", "top_n": args.top,
                       "image_types": IMAGE_TYPES, "max_images_per_line": MAX_IMAGES,
                       "simple_mode": SIMPLE, "sort_by": "max"},
        "types": types,
    }
    (BASE / "provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[190] wrote {BASE / 'index.csv'}")


if __name__ == "__main__":
    main()
