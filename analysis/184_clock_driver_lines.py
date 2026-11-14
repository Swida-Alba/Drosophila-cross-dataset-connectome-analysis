#!/usr/bin/env python
"""184 — NeuronBridge driver-line screen for the 32 validated clock types.

Question
    For each of the 32 clock types, which FlyLight driver line is the most
    specific available label? The EM→LM result alone is not enough: a line can
    match the target cells and still label other clock or non-clock neurons, so
    this script also scores every shortlisted line's best sample by LM→EM
    matches and prepares the images for a visual read (script `185` renders the
    panels and writes the final table).

Method
    `query`      two NeuronBridgeFinder.find_lines_batch calls: all 242 FAFB
                 bodyIds against flywire_FAFB_v783, all 245 male-CNS bodyIds
                 against male-cns:v0.9, CDS only, region Brain. PPPM is empty
                 for FAFB v783 in NeuronBridge v3_10_0, so CDS is the whole
                 screen. Per-bodyId `*_lines.csv` tables are kept.
    `rank`       intersect every line's matched bodyIds with the full 242/245
                 clock rosters, per type and per sample, at 30k/25k/20k; the
                 "other clock" count is the rest of the clock roster in the same
                 sample, `other_broad` is the rest outside the target's
                 `broad_type21`. Writes `line_type_candidates.csv`.
    `shortlist`  one coverage leader, one specificity leader and one balanced
                 line per type at 30k and 25k, plus the review-selected clean
                 wildcards below. Writes `shortlist.csv`.
    `specificity` fetch the CDS match table of each shortlisted sample and
                 classify every match as target type / other clock / non-clock
                 against the FAFB 242 and male-CNS 245 rosters. Each table is
                 ~0.6–6.3 MB and ~50 s, so the pass is deliberately limited to
                 the shortlist, not all 615 candidate samples. Writes
                 `shortlist_specificity.csv` and a parquet cache per sample.

Inputs
    data/clock_validated_32types/{FAFB_validated_242,MCNS_validated_245}_32types.csv
    data/clock_validated_32types/clock_32types_dictionary.csv
    NeuronBridge v3_10_0 via DROCAT `src/neuronbridge_finder.py`

Outputs (git-ignored working data unless force-added)
    data/processed/clock_driver_lines/em2lm/NB-find-lines_*/...
    data/processed/clock_driver_lines/line_type_candidates.csv
    data/processed/clock_driver_lines/shortlist.csv
    data/processed/clock_driver_lines/shortlist_specificity.csv
    data/processed/clock_driver_lines/lm2em_cache/*.parquet

Run
    python analysis/184_clock_driver_lines.py --phase all
    python analysis/184_clock_driver_lines.py --phase rank
    python analysis/184_clock_driver_lines.py --phase shortlist
    python analysis/184_clock_driver_lines.py --phase specificity

The final table and figures are produced by `analysis/185_clock_driver_lines_review.py`.
"""
from __future__ import annotations

import argparse
import glob
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

sys.path[:0] = [str(be.SRC), str(be.DROCAT), str(be.VISPATH)]

WORK = be.PROCESSED / "clock_driver_lines"
EM2LM = WORK / "em2lm"
CACHE = WORK / "lm2em_cache"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"

SCORE_PRIMARY = 30_000
SCORE_SENSITIVITY = 25_000
SCORE_FLOOR = 20_000
DATASETS = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v0.9"}
# Review-selected clean lines that the coverage ranking alone put below the
# A/B/C cut.  Each is a (type32, line, image_id) row; image_id is the sample
# the EM→LM table ranked highest for that line/type.
WILDCARDS = [
    ("l-LNv", "SS00702", 2711778693990055947),
    ("l-LNv", "SS00702", 2711776749301006347),
    ("s-LNv", "SS49963", 3005793581863534603),
    ("DN1pE", "SS02067", 2711778246000640011),
    ("APDN3d", "SS23879", 3113049955269832715),
    ("LNd_CRY+_ITP+", "SS36774", 2711778689804140555),
    ("DN1pB", "SS23213", 3005793783291404299),
    ("DN1pC", "SS14761", 2711778694526926859),
    ("DN2", "SS00849", 2711776645991104523),
    ("APDN3c", "SS33098", 2711776635702476811),
    ("LNd_CRY+_ITP+", "VT040022", 3005426485893726219),
    ("l-CPDN3", "SS32586", 2711778684817113099),
    ("s-CPDN3cd1", "VT034259", 2711777217272086539),
    ("APDN3d", "VT057282", 2711778479220719627),
    ("l-CPDN3", "R12G03", 2736923482699857931),
    ("DN1pE", "R71C02", 2711777911941103627),
    ("DN1pE", "VT040348", 2711778501022711819),
    ("DN1pB", "R64C11", 2728063944248786955),
]


