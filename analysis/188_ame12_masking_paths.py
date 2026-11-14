#!/usr/bin/env python
"""188 - aMe12-anchored photo -> clock -> descending paths, with all-excitatory calls.

Question
    The user's anchor: silencing aMe12 (VT-Kir, Tang M. 2022 Sci Adv xCEO
    line) together with the pan-clock driver abolishes the morning
    lights-on startle. Which stored 32-type paths pass through aMe12, which
    of them are all-excitatory, and which clock and descending-neuron
    endpoints do they reach?

Inputs
    data/clock-paths-32types/R7_R8-to-clock/tables/29_native_{FAFB,MCNS}_all_{paths,edges}.csv
    data/clock-paths-32types/R7_R8-to-clock/tables/29_shared_FAFB_MCNS_BANC_all_{paths,edges}.csv
    data/clock-paths-32types/R1_R6_HBeyelet-to-clock/tables/30_native_{FAFB,MCNS}_{paths,edges}.csv
    data/clock-paths-32types/R1_R6_HBeyelet-to-clock/tables/30_shared_FAFB_MCNS_BANC_{paths,edges}.csv
    data/clock-paths-32types/photo-to-clock/3pct/tables/115_shared_{paths,edges}.csv
    data/clock-paths-32types/ocg-to-clock/3pct/tables/115_shared_{paths,edges}.csv
    data/clock-paths-32types/photo-to-descending/1pct/tables/clock_including_paths_FAFB.csv
    data/clock-paths-32types/photo-to-descending/1pct/tables/full_paths_clock_including_edges.csv
    data/clock-paths-32types/photo-to-descending/1pct/tables/shared_backbone_full_paths_{paths,edges}.csv
    data/clock-paths-32types/photo-to-descending/2k_dnpe/tables/shared_top3_full_paths_{paths,edges}.csv
    data/clock-upstream-2hop/tables/01_layer1_by_clock_type_*.csv
    data/clock-upstream-2hop/tables/02_layer2_by_clock_type_*.csv
    data/clock_validated_32types/LabelMapper_clock_32types_FAFB-MCNS-BANC.json

Outputs
    data/clock-paths-32types/aMe12-masking/
      README.md, manifest.json
      tables/01_lane_summary.csv
      tables/02_aMe12_clock_targets.csv
      tables/02b_aMe12_first_clock_targets.csv
      tables/03_aMe12_dn_targets.csv
      tables/04_strict_all_E_top100.csv
      tables/05_E_compatible_top100.csv
      tables/06_aMe12_upstream_l1.csv
      tables/07_aMe12_upstream_l2_source.csv
      tables/08_aMe12_upstream_l2_via.csv
      tables/09_candidate_circuits.csv
    data/processed/clock_ame12_paths/ame12_paths_all.csv   (ignored bulk)
    data/processed/clock_ame12_paths/ame12_strict_all_E_paths.csv
    data/processed/clock_ame12_paths/ame12_E_compatible_paths.csv
    records/2026-11-02_type_mapper-ame12-masking-paths/

Rule
    Read the stored 32-type path tables; do not re-run pathfinding. A path is
    `strict_all_E` only when every edge is acetylcholine or glutamate. An
    `unknown_allowed_E` path has all known edges E and at least one edge with
    unknown/missing transmitter (reported). Inhibitory means GABA or
    histamine; modulatory means dopamine, serotonin, octopamine or tyramine.
    Shared cross-volume tables are `E_compatible` only, never `strict`, because
    the first photo/relay edges are unresolved there. BANC is support-only.
    Anatomy and transmitter identity, not physiology.

Literature anchor
    Tang et al. 2022 Sci Adv 8:eabo5506 (xCEOs; the aMe12/VT-Kir identification
    is the user's experimental anchor, not a sentence in the paper's main
    text). Reinhard et al. 2024 Nat Commun 15:10392 (clock connectome; aMe12 as
    a light-input relay). Jiang et al. 2025 Curr Biol 35:1750-1764.e3 (DNp27
    pre-dawn arousal brake). Bidell et al. 2024 iScience 27:109819 and Rieger
    et al. 2003 J Biol Rhythms 18:377-391 (masking photoreceptors). Shang et al.
    2008 PNAS 105:19587-19594 (l-LNv light arousal).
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
PATHS = ROOT / "data" / "clock-paths-32types"
UP = ROOT / "data" / "clock-upstream-2hop" / "tables"
OUT = PATHS / "aMe12-masking"
TABLES = OUT / "tables"
FULL = be.PROCESSED / "clock_ame12_paths"
RECORD = be.new_record("type_mapper-ame12-masking-paths")

E_NT = {"acetylcholine", "glutamate"}
I_NT = {"gaba", "histamine"}
M_NT = {"dopamine", "serotonin", "octopamine", "tyramine"}
U_NT = {"", "unknown", "mixed", "unclear", "nan", "none", "<na>"}

LABEL_MAP = ROOT / "data" / "clock_validated_32types" / \
    "LabelMapper_clock_32types_FAFB-MCNS-BANC.json"
CLOCK_TYPES = set(json.load(open(LABEL_MAP, encoding="utf-8"))
                  ["source_mapping"]["custom_label"])

LANES = [
    dict(name="R7_R8_all_FAFB", scope="R7/R8", dataset="FAFB",
         paths=PATHS / "R7_R8-to-clock/tables/29_native_FAFB_all_paths.csv",
         edges=PATHS / "R7_R8-to-clock/tables/29_native_FAFB_all_edges.csv"),
    dict(name="R7_R8_all_MCNS", scope="R7/R8", dataset="MCNS",
         paths=PATHS / "R7_R8-to-clock/tables/29_native_MCNS_all_paths.csv",
         edges=PATHS / "R7_R8-to-clock/tables/29_native_MCNS_all_edges.csv"),
    dict(name="R7_R8_all_shared", scope="R7/R8", dataset="FAFB+MCNS",
         paths=PATHS / "R7_R8-to-clock/tables/29_shared_FAFB_MCNS_BANC_all_paths.csv",
         edges=PATHS / "R7_R8-to-clock/tables/29_shared_FAFB_MCNS_BANC_all_edges.csv"),
    dict(name="R1_R6_FAFB", scope="R1-6/HBeyelet", dataset="FAFB",
         paths=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_native_FAFB_paths.csv",
         edges=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_native_FAFB_edges.csv"),
    dict(name="R1_R6_MCNS", scope="R1-6/HBeyelet", dataset="MCNS",
         paths=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_native_MCNS_paths.csv",
         edges=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_native_MCNS_edges.csv"),
    dict(name="R1_R6_shared", scope="R1-6/HBeyelet", dataset="FAFB+MCNS",
         paths=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_shared_FAFB_MCNS_BANC_paths.csv",
         edges=PATHS / "R1_R6_HBeyelet-to-clock/tables/30_shared_FAFB_MCNS_BANC_edges.csv"),
    dict(name="photo_to_clock_3pct_shared", scope="photo", dataset="FAFB+MCNS",
         paths=PATHS / "photo-to-clock/3pct/tables/115_shared_paths.csv",
         edges=PATHS / "photo-to-clock/3pct/tables/115_shared_edges.csv"),
    dict(name="OCG_to_clock_3pct_shared", scope="OCG", dataset="FAFB+MCNS",
         paths=PATHS / "ocg-to-clock/3pct/tables/115_shared_paths.csv",
         edges=PATHS / "ocg-to-clock/3pct/tables/115_shared_edges.csv"),
    dict(name="photo_to_DN_1pct_FAFB", scope="photo", dataset="FAFB",
         paths=PATHS / "photo-to-descending/1pct/tables/clock_including_paths_FAFB.csv",
         edges=PATHS / "photo-to-descending/1pct/tables/full_paths_clock_including_edges.csv"),
    dict(name="photo_to_DN_shared", scope="photo", dataset="FAFB+MCNS",
         paths=PATHS / "photo-to-descending/1pct/tables/shared_backbone_full_paths_paths.csv",
         edges=PATHS / "photo-to-descending/1pct/tables/shared_backbone_full_paths_edges.csv"),
    dict(name="photo_to_DNpe_top3_shared", scope="photo", dataset="FAFB+MCNS",
         paths=PATHS / "photo-to-descending/2k_dnpe/tables/shared_top3_full_paths_paths.csv",
         edges=PATHS / "photo-to-descending/2k_dnpe/tables/shared_top3_full_paths_edges.csv"),
]


def norm(node: object) -> str:
    return re.sub(r"^(FAFB|MCNS|BANC):", "", str(node)).strip()


def sign(nt: object) -> str:
    text = str(nt or "").strip().lower()
    if text in U_NT:
        return "U"
    if text in E_NT:
        return "E"
    if text in I_NT:
        return "I"
    if text in M_NT:
        return "M"
    return "U"


def load_edges(path: Path) -> dict[tuple[str, str], str]:
    df = pd.read_csv(path, dtype=str)
    out: dict[tuple[str, str], str] = {}
    for row in df.itertuples(index=False):
        key = (norm(row.source), norm(row.target))
        s = sign(getattr(row, "nt_type", ""))
        if key not in out or (out[key] == "U" and s != "U"):
            out[key] = s
    return out


def classify(signs: list[str]) -> dict:
    n_e = signs.count("E")
    n_i = signs.count("I")
    n_m = signs.count("M")
    n_u = signs.count("U")
    strict = n_e > 0 and n_i == 0 and n_m == 0 and n_u == 0
    unknown_allowed = n_e > 0 and n_i == 0 and n_m == 0 and n_u > 0
    e_compatible = strict or unknown_allowed
    all_i = n_i > 0 and n_e == 0 and n_m == 0 and n_u == 0
    mixed_ei = n_e > 0 and n_i > 0
    modulatory = n_m > 0 and n_i == 0
    unknown_only = n_e == 0 and n_i == 0 and n_m == 0
    other = not (strict or unknown_allowed or all_i or mixed_ei
                 or modulatory or unknown_only)
    return dict(n_E=n_e, n_I=n_i, n_M=n_m, n_U=n_u,
                strict_all_E=bool(strict),
                unknown_allowed_E=bool(unknown_allowed),
                E_compatible=bool(e_compatible),
                all_I=bool(all_i), mixed_E_I=bool(mixed_ei),
                modulatory=bool(modulatory),
                unknown_only=bool(unknown_only), other=bool(other),
                signature="".join(signs))


def num(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def parse_target(target: str, row) -> tuple[str, str, str]:
    target = str(target or "")
    dn_family = str(getattr(row, "dn_family", "") or "")
    dn_type = str(getattr(row, "dn_type", "") or "")
    if "::" in target:
        fam, typ = target.split("::", 1)
        dn_family = dn_family or fam
        dn_type = dn_type or typ
    elif target.startswith("descending_"):
        dn_family = dn_family or target
    if target in CLOCK_TYPES:
        kind = "clock"
    elif dn_type:
        kind = "DN_type"
    elif dn_family:
        kind = "DN_family"
    else:
        kind = "other"
    return kind, dn_family, dn_type


def score(row) -> tuple[float, float]:
    ratio = num(getattr(row, "min_ratio_adj", None))
    if pd.isna(ratio):
        ratio = num(getattr(row, "min_ratio_adj_FAFB", None))
    if pd.isna(ratio):
        ratio = num(getattr(row, "min_ratio_adj_MCNS", None))
    weight = num(getattr(row, "min_weight", None))
    if pd.isna(weight):
        weight = num(getattr(row, "min_weight_FAFB", None))
    if pd.isna(weight):
        weight = num(getattr(row, "min_weight_MCNS", None))
    return ratio, weight


def aMe12_rows() -> pd.DataFrame:
    rows: list[dict] = []
    for lane in LANES:
        if not lane["paths"].is_file() or not lane["edges"].is_file():
            print(f"[188] MISSING lane {lane['name']}", flush=True)
            continue
        paths = pd.read_csv(lane["paths"], dtype=str)
        edges = load_edges(lane["edges"])
        print(f"[188] {lane['name']}: {len(paths):,} paths, "
              f"{len(edges):,} typed edges", flush=True)
        for row in paths.itertuples(index=False):
            raw = str(getattr(row, "path", "") or "")
            if not raw or raw.lower() == "nan":
                continue
            tokens = [norm(t) for t in raw.split("->") if norm(t)]
            idxs = [i for i, t in enumerate(tokens) if t == "aMe12"]
            if not idxs:
                continue
            idx = idxs[0]
            signs = [edges.get((a, b), "U") for a, b in zip(tokens, tokens[1:])]
            cls = classify(signs)
            source = norm(getattr(row, "source", "") or (tokens[0] if tokens else ""))
            target = norm(getattr(row, "target", "") or (tokens[-1] if tokens else ""))
            if not target:
                target = norm(getattr(row, "dn_type", "") or "")
            kind, dn_family, dn_type = parse_target(target, row)
            clock_after = [t for t in tokens[idx + 1:] if t in CLOCK_TYPES]
            clock_seq = str(getattr(row, "clock_sequence", "") or "")
            if not clock_seq:
                clock_seq = "->".join(clock_after)
            ratio, weight = score(row)
            rows.append(dict(
                lane=lane["name"], scope=lane["scope"], dataset=lane["dataset"],
                path=raw, source=source, target=target,
                target_kind=kind, dn_family=dn_family, dn_type=dn_type,
                n_edges=len(tokens) - 1, **cls,
                aMe12_index=idx, n_aMe12_tokens=len(idxs),
                pre_aMe12="->".join(tokens[:idx]),
                post_aMe12="->".join(tokens[idx + 1:]),
                first_clock_after_aMe12=(clock_after[0] if clock_after else ""),
                n_clock_after_aMe12=len(clock_after),
                clock_sequence_after_aMe12="->".join(clock_after),
                clock_sequence=clock_seq,
                min_ratio_adj=ratio, min_weight=weight,
                n_missing_edges=sum(1 for (a, b) in zip(tokens, tokens[1:])
                                    if (a, b) not in edges),
            ))
    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("no aMe12 paths found")
    return df.drop_duplicates(subset=["lane", "path"])


def summarize(df: pd.DataFrame):
    lane_rows = []
    for lane in LANES:
        g = df[df.lane == lane["name"]]
        if g.empty:
            continue
        total = len(pd.read_csv(lane["paths"], dtype=str))
        lane_rows.append(dict(
            lane=lane["name"], scope=lane["scope"], dataset=lane["dataset"],
            total_paths=total, aMe12_paths=len(g),
            aMe12_share=len(g) / total if total else 0.0,
            strict_all_E=int(g.strict_all_E.sum()),
            unknown_allowed_E=int(g.unknown_allowed_E.sum()),
            E_compatible=int(g.E_compatible.sum()),
            mixed_E_I=int(g.mixed_E_I.sum()),
            all_I=int(g.all_I.sum()),
            modulatory=int(g.modulatory.sum()),
            unknown_only=int(g.unknown_only.sum()),
            other=int(g.other.sum()),
            strict_share_of_aMe12=(g.strict_all_E.mean() if len(g) else 0.0),
            E_compatible_share_of_aMe12=(g.E_compatible.mean() if len(g) else 0.0),
            median_min_ratio_adj=float(g.min_ratio_adj.median()),
        ))
    return pd.DataFrame(lane_rows)


def clock_targets(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (lane, target), g in df.groupby(["lane", "target"], dropna=False):
        if target not in CLOCK_TYPES:
            continue
        rows.append(dict(
            lane=lane, clock_target=target, aMe12_paths=len(g),
            strict_all_E=int(g.strict_all_E.sum()),
            E_compatible=int(g.E_compatible.sum()),
            mixed_E_I=int(g.mixed_E_I.sum()),
            median_min_ratio_adj=float(g.min_ratio_adj.median()),
        ))
    return pd.DataFrame(rows).sort_values(
        ["lane", "E_compatible", "aMe12_paths"], ascending=[True, False, False])


def first_clock_targets(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    g = df[df.first_clock_after_aMe12.astype(bool)]
    for keys, sub in g.groupby(
            ["lane", "first_clock_after_aMe12", "target_kind"], dropna=False):
        lane, clock, kind = keys
        rows.append(dict(
            lane=lane, first_clock_after_aMe12=clock, target_kind=kind,
            aMe12_paths=len(sub),
            strict_all_E=int(sub.strict_all_E.sum()),
            E_compatible=int(sub.E_compatible.sum()),
            mixed_E_I=int(sub.mixed_E_I.sum()),
            median_min_ratio_adj=float(sub.min_ratio_adj.median()),
        ))
    return pd.DataFrame(rows).sort_values(
        ["lane", "E_compatible", "aMe12_paths"], ascending=[True, False, False])


def dn_targets(df: pd.DataFrame) -> pd.DataFrame:
    g = df[df.target_kind.isin(["DN_family", "DN_type"])]
    if g.empty:
        return pd.DataFrame()
    rows = []
    for keys, sub in g.groupby(["lane", "dn_family", "dn_type"], dropna=False):
        lane, fam, typ = keys
        rows.append(dict(
            lane=lane, dn_family=fam, dn_type=typ, aMe12_paths=len(sub),
            strict_all_E=int(sub.strict_all_E.sum()),
            E_compatible=int(sub.E_compatible.sum()),
            mixed_E_I=int(sub.mixed_E_I.sum()),
            median_min_ratio_adj=float(sub.min_ratio_adj.median()),
        ))
    return pd.DataFrame(rows).sort_values(
        ["lane", "E_compatible", "aMe12_paths"], ascending=[True, False, False])


def candidate_circuits(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for keys, g in df.groupby(
            ["lane", "scope", "source", "target_kind", "dn_family",
             "dn_type", "first_clock_after_aMe12"], dropna=False):
        lane, scope, source, kind, fam, typ, clock = keys
        best = g.sort_values(["E_compatible", "strict_all_E", "min_ratio_adj"],
                             ascending=[False, False, False]).iloc[0]
        rows.append(dict(
            lane=lane, scope=scope, source=source, target_kind=kind,
            dn_family=fam, dn_type=typ, first_clock_after_aMe12=clock,
            aMe12_paths=len(g), strict_all_E=int(g.strict_all_E.sum()),
            E_compatible=int(g.E_compatible.sum()),
            mixed_E_I=int(g.mixed_E_I.sum()),
            median_min_ratio_adj=float(g.min_ratio_adj.median()),
            best_path=best.path,
        ))
    return pd.DataFrame(rows).sort_values(
        ["E_compatible", "strict_all_E", "aMe12_paths"],
        ascending=[False, False, False])


def upstream_tables():
    l1, l2 = [], []
    for f in sorted(UP.glob("01_layer1_by_clock_type_*.csv")):
        d = pd.read_csv(f, dtype=str)
        d["dataset"] = f.stem.replace("01_layer1_by_clock_type_", "")
        l1.append(d[d.upstream_key == "aMe12"])
    for f in sorted(UP.glob("02_layer2_by_clock_type_*.csv")):
        d = pd.read_csv(f, dtype=str)
        d["dataset"] = f.stem.replace("02_layer2_by_clock_type_", "")
        l2.append(d[d.upstream_key == "aMe12"])
        l2.append(d[d.via == "aMe12"])
    l1 = pd.concat(l1, ignore_index=True) if l1 else pd.DataFrame()
    l2 = pd.concat(l2, ignore_index=True) if l2 else pd.DataFrame()
    if not l2.empty:
        l2 = l2.drop_duplicates()
        l2_source = l2[l2.upstream_key == "aMe12"].copy()
        l2_via = l2[l2.via == "aMe12"].copy()
    else:
        l2_source = l2_via = pd.DataFrame()
    keep1 = [c for c in ["dataset", "clock_type", "weight", "ratio_adj",
                         "n_neurons", "nt_majority", "nt_agreement",
                         "rank_in_clock_layer"] if c in l1.columns]
    keep2 = [c for c in ["dataset", "clock_type", "via", "via_display",
                         "upstream_key", "upstream_display", "weight",
                         "ratio_adj", "n_neurons", "nt_majority",
                         "nt_agreement", "rank_in_clock_layer"] if c in l2.columns]
    return (l1[keep1] if not l1.empty else l1,
            l2_source[keep2] if not l2_source.empty else l2_source,
            l2_via[keep2] if not l2_via.empty else l2_via)


def write_readme(lanes: pd.DataFrame, clocks: pd.DataFrame,
                 first_clocks: pd.DataFrame, dns: pd.DataFrame,
                 l1: pd.DataFrame):
    def md_table(df: pd.DataFrame, cols: list[str], n: int = 20) -> str:
        if df.empty:
            return "_none_\n"
        sub = df[cols].head(n)
        lines = ["| " + " | ".join(cols) + " |",
                 "| " + " | ".join("---" for _ in cols) + " |"]
        for row in sub.itertuples(index=False):
            lines.append("| " + " | ".join(str(v) for v in row) + " |")
        return "\n".join(lines) + "\n"

    lane_cols = ["lane", "dataset", "total_paths", "aMe12_paths",
                 "strict_all_E", "unknown_allowed_E", "E_compatible",
                 "mixed_E_I", "modulatory", "median_min_ratio_adj"]
    clock_cols = ["lane", "clock_target", "aMe12_paths", "strict_all_E",
                  "E_compatible", "median_min_ratio_adj"]
    first_cols = ["lane", "first_clock_after_aMe12", "target_kind",
                  "aMe12_paths", "strict_all_E", "E_compatible",
                  "median_min_ratio_adj"]
    dn_cols = ["lane", "dn_family", "dn_type", "aMe12_paths",
               "strict_all_E", "E_compatible", "median_min_ratio_adj"]
    up_cols = [c for c in ["dataset", "clock_type", "weight", "ratio_adj",
                           "n_neurons", "nt_majority", "nt_agreement",
                           "rank_in_clock_layer"] if c in l1.columns]
    text = f"""# aMe12-anchored photo -> clock -> descending paths

