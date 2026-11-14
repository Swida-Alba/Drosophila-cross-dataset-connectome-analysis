#!/usr/bin/env python
"""185 — visual review and final 32-type driver-line table.

Reads `184`'s shortlist metrics and writes the final deliverables:
  - 32 review panels (type reference | LM expression with skeleton overlays |
    zoom) under `data/clock_validated_32types/driver_lines/figures/`;
  - `clock_32types_driver_lines.csv` (one row per type);
  - `clock_32types_driver_line_candidates.csv` (all shortlist evaluations);
  - `clock_32types_driver_line_cells.csv` (the exact labelled bodyIds);
  - `manifest.json`.

The line/class/verdict table below is the review result: the coverage and
off-target columns come from `184`, the class and visual verdict were read from
the panels by the reviewer. Changing a pick means changing `PICKS` and, if the
sample changes, `BEST_IMAGES` — the tables and panels then follow.
"""
from __future__ import annotations

import argparse
import json
import shutil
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
SWC = WORK / "swc_fafb"
LM = WORK / "lm_images"
MATCH = WORK / "lm2em_cache"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
SCALE = 0.518  # JRC2018_Unisex_20x_HR microns per pixel

# The review-selected finalist per type (the best target sample from 184).
BEST_IMAGES = {
    "l-LNv": 2711778693990055947, "s-LNv": 3005793581863534603,
    "5th-LNv": 3005426543287930891, "LNd_CRY+_ITP+": 2711778689804140555,
    "LNd_CRY+": 2711776702979112971, "LNd_CRY-": 2711777162595139595,
    "LPN": 2711778250991861771, "DN1a": 3005426511968210955,
    "DN1pA": 2711777227342610443, "DN1pB": 2777139149751189515,
    "DN1pC": 2711778706371641355, "DN1pD": 3005426524033089547,
    "DN1pE": 3005426520173215755, "DN2": 2711776997603803147,
    "l-CPDN3": 2736923482699857931, "APDN3a": 3095643240587866123,
    "APDN3b": 2872788309435023371, "APDN3c": 2711776635702476811,
    "APDN3d": 2711778479220719627, "s-CPDN3a1": 2711777836238110731,
    "s-CPDN3a2": 2711776760227168267, "s-CPDN3ab1": 2736923408422928395,
    "s-CPDN3b1": 2711778170767409163, "s-CPDN3bd1": 2711776738794274827,
    "s-CPDN3c1": 2711778505200238603, "s-CPDN3c2": 3005793512419721227,
    "s-CPDN3cd1": 2711777217272086539, "s-CPDN3d1": 2711776977106239499,
    "s-CPDN3d2": 3005426500724457483, "s-CPDN3d3": 2738012989293592587,
    "s-CPDN3e1": 2728063905195622411, "s-CPDN3e2": 2711777902818492427,
}