def _tables():
    fafb = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv", dtype={"bodyId": str})
    mcns = pd.read_csv(TYPE_DIR / "MCNS_validated_245_32types.csv", dtype={"bodyId": str})
    dic = pd.read_csv(TYPE_DIR / "clock_32types_dictionary.csv")
    return fafb, mcns, dic


def query():
    """Run the two EM→LM queries (network; safe to skip when the runs exist)."""
    from neuronbridge_finder import NeuronBridgeFinder

    fafb, mcns, _ = _tables()
    EM2LM.mkdir(parents=True, exist_ok=True)
    finder = NeuronBridgeFinder(verbose=True, region="Brain", max_workers=8)
    for label, ids, dataset in (
        ("FAFB", [int(v) for v in fafb.bodyId], DATASETS["FAFB"]),
        ("MCNS", [int(v) for v in mcns.bodyId], DATASETS["MCNS"]),
    ):
        t = time.time()
        res = finder.find_lines_batch(
            queries=ids, dataset=dataset, match_type="cds",
            output_dir=str(EM2LM), download_images=None, summary_format=None,
            sort_by="completeness", keep_per_match_csv=True, simple_mode=False,
        )
        print(f"[184] {label}: {len(res):,} rows / {res.line.nunique():,} lines "
              f"in {time.time() - t:.1f}s", flush=True)


def _load_em2lm():
    fafb, mcns, _ = _tables()
    fmap = dict(zip(fafb.bodyId, fafb.type32))
    mmap = dict(zip(mcns.bodyId, mcns.type32))
    frames = []
    for ds, pat, mp in (("FAFB", "NB-find-lines_FAFB_*", fmap), ("MCNS", "NB-find-lines_MCNS_*", mmap)):
        runs = sorted(EM2LM.glob(pat))
        if not runs:
            raise SystemExit(f"[184] missing {ds} query under {EM2LM}; run --phase query")
        files = sorted(glob.glob(str(runs[-1] / "*_lines.csv")))
        if not files:
            raise SystemExit(f"[184] no per-bodyId lines in {runs[-1]}")
        d = pd.concat([pd.read_csv(f, dtype={"source_bodyId": str}, low_memory=False) for f in files],
                      ignore_index=True)
        d = d[d.match_type == "cds"].copy()
        d["ds"] = ds
        d["type32"] = d.source_bodyId.map(mp)
        frames.append(d[d.type32.notna()])
        print(f"[184] {ds}: {len(d):,} rows, {len(files)} bodyId tables, folder {runs[-1].name}", flush=True)
    return pd.concat(frames, ignore_index=True)