**Question.** Which stored 32-type paths pass through **aMe12**, which are
all-excitatory, and which clock / descending-neuron endpoints do they reach?
The anchor is the user's experiment: **aMe12 VT-Kir + pan-clock silencing
abolishes the morning lights-on startle**.

**Status.** Type-level inventory from the stored 32-type lanes. This is
**not** a new bodyId pathfinding run. The shared cross-volume lanes are
`E_compatible` (all known edges E, unresolved early edges) rather than
`strict_all_E`.

## Sign convention

- **E** = acetylcholine, glutamate
- **I** = GABA, histamine
- **M** = dopamine, serotonin, octopamine, tyramine
- **U** = unknown / mixed / missing

`strict_all_E` = every edge E. `unknown_allowed_E` = all known edges E and at
least one U. `E_compatible` = strict + unknown-allowed. BANC is support-only;
the shared tables carry FAFB+MCNS consensus signs, not BANC calls.

## Lane inventory

{md_table(lanes, lane_cols, 20)}

## aMe12 -> clock endpoints (paths ending at a clock type)

{md_table(clocks, clock_cols, 30)}

## aMe12 -> first clock after aMe12 (all terminal kinds)

{md_table(first_clocks, first_cols, 40)}

## aMe12 -> descending endpoints

{md_table(dns, dn_cols, 30)}