# type -> (line, class, visual verdict, alternative line or "", note)
PICKS = {
 "l-LNv": ("SS00702", "specific", "clean: target optic-lobe mesh + commissure only; no visible off-target", "SS00642", "11/16 cells; SS00642 labels 12 but 17 non-clock"),
 "s-LNv": ("SS49963", "specific", "clean: four target hook-shapes only; background empty", "VT049726", "8/8 FAFB + 1 MCNS; VT049726 has 87 non-clock"),
 "5th-LNv": ("SS24263", "pair_specific", "target dorsal/ventral arbors; the one other-clock is the known LNd_CRY+_ITP+ double claim", "R34A03", "4/4 cells; R34A03 is clock-pure but visually broad"),
 "LNd_CRY+_ITP+": ("SS36774", "none", "broad dorsal expression; not specific", "SS24267", "SS36774 labels 1/4 clock-pure; SS24267 labels 3/4 plus l-CPDN3"),
 "LNd_CRY+": ("SS36774", "acceptable", "target dorsal fan dominates; minor adjacent dorsal cells", "", "6/8 cells; one s-CPDN3d2 + one non-clock"),
 "LNd_CRY-": ("VT059001", "clock_pure_broad", "dorsal band is broad; many non-target dorsal cells", "R49E12", "VT059001 7/12 clock-pure; R49E12 covers 12/12 but 27 non-clock"),
 "LPN": ("SS35227", "clock_pure_broad", "broad dorsal band + VNC-like expression; many non-targets", "SS32214", "SS35227 7/12; SS32214 same coverage, 18 non-clock"),
 "DN1a": ("R23E05", "specific", "clean two vertical pairs; sparse background", "", "8/8 cells; 7 non-clock"),
 "DN1pA": ("R79A11", "specific", "clean dorsal band; no bright off-target", "R27B03", "9/16 cells, 0 off-target; R27B03 covers 15/16 with 3 other-clock"),
 "DN1pB": ("VT048640", "none", "dorsal band with several off-target cells; weak", "R64C11", "VT048640 4/8; R64C11 clean but 1/8"),
 "DN1pC": ("SS36770", "specific_subset", "clean dorsal tips; subset only", "SS65842", "SS36770 3/8; SS65842 covers 8/8 but 10 other-clock + 55 non-clock"),
 "DN1pD": ("R46B11", "specific", "target dorsal fan + one central vertical non-clock; mostly clean", "SS38543", "14/16 cells, 0 other-clock"),
 "DN1pE": ("R45B03", "none", "broad dorsal + ventral expression; not specific", "R71C02", "R45B03 7/8 but 1 other-clock + 30 non-clock; R71C02 3/8"),
 "DN2": ("R49B08", "specific_subset", "clean thin dorsal line + two somata; sparse", "SS00849", "3/7 cells, 0/0; SS00849 covers 6/7 but labels DN1pA/DN1pD"),
 "l-CPDN3": ("R12G03", "specific_subset", "partial: target fiber in a broad dorsal band", "SS32586", "2/4 cells; no full-coverage line"),
 "APDN3a": ("SS46059", "specific", "clean two vertical neurons; sparse", "", "6/8 cells, 0 other-clock"),
 "APDN3b": ("IS74481", "acceptable", "target pairs clear; central-brain expression present", "", "4/4 cells; one APDN3c + 2 non-clock"),
 "APDN3c": ("SS33098", "specific", "clean two vertical pairs; one adjacent non-clock", "SS32586", "4/8 cells; SS32586 covers 6/8 but 34 non-clock"),
 "APDN3d": ("VT057282", "none", "broad central/optic expression; target not isolated", "SS02943", "no specific APDN3d line; VT057282 2/4 but 16 non-clock"),
 "s-CPDN3a1": ("SS51274", "family", "target family arbors dominate; 4 within-group matches", "SS29337", "21/32 cells; SS29337 covers 28 but 72 other-clock"),
 "s-CPDN3a2": ("SS45015", "none", "only MCNS target cells; panel lacks green overlay; not confirmed", "R11B03", "no specific a2 line; SS45015 3/19, R11B03 covers 18 but 182 other-clock"),
 "s-CPDN3ab1": ("SS32666", "specific_subset", "clean sparse dorsal subset", "R59F02", "5/32 cells; R59F02 covers 15 but 10 other-clock + 10 non-clock"),
 "s-CPDN3b1": ("R51B11", "family", "target fan dominates but extensive horizontal non-clock fibers", "VT033047", "25/37 cells; VT033047 clean but 9/37"),
 "s-CPDN3bd1": ("SS33071", "none", "broad at 25k; many orange other-clock cells", "R51H05", "no stable specific bd1 line; SS33071 4/16, R51H05 covers 16 but 42 other-clock"),
 "s-CPDN3c1": ("VT040971", "none", "partial target in a broad dorsal band; large ventral non-clock cells", "R81G11", "no specific c1 line; VT040971 5/26, R81G11 covers 16 but 37 other-clock"),
 "s-CPDN3c2": ("R72C09", "family", "target band filled; c1 and non-clock also labeled", "SS32673", "R72C09 covers 16/16 but 15 other-clock; SS32673 only 2 MCNS cells"),
 "s-CPDN3cd1": ("VT034259", "none", "partial target in a broad band; many other-clock at 25k", "R18H03", "no specific cd1 line; VT034259 9/30, R18H03 covers 27 but 132 other-clock"),
 "s-CPDN3d1": ("VT002670", "family", "dorsal band dominated by other-clock; family only", "R11B03", "VT002670 14/24 but 93 other-clock"),
 "s-CPDN3d2": ("VT039429", "family", "dorsal band dominated by other-clock; family only", "R81H11", "VT039429 covers 20/20 but 150 other-clock"),
 "s-CPDN3d3": ("R44H10", "none", "dorsal band + central complex; very broad", "SS32586", "no specific d3 line; R44H10 11/14 but 86 other-clock + 154 non-clock"),
 "s-CPDN3e1": ("R35F03", "acceptable", "target dorsal arbors clean; prominent ventral non-clock pair", "VT020742", "R35F03 15/21; VT020742 clean subset 6/21"),
 "s-CPDN3e2": ("VT013947", "specific_subset", "clean sparse target subset; no visible off-target", "R48A08", "13/28 cells; R48A08 covers 17 but 9 other-clock"),
}