def rank():
    """Line × type coverage/off-target table at the three score cuts."""
    fafb, mcns, dic = _tables()
    broad = dict(zip(dic.type32, dic.broad_type21))
    n_f = fafb.type32.value_counts().to_dict()
    n_m = mcns.type32.value_counts().to_dict()
    df = _load_em2lm()
    rows = []
    for cut in (SCORE_PRIMARY, SCORE_SENSITIVITY, SCORE_FLOOR):
        d = df[df.score >= cut].copy()
        d["broad"] = d.type32.map(broad)
        cells = (d.groupby(["line", "image_id", "ds", "source_bodyId", "type32", "broad"], as_index=False)
                   .agg(score=("score", "max")))
        img = cells.groupby(["line", "image_id"]).agg(
            img_cells=("source_bodyId", "nunique"), img_mx=("score", "max")).reset_index()
        tgt = cells.groupby(["type32", "line", "image_id"]).agg(
            cells=("source_bodyId", "nunique")).reset_index()
        pf = (cells[cells.ds == "FAFB"].groupby(["type32", "line", "image_id"])
              .agg(tf=("source_bodyId", "nunique"), mxf=("score", "max")).reset_index())
        pm = (cells[cells.ds == "MCNS"].groupby(["type32", "line", "image_id"])
              .agg(tm=("source_bodyId", "nunique"), mxm=("score", "max")).reset_index())
        tgt = tgt.merge(pf, on=["type32", "line", "image_id"], how="left")
        tgt = tgt.merge(pm, on=["type32", "line", "image_id"], how="left")
        tgt[["tf", "tm", "mxf", "mxm"]] = tgt[["tf", "tm", "mxf", "mxm"]].fillna(0)
        tgt = tgt.merge(img, on=["line", "image_id"], how="left")
        ob, oth = [], []
        for r in tgt.itertuples(index=False):
            sub = cells[(cells.line == r.line) & (cells.image_id == r.image_id)]
            o = sub[sub.type32 != r.type32]
            ob.append(o[o.broad != broad[r.type32]].source_bodyId.nunique())
            oth.append(o.source_bodyId.nunique())
        tgt["other_broad"] = ob
        tgt["other_clock"] = oth
        tgt["coverage"] = (tgt.tf + tgt.tm) / tgt.type32.map(lambda t: n_f.get(t, 0) + n_m.get(t, 0))
        tgt["cov_f"] = tgt.tf / tgt.type32.map(n_f)
        tgt["cov_m"] = tgt.tm / tgt.type32.map(n_m)
        best = (tgt.sort_values(["cells", "mxf", "mxm"], ascending=False)
                   .groupby(["type32", "line"], as_index=False).head(1))
        best["cut"] = {SCORE_PRIMARY: "30k", SCORE_SENSITIVITY: "25k", SCORE_FLOOR: "20k"}[cut]
        rows.append(best)
    out = pd.concat(rows, ignore_index=True)
    lib = df.groupby("line").library.first()
    out["library"] = out.line.map(lib)
    cols = ["cut", "type32", "line", "library", "image_id", "cells", "tf", "tm", "cov_f", "cov_m",
            "coverage", "other_clock", "other_broad", "mxf", "mxm", "img_cells"]
    out = out[cols].sort_values(["cut", "type32", "coverage", "other_broad", "other_clock", "mxf"],
                                ascending=[True, True, False, True, True, False])
    path = WORK / "line_type_candidates.csv"
    out.to_csv(path, index=False)
    print(f"[184] wrote {path} ({len(out):,} rows; {out.line.nunique():,} lines)", flush=True)


def shortlist():
    """One coverage/specificity/balanced leader per type plus clean wildcards."""
    cand = pd.read_csv(WORK / "line_type_candidates.csv")
    rows = []
    for t, g in cand.groupby("type32"):
        keep = []
        for cut in ("30k", "25k"):
            d = g[(g.cut == cut) & (g.cells >= 2)].copy()
            if d.empty:
                continue
            d["balance"] = d.coverage * d.cells / (d.cells + d.other_clock + 1)
            keep.append((cut, "A", d.sort_values(["coverage", "other_broad", "other_clock", "mxf"],
                                                  ascending=[False, True, True, False]).iloc[0]))
            b = d[d.cells >= 3].sort_values(["other_broad", "other_clock", "coverage", "mxf"],
                                            ascending=[True, True, False, False])
            if len(b):
                keep.append((cut, "B", b.iloc[0]))
            keep.append((cut, "C", d.sort_values("balance", ascending=False).iloc[0]))
        seen, picked = set(), []
        for cut, role, r in keep:
            if r.line in seen:
                continue
            seen.add(r.line)
            picked.append((cut, role, r))
        for cut, role, r in picked[:4]:
            rows.append(dict(type32=t, cut=cut, role=role, line=r.line, image_id=r.image_id,
                             cells=r.cells, tf=r.tf, tm=r.tm, cov_f=r.cov_f, cov_m=r.cov_m,
                             coverage=r.coverage, other_clock=r.other_clock, other_broad=r.other_broad,
                             mxf=r.mxf, library=r.library))
    for t, line, image_id in WILDCARDS:
        rows.append(dict(type32=t, cut="30k", role="W", line=line, image_id=image_id))
    out = pd.DataFrame(rows).drop_duplicates(["type32", "line", "image_id"])
    path = WORK / "shortlist.csv"
    out.to_csv(path, index=False)
    print(f"[184] wrote {path} ({len(out)} rows, {out.line.nunique()} lines, "
          f"{out.image_id.nunique()} samples)", flush=True)