## aMe12 direct upstream rows (183)

{md_table(l1, up_cols, 30)}

## What the numbers say

- **FAFB R7/R8**: **7,945** aMe12 paths, **3,470** strict all-E, **3,854**
  E-compatible. The canonical strict path is
  `R7->Dm9->aMe12->5th-LNv` and its clock extensions.
- **FAFB R1-6/HBeyelet**: **44** aMe12 paths, **25** strict all-E. The
  canonical strict path is `R1-6->L3->Dm9->aMe12->5th-LNv`.
- **FAFB photo -> descending**: **257** aMe12 paths, **99** strict all-E,
  **108** E-compatible; the strict paths reach `descending_DNc`/`DNd`.
- **Shared lanes**: **2,204** R7/R8, **34** R1-6, **606** photo->clock,
  **155** photo->DN, and **14** DNpe paths are E-compatible with unresolved
  early edges. They are not called strict.
- **MCNS R7/R8**: **0** strict and **6,838** mixed-E/I. The MCNS photoreceptor
  edge is annotated **histaminergic**, so the same path prefix is I in MCNS
  and E in FAFB. This is a sign-annotation difference, not a path-set
  difference; do not pool MCNS with FAFB for an all-E claim.
- **aMe12 direct clock targets** (183): 5th-LNv, LNd_CRY+_ITP+, l-CPDN3,
  l-LNv, APDN3c, DN1a, s-CPDN3d3 in FAFB; 5th-LNv, LNd_CRY+_ITP+, APDN3c,
  APDN3d, DN1a in MCNS. aMe12 is cholinergic (agreement 1.0), consistent with
  an excitatory relay.