def tables():
    fafb = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv", dtype={"bodyId": str})
    mcns = pd.read_csv(TYPE_DIR / "MCNS_validated_245_32types.csv", dtype={"bodyId": str})
    dic = pd.read_csv(TYPE_DIR / "clock_32types_dictionary.csv")
    return fafb, mcns, dic


def _segs(path: Path):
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


def _flat(segs):
    return [s for arr in segs for s in arr] if segs else []


def _client():
    from neuronbridge_client import Client

    if not hasattr(_client, "_c"):
        _client._c = Client()
    return _client._c


def _swc(bid: str, cache=SWC):
    q = cache / f"{bid}.swc"
    if q.exists() and q.stat().st_size > 1000:
        return q
    c = _client()
    for attempt in range(3):
        try:
            ims = [i for i in c.get_em_images(bid) if "FAFB" in str(i.libraryName)]
            if not ims:
                return None
            r = requests.get(c._get_files_url(ims[0].files, "AlignedBodySWC"), timeout=90)
            r.raise_for_status()
            q.write_text(r.text)
            return q
        except Exception:
            if attempt == 2:
                return None


def _lm_rgb(line: str, image_id: str):
    q = LM / f"{image_id}.png"
    if not q.exists():
        import urllib.request
        c = _client()
        im = [i for i in c.get_lm_images(line) if str(getattr(i, "id", "")) == str(image_id)][0]
        urllib.request.urlretrieve(c._get_files_url(im.files, "CDM"), q)
    return np.array(Image.open(q).convert("RGB"))


def render(row, out_dir: Path):
    fafb, mcns, dic = tables()
    broad = dict(zip(dic.type32, dic.broad_type21))
    t = row.type32
    line = row.line
    image_id = str(row.image_id)
    refs = [_swc(b) for b in fafb[fafb.type32 == t].bodyId]
    ref_seg = [_segs(p) for p in refs if p]
    rgb = _lm_rgb(line, image_id)
    lum = rgb.max(2)
    hi = np.percentile(lum[lum > 5], 99.5) if (lum > 5).any() else 255
    disp = np.clip(lum / max(hi, 1), 0, 1) ** 0.7
    m = pd.read_parquet(MATCH / f"{image_id}.parquet")
    tgt_f = m[(m.ds == "FAFB") & (m.type32 == t) & (m.score >= 30000)].sort_values("score", ascending=False)
    tgt_m = m[(m.ds == "MCNS") & (m.type32 == t) & (m.score >= 30000)].sort_values("score", ascending=False)
    oth = m[(m.ds == "FAFB") & m.type32.notna() & (m.type32 != t) & (m.score >= 25000)].sort_values("score", ascending=False)
    nc = m[(m.ds == "FAFB") & m.type32.isna() & (m.score >= 30000)].sort_values("score", ascending=False).head(6)
    tgt_ids = tgt_f.bodyId.drop_duplicates().tolist()
    tgt_seg = [_segs(p) for p in [_swc(b) for b in tgt_ids] if p]
    if not tgt_seg:
        tgt_ids = tgt_m.bodyId.drop_duplicates().head(8).tolist()
        tgt_seg = [_segs(p) for p in [_swc(b) for b in tgt_ids] if p]
    oth_seg = [_segs(p) for p in [_swc(b) for b in oth.bodyId.drop_duplicates().head(20).tolist()] if p]
    nc_seg = [_segs(p) for p in [_swc(b) for b in nc.bodyId.drop_duplicates().tolist()] if p]
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.2),
                             gridspec_kw={"width_ratios": [1, 1.55, 1.15]})
    base = (np.concatenate(tgt_seg).reshape(-1, 2) if tgt_seg
            else np.concatenate(ref_seg).reshape(-1, 2) if ref_seg
            else np.array([[0, 0], [1210, 566]]))
    x0, y0 = base.min(0); x1, y1 = base.max(0)
    mx = max(35, (x1 - x0) * 0.18); my = max(25, (y1 - y0) * 0.18)
    xlim = (max(0, x0 - mx), min(disp.shape[1], x1 + mx))
    ylim = (min(disp.shape[0], y1 + my), max(0, y0 - my))
    ax = axes[0]; ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off")
    ax.set_facecolor("#050505")
    if ref_seg:
        ax.add_collection(LineCollection(_flat(ref_seg), colors="#2e8b57", linewidths=0.4, alpha=0.9))
    ax.set_title(f"{t}: all {len(refs)} FAFB cells", fontsize=8)

    def draw(a, lw):
        if nc_seg: a.add_collection(LineCollection(_flat(nc_seg), colors="#4fc3f7", linewidths=lw * 0.9, alpha=0.7))
        if oth_seg: a.add_collection(LineCollection(_flat(oth_seg), colors="#ff9f1c", linewidths=lw, alpha=0.9))
        if tgt_seg: a.add_collection(LineCollection(_flat(tgt_seg), colors="#00ff66", linewidths=lw * 1.2, alpha=0.95))

    for a in axes[1:]:
        a.imshow(disp, cmap="gray", vmin=0, vmax=1)
        a.set_xlim(0, disp.shape[1]); a.set_ylim(disp.shape[0], 0); a.axis("off")
    draw(axes[1], 0.32)
    axes[1].set_title(f"{line} {getattr(row, 'slide', '')} | {int(row.target)} target "
                      f"({int(row.tf)}F/{int(row.tm)}M) | {int(row.off_clock)} other-clock | "
                      f"{int(row.nonclock_f) + int(row.nonclock_m)} non-clock | cov {row.coverage:.0%}",
                      fontsize=8)
    axes[2].imshow(disp, cmap="gray", vmin=0, vmax=1)
    axes[2].set_xlim(*xlim); axes[2].set_ylim(*ylim); axes[2].axis("off")
    draw(axes[2], 0.55); axes[2].set_title("crop", fontsize=8)
    fig.suptitle(f"{t} | recommended: {line}", fontsize=10)
    fig.tight_layout(pad=0.3)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{t.replace('+', 'p').replace('-', 'm')}_{line}.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


