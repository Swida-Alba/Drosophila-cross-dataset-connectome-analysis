#!/usr/bin/env python
"""188 — multi-line, multi-group driver-line candidates, validated against Yoshii 2019.

Question
    The 32-type screen picked one line per type. Which other lines label the
    same clock group, and which lines label several clock groups at once? The
    classical clock-GAL4 catalog of Sekiguchi et al. (J Biol Rhythms
    2020;35:207-213, doi:10.1177/0748730419895154; online 2019) is the
    independent report used to validate the candidates.

Method
    Aggregate the EM→LM tables of `184` at score ≥30,000 to a line × clock-group
    matrix. Groups are the paper's nine classical groups (DN1a, DN1p, DN2, DN3,
    LNd, s-LNv, l-LNv, 5ths-LNv, LPN) plus APDN3, which the paper does not
    tabulate. For each (line, group) the best sample is the sample with the most
    distinct labelled clock cells in that group; a line can therefore have a
    different best sample per group. A line's page sample is the sample with the
    most labelled clock cells across all groups. Counts are FAFB + male-CNS
    (cross-volume), unlike the paper's anti-GFP cells per hemisphere: the paper
    count is shown beside the observed count, never substituted for it.

Inputs
    data/processed/clock_driver_lines/em2lm/<run>/<bodyId>_lines.csv   (184)
    data/clock_validated_32types/{FAFB_validated_242_32types,
                                  MCNS_validated_245_32types}.csv
    ../background_research/papers/clock/2019-JBiolRhythms-Yoshii_*.pdf
    data/clock_validated_32types/driver_lines/
        clock_32types_driver_lines.csv, s_cpdn3_broad_lines.csv

Outputs
    data/clock_validated_32types/driver_lines/yoshii2019_table1.csv
    data/clock_validated_32types/driver_lines/line_group_coverage.csv
    data/clock_validated_32types/driver_lines/candidate_lines.csv
    data/clock_validated_32types/driver_lines/candidate_pages.csv

Dataset versions
    FlyWire FAFB v783; male-CNS v0.9; NeuronBridge v3_10_0 CDS tables;
    Yoshii/Sekiguchi 2019 Table 1.

Run
    python analysis/188_clock_driver_line_candidates.py --phase all
    python analysis/188_clock_driver_line_candidates.py --phase verify
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be

WORK = be.PROCESSED / "clock_driver_lines"
OUT = be.PROJECT / "data" / "clock_validated_32types" / "driver_lines"
TYPE_DIR = be.PROJECT / "data" / "clock_validated_32types"
PAPER = be.PROJECT.parent / "background_research" / "papers" / "clock" / (
    "2019-JBiolRhythms-Yoshii_A_Catalog_of_GAL4_Drivers_for_Labeling_and_"
    "Manipulating_Circadian_Clock_Neurons_in_Drosophila_melanogaster.pdf"
)
SCORE_CUT = 30000
PAPER_GROUPS = ["DN1a", "DN1p", "DN2", "DN3", "LNd", "s-LNv", "l-LNv",
                "5ths-LNv", "LPN"]
GROUPS = PAPER_GROUPS + ["APDN3"]


def group_of(type32: str) -> str:
    if type32 == "DN1a":
        return "DN1a"
    if type32.startswith("DN1p"):
        return "DN1p"
    if type32 == "DN2":
        return "DN2"
    if type32.startswith("s-CPDN3"):
        return "DN3"
    if type32.startswith("LNd_CRY"):
        return "LNd"
    if type32 == "s-LNv":
        return "s-LNv"
    if type32 == "l-LNv":
        return "l-LNv"
    if type32 == "5th-LNv":
        return "5ths-LNv"
    if type32 == "LPN":
        return "LPN"
    if type32.startswith("APDN3"):
        return "APDN3"
    return "other"


def _num(v: str) -> float:
    if v is None or str(v).strip() in ("", "0"):
        return 0.0
    m = re.search(r"\d+(?:\.\d+)?", str(v))
    return float(m.group()) if m else 0.0


def parse_paper() -> pd.DataFrame:
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
        txt = Path(tmp.name)
    subprocess.run(["pdftotext", "-layout", str(PAPER), str(txt)], check=True)
    lines = txt.read_text().splitlines()
    txt.unlink(missing_ok=True)
    start = next(i for i, l in enumerate(lines) if l.strip().startswith("Table 1."))
    end = next(i for i, l in enumerate(lines) if l.strip() == "a." and i > start)
    raw = []
    for line in lines[start:end]:
        t = line.strip()
        if not t or t.startswith("Strain") or t.startswith("Table 1") \
                or t == "(continued)":
            continue
        p = re.split(r"\s{2,}", t)
        if len(p) == 10:
            raw.append(p)
    df = pd.DataFrame(raw, columns=["line"] + PAPER_GROUPS)
    df["split"] = df.line.str.contains(";", regex=False)
    df["previously_reported"] = df.line.str.endswith("b") & ~df.split
    df["line_norm"] = df.line.str.replace(r"b$", "", regex=True)
    for g in PAPER_GROUPS:
        df[g + "_num"] = df[g].map(_num)
        df[g + "_many"] = df[g].astype(str).str.contains("Many", case=False)
    df["paper_groups"] = df.apply(
        lambda r: ",".join(g for g in PAPER_GROUPS
                           if r[g + "_num"] > 0 or r[g + "_many"]), axis=1)
    df["paper_n_groups"] = df.paper_groups.map(
        lambda s: 0 if not s else len(s.split(",")))
    df["paper_total_min"] = df[[g + "_num" for g in PAPER_GROUPS]].sum(axis=1)
    df["paper_any_many"] = df[[g + "_many" for g in PAPER_GROUPS]].any(axis=1)
    df["paper_source"] = "Sekiguchi et al. 2020 (online 2019) Table 1"
    return df


def roster() -> pd.DataFrame:
    fafb = pd.read_csv(TYPE_DIR / "FAFB_validated_242_32types.csv",
                       dtype={"bodyId": str})
    mcns = pd.read_csv(TYPE_DIR / "MCNS_validated_245_32types.csv",
                       dtype={"bodyId": str})
    df = pd.concat([fafb.assign(ds="FAFB"), mcns.assign(ds="MCNS")],
                   ignore_index=True)
    df = df[["bodyId", "type32", "ds"]].rename(columns={"bodyId": "source_bodyId"})
    df["group"] = df.type32.map(group_of)
    return df


def observed() -> pd.DataFrame:
    rows = []
    for p in sorted((WORK / "em2lm").glob("*/*_lines.csv")):
        ds = "FAFB" if "FAFB" in p.parent.name else "MCNS"
        d = pd.read_csv(p, usecols=["line", "image_id", "score", "source_bodyId"],
                        dtype={"source_bodyId": str, "image_id": str})
        d = d[d.score >= SCORE_CUT]
        d["ds"] = ds
        rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    d = d.merge(roster(), on=["source_bodyId", "ds"], how="inner")
    return d


def page_overrides() -> dict:
    cur = pd.read_csv(OUT / "clock_32types_driver_lines.csv")
    cur["n"] = cur.target_fafb + cur.target_mcns
    cur = cur.sort_values("n", ascending=False).drop_duplicates("recommended_line")
    m = {r.recommended_line: str(r.best_image_id) for r in cur.itertuples(index=False)}
    broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
    for r in broad.itertuples(index=False):
        m.setdefault(r.line, str(r.image_id))
    return m


def coverage(d: pd.DataFrame, ros: pd.DataFrame,
             override: dict | None = None) -> pd.DataFrame:
    den = ros.groupby("group").size().to_dict()
    page = d.groupby(["line", "image_id"]).source_bodyId.nunique().reset_index(
        name="n")
    page = page.sort_values(["line", "n"], ascending=[True, False])
    page = page.drop_duplicates("line").set_index("line")
    override = override or {}
    rows = []
    for (line, g), x in d.groupby(["line", "group"]):
        iid = override.get(line, page.loc[line, "image_id"])
        xp = x[x.image_id == iid]
        cache = WORK / "lm2em_cache" / f"{iid}.parquet"
        if cache.exists():
            c = pd.read_parquet(cache)
            c = c[(c.score >= SCORE_CUT) & c.ds.isin(["FAFB", "MCNS"])]
            cg = c[c.type32.notna()].copy()
            cg["group"] = cg.type32.map(group_of)
            cg = cg[cg.group == g]
            n_page = cg.bodyId.nunique()
            n_page_fafb = cg[cg.ds == "FAFB"].bodyId.nunique()
            n_page_mcns = cg[cg.ds == "MCNS"].bodyId.nunique()
            page_source = "LM→EM cache"
        else:
            n_page = xp.source_bodyId.nunique()
            n_page_fafb = xp[xp.ds == "FAFB"].source_bodyId.nunique()
            n_page_mcns = xp[xp.ds == "MCNS"].source_bodyId.nunique()
            page_source = "EM→LM lower bound"
        rows.append(dict(
            line=line, group=g, page_image_id=iid,
            n_union=x.source_bodyId.nunique(),
            n_union_fafb=x[x.ds == "FAFB"].source_bodyId.nunique(),
            n_union_mcns=x[x.ds == "MCNS"].source_bodyId.nunique(),
            coverage_union=round(x.source_bodyId.nunique() / max(den[g], 1), 3),
            n_page=n_page, n_page_fafb=n_page_fafb, n_page_mcns=n_page_mcns,
            coverage_page=round(n_page / max(den[g], 1), 3),
            page_source=page_source,
            denominator=den[g]))
    return pd.DataFrame(rows).sort_values(["line", "group"]).reset_index(drop=True)


def line_table(d: pd.DataFrame, cov: pd.DataFrame, paper: pd.DataFrame) -> pd.DataFrame:
    piv = cov.pivot(index="line", columns="group", values="n_union").fillna(0).astype(int)
    for g in GROUPS:
        if g not in piv:
            piv[g] = 0
    piv = piv[GROUPS]
    piv["total_clock"] = piv.sum(axis=1)
    piv["n_groups"] = (piv[GROUPS] >= 2).sum(axis=1)
    piv["groups_summary"] = piv.apply(
        lambda r: ",".join(f"{g}:{int(r[g])}" for g in GROUPS if r[g] >= 2), axis=1)
    out = piv.reset_index()

    pg = cov.pivot(index="line", columns="group", values="n_page").fillna(0).astype(int)
    for g in GROUPS:
        if g not in pg:
            pg[g] = 0
    pg = pg[GROUPS]
    out["page_total"] = out.line.map(pg.sum(axis=1))
    out["page_groups_summary"] = out.line.map(pg.apply(
        lambda r: ",".join(f"{g}:{int(r[g])}" for g in GROUPS if r[g] >= 2), axis=1))
    out["page_image_id"] = out.line.map(cov.groupby("line").page_image_id.first())
    out["page_source"] = out.line.map(cov.groupby("line").page_source.first())
    out["n_fafb"] = out.line.map(cov.groupby("line").n_union_fafb.sum())
    out["n_mcns"] = out.line.map(cov.groupby("line").n_union_mcns.sum())

    pmap = paper.set_index("line_norm").to_dict("index")
    for col in ("paper_groups", "paper_n_groups", "paper_total_min", "paper_any_many"):
        out[col] = out.line.map(lambda l: pmap.get(l, {}).get(col, np.nan))
    out["in_paper"] = out.line.isin(pmap)
    out["split_paper"] = out.line.isin(paper[paper.split].line)

    def status(r):
        if not r.in_paper:
            return "not in Yoshii Table 1"
        if pd.isna(r.paper_groups) or not str(r.paper_groups):
            return "paper has no clock group"
        obs = set(r.groups_summary.split(",")) if r.groups_summary else set()
        obs = {x.split(":")[0] for x in obs}
        pap = set(str(r.paper_groups).split(","))
        if not obs:
            return "paper only; no CDS group"
        core_ok = pap <= obs
        extra = sorted(obs - pap)
        miss = sorted(pap - obs)
        if core_ok and not extra:
            return "confirmed"
        if core_ok:
            return "confirmed (+" + ",".join(extra) + ")"
        if obs & pap:
            tail = []
            if miss:
                tail.append("misses " + ",".join(miss))
            if extra:
                tail.append("extra " + ",".join(extra))
            return "partial (" + "; ".join(tail) + ")"
        return "not confirmed"

    out["paper_status"] = out.apply(status, axis=1)

    cur = pd.read_csv(OUT / "clock_32types_driver_lines.csv")
    cmap: dict[str, list[str]] = {}
    for r in cur.itertuples(index=False):
        cmap.setdefault(r.recommended_line, []).append(r.type32)
    out["recommended_for"] = out.line.map(
        lambda l: ",".join(cmap.get(l, [])))
    out["current_class"] = out.line.map(
        lambda l: ",".join(sorted({r.specificity_class for r in cur.itertuples(index=False)
                                   if r.recommended_line == l})))
    broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
    bmap = broad.set_index("line").to_dict("index")
    out["broad_s_cpdn3"] = out.line.map(
        lambda l: int(bmap[l]["s_cpdn3_30k"]) if l in bmap else np.nan)
    out["broad_cov"] = out.line.map(
        lambda l: bmap[l]["coverage_30k"] if l in bmap else np.nan)

    def reason(r):
        reasons = []
        if isinstance(r.current_class, str) and r.current_class:
            reasons.append(f"current {r.current_class}")
        if not pd.isna(r.broad_s_cpdn3):
            reasons.append(f"broad s-CPDN3 {int(r.broad_s_cpdn3)}/316")
        if r.n_groups >= 3:
            reasons.append(f"multi-group {r.n_groups}")
        if r.in_paper and r.paper_n_groups >= 3:
            reasons.append(f"paper {int(r.paper_n_groups)} groups")
        return "; ".join(reasons)

    out["candidate_reason"] = out.apply(reason, axis=1)
    out = out.sort_values(["n_groups", "total_clock"], ascending=False)
    return out.reset_index(drop=True)


def pages() -> None:
    cur = pd.read_csv(OUT / "clock_32types_driver_lines.csv")
    broad = pd.read_csv(OUT / "s_cpdn3_broad_lines.csv")
    cl = pd.read_csv(OUT / "candidate_lines.csv").set_index("line")
    sel = pd.read_csv(WORK / "flylight_selection.csv")
    sel["key"] = sel.type32 + "|" + sel.line
    smap = sel.set_index("key").to_dict("index")
    FL = WORK / "flylight"
    LM = WORK / "lm_images"
    rows = []

    def add(line, image_id, why, type_key):
        s = smap.get(f"{type_key}|{line}", {})
        fn = s.get("aligned", "")
        orig = FL / line / fn if isinstance(fn, str) and fn else None
        row = cl.loc[line] if line in cl.index else None
        rows.append(dict(
            line=line, image_id=str(image_id), sample=s.get("sample", ""),
            why=why,
            original="" if orig is None or not orig.exists() else str(orig),
            cdm=str(LM / f"{image_id}.png") if (LM / f"{image_id}.png").exists() else "",
            union_total=int(row.total_clock) if row is not None else np.nan,
            n_groups=int(row.n_groups) if row is not None else np.nan,
            groups_summary=row.groups_summary if row is not None else "",
            paper_groups=row.paper_groups if row is not None else "",
            paper_status=row.paper_status if row is not None else "",
        ))

    for r in cur.itertuples(index=False):
        if r.specificity_class in ("none", "family", "clock_pure_broad",
                                   "acceptable") or r.type32 in ("s-CPDN3ab1",
                                                                 "DN1pC"):
            if r.recommended_line == "SS36774" and r.type32 != "LNd_CRY+":
                continue
            add(r.recommended_line, r.best_image_id,
                f"current {r.specificity_class} ({r.type32})", r.type32)
    for r in broad.itertuples(index=False):
        add(r.line, r.image_id, "broad s-CPDN3 group", "s-CPDN3-group")

    df = pd.DataFrame(rows).drop_duplicates("line")
    df.to_csv(OUT / "candidate_pages.csv", index=False)
    print(f"[188] pages: {len(df)} lines, {df.original.astype(bool).sum()} with original, "
          f"{df.cdm.astype(bool).sum()} with CDM")
    print(df[["line", "why", "sample", "union_total", "n_groups"]].to_string(index=False))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--phase", choices=["paper", "matrix", "pages", "all", "verify"],
                    default="all")
    args = ap.parse_args()
    if args.phase in ("paper", "all"):
        paper = parse_paper()
        paper.to_csv(OUT / "yoshii2019_table1.csv", index=False)
        print(f"[188] paper: {len(paper)} lines, "
              f"{paper.split.sum()} split, {paper.paper_n_groups.gt(0).sum()} with clock groups")
    if args.phase in ("matrix", "all"):
        paper = pd.read_csv(OUT / "yoshii2019_table1.csv")
        ros = roster()
        d = observed()
        cov = coverage(d, ros, page_overrides())
        cov.to_csv(OUT / "line_group_coverage.csv", index=False)
        (
            d.drop_duplicates(["line", "ds", "source_bodyId"])
            [["line", "source_bodyId", "ds", "type32", "group"]]
            .to_csv(OUT / "line_cells.csv", index=False)
        )
        lines = line_table(d, cov, paper)
        lines.to_csv(OUT / "candidate_lines.csv", index=False)
        print(f"[188] observed: {len(d)} clock matches, {lines.line.nunique()} lines, "
              f"{(lines.n_groups >= 3).sum()} multi-group, "
              f"{lines.in_paper.sum()} in the paper")
        print(lines[["line", "n_groups", "total_clock", "groups_summary",
                     "paper_groups", "paper_status"]].head(20).to_string(index=False))
    if args.phase in ("pages", "all"):
        pages()
    if args.phase == "verify":
        lines = pd.read_csv(OUT / "candidate_lines.csv")
        paper = pd.read_csv(OUT / "yoshii2019_table1.csv")
        cov = pd.read_csv(OUT / "line_group_coverage.csv")
        bad = []
        if len(paper) != 75:
            bad.append(("paper rows", len(paper)))
        if cov.groupby(["line", "group"]).size().max() != 1:
            bad.append(("coverage duplicates", "line/group"))
        for r in lines.head(50).itertuples(index=False):
            if not (0 <= r.n_groups <= len(GROUPS)):
                bad.append((r.line, "n_groups"))
            if r.total_clock < 1:
                bad.append((r.line, "total_clock"))
        print(f"[188] verified {len(lines)} lines, {len(cov)} line/group rows, "
              f"{len(paper)} paper rows; {len(bad)} issues")
        if bad:
            print("[188] ISSUES:", bad[:10])
            raise SystemExit(1)


if __name__ == "__main__":
    main()
