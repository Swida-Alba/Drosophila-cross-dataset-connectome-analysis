#!/usr/bin/env python
"""186 — broad s-CPDN3 driver lines (the 13 subtypes as one group).

Question
    The 32-type split is finer than any FlyLight line, so which lines label the
    s-CPDN3 group as a group — accepting broad, non-subtype-specific expression?
    The classical DN3 catalog of Sekiguchi et al. (J Biol Rhythms 2020;35:207-
    213, doi:10.1177/0748730419895154; online 2019) is the reference for the
    classical DN3 labels, but its anti-GFP counts do not transfer to the
    32-type s-CPDN3 roster; both are reported side by side.

Group
    All 13 `s-CPDN3*` types: 157 FAFB + 159 male-CNS = 316 cells. A line's
    count is the **best single sample** (LM→EM CDS table at 30k), not a union
    across samples.

Inputs
    data/clock_validated_32types/driver_lines/s_cpdn3_broad_lines.csv
    data/clock_validated_32types/driver_lines/s_cpdn3_paper_dn3_lines.csv
    data/processed/clock_driver_lines/lm2em_cache/<image_id>.parquet

Outputs
    Re-renders `figures/s_cpdn3_<line>.png` and gates every row against the
    cached match table (a moved count refuses); updates `manifest.json`.

Run
    python analysis/186_clock_driver_lines_s_cpdn3_broad.py --phase all
    python analysis/186_clock_driver_lines_s_cpdn3_broad.py --phase verify
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

WORK = be.PROCESSED / "clock_driver_lines"
OUT = be.PROJECT / "data" / "clock_validated_32types" / "driver_lines"
FIG = OUT / "figures"
CACHE = WORK / "lm2em_cache"
SWC = WORK / "swc_fafb"
LM = WORK / "lm_images"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
SCALE = 0.518

fafb = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv", dtype={"bodyId": str})
mcns = pd.read_csv(TYPE_DIR / "MCNS_validated_245_32types.csv", dtype={"bodyId": str})
dic = pd.read_csv(TYPE_DIR / "clock_32types_dictionary.csv")
GROUP = [t for t in dic.type32 if t.startswith("s-CPDN3")]
GROUP_N = len(fafb[fafb.type32.isin(GROUP)]) + len(mcns[mcns.type32.isin(GROUP)])

from neuronbridge_client import Client  # noqa: E402

C = Client()


def _swc(bid):
    q = SWC / f"{bid}.swc"
    if q.exists() and q.stat().st_size > 1000:
        return q
    for attempt in range(3):
        try:
            ims = [i for i in C.get_em_images(bid) if "FAFB" in str(i.libraryName)]
            if not ims:
                return None
            r = requests.get(C._get_files_url(ims[0].files, "AlignedBodySWC"), timeout=90)
            r.raise_for_status()
            q.write_text(r.text)
            return q
        except Exception:
            if attempt == 2:
                return None


def _segs(path):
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


def _lm_rgb(line, iid):
    q = LM / f"{iid}.png"
    if not q.exists():
        import urllib.request
        im = [i for i in C.get_lm_images(line) if str(getattr(i, "id", "")) == str(iid)][0]
        urllib.request.urlretrieve(C._get_files_url(im.files, "CDM"), q)
    return np.array(Image.open(q).convert("RGB"))


def metrics(line, iid):
    d = pd.read_parquet(CACHE / f"{iid}.parquet")
    out = {}
    for cut in (30000, 25000):
        x = d[d.score >= cut]
        tgt = x[x.type32.isin(GROUP)]
        tf = tgt[tgt.ds == "FAFB"].bodyId.nunique()
        tm = tgt[tgt.ds == "MCNS"].bodyId.nunique()
        subs = sorted(tgt[tgt.ds == "FAFB"].type32.unique())
        oth = x[x.type32.notna() & ~x.type32.isin(GROUP)]
        nf = x[(x.ds == "FAFB") & x.type32.isna()]
        nm = x[(x.ds == "MCNS") & x.type32.isna()]
        out[cut] = dict(tf=tf, tm=tm, target=tf + tm, subtypes=len(subs),
                        subtype_list=",".join(s.replace("s-CPDN3", "") for s in subs),
                        other_clock=oth.bodyId.nunique(),
                        other_types=";".join(f"{k}:{v}" for k, v in oth.type32.value_counts().head(6).items()),
                        nonclock=nf.bodyId.nunique() + nm.bodyId.nunique(),
                        precision=(tf + tm) / max(tf + tm + oth.bodyId.nunique()
                                                  + nf.bodyId.nunique() + nm.bodyId.nunique(), 1),
                        maxscore=round(tgt.score.max() if len(tgt) else 0, 1))
    return out


def verify():
    broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
    paper = pd.read_csv(OUT / "s_cpdn3_paper_dn3_lines.csv", dtype={"image_id": str})
    checks = []
    for r in broad.itertuples(index=False):
        m = metrics(r.line, str(r.image_id))[30000]
        checks.append((r.line, m["target"] == r.s_cpdn3_30k and m["tf"] == r.fafb and m["tm"] == r.mcns
                       and m["subtypes"] == r.subtypes_30k and m["other_clock"] == r.other_clock_30k
                       and m["nonclock"] == r.nonclock_30k))
    for r in paper.dropna(subset=["lm2em_s_cpdn3_30k"]).itertuples(index=False):
        iid = str(getattr(r, "image_id", ""))
        if not iid or not (CACHE / f"{iid}.parquet").exists():
            continue
        m = metrics(r.line, iid)[30000]
        checks.append((r.line, m["target"] == r.lm2em_s_cpdn3_30k and m["subtypes"] == r.subtypes
                       and m["other_clock"] == r.other_clock and m["nonclock"] == r.nonclock))
    bad = [c for c in checks if not c[1]]
    print(f"[186] group={GROUP_N} cells; verified {len(checks)} rows, {len(bad)} moved", flush=True)
    if bad:
        print("[186] MOVED:", bad, flush=True)
        raise SystemExit(1)


def render(line, iid):
    refs = [_swc(b) for b in fafb[fafb.type32.isin(GROUP)].bodyId]
    ref_seg = [_segs(p) for p in refs if p]
    rgb = _lm_rgb(line, iid)
    lum = rgb.max(2)
    hi = np.percentile(lum[lum > 5], 99.5) if (lum > 5).any() else 255
    disp = np.clip(lum / max(hi, 1), 0, 1) ** 0.7
    m = pd.read_parquet(CACHE / f"{iid}.parquet")
    tg = m[m.type32.isin(GROUP) & (m.ds == "FAFB") & (m.score >= 30000)].sort_values("score", ascending=False)
    tgm = m[m.type32.isin(GROUP) & (m.ds == "MCNS") & (m.score >= 30000)]
    oth = m[m.type32.notna() & ~m.type32.isin(GROUP) & (m.ds == "FAFB") & (m.score >= 25000)].sort_values("score", ascending=False)
    nc = m[(m.ds == "FAFB") & m.type32.isna() & (m.score >= 30000)].sort_values("score", ascending=False).head(6)
    tg_ids = tg.bodyId.drop_duplicates().tolist()
    tg_seg = [_segs(p) for p in [_swc(b) for b in tg_ids] if p]
    if not tg_seg:
        tg_ids = tgm.bodyId.drop_duplicates().head(8).tolist()
        tg_seg = [_segs(p) for p in [_swc(b) for b in tg_ids] if p]
    oth_seg = [_segs(p) for p in [_swc(b) for b in oth.bodyId.drop_duplicates().head(20).tolist()] if p]
    nc_seg = [_segs(p) for p in [_swc(b) for b in nc.bodyId.drop_duplicates().tolist()] if p]
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.2), gridspec_kw={"width_ratios": [1, 1.55, 1.15]})
    ax = axes[0]
    ax.set_xlim(0, disp.shape[1]); ax.set_ylim(disp.shape[0], 0); ax.axis("off")
    ax.set_facecolor("#050505")
    if ref_seg:
        ax.add_collection(LineCollection(flat(ref_seg), colors="#2e8b57", linewidths=0.35, alpha=0.8))
    ax.set_title(f"s-CPDN3 group: all {len(refs)} FAFB cells", fontsize=8)
    for a in axes[1:]:
        a.imshow(disp, cmap="gray", vmin=0, vmax=1)
        a.set_xlim(0, disp.shape[1]); a.set_ylim(disp.shape[0], 0); a.axis("off")

    def draw(a, lw):
        if nc_seg:
            a.add_collection(LineCollection(flat(nc_seg), colors="#4fc3f7", linewidths=lw * 0.9, alpha=0.7))
        if oth_seg:
            a.add_collection(LineCollection(flat(oth_seg), colors="#ff9f1c", linewidths=lw, alpha=0.9))
        if tg_seg:
            a.add_collection(LineCollection(flat(tg_seg), colors="#00ff66", linewidths=lw * 1.2, alpha=0.95))

    draw(axes[1], 0.3)
    met = metrics(line, iid)[30000]
    axes[1].set_title(f"{line} | s-CPDN3 {met['target']}/{GROUP_N} ({met['target'] / GROUP_N:.0%}) | "
                      f"{met['subtypes']}/13 subtypes | {met['other_clock']} other-clock | {met['nonclock']} non-clock",
                      fontsize=8)
    base = np.concatenate(ref_seg).reshape(-1, 2) if ref_seg else np.array([[0, 0], [1210, 566]])
    x0, y0 = base.min(0); x1, y1 = base.max(0)
    mx = max(35, (x1 - x0) * 0.08); my = max(25, (y1 - y0) * 0.08)
    axes[2].imshow(disp, cmap="gray", vmin=0, vmax=1)
    axes[2].set_xlim(max(0, x0 - mx), min(disp.shape[1], x1 + mx))
    axes[2].set_ylim(min(disp.shape[0], y1 + my), max(0, y0 - my))
    axes[2].axis("off")
    draw(axes[2], 0.5)
    axes[2].set_title("crop", fontsize=8)
    fig.suptitle(f"broad s-CPDN3 line | {line}", fontsize=10)
    fig.tight_layout(pad=0.3)
    out = FIG / f"s_cpdn3_{line}.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print(f"[186] {out.name} target={met['target']} subtypes={met['subtypes']} "
          f"off={met['other_clock']} nc={met['nonclock']}", flush=True)


def manifest():
    broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
    paper = pd.read_csv(OUT / "s_cpdn3_paper_dn3_lines.csv", dtype={"image_id": str})
    path = OUT / "manifest.json"
    m = json.loads(path.read_text()) if path.exists() else {}
    m.setdefault("counts", {})["s_cpdn3_broad_lines"] = len(broad)
    m["counts"]["s_cpdn3_paper_dn3_lines"] = len(paper)
    m["counts"]["figures"] = len(list(FIG.glob("*.png")))
    m["s_cpdn3_group"] = {
        "subtypes": len(GROUP), "cells": GROUP_N,
        "broadest": "R11B03 (224/316, 13/13)",
        "cleanest_broad": "R31B01 (116/316, 12/13, 10 other clock)",
        "paper": "Sekiguchi et al. J Biol Rhythms 2020;35:207-213 (online 2019)",
        "paper_warning": "classical DN3 counts do not transfer to the 32-type s-CPDN3 roster; R77H08 is a 4-cell a1 subset here",
    }
    m["files"] = sorted(p.name for p in OUT.iterdir() if p.is_file())
    path.write_text(json.dumps(m, indent=2))
    print(f"[186] manifest figures={m['counts']['figures']}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=["verify", "review", "manifest", "all"], default="all")
    args = ap.parse_args()
    if args.phase in ("verify", "all"):
        verify()
    if args.phase in ("review", "all"):
        broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
        for r in broad.itertuples(index=False):
            render(r.line, str(r.image_id))
        render("R77H08", "2728063922056724491")
    if args.phase in ("manifest", "all"):
        manifest()


if __name__ == "__main__":
    main()