_SLIDE_CACHE = {}


def _slide(line, image_id):
    key = (line, str(image_id))
    if key not in _SLIDE_CACHE:
        try:
            c = _client()
            hit = [i for i in c.get_lm_images(line) if str(getattr(i, "id", "")) == str(image_id)]
            _SLIDE_CACHE[key] = ((getattr(hit[0], "slideCode", ""), getattr(hit[0], "gender", ""))
                                 if hit else ("", ""))
        except Exception:
            _SLIDE_CACHE[key] = ("", "")
    return _SLIDE_CACHE[key]


def _metrics(spec, t, line, image_id=None, cut=30000):
    d = spec[(spec.type32 == t) & (spec.line == line) & (spec.cut == cut)]
    if image_id is not None:
        d = d[d.image_id.astype(str) == str(image_id)]
    return d.sort_values(["precision_all", "target"], ascending=False).iloc[0] if len(d) else None


def finalize():
    fafb, mcns, dic = tables()
    n_f = fafb.type32.value_counts().to_dict()
    n_m = mcns.type32.value_counts().to_dict()
    order = dic.type32.tolist()
    spec = pd.read_csv(WORK / "shortlist_specificity.csv")
    sl = pd.read_csv(WORK / "shortlist.csv")
    libmap = sl.drop_duplicates("line").set_index("line").library.to_dict()
    rows = []
    for i, t in enumerate(order, 1):
        line, cls, verdict, alt, note = PICKS[t]
        iid = BEST_IMAGES[t]
        m30 = _metrics(spec, t, line, iid, 30000)
        if m30 is None:
            raise SystemExit(f"[185] no 30k metrics for {t} {line} {iid}")
        m25 = _metrics(spec, t, line, iid, 25000)
        a = _metrics(spec, t, alt) if alt else None
        rows.append(dict(
            order=i, type32=t, broad_type21=dic[dic.type32 == t].broad_type21.iloc[0],
            recommended_line=line,
            line_type=("Split-GAL4" if "Split" in str(libmap.get(line, "")) else "GAL4"),
            library=libmap.get(line, ""), specificity_class=cls,
            coverage=(m30.tf + m30.tm) / (n_f.get(t, 0) + n_m.get(t, 0)),
            target_cells=int(m30.target), target_fafb=int(m30.tf), target_mcns=int(m30.tm),
            fafb_total=n_f.get(t, 0), mcns_total=n_m.get(t, 0),
            target_max_score=round(float(m30.max_target), 1),
            off_clock_30k=int(m30.off_clock), off_broad_30k=int(m30.off_broad),
            nonclock_30k=int(m30.nonclock_f + m30.nonclock_m),
            precision_clock_30k=round(float(m30.precision_clock), 3),
            precision_all_30k=round(float(m30.precision_all), 3),
            off_clock_25k=int(m25.off_clock) if m25 is not None else None,
            nonclock_25k=int(m25.nonclock_f + m25.nonclock_m) if m25 is not None else None,
            score_gap=round(float(m30.gap), 1), best_image_id=str(iid),
            best_sample_slide=_slide(line, iid)[0],
            best_sample_gender=_slide(line, iid)[1],
            visual_verdict=verdict, alternative_line=alt,
            alternative_target=int(a.target) if a is not None else None,
            alternative_coverage=round(float(a.coverage), 3) if a is not None else None,
            alternative_off_clock=int(a.off_clock) if a is not None else None,
            alternative_nonclock=int(a.nonclock_f + a.nonclock_m) if a is not None else None,
            note=note, review_figure=f"figures/{t.replace('+', 'p').replace('-', 'm')}_{line}.png",
        ))
    final = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    final.to_csv(OUT / "clock_32types_driver_lines.csv", index=False)
    cand = spec.copy()
    cand["recommended"] = [any((r.type32 == f.type32 and r.line == f.recommended_line
                                and str(r.image_id) == str(f.best_image_id))
                               for f in final.itertuples(index=False)) for r in cand.itertuples(index=False)]
    cand["alternative"] = [any((r.type32 == f.type32 and r.line == f.alternative_line)
                               for f in final.itertuples(index=False)) for r in cand.itertuples(index=False)]
    cand.to_csv(OUT / "clock_32types_driver_line_candidates.csv", index=False)
    cells = []
    for f in final.itertuples(index=False):
        for role, line, iid in (("recommended", f.recommended_line, f.best_image_id),
                                ("alternative", f.alternative_line, None)):
            if not line:
                continue
            if iid is None:
                d = spec[(spec.type32 == f.type32) & (spec.line == line) & (spec.cut == 30000)]
                if not len(d):
                    continue
                iid = d.sort_values(["precision_all", "target"], ascending=False).iloc[0].image_id
            p = MATCH / f"{iid}.parquet"
            if not p.exists():
                continue
            d = pd.read_parquet(p)
            d = d[(d.type32 == f.type32) & (d.score >= 30000)]
            for q in d.itertuples(index=False):
                cells.append(dict(type32=f.type32, line=line, role=role, image_id=str(iid),
                                  dataset=q.ds, bodyId=q.bodyId, match_score=round(float(q.score), 1)))
    pd.DataFrame(cells).drop_duplicates(["type32", "line", "role", "dataset", "bodyId"]).to_csv(
        OUT / "clock_32types_driver_line_cells.csv", index=False)
    manifest = {
        "date": "2026-11-02",
        "source_population": "FAFB_validated_242_32types.csv (242 cells, 32 types)",
        "query": "NeuronBridge EM->LM, flywire_FAFB_v783 + male-cns:v0.9, match_type=cds, region=Brain",
        "specificity": "LM->EM CDS match tables for the best target image per candidate; FAFB/MCNS rosters; BANC v626 not in precision (107/197 bodyIds resolve)",
        "thresholds": {"primary": 30000, "sensitivity": 25000},
        "counts": {"types": len(final), "recommended_lines": int(final.recommended_line.nunique()),
                   "specific_classes": final.specificity_class.value_counts().to_dict(),
                   "figures": len(list(FIG.glob("*.png")))},
        "files": sorted(p.name for p in OUT.iterdir() if p.is_file()),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"[185] wrote {OUT / 'clock_32types_driver_lines.csv'} ({len(final)} rows)", flush=True)


def review():
    spec = pd.read_csv(WORK / "shortlist_specificity.csv")
    meta = WORK / "shortlist_sample_meta.csv"
    if meta.exists():
        md = pd.read_csv(meta, dtype={"image_id": str})
        mm = dict(zip(md.image_id, md.slideCode))
    else:
        mm = {}
    for i, t in enumerate(tables()[2].type32.tolist(), 1):
        line, cls, verdict, alt, note = PICKS[t]
        iid = BEST_IMAGES[t]
        m = _metrics(spec, t, line, iid, 30000)
        if m is None:
            print(f"[185] no metrics for {t} {line}", flush=True)
            continue
        row = m.copy()
        row["slide"] = mm.get(str(iid), "")
        out = render(row, FIG)
        print(f"[185] {i}/{len(PICKS)} {out.name} target={int(m.target)} "
              f"off={int(m.off_clock)} nc={int(m.nonclock_f + m.nonclock_m)}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=["review", "finalize", "all"], default="all")
    args = ap.parse_args()
    if args.phase in ("review", "all"):
        review()
    if args.phase in ("finalize", "all"):
        finalize()


if __name__ == "__main__":
    main()