def _client():
    from neuronbridge_client import Client

    if not hasattr(_client, "_c"):
        _client._c = Client()
    return _client._c


def specificity():
    """Fetch LM→EM match tables for the shortlist and score them."""
    fafb, mcns, dic = _tables()
    broad = dict(zip(dic.type32, dic.broad_type21))
    fmap = dict(zip(fafb.bodyId, fafb.type32))
    mmap = dict(zip(mcns.bodyId, mcns.type32))
    fi = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783/neuron_index.parquet")
    fi["bodyId"] = fi.bodyId.astype(str)
    ft = dict(zip(fi.bodyId, fi.type))
    mi = pd.read_parquet(be.NEURON_INDEXES / "male-cns_v0_9/neuron_index.parquet")
    mi["bodyId"] = mi.bodyId.astype(str)
    mt = dict(zip(mi.bodyId, mi.type))
    banc = pd.read_csv(TYPE_DIR / "BANC_validated_197_32types.csv", dtype={"bodyId": str})
    bmap = dict(zip(banc.bodyId, banc.type32))
    n_f = fafb.type32.value_counts().to_dict()
    n_m = mcns.type32.value_counts().to_dict()

    def classify(m):
        lib = str(m.image.libraryName)
        bid = str(m.image.publishedName).split(":")[-1]
        if "FAFB" in lib:
            return "FAFB", fmap.get(bid), broad.get(fmap.get(bid)), bid, ft.get(bid, "")
        if "Male_CNS" in lib:
            return "MCNS", mmap.get(bid), broad.get(mmap.get(bid)), bid, mt.get(bid, "")
        if "BANC" in lib:
            return "BANC", bmap.get(bid), broad.get(bmap.get(bid)), bid, ""
        if "Hemibrain" in lib:
            return "HB", None, None, bid, ""
        if "MANC" in lib:
            return "MANC", None, None, bid, ""
        return lib, None, None, bid, ""

    sl = pd.read_csv(WORK / "shortlist.csv")
    lines = dict(zip(sl.image_id.astype(str), sl.line))
    CACHE.mkdir(parents=True, exist_ok=True)
    meta_path = WORK / "shortlist_sample_meta.csv"
    meta = {}

    def fetch(image_id):
        q = CACHE / f"{image_id}.parquet"
        if q.exists() and q.stat().st_size > 100:
            return
        line = lines[str(image_id)]
        c = _client()
        ims = [i for i in c.get_lm_images(line) if str(getattr(i, "id", "")) == str(image_id)]
        if not ims:
            print(f"[184] no LM image {image_id} for {line}", flush=True)
            return
        im = ims[0]
        meta[str(image_id)] = dict(image_id=str(image_id), slideCode=getattr(im, "slideCode", ""),
                                   gender=getattr(im, "gender", ""), area=getattr(im, "anatomicalArea", ""))
        for attempt in range(5):
            try:
                ms = c.get_cds_matches(im)
                break
            except Exception as e:
                if attempt == 4:
                    print(f"[184] FAIL {image_id} {e!r}", flush=True)
                    return
                time.sleep(2 + 3 * attempt)
        rows = []
        for m in ms:
            ds, t, b, bid, native = classify(m)
            sc = float(m.normalizedScore)
            if sc < 15_000:
                continue
            rows.append((ds, t, b, bid, native, sc))
        pd.DataFrame(rows, columns=["ds", "type32", "broad", "bodyId", "native_type", "score"]).to_parquet(q)

    import concurrent.futures as cf

    ids = sl.image_id.astype(str).unique().tolist()
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(fetch, ids))
    if meta:
        pd.DataFrame(meta.values()).to_csv(meta_path, index=False)

    slide_cache = {}

    def slide_info(line, image_id):
        if line not in slide_cache:
            try:
                slide_cache[line] = {str(getattr(x, "id", "")):
                                     (getattr(x, "slideCode", ""), getattr(x, "gender", ""))
                                     for x in _client().get_lm_images(line)}
            except Exception:
                slide_cache[line] = {}
        return slide_cache[line].get(str(image_id), ("", ""))

    rows = []
    for r in sl.itertuples(index=False):
        q = CACHE / f"{r.image_id}.parquet"
        if not q.exists():
            continue
        d = pd.read_parquet(q)
        for cut in (SCORE_FLOOR, SCORE_SENSITIVITY, SCORE_PRIMARY):
            x = d[d.score >= cut]
            tf = x[(x.ds == "FAFB") & (x.type32 == r.type32)]
            tm = x[(x.ds == "MCNS") & (x.type32 == r.type32)]
            tb = x[(x.ds == "BANC") & (x.type32 == r.type32)]
            of = x[(x.ds == "FAFB") & x.type32.notna() & (x.type32 != r.type32)]
            om = x[(x.ds == "MCNS") & x.type32.notna() & (x.type32 != r.type32)]
            nf = x[(x.ds == "FAFB") & x.type32.isna()]
            nm = x[(x.ds == "MCNS") & x.type32.isna()]
            oem = x[x.ds.isin(["HB", "MANC"]) | ((x.ds == "BANC") & x.type32.isna())]
            ofb = of[of.broad != broad[r.type32]]
            omb = om[om.broad != broad[r.type32]]
            target = tf.bodyId.nunique() + tm.bodyId.nunique()
            off_clock = of.bodyId.nunique() + om.bodyId.nunique()
            off_broad = ofb.bodyId.nunique() + omb.bodyId.nunique()
            off_any = off_clock + nf.bodyId.nunique() + nm.bodyId.nunique()
            max_t = max(tf.score.max() if len(tf) else 0, tm.score.max() if len(tm) else 0)
            offs = pd.concat([of, om, nf, nm])
            max_o = offs.score.max() if len(offs) else 0
            ot = " ".join(f"{k}:{v}" for k, v in pd.concat([of, om]).groupby("type32").bodyId
                          .nunique().sort_values(ascending=False).head(6).items()) if len(of) + len(om) else ""
            non = " ".join(f"{k}:{v}" for k, v in pd.concat([nf, nm]).groupby("native_type").bodyId
                           .nunique().sort_values(ascending=False).head(5).items()) if len(nf) + len(nm) else ""
            slide, gender = slide_info(r.line, r.image_id)
            rows.append(dict(type32=r.type32, line=r.line, image_id=r.image_id, cut=cut,
                             slide=slide, gender=gender,
                             tf=tf.bodyId.nunique(), tm=tm.bodyId.nunique(), tb=tb.bodyId.nunique(),
                             target=target,
                             cov_f=tf.bodyId.nunique() / n_f.get(r.type32, 1),
                             cov_m=tm.bodyId.nunique() / n_m.get(r.type32, 1),
                             coverage=target / (n_f.get(r.type32, 0) + n_m.get(r.type32, 0)),
                             off_clock=off_clock, off_broad=off_broad,
                             nonclock_f=nf.bodyId.nunique(), nonclock_m=nm.bodyId.nunique(),
                             other_em=oem.bodyId.nunique(), off_any=off_any,
                             precision_clock=target / (target + off_clock) if target + off_clock else 0,
                             precision_all=target / (target + off_any) if target + off_any else 0,
                             max_target=max_t, max_off=max_o, gap=max_t - max_o,
                             off_types=ot, off_native=non))
    out = pd.DataFrame(rows)
    out.to_csv(WORK / "shortlist_specificity.csv", index=False)
    print(f"[184] wrote {WORK / 'shortlist_specificity.csv'} ({len(out)} rows, "
          f"{out.line.nunique() if len(out) else 0} lines)", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=["query", "rank", "shortlist", "specificity", "all"], default="all")
    args = ap.parse_args()
    print(f"[184] NeuronBridge v3_10_0; CDS only; cuts {SCORE_PRIMARY:,}/{SCORE_SENSITIVITY:,}/{SCORE_FLOOR:,}; "
          f"datasets {DATASETS}", flush=True)
    if args.phase in ("query", "all"):
        query()
    if args.phase in ("rank", "all"):
        rank()
    if args.phase in ("shortlist", "all"):
        shortlist()
    if args.phase in ("specificity", "all"):
        specificity()


if __name__ == "__main__":
    main()
