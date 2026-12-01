#!/usr/bin/env python
"""217 — summary sheets for the user's hand-picked split-GAL4 lines.

Question
    The user selected driver lines by hand in
    `data/NB_clock-lines/user_selection.xlsx` (one row per clock type,
    `;`-separated line names) — the same workbook `253` renders as the article
    table, so one file governs both lanes. Build a contact sheet of exactly those lines for each type,
    plus one combined sheet, without touching the existing top-30 generation.

Method
    Read the workbook, expand its shorthand (`a1` → `s-CPDN3a1`, and the
    `5th-LNv and LNd_CRY+_ITP+` row into both types), write the normalized pairs
    to `selected_lines.csv`, then per type download through
    `_download_flylight_images_with_category(category=['SplitGAL4'],
    formats=['png'], image_types=['mip'], max_files=12, simple_mode=False)` and
    reduce each line to one projection kind with the same ladder as `216`
    (`mip` → `vt_total` → `cdm` → `aligned`). Build the 3×2 landscape black
    sheet, compress with Ghostscript, unhide, delete the working images, and
    finally concatenate the per-type sheets into `all_selected_lines.pdf`.
    Everything lands in the NEW folder `data/NB_clock-lines/selected/`; the
    existing `data/NB_clock-lines/*.pdf` files are never read or rewritten.

Inputs
    data/NB_clock-lines/user_selection.xlsx   (Sheet1: `clock type`, `lines`)
    data/NB_clock-lines/clock_type_split_lines_all.csv   (rank lookup only)

Outputs
    data/NB_clock-lines/selected/<type>.pdf             (one per selected type)
    data/NB_clock-lines/selected/all_selected_lines.pdf
    data/NB_clock-lines/selected/selected_lines.csv
    data/NB_clock-lines/selected/pdf_manifest.csv
    data/NB_clock-lines/selected/pdf_provenance.json
    working, deleted after each PDF:
        data/processed/clock_driver_lines/nb_splitgal4_selected/<type>/

Run
    python analysis/217_nb_splitgal4_selected_pdfs.py --workers 1
    python analysis/217_nb_splitgal4_selected_pdfs.py --types DN1pA --keep-runs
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

XLSX = be.PROJECT / "data" / "NB_clock-lines" / "user_selection.xlsx"
SPLIT_ALL = be.PROJECT / "data" / "NB_clock-lines" / "clock_type_split_lines_all.csv"
BASE = be.PROCESSED / "clock_driver_lines" / "nb_splitgal4_selected"
OUT = be.PROJECT / "data" / "NB_clock-lines" / "selected"
SEL = OUT / "selected_lines.csv"
MAX_IMAGES = 12
CATEGORY = ["SplitGAL4"]
COMBINED = "all_selected_lines.pdf"

# The workbook writes the s-CPDN3 subtypes in shorthand.
ABBREV = {k: f"s-CPDN3{k}" for k in
          ["a1", "a2", "ab1", "b1", "bd1", "c1", "c2", "cd1", "d1", "d2",
           "d3", "e1", "e2"]}
# `/` in a `lines` cell means "nothing selected for this type".
SKIP_TOKENS = {"", "/", "\\", "-", "--", "–", "—", ".", "none", "n/a", "na"}
# Same ladder as `216`: whole-mount projections only, newest kind first.
KIND_TIERS = [
    ("mip", re.compile(r"(signals_mip|multichannel_mip)\.png$")),
    ("vt_total", re.compile(r"_(ch2_)?total\.jpg$")),
    ("cdm", re.compile(r"-CDM_\d+\.png$")),
    ("aligned", re.compile(r"-aligned_stack\.png$")),
]


def _types_in(cell: str) -> list[str]:
    """Expand one `clock type` cell into canonical type32 names."""
    out = []
    for part in re.split(r"\s+and\s+", str(cell).strip()):
        part = part.strip()
        out.append(ABBREV.get(part, part))
    return out


def _read_selection() -> pd.DataFrame:
    import openpyxl
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Sheet1"]
    rows, unknown, skipped = [], [], []
    known = set(pd.read_csv(SPLIT_ALL).line) if SPLIT_ALL.exists() else set()
    for i, (cell_type, cell_lines) in enumerate(
            ws.iter_rows(min_row=2, values_only=True), start=2):
        if not cell_type or not cell_lines:
            continue
        tokens = []
        for raw in (x.strip() for x in re.split(r"[;,\n]", str(cell_lines))
                    if x.strip()):
            if raw.lower() in SKIP_TOKENS:
                skipped.append((str(cell_type).strip(), raw))
                continue
            token = raw.rstrip(" ?")          # `IS75400?` → `IS75400`
            if token != raw:
                skipped.append((str(cell_type).strip(), f"{raw} → {token}"))
            tokens.append(token)
        if not tokens:
            print(f"[217] {str(cell_type).strip()}: no lines selected, skipped")
            continue
        for type32 in _types_in(cell_type):
            for k, line in enumerate(tokens, start=1):
                if known and line not in known:
                    unknown.append((type32, line))
                rows.append({"clock_type": type32, "line": line,
                             "appearance_in_cell": k,
                             "source_label": str(cell_type).strip(),
                             "source_row": i})
    df = pd.DataFrame(rows).drop_duplicates(["clock_type", "line"],
                                            keep="first")
    if SPLIT_ALL.exists():
        rank = pd.read_csv(SPLIT_ALL)[["clock_type", "line", "rank_split"]]
        df = df.merge(rank, on=["clock_type", "line"], how="left")
    df = df[["clock_type", "line", "appearance_in_cell", "rank_split",
             "source_label", "source_row"]]
    if skipped:
        print(f"[217] workbook tokens interpreted: {skipped}")
    if unknown:
        print(f"[217] NOTE {len(unknown)} (type, line) pairs are absent from the "
              f"split-GAL4 table (downloaded anyway if FlyLight knows them): "
              f"{unknown[:6]}")
    return df


def _keep_projections(images_dir: Path) -> tuple[int, list[str], list[tuple]]:
    kept, empty, tiers = 0, [], []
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
            dst.unlink()
        else:
            info = subprocess.check_output(["pdfinfo", str(dst)],
                                           stderr=subprocess.DEVNULL).decode()
            pages = int([l for l in info.splitlines()
                         if l.startswith("Pages")][0].split()[-1])
            return {"type": type32, "status": "cached", "pdf": dst.name,
                    "pages": pages, "bytes": dst.stat().st_size, "images": n,
                    "compressed": True, "max_images_per_line": MAX_IMAGES,
                    "elapsed_s": 0}
    out = BASE / type32
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    lines = pd.read_csv(SEL).query("clock_type == @type32").line.tolist()
    if not lines:
        return {"type": type32, "status": "no selected lines"}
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
                        "dropped_lines": ";".join(no_img)}
            nbf._generate_image_summaries(
                images_dir=str(out / "images"), output_path=str(out),
                download_lines=drawn, summary_format=["pdf"],
                pdf_images_per_page=(3, 2), pdf_landscape=True,
                summary_background_color="black",
            )
        pdf = out / "images_summary.pdf"
        kind_counts = collections.Counter(tier for _, tier, _ in tiers)
        if not pdf.exists():
            return {"type": type32, "status": "no PDF", "images": kept,
                    "lines_with_images": len(drawn)}
        if _embedded_images(pdf) == 0:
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
        pages = int([l for l in info.splitlines()
                     if l.startswith("Pages")][0].split()[-1])
        subdirs = [p for p in (out / "images").iterdir() if p.is_dir()]
        rec = {
            "type": type32, "status": "ok", "pdf": dst.name, "pages": pages,
            "bytes": dst.stat().st_size, "bytes_raw": raw_bytes,
            "compressed": compressed, "max_images_per_line": MAX_IMAGES,
            "images": kept, "lines_selected": len(lines),
            "lines_with_images": len(subdirs),
            "missing_lines": ";".join(sorted(set(missing) | set(no_img))),
            "dropped_lines": ";".join(sorted(no_img)),
            "image_kinds": ";".join(f"{k}:{v}" for k, v in kind_counts.items()),
            "tiers": tiers, "elapsed_s": round(time.time() - t0, 1),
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
    path = OUT / "pdf_manifest.csv"
    new = pd.DataFrame(rows)
    if path.exists():
        old = pd.read_csv(path)
        keep = old[~old.type.isin({r.get("type") for r in rows})]
        new = pd.concat([keep, new], ignore_index=True)
    new.to_csv(path, index=False)


def _combine(types: list[str]) -> dict:
    """Concatenate the per-type sheets, in workbook order, into one PDF."""
    parts = [OUT / f"{t}.pdf" for t in types if (OUT / f"{t}.pdf").exists()]
    dst = OUT / COMBINED
    subprocess.run(["pdfunite", *[str(p) for p in parts], str(dst)],
                   check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    subprocess.run(["chflags", "nohidden", str(dst)], check=False)
    info = subprocess.check_output(["pdfinfo", str(dst)],
                                   stderr=subprocess.DEVNULL).decode()
    pages = int([l for l in info.splitlines()
                 if l.startswith("Pages")][0].split()[-1])
    return {"pdf": dst.name, "parts": len(parts), "pages": pages,
            "bytes": dst.stat().st_size,
            "images": _embedded_images(dst)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--types", default="", help="comma-separated canonical types")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--keep-runs", action="store_true")
    ap.add_argument("--combine-only", action="store_true")
    args = ap.parse_args()
    others = [p for p in subprocess.run(["pgrep", "-f",
                                         "217_nb_splitgal4_selected"],
                                        capture_output=True,
                                        text=True).stdout.split()
              if p != str(os.getpid())]
    if others:
        raise SystemExit(f"[217] another 217 run is alive ({others}); "
                         "stop it before starting a new pass")
    OUT.mkdir(parents=True, exist_ok=True)
    sel = _read_selection()
    sel.to_csv(SEL, index=False)
    order = sel.clock_type.drop_duplicates().tolist()
    print(f"[217] {len(sel)} selected (type, line) pairs over {len(order)} "
          f"types from {XLSX.name}; category {CATEGORY}, max {MAX_IMAGES} "
          f"images/line, kinds {[k for k, _ in KIND_TIERS]}")
    types = [x.strip() for x in args.types.split(",") if x.strip()] or order
    if args.combine_only:
        print(f"[217] {_combine(order)}")
        return
    BASE.mkdir(parents=True, exist_ok=True)
    rows, kind_rows = [], []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_run_one, ty, args.keep_runs): ty for ty in types}
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            rows.append(rec)
            for line, tier, n in rec.pop("tiers", []):
                kind_rows.append({"type": rec.get("type"), "line": line,
                                  "image_kind": tier, "files": n})
            print(f"[217] {i}/{len(types)} {rec.get('type')}: "
                  f"{rec.get('status')} images={rec.get('images','—')} "
                  f"lines={rec.get('lines_with_images','—')}/"
                  f"{rec.get('lines_selected','—')} "
                  f"pages={rec.get('pages','—')} "
                  f"kinds={rec.get('image_kinds','—')} "
                  f"dropped={rec.get('dropped_lines','') or '-'}", flush=True)
            _write_manifest(rows)
    if kind_rows:
        path = OUT / "image_kinds.csv"
        frame = pd.DataFrame(kind_rows)
        if path.exists():
            old = pd.read_csv(path)
            frame = pd.concat([old[~old.type.isin(
                {r["type"] for r in kind_rows})], frame], ignore_index=True)
        frame.sort_values(["type", "line"]).to_csv(path, index=False)
    prov = {
        "drocat_sha": subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "rev-parse", "HEAD"]).decode().strip(),
        "drocat_dirty": bool(subprocess.check_output(
            ["git", "-C", str(be.DROCAT), "status", "--porcelain"]).decode().strip()),
        "parameters": {"collection": CATEGORY, "image_types": ["mip"],
                       "image_kind_tiers": [k for k, _ in KIND_TIERS],
                       "max_images_per_line": MAX_IMAGES,
                       "pdf_images_per_page": [3, 2], "background": "black",
                       "selection": str(XLSX), "pairs": int(len(sel))},
        "types": types,
    }
    (OUT / "pdf_provenance.json").write_text(json.dumps(prov, indent=2))
    print(f"[217] combined: {_combine(order)}")


if __name__ == "__main__":
    main()
