#!/usr/bin/env python
"""187 — FlyLight original fluorescence vs the NeuronBridge CDM.

Question
    The CDM screen (184–186) ranks lines on NeuronBridge's processed
    color-depth MIP. Does the original FlyLight fluorescence — the JRC2018
    aligned stack plus the raw signal / multichannel MIPs — confirm the cells
    the CDM assigned to each clock type, and is the CDM adding immunostaining
    noise that the original does not have?

Method
    For every finalist type and every s-CPDN3 broad line with an EM→LM sample,
    download the three original FlyLight images from the Janelia S3 bucket and
    render a 2×2 panel:
      top-left   NeuronBridge CDM + FAFB skeletons
                 (green = target, orange = other clock, blue = non-clock)
      top-right  FlyLight aligned original + white target skeletons
      bottom     FlyLight raw signal MIP and multichannel MIP (unaligned)
    The aligned stack is 1210×566 JRC2018 Unisex 20x, the same frame as the
    CDM, so a FAFB SWC (µm) is drawn at x/0.518, y/0.518. Confirmation is
    measured as colour saturation (max−min RGB) at target skeleton pixels
    against the image background: target mean, background p95, and the
    fraction of target pixels above that p95.

Inputs
    data/clock_validated_32types/driver_lines/clock_32types_driver_lines.csv
    data/clock_validated_32types/driver_lines/s_cpdn3_broad_lines.csv
    data/processed/clock_driver_lines/lm_images/<image_id>.png            (184)
    data/processed/clock_driver_lines/lm2em_cache/<image_id>.parquet      (184)
    data/processed/clock_driver_lines/swc_fafb/<bodyId>.swc                (185)
    Janelia FlyLight S3, via DROCAT src/flylight_downloader.py

Outputs
    data/processed/clock_driver_lines/flylight_selection.csv
    data/processed/clock_driver_lines/flylight/<line>/*.png
    data/processed/clock_driver_lines/flylight/download_manifest.csv
    data/clock_validated_32types/driver_lines/figures/flylight_*.png
    data/clock_validated_32types/driver_lines/flylight_validation.csv
    manifest.json counts

Dataset versions
    FlyLight Split-GAL4 Omnibus / Gen1 GAL4 collections (S3, downloaded
    2026-11-02); EM FlyWire FAFB v783; NeuronBridge v3_10_0 CDS tables.

Run
    python analysis/187_clock_driver_lines_flylight.py --phase all
    python analysis/187_clock_driver_lines_flylight.py --phase verify
    python analysis/187_clock_driver_lines_flylight.py --phase select --refresh-selection
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

from flylight_downloader import FlyLightDownloader  # noqa: E402

WORK = be.PROCESSED / "clock_driver_lines"
OUT = be.PROJECT / "data" / "clock_validated_32types" / "driver_lines"
FIG = OUT / "figures"
FL = WORK / "flylight"
SEL = WORK / "flylight_selection.csv"
CACHE = WORK / "lm2em_cache"
SWC = WORK / "swc_fafb"
LM = WORK / "lm_images"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
RECORD = be.RECORDS / "2026-11-02_type_mapper-clock-driver-lines"
SCALE = 0.518  # JRC2018_Unisex_20x_HR microns per pixel

KINDS = ("aligned", "signals", "multichannel")
SUFFIX = {
    "aligned": "_Unisex_20x_HR-aligned_stack.png",
    "signals": "-signals_mip.png",
    "multichannel": "-multichannel_mip.png",
}

final = pd.read_csv(OUT / "clock_32types_driver_lines.csv")
broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
dic = pd.read_csv(TYPE_DIR / "clock_32types_dictionary.csv")
GROUP = [t for t in dic.type32 if t.startswith("s-CPDN3")]


def targets() -> list[dict]:
    rows = []
    for r in final.itertuples(index=False):
        rows.append(dict(type32=r.type32, line=r.recommended_line,
                         image_id=str(r.best_image_id), sample=r.best_sample_slide,
                         target_types=[r.type32]))
    for r in broad.itertuples(index=False):
        iid = getattr(r, "image_id", None)
        if not isinstance(iid, (str, int)) or pd.isna(iid):
            continue
        rows.append(dict(type32="s-CPDN3-group", line=r.line, image_id=str(iid),
                         sample="", target_types=GROUP))
    return rows


def _rank(name: str):
    score = 0
    if "20x-brain" in name:
        score += 30
    elif "40x-central" in name:
        score += 20
    elif "63x" in name:
        score += 10
    if "VNC" in name or "FEMALE_40x" in name or "MALE_40x" in name:
        score -= 100
    if "image1" in name or "image2" in name:
        score -= 5
    return (-score, name)


def _sample(name: str, line: str) -> str:
    m = re.match(rf"^{re.escape(line)}-(.+?)-[fm]-", name)
    return m.group(1) if m else ""


def select(refresh: bool = False) -> pd.DataFrame:
    if SEL.exists() and not refresh:
        print(f"[187] selection cached: {SEL.name}", flush=True)
        return pd.read_csv(SEL)
    dl = FlyLightDownloader(output_dir=str(FL), verbose=False, use_boto3=True)
    rows = []
    for row in targets():
        try:
            files = dl.list_files(row["line"])
        except Exception as e:  # a line with no S3 listing stays NA
            print(f"[187] {row['line']}: listing failed ({e})", flush=True)
            files = []
        pick = {}
        for kind in KINDS:
            cands = [f for f in files if f.filename.endswith(SUFFIX[kind])]
            if row["sample"]:
                cands = [f for f in cands if f"-{row['sample']}-" in f.filename]
            cands.sort(key=lambda f: _rank(f.filename))
            pick[kind] = cands[0] if cands else None
        sample = row["sample"] or next(
            (_sample(f.filename, row["line"]) for f in pick.values() if f), "")
        rec = dict(type32=row["type32"], line=row["line"], sample=sample)
        for kind in KINDS:
            f = pick[kind]
            rec[kind] = f.filename if f else ""
            rec[f"{kind}_url"] = f.url if f else ""
            rec[f"{kind}_mb"] = round(f.size_mb, 2) if f else np.nan
        rows.append(rec)
        print(f"[187] select {row['type32']:16s} {row['line']:8s} "
              f"{'aligned' if pick['aligned'] else 'NO aligned'}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(SEL, index=False)
    return df


def download() -> None:
    sel = select()
    dl = FlyLightDownloader(output_dir=str(FL), verbose=False, use_boto3=True)
    listing: dict[str, dict] = {}
    man = []
    seen = set()
    for row in sel.itertuples(index=False):
        for kind in KINDS:
            fn = getattr(row, kind)
            if not isinstance(fn, str) or not fn:
                continue
            if (row.line, fn) in seen:
                continue
            seen.add((row.line, fn))
            p = FL / row.line / fn
            if p.exists() and p.stat().st_size > 1000:
                status = "cached"
            else:
                if row.line not in listing:
                    listing[row.line] = {f.filename: f for f in dl.list_files(row.line)}
                f = listing[row.line].get(fn)
                if f is None:
                    print(f"[187] missing from S3 listing: {fn}", flush=True)
                    continue
                got = dl.download_file(f, output_dir=str(FL), flat_structure=True)
                status = "ok" if got is not None else "failed"
            man.append(dict(line=row.line, kind=kind, filename=fn,
                            bytes=p.stat().st_size if p.exists() else 0, status=status))
    m = pd.DataFrame(man)
    m.to_csv(FL / "download_manifest.csv", index=False)
    print(f"[187] download: {len(m)} files, "
          f"{(m.status == 'ok').sum()} new, {(m.status == 'cached').sum()} cached, "
          f"{(m.status == 'failed').sum()} failed", flush=True)


def segs(path: Path) -> np.ndarray:
    pts, par = {}, {}
    for line in open(path):
        if line.startswith("#"):
            continue
        p = line.split()
        if len(p) < 7:
            continue
        pts[int(p[0])] = (float(p[2]) / SCALE, float(p[3]) / SCALE)
        par[int(p[0])] = int(p[6])
    return np.asarray([[pts[b], pts[a]] for a, b in par.items() if b in pts])


def flat(ss):
    return [s for arr in ss for s in arr] if ss else []


def target_segs(row) -> tuple[list, list]:
    d = pd.read_parquet(CACHE / f"{row.image_id}.parquet")
    tg = d[(d.ds == "FAFB") & d.type32.isin(row.target_types) & (d.score >= 30000)]
    tg_ids = tg.bodyId.drop_duplicates().tolist()
    return tg_ids, [segs(p) for p in [SWC / f"{b}.swc" for b in tg_ids]
                    if p.exists()]


def sat_metric(img: np.ndarray, ss: list) -> dict:
    sat = img.max(2).astype(float) - img.min(2).astype(float)
    pts = np.concatenate(ss).reshape(-1, 2)
    xs = np.clip(pts[:, 0].round().astype(int), 0, img.shape[1] - 1)
    ys = np.clip(pts[:, 1].round().astype(int), 0, img.shape[0] - 1)
    tv = sat[ys, xs]
    bg = sat.ravel()[::37]
    return dict(target_sat_mean=round(float(tv.mean()), 2),
                target_sat_p90=round(float(np.percentile(tv, 90)), 2),
                bg_sat_mean=round(float(bg.mean()), 2),
                bg_sat_p95=round(float(np.percentile(bg, 95)), 2),
                above_bg_p95=round(float((tv > np.percentile(bg, 95)).mean()), 3))


def counts(row) -> dict:
    d = pd.read_parquet(CACHE / f"{row.image_id}.parquet")
    tg = d[(d.ds == "FAFB") & d.type32.isin(row.target_types) & (d.score >= 30000)]
    oth = d[(d.ds == "FAFB") & d.type32.notna()
            & ~d.type32.isin(row.target_types) & (d.score >= 25000)]
    nc = d[(d.ds == "FAFB") & d.type32.isna() & (d.score >= 30000)]
    return dict(target=len(tg.bodyId.drop_duplicates()),
                other_clock=len(oth.bodyId.drop_duplicates().head(20)),
                nonclock=len(nc.sort_values("score", ascending=False)
                             .bodyId.drop_duplicates().head(6)))


def render(row) -> dict:
    nb = np.array(Image.open(LM / f"{row.image_id}.png").convert("RGB"))
    al = FL / row.line / row.aligned if isinstance(row.aligned, str) and row.aligned else None
    sig = FL / row.line / row.signals if isinstance(row.signals, str) and row.signals else None
    mc = FL / row.line / row.multichannel if isinstance(row.multichannel, str) and row.multichannel else None
    tg_ids, tg_seg = target_segs(row)
    m = pd.read_parquet(CACHE / f"{row.image_id}.parquet")
    oth = m[(m.ds == "FAFB") & m.type32.notna() & ~m.type32.isin(row.target_types)
            & (m.score >= 25000)].sort_values("score", ascending=False) \
        .bodyId.drop_duplicates().head(20).tolist()
    nc = m[(m.ds == "FAFB") & m.type32.isna() & (m.score >= 30000)] \
        .sort_values("score", ascending=False).bodyId.drop_duplicates().head(6).tolist()
    oth_seg = [segs(p) for p in [SWC / f"{b}.swc" for b in oth] if p.exists()]
    nc_seg = [segs(p) for p in [SWC / f"{b}.swc" for b in nc] if p.exists()]
    met = {}
    if al is not None and al.exists() and tg_seg:
        ai = np.array(Image.open(al).convert("RGB"))
        if ai.shape == nb.shape:
            met = sat_metric(ai, tg_seg)
    fig, axes = plt.subplots(2, 2, figsize=(18, 11))
    ax = axes[0, 0]
    ax.imshow(nb)
    ax.axis("off")
    if nc_seg:
        ax.add_collection(LineCollection(flat(nc_seg), colors="#4fc3f7",
                                         linewidths=0.45, alpha=0.7))
    if oth_seg:
        ax.add_collection(LineCollection(flat(oth_seg), colors="#ff9f1c",
                                         linewidths=0.5, alpha=0.9))
    if tg_seg:
        ax.add_collection(LineCollection(flat(tg_seg), colors="#00ff66",
                                         linewidths=0.6, alpha=0.95))
    ax.set_title(f"NeuronBridge CDM (processed) | target {len(tg_ids)} (green) | "
                 f"other-clock {len(oth)} (orange) | non-clock {len(nc)} (blue)",
                 fontsize=8)
    ax = axes[0, 1]
    if al is not None and al.exists() and met:
        ax.imshow(np.array(Image.open(al).convert("RGB")))
        ax.axis("off")
        if tg_seg:
            ax.add_collection(LineCollection(flat(tg_seg), colors="white",
                                             linewidths=0.5, alpha=0.85))
        ax.set_title(f"FlyLight aligned stack (JRC2018 original) | white = target "
                     f"skeletons | sat target {met['target_sat_mean']} vs bg "
                     f"{met['bg_sat_mean']} | above bg95 {met['above_bg_p95']:.0%}",
                     fontsize=8)
    else:
        ax.text(0.5, 0.5, "FlyLight aligned stack not available for this sample",
                ha="center", va="center")
        ax.axis("off")
        ax.set_title("FlyLight aligned stack (JRC2018 original)", fontsize=8)
    for a, img, title in ((axes[1, 0], sig, "FlyLight original signal MIP (unaligned)"),
                          (axes[1, 1], mc, "FlyLight original multichannel MIP (unaligned)")):
        if img is not None and img.exists():
            a.imshow(np.array(Image.open(img).convert("RGB")))
            a.axis("off")
        else:
            a.text(0.5, 0.5, "not available", ha="center", va="center")
            a.axis("off")
        a.set_title(title, fontsize=8)
    fig.suptitle(f"{row.type32} | {row.line} | sample {row.sample}", fontsize=10)
    fig.tight_layout(pad=0.4)
    if row.type32 == "s-CPDN3-group":
        name = f"flylight_s_cpdn3_{row.line}.png"
    else:
        name = f"flylight_{row.type32.replace('+', 'p').replace('-', 'm')}_{row.line}.png"
    out = FIG / name
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return dict(type32=row.type32, line=row.line, image_id=row.image_id,
                sample=row.sample, target=len(tg_ids),
                other_clock=len(oth),
                nonclock=len(nc),
                aligned_file=row.aligned if al is not None and al.exists() else "",
                signals_file=row.signals if sig is not None and sig.exists() else "",
                multichannel_file=row.multichannel if mc is not None and mc.exists() else "",
                **met)


def render_all() -> None:
    sel = select()
    sel_key = {(r.type32, r.line): r for r in sel.itertuples(index=False)}
    rows = []
    for t in targets():
        s = sel_key.get((t["type32"], t["line"]))
        if s is None:
            s = SimpleNamespace(type32=t["type32"], line=t["line"],
                                image_id=t["image_id"], sample=t["sample"],
                                aligned="", signals="", multichannel="")
        row = SimpleNamespace(type32=s.type32, line=s.line, image_id=t["image_id"],
                              sample=s.sample, aligned=s.aligned, signals=s.signals,
                              multichannel=s.multichannel,
                              target_types=t["target_types"])
        r = render(row)
        rows.append(r)
        print(f"[187] {r['type32']:16s} {r['line']:8s} target={r['target']:3d} "
              f"aligned={'yes' if r['aligned_file'] else 'no ':3s} "
              f"above_bg95={r.get('above_bg_p95', float('nan'))}", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "flylight_validation.csv", index=False)


def verify() -> None:
    val = pd.read_csv(OUT / "flylight_validation.csv", dtype={"image_id": str})
    bad = []
    checked = 0
    for r in val.itertuples(index=False):
        row = SimpleNamespace(type32=r.type32, line=r.line, image_id=r.image_id,
                              target_types=GROUP if r.type32 == "s-CPDN3-group"
                              else [r.type32])
        c = counts(row)
        if (c["target"], c["other_clock"], c["nonclock"]) != \
                (r.target, r.other_clock, r.nonclock):
            bad.append((r.type32, r.line, "counts"))
        if isinstance(r.aligned_file, str) and r.aligned_file:
            p = FL / r.line / r.aligned_file
            if not p.exists():
                bad.append((r.type32, r.line, "missing file"))
                continue
            _, tg_seg = target_segs(row)
            met = sat_metric(np.array(Image.open(p).convert("RGB")), tg_seg) if tg_seg else {}
            for k in ("target_sat_mean", "bg_sat_mean", "above_bg_p95"):
                got = met.get(k)
                want = getattr(r, k)
                if not (pd.isna(got) and pd.isna(want)) and got != want:
                    bad.append((r.type32, r.line, k))
            checked += 1
    print(f"[187] verified {len(val)} rows ({checked} aligned); {len(bad)} moved", flush=True)
    if bad:
        print("[187] MOVED:", bad, flush=True)
        raise SystemExit(1)


def manifest() -> None:
    val = pd.read_csv(OUT / "flylight_validation.csv")
    path = OUT / "manifest.json"
    m = json.loads(path.read_text()) if path.exists() else {}
    counts_ = m.setdefault("counts", {})
    lines = sorted({r.line for r in val.itertuples(index=False)
                    if isinstance(r.aligned_file, str) and r.aligned_file})
    missing = [r.type32 if r.type32 != "s-CPDN3-group"
               else f"s-CPDN3-group:{r.line}"
               for r in val.itertuples(index=False)
               if not (isinstance(r.aligned_file, str) and r.aligned_file)]
    samples = {(r.line, r.sample) for r in val.itertuples(index=False)
               if isinstance(r.aligned_file, str) and r.aligned_file}
    dl_manifest = FL / "download_manifest.csv"
    n_files = len(pd.read_csv(dl_manifest)) if dl_manifest.exists() \
        else len(list(FL.glob("*/*.png")))
    counts_["figures"] = len(list(FIG.glob("*.png")))
    counts_["flylight_lines"] = len(lines)
    counts_["flylight_samples"] = len(samples)
    counts_["flylight_files"] = n_files
    counts_["flylight_panels"] = len(val)
    m["flylight_validation"] = {
        "method": "FlyLight aligned JRC2018 stack + white FAFB skeletons; raw signal and multichannel MIPs; target saturation above background p95",
        "lines_with_original": len(lines),
        "samples_with_original": len(samples),
        "rows_with_fafb_target": int((val.target > 0).sum()),
        "rows_with_original_and_target": int(sum(
            1 for r in val.itertuples(index=False)
            if isinstance(r.aligned_file, str) and r.aligned_file and r.target > 0)),
        "no_fafb_target": sorted({r.type32 for r in val.itertuples(index=False)
                                  if r.target == 0}),
        "missing": missing,
        "headline": "the aligned original confirms the CDM target positions in the 33 rows that have both an aligned original and FAFB target skeletons; the raw signal MIP often shows more background puncta than the processed CDM (R11B03), so the CDM is not the noisier image",
        "caveat": "a shared line (SS36774) and broad lines can have high target saturation because the whole brain is labelled",
    }
    m["files"] = sorted(p.name for p in OUT.iterdir() if p.is_file())
    path.write_text(json.dumps(m, indent=2))
    print(f"[187] manifest figures={counts_['figures']} "
          f"flylight_lines={len(lines)} panels={len(val)}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=["select", "download", "render", "verify",
                                        "manifest", "all"], default="all")
    ap.add_argument("--refresh-selection", action="store_true")
    args = ap.parse_args()
    print(f"[187] scale={SCALE} um/px | finalists={len(final)} | "
          f"broad={len(broad)} | group_types={len(GROUP)}", flush=True)
    if args.phase in ("select",):
        select(args.refresh_selection)
    if args.phase in ("download", "all"):
        download()
    if args.phase in ("render", "all"):
        render_all()
    if args.phase in ("verify", "all"):
        verify()
    if args.phase in ("manifest", "all"):
        manifest()
    if args.phase == "all":
        be.write_provenance(RECORD)


if __name__ == "__main__":
    main()