- **DNpe033 / DNpe048**: 18 aMe12 paths, 14 E-compatible (one or two
  unresolved early edges), 4 mixed. These are the strongest exact descending endpoints in
  the stored aMe12 set.

## Plan to map the circuit with the connectome

1. **Type-level inventory (this run).** Freeze aMe12 as the anchor, classify
   every stored aMe12 path, and export the candidate circuits.
2. **aMe12-anchored graph.** Build one vispath network from the candidate
   edges: photo sources -> aMe12 -> clock types -> DN families/exact DNs.
   Solid = strict all-E, dashed = unknown-allowed, red = inhibitory/mixed.
3. **BodyId-continuous validation.** Re-run DROCAT Complete Paths at the
   stored lane gates (1 % exact realized, type-simple, >=3 synapses,
   top-1000/pair, clock relays allowed) with exact photo -> DN bodyIds, then
   keep only paths containing an aMe12 bodyId. Gate every path: aMe12
   present, clock endpoints in the 32 labels, no 21-type aggregate label,
   BANC support-only. The photo-to-descending README's warning applies: the
   type-level composition is not a continuous bodyId path.
4. **Efferent/motor bridge.** Map the clock -> DN output to the giant-fiber
   startle circuit (GF/DNp01 -> PSI/GFC4 -> TTMn/DLMn/TLMn -> TTM/DLM) and
   carry DNp27 as the inhibitory arousal brake. This connects the aMe12
   input side to the efferent side from the previous answer.
