#!/usr/bin/env python
"""192 - all photoreceptor -> clock -> DN -> leg-MN paths, Glut=I.

Question
    The aMe12 summary in `191` is one relay. The user asks for the full
    photoreceptor -> clock -> MN set, including paths not mediated by aMe12.
    Compose the FM-shared photo -> clock lanes (photo + OCG) with the typed
    MCNS clock -> DN -> leg-MN chains under Glut=I and summarize the
    non-aMe12 relays and surviving circuits.

Inputs
    data/clock-paths-32types/photo-to-clock/3pct/tables/115_shared_{paths,edges}.csv
    data/clock-paths-32types/ocg-to-clock/3pct/tables/115_shared_{paths,edges}.csv
    data/processed/clock_ame12_glutI/typed_paths_glutI.csv
    data/processed/clock_ame12_glutI/dn_mn_glutI.csv

Outputs
    data/clock-paths-32types/aMe12-masking/all-photo-clock-MN/
      README.md, manifest.json
      tables/01_photo_clock_paths.csv
      tables/02_photo_clock_summary.csv
      tables/03_clock_DN_MN_chains.csv
      tables/04_photo_clock_MN_top200.csv
      tables/05_summary.csv
      tables/06_non_aMe12_top200.csv
      tables/07_aMe12_top200.csv
      tables/08_connectivity_summary.csv
      tables/09_by_clock_summary.csv
    data/processed/clock_ame12_glutI/all_photo_clock_MN_composite.csv
    records/2026-11-02_type_mapper-photo-clock-MN/

Rule
    E = ACh only; I = Glut/GABA/Hist; M = DA/Ser/Oct/Tyr; U = unknown.
    FM-shared photo->clock paths from the photo and OCG lanes; typed MCNS
    clock->DN->MN chains from `190`/`191`; BANC support is the DN->MN edge.
    Composite is a type-level composition of two stored legs, not a
    continuous bodyId path. aMe12 is a flag, not a filter.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

ROOT = be.PROJECT
PHOTO = ROOT / "data" / "clock-paths-32types" / "photo-to-clock" / "3pct" / "tables"
OCG = ROOT / "data" / "clock-paths-32types" / "ocg-to-clock" / "3pct" / "tables"
GLUT = be.PROCESSED / "clock_ame12_glutI"
OUT = ROOT / "data" / "clock-paths-32types" / "aMe12-masking" / "all-photo-clock-MN"
TABLES = OUT / "tables"
FULL = GLUT / "all_photo_clock_MN_composite.csv"
RECORD = be.new_record("type_mapper-photo-clock-MN")

E_NT = {"acetylcholine"}
I_NT = {"glutamate", "gaba", "histamine"}
M_NT = {"dopamine", "serotonin", "octopamine", "tyramine"}
CLOCK = set(json.load(open(
    ROOT / "data" / "clock_validated_32types" /
    "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"))["source_mapping"]["custom_label"])


def log(*a):
    print("[192]", *a, flush=True)


def norm(x):
    return re.sub(r"^(FAFB|MCNS|BANC):", "", str(x)).strip()


def edge_map(path):
    d = pd.read_csv(path, dtype=str)
    out = {}
    for r in d.itertuples(index=False):
        k = (norm(r.source), norm(r.target))
        s = str(r.nt_type).lower()
        sg = "E" if s in E_NT else "I" if s in I_NT else "M" if s in M_NT else "U"
        if k not in out or (out[k] == "U" and sg != "U"):
            out[k] = sg
    return out


def photo_paths():
    frames = []
    for lane, pf, ef in [
        ("photo_to_clock_shared", PHOTO / "115_shared_paths.csv",
         PHOTO / "115_shared_edges.csv"),
        ("OCG_to_clock_shared", OCG / "115_shared_paths.csv",
         OCG / "115_shared_edges.csv"),
    ]:
        d = pd.read_csv(pf, dtype=str)
        em = edge_map(ef)
        rows = []
        for r in d.itertuples(index=False):
            toks = [norm(t) for t in str(r.path).split("->") if norm(t)]
            sg = [em.get((a, b), "U") for a, b in zip(toks, toks[1:])]
            rows.append(dict(
                lane=lane, path=r.path, source=r.source, target=r.target,
                has_aMe12="aMe12" in toks, n_hops=len(toks) - 1,
                signs="".join(sg),
                strict_ACh=bool(sg) and set(sg) <= {"E"},
                E_compatible=bool(sg) and set(sg) <= {"E", "U"},
                mixed_I="I" in sg,
                min_ratio_adj=float(r.min_ratio_adj)
                if str(r.min_ratio_adj) not in ("", "nan") else None,
                tokens="->".join(toks),
            ))
        frames.append(pd.DataFrame(rows))
    return pd.concat(frames, ignore_index=True)


def typed_chains():
    t = pd.read_csv(GLUT / "typed_paths_glutI.csv", dtype=str)
    mn = pd.read_csv(GLUT / "dn_mn_glutI.csv", dtype=str)
    mn["banc_supported"] = mn.banc_supported.astype(str).str.lower() == "true"
    t["strict_ACh"] = t.strict_ACh.astype(str).str.lower() == "true"
    t["E_compatible"] = t.E_compatible.astype(str).str.lower() == "true"
    ch = t.merge(mn[mn.banc_supported], left_on="target_dn",
                 right_on="dn_type", how="inner")
    return (ch.groupby(["source_clock", "target_dn", "mn_type"], as_index=False)
            .agg(typed_paths=("path", "nunique"),
                 strict_typed=("strict_ACh", "sum"),
                 Ecomp_typed=("E_compatible", "sum"),
                 dn_nt=("dn_nt", "first"),
                 dn_sign=("dn_sign", "first"),
                 example_typed=("path", "first")))


def top_counts(series, n=2):
    return "; ".join(f"{k}({v})" for k, v in series.value_counts().head(n).items())


def by_clock(p, ch):
    typed = pd.read_csv(GLUT / "typed_paths_glutI.csv",
                        usecols=["source_clock", "path"], dtype=str)
    tp = typed.groupby("source_clock").path.nunique()
    rows = []
    for clock in sorted(CLOCK):
        g = p[p.target == clock]
        h = ch[ch.source_clock == clock]
        non = g[~g.has_aMe12]
        relays = Counter()
        for tok in non.tokens:
            toks = [norm(t) for t in str(tok).split("->")]
            for t in toks[1:-1]:
                if t not in CLOCK:
                    relays[t] += 1
        rows.append(dict(
            clock=clock,
            photo_paths=len(g),
            aMe12_paths=int(g.has_aMe12.sum()),
            non_aMe12_paths=int((~g.has_aMe12).sum()),
            top_sources=top_counts(g.source, 2) if not g.empty else "",
            top_non_aMe12_relays="; ".join(
                f"{k}({v})" for k, v in relays.most_common(3)),
            banc_chains=len(h),
            DNs=h.target_dn.nunique(),
            MNs=h.mn_type.nunique(),
            clock_DN_typed_paths=int(tp.get(clock, 0)),
            photo_chain_combos=len(g) * len(h),
        ))
    return (pd.DataFrame(rows)
            .sort_values(["photo_paths", "photo_chain_combos"],
                         ascending=False))


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)
    p = photo_paths()
    p.to_csv(TABLES / "01_photo_clock_paths.csv", index=False)
    summary = (p.groupby(["lane", "source"], as_index=False)
               .agg(paths=("path", "size"),
                    aMe12=("has_aMe12", "sum"),
                    non_aMe12=("has_aMe12", lambda s: int((~s).sum())),
                    strict_ACh=("strict_ACh", "sum"),
                    E_compatible=("E_compatible", "sum"),
                    mixed_I=("mixed_I", "sum")))
    summary.to_csv(TABLES / "02_photo_clock_summary.csv", index=False)

    ch = typed_chains()
    ch.to_csv(TABLES / "03_clock_DN_MN_chains.csv", index=False)
    comp = p.merge(ch, left_on="target", right_on="source_clock", how="inner")
    comp = comp.rename(columns={"path": "photo_path"})
    comp["composite_pairs"] = 1
    agg = (comp.groupby(["source", "target", "target_dn", "mn_type",
                         "has_aMe12"], as_index=False)
           .agg(photo_paths=("photo_path", "nunique"),
                typed_paths=("typed_paths", "max"),
                dn_nt=("dn_nt", "first"),
                dn_sign=("dn_sign", "first"),
                strict_photo=("strict_ACh", "sum"),
                strict_typed=("strict_typed", "max"),
                Ecomp_photo=("E_compatible", "sum"),
                Ecomp_typed=("Ecomp_typed", "max"),
                example_photo=("photo_path", "first"),
                example_typed=("example_typed", "first")))
    agg["aMe12_photo"] = agg.has_aMe12
    agg["composite_pairs"] = agg.photo_paths * agg.typed_paths
    agg.to_csv(FULL, index=False)
    agg.sort_values(["composite_pairs", "strict_photo", "strict_typed"],
                    ascending=False).head(200).to_csv(
        TABLES / "04_photo_clock_MN_top200.csv", index=False)
    agg[~agg.aMe12_photo].sort_values(
        ["composite_pairs", "photo_paths", "typed_paths"],
        ascending=False).head(200).to_csv(
        TABLES / "06_non_aMe12_top200.csv", index=False)
    agg[agg.aMe12_photo].sort_values(
        ["composite_pairs", "photo_paths", "typed_paths"],
        ascending=False).head(200).to_csv(
        TABLES / "07_aMe12_top200.csv", index=False)

    all_a_ch = int(((agg.strict_photo > 0) & (agg.strict_typed > 0)
                    & (agg.dn_sign == "E")).sum())
    summary_rows = [
        dict(metric="photo_clock_paths", value=len(p)),
        dict(metric="photo_clock_aMe12", value=int(p.has_aMe12.sum())),
        dict(metric="photo_clock_non_aMe12", value=int((~p.has_aMe12).sum())),
        dict(metric="photo_clock_strict_ACh", value=int(p.strict_ACh.sum())),
        dict(metric="photo_clock_E_compatible", value=int(p.E_compatible.sum())),
        dict(metric="photo_clock_mixed_I", value=int(p.mixed_I.sum())),
        dict(metric="clock_DN_MN_BANC_chains", value=len(ch)),
        dict(metric="photo_clock_MN_composite_rows", value=len(comp)),
        dict(metric="photo_clock_MN_aMe12_rows",
             value=int((comp.has_aMe12).sum())),
        dict(metric="photo_clock_MN_non_aMe12_rows",
             value=int((~comp.has_aMe12).sum())),
        dict(metric="photo_clock_MN_strict_ACh_chains", value=all_a_ch),
    ]
    pd.DataFrame(summary_rows).to_csv(TABLES / "05_summary.csv", index=False)
    # Rule 1: clock/premotor I/E is annotation only; connectivity is the filter.
    conn_metrics = {
        "photo_clock_paths", "photo_clock_aMe12", "photo_clock_non_aMe12",
        "clock_DN_MN_BANC_chains", "photo_clock_MN_composite_rows",
        "photo_clock_MN_aMe12_rows", "photo_clock_MN_non_aMe12_rows",
    }
    conn_rows = [r for r in summary_rows if r["metric"] in conn_metrics]
    pd.DataFrame(conn_rows).to_csv(
        TABLES / "08_connectivity_summary.csv", index=False)
    by_clock(p, ch).to_csv(
        TABLES / "09_by_clock_summary.csv", index=False)
    manifest = dict(
        script="analysis/192_all_photo_clock_MN_paths.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        convention="Glut=I; E=ACh only",
        photo_clock_paths=int(len(p)),
        photo_clock_aMe12=int(p.has_aMe12.sum()),
        photo_clock_non_aMe12=int((~p.has_aMe12).sum()),
        composite_rows=int(len(comp)),
        composite_aMe12_rows=int((comp.has_aMe12).sum()),
        composite_non_aMe12_rows=int((~comp.has_aMe12).sum()),
        strict_ACh_composite_chains=all_a_ch,
        record=str(RECORD.relative_to(ROOT)),
        full_table=str(FULL.relative_to(ROOT)),
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)
    log(manifest)
    log("wrote", OUT)


if __name__ == "__main__":
    main()