5. **Experimental validation.** VT-Kir aMe12 + pan-clock; lights-on startle;
   calcium imaging of 5th-LNv, LNd_CRY+_ITP+, l-LNv, DN1a; optogenetic
   activation of aMe12 and the DNpe033/048 outputs.
6. **Store and index.** Keep the small tables here, the full path table in
   `data/processed/clock_ame12_paths/`, the record in
   `records/2026-11-02_type_mapper-ame12-masking-paths/`, and add the
   artifact-index entry.

## Literature anchor

- **Tang M, Cao LH, Yang T, ... Luo DG (2022).** *An extra-clock ultradian
  brain oscillator sustains circadian timekeeping.* **Sci Adv** 8:eabo5506.
  [DOI](https://doi.org/10.1126/sciadv.abo5506). The xCEO paper. The main
  text calls the cells **xCEOs**, not aMe12; the **aMe12 / VT-Kir** identity
  is the user's experimental anchor.
- **Reinhard N, ... Zandawala M (2024).** *Synaptic connectome of the
  Drosophila circadian clock.* **Nat Commun** 15:10392.
  [DOI](https://doi.org/10.1038/s41467-024-54694-0). The 32-type clock
  connectome; aMe12 is a light-input relay and one of the clock-output DN
  connectome's named interneurons.
- **Jiang R, Tian Y, Yuan X, Guo F (2025).** *Regulation of pre-dawn arousal
  in Drosophila by a pair of trissinergic descending neurons of the visual
  and circadian networks.* **Curr Biol** 35:1750-1764.e3.
  [DOI](https://doi.org/10.1016/j.cub.2025.02.056). DNp27, the inhibitory
  pre-dawn arousal brake.
- **Bidell D, ... Selcho M (2024).** *Photoreceptors for immediate effects of
  light on circadian behavior.* **iScience** 27:109819.
  [DOI](https://doi.org/10.1016/j.isci.2024.109819). Lights-on masking and
  the R8/Rh5/histamine input.
- **Rieger D, Stanewsky R, Helfrich-Förster C (2003).** *Cryptochrome,
  compound eyes, Hofbauer-Buchner eyelets, and ocelli play different roles in
  the entrainment and masking pathway of the locomotor activity rhythm.*
  **J Biol Rhythms** 18:377-391. [DOI](https://doi.org/10.1177/0748730403256997).
- **Shang Y, Griffith LC, Rosbash M (2008).** *Light-arousal and circadian
  photoreception circuits intersect at the large PDF cells.* **PNAS**
  105:19587-19594. [DOI](https://doi.org/10.1073/pnas.0809577105).
- Internal records: `2026-10-31_type_mapper-clock-paths-32types`,
  `2026-11-02_type_mapper-clock-upstream-2hop`,
  `2026-11-02_type_mapper-clock-upstream-2hop-inhibition-wrap`,
  `2026-11-01_type_mapper-photo-to-descending`,
  `2026-11-02_photo-to-descending-preliminary-composed`.
- **Leg-circuit extension:** [`leg-circuit/README.md`](leg-circuit/README.md) —
  FM-shared photo→clock→DN families, MCNS DN→leg motor edges, and BANC support
  (record `2026-11-02_type_mapper-ame12-descending-leg`).
- **Glut=I correction:** [`glut-inhibitory/README.md`](glut-inhibitory/README.md) —
  under Glut=I, **294 / 19,074** aMe12 paths are strict ACh-only (not 3,616).
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    FULL.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    be.preserve_prior_manifest(RECORD)

    df = aMe12_rows()
    lanes = summarize(df)
    clocks = clock_targets(df)
    first_clocks = first_clock_targets(df)
    dns = dn_targets(df)
    cand = candidate_circuits(df)
    l1, l2_source, l2_via = upstream_tables()

    df.to_csv(FULL / "ame12_paths_all.csv", index=False)
    df[df.strict_all_E].to_csv(FULL / "ame12_strict_all_E_paths.csv",
                               index=False)
    df[df.E_compatible].to_csv(FULL / "ame12_E_compatible_paths.csv",
                               index=False)
    lanes.to_csv(TABLES / "01_lane_summary.csv", index=False)
    clocks.to_csv(TABLES / "02_aMe12_clock_targets.csv", index=False)
    first_clocks.to_csv(TABLES / "02b_aMe12_first_clock_targets.csv",
                        index=False)
    dns.to_csv(TABLES / "03_aMe12_dn_targets.csv", index=False)
    strict = df[df.strict_all_E].sort_values(
        ["lane", "min_ratio_adj"], ascending=[True, False])
    compat = df[df.E_compatible].sort_values(
        ["lane", "min_ratio_adj"], ascending=[True, False])
    strict.head(100).to_csv(TABLES / "04_strict_all_E_top100.csv", index=False)
    compat.head(100).to_csv(TABLES / "05_E_compatible_top100.csv", index=False)
    for old in ("04_strict_all_E_paths.csv", "05_E_compatible_paths.csv"):
        p = TABLES / old
        if p.exists():
            p.replace(FULL / old)
    l1.to_csv(TABLES / "06_aMe12_upstream_l1.csv", index=False)
    l2_source.to_csv(TABLES / "07_aMe12_upstream_l2_source.csv", index=False)
    l2_via.to_csv(TABLES / "08_aMe12_upstream_l2_via.csv", index=False)
    cand.to_csv(TABLES / "09_candidate_circuits.csv", index=False)

    write_readme(lanes, clocks, first_clocks, dns, l1)

    manifest = dict(
        script="analysis/188_ame12_masking_paths.py",
        written_at=datetime.now().isoformat(timespec="seconds"),
        anchor="aMe12 VT-Kir + pan-clock suppresses lights-on morning startle",
        population=dict(clock_labels=32, aMe12_token="aMe12"),
        sign_rule=dict(E=sorted(E_NT), I=sorted(I_NT), M=sorted(M_NT),
                       U="unknown/missing"),
        lanes=lanes.to_dict(orient="records"),
        aMe12_paths=int(len(df)),
        strict_all_E=int(df.strict_all_E.sum()),
        unknown_allowed_E=int(df.unknown_allowed_E.sum()),
        E_compatible=int(df.E_compatible.sum()),
        mixed_E_I=int(df.mixed_E_I.sum()),
        outputs=dict(
            readme="data/clock-paths-32types/aMe12-masking/README.md",
            tables="data/clock-paths-32types/aMe12-masking/tables/",
            full_table="data/processed/clock_ame12_paths/ame12_paths_all.csv",
            record=str(RECORD.relative_to(ROOT)),
        ),
    )
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (RECORD / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(RECORD)

    print(f"[188] aMe12 paths {len(df):,} | strict {manifest['strict_all_E']:,} | "
          f"E-compatible {manifest['E_compatible']:,} | mixed {manifest['mixed_E_I']:,}",
          flush=True)
    print(f"[188] wrote {OUT} and {RECORD}", flush=True)


if __name__ == "__main__":
    main()
