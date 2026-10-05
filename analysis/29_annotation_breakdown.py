#!/usr/bin/env python
"""29: how deeply each volume's clock population is annotated, as counts that carry their own rules.

Question
    `16`'s rosters hold one row per neuron, and a neuron's identity can come from several places at
    once: a **name** in `type`, a `Class`, a `Sub Class`, or the FAFB mapping. The article needs to
    say how much of each population is actually *named* rather than merely admitted -- and a bodyId
    count is meaningless without its basis (AGENTS.md §9), so every number published here travels
    with the exact column test that produced it.

    The two volumes come out as two different shapes, and that is the finding:

    * **BANC** -- three overlapping levels (Class 162, Sub Class 195, fine annotated 64). The name
      tier sits **strictly inside** the Class tier (`fine annotated − Class = 0`), and every neuron
      that has a name and no Sub Class is one of the three LNv names, so the depth ladder has two
      steps, not three: 64 named / 98 Class-only / 51 that only `Sub Class == 'DN3'` reaches.
    * **male-CNS** -- one inclusion chain: 52 fine typed ⊂ 204 claimed ⊂ 219. Every named neuron is
      a claim (`fine typed − claimed = 0`), so there is no residue to break down, and no `Class` or
      `Sub Class` column in its roster to residue against.

Inputs
    `data/clock_native_and_mapper/BANC_native_and_mapper.csv` (213 x 9) and
    `data/clock_native_and_mapper/MCNS_native_and_mapper.csv` (219 x 8) -- `16`, the rosters.
    `user_data/banc_clock_type_set.csv` (14 names) and `user_data/mcns_native_clock_types.csv`
        (10 names), resolved through `08.curated_ids()` -- this script restates no name list.
    `datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet` -- BANC's own index, read for the two
        coverage questions the roster cannot answer: whether any OTHER naming layer names the neurons
        BANC left accession-named, and which clock-named neurons sit outside the population.

Outputs
    `data/clock_native_and_mapper/BANC_annotation_breakdown.csv` and
    `.../MCNS_annotation_breakdown.csv` -- long format, one row per count.
    `records/<date>_<producer>-annotation-breakdown/{run_manifest.json, record.md, provenance.json}`

Bases this run does NOT restate
    The claim sets (BANC 198 / male-CNS 204) belong to `03`->`15`->`16`; the pool figures to `15`.
    `mapper_status` appears here only as the mapping axis of a combination, never as a claim number.
    No DROCAT mapper call happens in this script, so the dirty flag in provenance.json cannot move a
    count -- only `banc_v888`'s index can, and that is one of the inputs.

Usage: python analysis/29_annotation_breakdown.py [--dry-run] [--volumes BANC,MCNS]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

# 08 owns the one curation matcher this repo uses, so its module is loaded as a consumer of
# user_data/ rather than restating a name list here. Its own module-level imports reach into DROCAT.
be.use_drocat()
_SPEC08 = importlib.util.spec_from_file_location(
    "sets08", be.ANALYSIS / "08_banc_clock_sets_vs_mapped.py")
p08 = importlib.util.module_from_spec(_SPEC08)
_SPEC08.loader.exec_module(p08)
# 16 owns the code -> disposition-token vocabulary, so this script counts tokens through it rather than
# restating the names -- four since 2026-10-05, because the curator's `x` splits into `unmatched_excluded`
# and `retyped_clock`. A re-code then moves these notes with the roster, not against it.
_SPEC16 = importlib.util.spec_from_file_location(
    "roster16", be.ANALYSIS / "16_native_and_mapper_tables.py")
p16 = importlib.util.module_from_spec(_SPEC16)
_SPEC16.loader.exec_module(p16)
DISPOSITION_TOKENS = p16.disposition_tokens()

ROSTER_DIR = "data/clock_native_and_mapper"
CLOCK_CLASS = "circadian_neuron"
#: The Sub Class labels that ADMIT a name beyond the nucleus names -- the article's own formula:
#: fine annotated = fine typed + (Sub Class == LPN or APDN3).
SUB_CLASS_ADMITS = ["LPN", "APDN3"]
#: A name is *fine typed* when it is not merely inherited from its Sub Class label, i.e. the row's
#: Sub Class is not an admitting one, or the name IS that label (BANC's APDN3 rows). Deriving the
#: split from the curation plus this rule keeps the 10-name list out of code.
#: Used two ways on purpose: `match()` (anchored) asks whether a layer NAMES a neuron a clock type,
#: `contains` (unanchored) sweeps the index for clock-ish names anywhere -- the second is what
#: surfaces LN-DN1/LN-DN2, which an anchored test would miss.
NAME_LAYER_PROBE = re.compile(r"(?:DN1|DN2|DN3|LNv|LNd|LPN|APDN|CPDN|5th)")
#: Index columns carrying a cell-type name from somewhere other than BANC's own annotation.
OTHER_NAME_LAYERS = ["fafb_cell_type", "fafb_alignment_cell_type", "malecns_cell_type",
                     "hemibrain_cell_type", "Alternative Cell Type(s)"]
#: (display, token) -- `status` is free text holding comma-joined flags, so each is a substring
#: count and one neuron can carry several. TRACING_ISSUE* is the prefix family: it also counts
#: TRACING_ISSUE_2 and TRACING_ISSUE_MISSING_AXON, which is what the article wants to see.
STATUS_FLAGS = [("NOT_AN_DN", "NOT_AN_DN"), ("UNROOTED", "UNROOTED"), ("DUPLICATED", "DUPLICATED"),
                ("TRACING_ISSUE*", "TRACING_ISSUE"), ("TO_REVIEW_MATCH_AN_DN", "TO_REVIEW_MATCH_AN_DN")]
BANC_CLOCK_SUB_CLASSES = ["DN3", "APDN3", "LPN"]        # `14`'s Sub Class side of its 213

VOL = {
    "BANC": {
        "roster": f"{ROSTER_DIR}/BANC_native_and_mapper.csv",
        "out": "BANC_annotation_breakdown.csv",
        "curation": "banc_clock_type_set.csv",
        "dataset_name": "banc_v888",
        "group_col": "Sub Class",
        "rows": 213,
        # `08`'s published partition and `16`'s population, re-derived rather than trusted.
        "expect": {"rows": 213, "class": 162, "sub_class_any": 195, "sub_class_blank": 18,
                   "fine_typed": 52, "fine_annotated": 64, "a_and_c": 82, "a_minus_c": 80,
                   "c_minus_a": 51, "dn3": 133, "tiers": (64, 98, 51, 0)},
    },
    "MCNS": {
        "roster": f"{ROSTER_DIR}/MCNS_native_and_mapper.csv",
        "out": "MCNS_annotation_breakdown.csv",
        "curation": "mcns_native_clock_types.csv",
        "dataset_name": "male-cns:v1.0",
        "group_col": "fafb_clock_type",
        "rows": 219,
        "expect": {"rows": 219, "claimed": 204, "pooled": 15, "fine_typed": 52,
                   "fine_typed_and_claimed": 52, "mapped_only": 167, "multi_valued": 8},
    },
}

COLS = ["block", "label", "rule", "neurons", "pct_of_population", "n_type_names", "type_names",
        "group_labels", "mapper_named", "curator_coded", "note"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def txt(s: pd.Series) -> pd.Series:
    """Column as strings with real blanks -- the index writes None where the roster writes ''."""
    return s.fillna("").astype(str).replace({"None": "", "nan": "", "NaN": ""})


def clock_named(value: str) -> bool:
    """Does a layer's value read as a clock type NAME? Start-anchored, `auto:` prefix stripped."""
    return bool(NAME_LAYER_PROBE.match(value.replace("auto:", "")))


def counts(s: pd.Series) -> str:
    return json.dumps({str(k): int(v) for k, v in s.value_counts().items()}, sort_keys=True)


class Table:
    """Rows for one volume's breakdown CSV, each carrying the test that made it.

    `sets` records the bodyIds behind every published count, so a downstream reader (the plate in
    `30`) consumes THE SET rather than re-deriving the rule from prose -- two scripts reading the
    same sentence is how 06's note and 11's reader drifted apart (AGENTS.md §7).
    """

    def __init__(self, total: int, group_col: str):
        self.out, self.total, self.group_col, self.sets = [], total, group_col, []

    def add(self, block: str, label: str, rule: str, *, mask: pd.Series | None = None,
            neurons: int | None = None, d: pd.DataFrame | None = None, note: str = "",
            ids: list | None = None) -> int:
        n = int(mask.sum()) if mask is not None else int(neurons)
        row = {"block": block, "label": label, "rule": rule, "neurons": n,
               "pct_of_population": round(100.0 * n / self.total, 1), "n_type_names": "",
               "type_names": "", "group_labels": "", "mapper_named": "", "curator_coded": "",
               "note": note}
        if mask is not None and d is not None:
            sub = d[mask]
            names = sorted(set(txt(sub["type"])))
            row["n_type_names"] = len(names)
            row["type_names"] = ";".join(names)
            row["mapper_named"] = int((txt(sub["fafb_mapped_type"]) != "").sum())
            # "a person wrote about this neuron" -- since 2026-10-05 that is TWO columns: a type in
            # custom_annotation (an assignment, or a verified correction), or the revalidation token
            # in match_annotation. Counting either alone would understate the curation on BANC.
            row["curator_coded"] = int((txt(sub["custom_annotation"]).ne("")
                                        | txt(sub["match_annotation"]).ne("")).sum())
            if self.group_col in sub.columns:
                row["group_labels"] = ";".join(sorted(v for v in set(txt(sub[self.group_col])) if v))
            self.sets.append({"block": block, "label": label, "rule": rule, "neurons": n,
                              "body_ids": sorted(str(b) for b in sub.bodyId)})
        elif ids is not None:
            # an index-side count still names real neurons, so it publishes their ids and `30`
            # can draw them as a scene rather than a bar
            self.sets.append({"block": block, "label": label, "rule": rule, "neurons": n,
                              "body_ids": sorted(str(b) for b in ids), "source": "index"})
        else:
            # an aggregate row (a sum) has no neuron set behind it, and `30` must see that as `null`
            # rather than as "the empty set"
            self.sets.append({"block": block, "label": label, "rule": rule, "neurons": n,
                              "body_ids": None})
        self.out.append(row)
        return n

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.out, columns=COLS)


def masks_banc(d: pd.DataFrame) -> pd.DataFrame:
    sc = txt(d["Sub Class"])
    d["_class"] = txt(d["Class"]).eq(CLOCK_CLASS)
    d["_sub"] = sc.ne("")
    d["_fine_typed"] = d["_named"] & (~sc.isin(SUB_CLASS_ADMITS) | (d.type == sc))
    d["_fine_annot"] = d["_fine_typed"] | (d["_named"] & sc.isin(SUB_CLASS_ADMITS))
    d["_mapped"] = txt(d["fafb_mapped_type"]).ne("")
    return d


def masks_mcns(d: pd.DataFrame) -> pd.DataFrame:
    d["_class"] = txt(d["is_native"]).eq("true")
    d["_sub"] = txt(d["fafb_clock_type"]).ne("")
    d["_fine_typed"] = d["_named"]
    d["_fine_annot"] = d["_named"]
    d["_mapped"] = d["_sub"]
    return d


def build(vol: str, d: pd.DataFrame, cfg: dict, idx: pd.DataFrame | None
          ) -> tuple[Table, list[dict]]:
    """Every block for one volume. Returns the table and the per-name census of the curation."""
    named, by_name = p08.curated_ids(d, cfg["curation"], dataset_name=cfg["dataset_name"])
    d["_named"] = d.bodyId.isin(named)
    d = masks_banc(d) if vol == "BANC" else masks_mcns(d)
    R = Table(len(d), cfg["group_col"])
    status_census = counts(d.mapper_status)

    R.add("population", f"{vol} clock population", f"all rows of {cfg['roster']}",
          mask=pd.Series(True, index=d.index), d=d,
          note=f"{d.bodyId.nunique()} unique bodyIds; mapper_status {status_census}; "
               f"custom_annotation (a type) filled on "
               f"{int((txt(d.custom_annotation) != '').sum())}, match_annotation (a revalidation "
               f"token) on {int((txt(d.match_annotation) != '').sum())}")

    # ---- category: the counts as asked. They OVERLAP; only combination/tier are disjoint. -------
    if vol == "BANC":
        R.add("category", "class: circadian_neuron", f"Class == '{CLOCK_CLASS}'", mask=d["_class"],
              d=d, note="exact match only: `contains` also reaches BANC's Sub Class and 2 seed_01 "
                        "rows (AGENTS.md §0), and no other Class value exists for these neurons")
        for v in sorted(set(txt(d["Sub Class"])) - {""}):
            R.add("category", f"sub class: {v}", f"Sub Class == '{v}'",
                  mask=txt(d["Sub Class"]).eq(v), d=d,
                  note="Sub Class is single-valued, so its labels and the blank row sum to the "
                       f"population ({len(d)})")
        R.add("category", "sub class: (blank)", "Sub Class == ''", mask=~d["_sub"], d=d,
              note="not missing data: the three LNv names and SLP463 carry no Sub Class in BANC")
        R.add("category", "fine typed", "fine annotated AND NOT (Sub Class in "
              f"{SUB_CLASS_ADMITS} unless type == Sub Class)", mask=d["_fine_typed"], d=d,
              note="the nucleus names the article listed: l-LNv, s-LNv_a, s-LNv_b, DN1a, DN1pA, "
                   "DN1pB, LNd_a, LNd_b, LNd_c, APDN3")
        R.add("category", "fine annotated", "fine typed OR Sub Class in "
              f"{SUB_CLASS_ADMITS}", mask=d["_fine_annot"], d=d,
              note="the article's formula, gated equal to banc_clock_type_set.csv's 14 names "
                   "resolved by 08.curated_ids()")
        for v in ("claimed", "pooled", "evidence_reached", "not_mapped"):
            R.add("category", f"mapper status: {v}", f"mapper_status == '{v}'",
                  mask=d.mapper_status.eq(v), d=d, note="the mapping axis, kept separate from the "
                                                        "annotation counts above")
    else:
        R.add("category", "mapped: claimed", "mapper_status == 'claimed'",
              mask=d.mapper_status.eq("claimed"), d=d,
              note="`15`/`16`'s claim basis, carried as a denominator only, never restated")
        R.add("category", "mapped: pooled", "mapper_status == 'pooled'",
              mask=d.mapper_status.eq("pooled"), d=d,
              note="inside an involved type's pool but not adopted")
        R.add("category", "fine typed", "is_native == 'true' AND type in mcns_native_clock_types.csv",
              mask=d["_fine_typed"], d=d,
              note="male-CNS has no Class/Sub Class columns in `16`'s roster: its name tier IS its "
                   "native clock curation, so the gated equality with the curated ids is the test")
        R.add("category", "FAFB parent named", "fafb_clock_type != ''", mask=d["_mapped"], d=d,
              note="filled on the native rows only, so these are the same 52 neurons read from the "
                   "FAFB side -- not a second annotation")
        for r in by_name:
            R.add("census", f"type: {r['value']}", f"type == '{r['value']}'",
                  mask=txt(d["type"]).eq(r["value"]), d=d,
                  note=f"curated under group {r['group']!r}; FAFB parents "
                       f"{counts(d.loc[txt(d['type']).eq(r['value']), 'fafb_clock_type'])}")

    # ---- combination: exclusive cells; each neuron lands in exactly one --------------------------
    FA, CL, SB = "fine annotated", f"Class == '{CLOCK_CLASS}'", "Sub Class != ''"
    NFA, NCL, NSB = f"NOT {FA}", f"Class == ''", "Sub Class == ''"
    if vol == "BANC":
        cells = [("type + Class + Sub Class", f"{FA} AND {CL} AND {SB}",
                  d["_fine_annot"] & d["_class"] & d["_sub"]),
                 ("type + Class, no Sub Class", f"{FA} AND {CL} AND {NSB}",
                  d["_fine_annot"] & d["_class"] & ~d["_sub"]),
                 ("type + Sub Class, no Class", f"{FA} AND NOT {CL} AND {SB}",
                  d["_fine_annot"] & ~d["_class"] & d["_sub"]),
                 ("type only", f"{FA} AND NOT {CL} AND {NSB}",
                  d["_fine_annot"] & ~d["_class"] & ~d["_sub"]),
                 ("Class + Sub Class, no name", f"{CL} AND NOT {FA} AND {SB}",
                  d["_class"] & ~d["_fine_annot"] & d["_sub"]),
                 ("Class only", f"{CL} AND NOT {FA} AND {NSB}",
                  d["_class"] & ~d["_fine_annot"] & ~d["_sub"]),
                 ("Sub Class only", f"{SB} AND NOT {CL} AND NOT {FA}",
                  d["_sub"] & ~d["_class"] & ~d["_fine_annot"]),
                 ("none of the three", f"NOT {FA} AND NOT {CL} AND {NSB}",
                  ~d["_sub"] & ~d["_class"] & ~d["_fine_annot"])]
        for label, rule, m in cells:
            R.add("combination", label, rule, mask=m, d=d,
                  note="0 is a real result: it says the cell is structurally empty")
        R.add("combination", "union of the three levels", "fine annotated | Class | Sub Class",
              mask=d["_fine_annot"] | d["_class"] | d["_sub"], d=d,
              note="the population describes itself completely: no neuron sits outside all three")
    else:
        FT, CK, PO = "fine typed", "mapper_status == 'claimed'", "mapper_status == 'pooled'"
        cells = [("fine typed + claimed", f"{FT} AND {CK}",
                  d["_fine_typed"] & d.mapper_status.eq("claimed")),
                 ("fine typed + pooled", f"{FT} AND {PO}",
                  d["_fine_typed"] & d.mapper_status.eq("pooled")),
                 ("fine typed, neither claimed nor pooled", f"{FT} AND NOT ({CK} OR {PO})",
                  d["_fine_typed"] & ~d.mapper_status.isin(["claimed", "pooled"])),
                 ("claimed, no native clock name", f"{CK} AND NOT {FT}",
                  ~d["_fine_typed"] & d.mapper_status.eq("claimed")),
                 ("pooled, no native clock name", f"{PO} AND NOT {FT}",
                  ~d["_fine_typed"] & d.mapper_status.eq("pooled"))]
        for label, rule, m in cells:
            R.add("combination", label, rule, mask=m, d=d,
                  note="the article's claim lives here: 'fine typed, neither claimed nor pooled' is "
                       "0, so every named male-CNS neuron is a FAFB claim")
        R.add("combination", "union of named and claimed", "fine typed | claimed",
              mask=d["_fine_typed"] | d.mapper_status.eq("claimed"), d=d,
              note="below the population by the pooled rows: pooled neurons are mapped but not "
                   "adopted, so they are not in the claim union")

    # ---- tier: the priority order the article asked for -----------------------------------------
    if vol == "BANC":
        t1 = d["_fine_annot"]
        t2 = ~t1 & d["_class"]
        t3 = ~t1 & ~t2 & d["_sub"]
        t4 = ~t1 & ~t2 & ~t3
        for label, rule, m, why in (
                ("1: named type", FA, t1, "a BANC name rather than an accession id"),
                ("2: Class only", f"NOT {FA} AND {CL}", t2,
                 "no name, so the Class column carries the neuron"),
                ("3: Sub Class only", f"NOT {FA} AND NOT {CL} AND {SB}", t3,
                 "no name and no Class: `Sub Class == 'DN3'` is the only test that reaches these "
                 "neurons"),
                ("4: unresolvable", f"NOT {FA} AND NOT {CL} AND {NSB}", t4,
                 "must be 0, or a neuron has no annotation at all")):
            R.add("tier", label, f"type -> Class -> Sub Class, first test that fires: {rule}",
                  mask=m, d=d, note=why)
        R.add("tier", "tiers 1+2+3", "the disjoint reading of the population",
              neurons=int(t1.sum() + t2.sum() + t3.sum()),
              note=f"population is {len(d)}; the 4th tier is 0 so the three close")

    # ---- residue: X minus Y ---------------------------------------------------------------------
    if vol == "BANC":
        for a, b, m in (
                ("Class", "fine annotated", d["_class"] & ~d["_fine_annot"]),
                ("Class", "Sub Class", d["_class"] & ~d["_sub"]),
                ("Sub Class", "Class", d["_sub"] & ~d["_class"]),
                ("Sub Class", "fine annotated", d["_sub"] & ~d["_fine_annot"]),
                ("fine annotated", "Class", d["_fine_annot"] & ~d["_class"]),
                ("fine annotated", "Sub Class", d["_fine_annot"] & ~d["_sub"]),
                ("Sub Class", "Class or fine annotated", d["_sub"] & ~d["_class"] & ~d["_fine_annot"]),
                ("Class", "Sub Class or fine annotated", d["_class"] & ~d["_sub"] & ~d["_fine_annot"])):
            R.add("residue", f"{a} - {b}", f"in {a}, not in {b}", mask=m, d=d,
                  note="`fine annotated - Class` is structurally 0: the name tier is a strict "
                       "subset of the Class tier on BANC")

    # ---- coverage: what the roster itself cannot see ---------------------------------------------
    acc = ~d["_fine_annot"]
    if vol == "BANC":
        R.add("coverage", "accession id, but the mapper names a FAFB clock type",
              "NOT fine annotated AND fafb_mapped_type != ''", mask=acc & d["_mapped"], d=d,
              note="no BANC name behind these: their identity comes only from the mapping, "
                   + counts(d.loc[acc & d["_mapped"], "fafb_mapped_type"]))
        R.add("coverage", "no fine name from BANC or the mapper",
              "NOT fine annotated AND fafb_mapped_type == ''", mask=acc & ~d["_mapped"], d=d,
              note="all SMP217, all mapper_status not_mapped, each carrying the curator's "
                   "custom_annotation s-CPDN3A -- an assignment, not an annotation")
        R.add("coverage", "fine typed inside Class", f"fine typed AND Class == '{CLOCK_CLASS}'",
              mask=d["_fine_typed"] & d["_class"], d=d,
              note="equal to fine typed: the ladder is two levels deep, not three")
        # Counted off the roster's own columns, in `16`'s token order, so a re-coded neuron moves
        # these notes with the table instead of leaving the table behind.
        cur, mat = txt(d["custom_annotation"]), txt(d["match_annotation"])
        n_disp = int(mat.ne("").sum())
        # `retyped_clock` is in the vocabulary but not in DISPOSITIONS, because one curator letter (`x`)
        # splits into it and `unmatched_excluded` on what human_verified_type says.
        disp_census = " / ".join(
            f"{int((mat == t).sum())} {t.removeprefix('unmatched_').replace('_', ' ')}"
            for t in (*p16.DISPOSITIONS.values(), p16.RETYPE_TOKEN))
        _d, _c, _v, _vc, nonclock, _nc = p16.dispositions("BANC")
        n_excl = int((mat == p16.DISPOSITIONS["x"]).sum())
        n_ret = int((mat.ne("") & cur.ne("")).sum())
        R.add("coverage", "curator rejections (match_annotation)", "match_annotation != ''",
              mask=mat.ne(""), d=d,
              note=f"{n_disp} revalidation dispositions ({disp_census}); {n_ret} of them also carry "
                   "a human-verified type here, so `27` removes the other "
                   f"{n_disp - n_ret} and keeps those {n_ret} retyped -- a token settles nothing on "
                   "its own, a token beside a type settles on that type (basis `human_retyped`). "
                   f"Of the {n_excl} `unmatched_excluded`, {len(nonclock)} name a type outside §0 "
                   f"({', '.join(sorted(nonclock.values()))}) and {n_excl - len(nonclock)} name "
                   "nothing: neither settles, and the non-clock names cannot be a column of this "
                   "roster, which holds FAFB clock types")
        n_assign = int((cur.ne("") & mat.eq("")).sum())
        R.add("coverage", "curator types (custom_annotation)", "custom_annotation != ''",
              mask=cur.ne(""), d=d,
              note=f"{int(cur.ne('').sum())} rows: {n_assign} assignments with no rejection beside "
                   f"them (the SMP217 s-CPDN3A rows) + {n_ret} corrected types; a token now lives in "
                   "match_annotation, so this column holds types only")
        sub = idx.loc[idx.index.isin(set(d.bodyId))]
        acc_ids = set(d.loc[acc, "bodyId"])
        own = dict(zip(txt(d["bodyId"]), d["type"]))
        for layer in OTHER_NAME_LAYERS:
            v = txt(sub[layer])
            filled = int((v != "").sum())
            hits = [(b, x) for b, x in zip(sub.index, v) if b in acc_ids and clock_named(x)]
            auto = [x for _, x in hits if x.startswith("auto:")]
            if len(auto) != len(hits):
                raise SystemExit(
                    f"[29] BANC: {layer} carries a CURATED clock name for an accession-named "
                    f"neuron ({[x for _, x in hits if not x.startswith('auto:')]}). The claim that "
                    f"the 64 fine-annotated set is the whole of BANC's own naming is then wrong, "
                    f"and the breakdown needs a new basis -- do not fold this layer in silently.")
            detail = ("none" if not hits else "; ".join(
                f"{own.get(str(b), '?')} -> {layer} {x}" for b, x in hits[:6]))
            R.add("coverage", f"other naming layer: {layer}",
                  f"BANC index {layer} (auto: prefix stripped) names a clock type for a roster row "
                  f"that is not fine annotated", neurons=len(hits),
                  ids=[str(b) for b, _ in hits],
                  note=f"the layer is filled on {filled}/{len(sub)} of the population, so it cannot "
                       f"carry a basis. Names behind these hits: {detail}"
                       + (f" -- all {len(auto)} are hemibrain's own `auto:` propagations, and each "
                          f"disagrees with the FAFB mapper's name for the same neuron "
                          f"(SLP463 -> DN2, aMe13 -> l-CPDN3), so no accession-named neuron gains a "
                          f"curated clock name from any layer" if auto else ""))
        st = txt(sub["status"])
        flagged = [str(b) for b, k in zip(sub.index, (st != "")) if k]
        R.add("coverage", "BANC's own status flags", "index status != ''",
              neurons=len(flagged), ids=flagged,
              note="free text, one neuron can carry several: "
                   + "; ".join(f"{name} {int(st.str.contains(tok, regex=False).sum())}"
                               for name, tok in STATUS_FLAGS)
                   + " -- the volume's own doubt about its DN calls, on neurons this table counts "
                     "as annotated and claimed")
        pf = txt(sub["proofread"]).str.upper() == "FALSE"
        R.add("coverage", "BANC index proofread == FALSE", "index proofread == 'False'",
              neurons=int(pf.sum()), ids=[str(b) for b, k in zip(sub.index, pf) if k],
              note="quality of the trace, not of the annotation: a caption that reads 'annotated' "
                   "must not read 'final'")
        sweep = idx[idx.type.astype(str).str.contains(NAME_LAYER_PROBE, na=False, regex=True)]
        out = sweep[~sweep.index.isin(set(d.bodyId))]
        R.add("coverage", "clock-named in BANC, outside this population",
              "index type contains a clock token (substring) AND bodyId not in the roster",
              neurons=len(out), ids=[str(b) for b in out.index],
              note="; ".join(f"{t} {n}" for t, n in out.type.value_counts().items())
                   + " -- BANC gives them Class lateral_horn_output_neuron / orphan_neuron with "
                     "Sub Class labellum_orphan_neuron, so `14`'s basis never admits them and this "
                     "breakdown cannot see them")
    else:
        mv = txt(d["fafb_mapped_type"]).str.contains(";", regex=False)
        R.add("coverage", "two FAFB types named for one neuron", "fafb_mapped_type contains ';'",
              mask=mv, d=d,
              note="the all-valid union, not a claim count (AGENTS.md §9): "
                   + counts(d.loc[mv, "fafb_mapped_type"]))
        R.add("coverage", "settled by the curator's pick",
              "multi-valued AND custom_annotation != ''", mask=mv & txt(d["custom_annotation"]).ne(""),
              d=d, note="every multi-valued cell resolves through `16.settled_type()`; BANC's "
                        "disposition tokens live in match_annotation and never appear in this roster")
        R.add("coverage", "mapped-only neurons", "is_native == 'false'", mask=~d["_fine_typed"], d=d,
              note="named by male-CNS but outside the curated clock set -- `13`'s B-M panel; their "
                   "names are this volume's, and 29 does not judge whether they should be clock")
    return R, by_name


def gate(vol: str, d: pd.DataFrame, cfg: dict, R: Table) -> dict:
    """Re-check every published number against the roster it came from. Fail, never adjust."""
    def fail(msg: str) -> None:
        raise SystemExit(f"[29] {vol}: {msg}")

    exp = cfg["expect"]
    if len(d) != exp["rows"] or d.bodyId.nunique() != exp["rows"]:
        fail(f"expected {exp['rows']} unique bodyIds, got {len(d)} rows / {d.bodyId.nunique()} ids")
    if (txt(d.type) == "").any():
        fail("a row has no `type` value, so the priority order cannot start at type")
    if not {"fafb_mapped_type", "custom_annotation", "match_annotation", "mapper_status",
            "instance"} <= set(d.columns):
        fail("the roster lost a column this script reads by name")
    if set(txt(d.mapper_status)) - {"claimed", "pooled", "evidence_reached", "not_mapped"}:
        fail(f"unknown mapper_status {sorted(set(txt(d.mapper_status)) - {'claimed', 'pooled', 'evidence_reached', 'not_mapped'})}")

    cells = [r for r in R.out if r["block"] == "combination" and not r["label"].startswith("union")]
    if sum(r["neurons"] for r in cells) != len(d):
        fail(f"exclusive combination cells sum to {sum(r['neurons'] for r in cells)}, not {len(d)}")

    census: dict = {"rows": len(d), "unique_bodyIds": int(d.bodyId.nunique()),
                    "mapper_status": {str(k): int(v) for k, v in d.mapper_status.value_counts().items()},
                    "distinct_type_names": int(d.type.nunique())}

    if vol == "BANC":
        if (txt(d.instance) != txt(d.type)).any():
            fail("instance != type: `16` writes one row per neuron, so this roster changed shape")
        if set(txt(d["Class"])) - {CLOCK_CLASS, ""}:
            fail(f"unexpected Class values {sorted(set(txt(d['Class'])) - {CLOCK_CLASS, ''})}")
        for label, got, want in (
                ("Class", int(d["_class"].sum()), exp["class"]),
                ("Sub Class != ''", int(d["_sub"].sum()), exp["sub_class_any"]),
                ("Sub Class == ''", int((~d["_sub"]).sum()), exp["sub_class_blank"]),
                ("fine typed", int(d["_fine_typed"].sum()), exp["fine_typed"]),
                ("fine annotated", int(d["_fine_annot"].sum()), exp["fine_annotated"])):
            if got != want:
                fail(f"{label} counts {got}, expected {want}")
        if int((d["_fine_annot"] ^ d["_named"]).sum()):
            fail("the article's formula no longer equals banc_clock_type_set.csv's 14 names "
                 f"({int(d['_fine_annot'].sum())} vs {int(d['_named'].sum())}) -- re-read the "
                 "curation deliberately, do not bend either side")
        if int((d["_fine_annot"] & ~d["_class"]).sum()):
            fail("a named neuron has no Class: the name tier is no longer inside the Class tier, "
                 "so the 3-level ladder would double-count")
        for label, m, want in (("A and C (Class & DN3)", d["_class"] & txt(d["Sub Class"]).eq("DN3"),
                                exp["a_and_c"]),
                               ("A - C", d["_class"] & ~txt(d["Sub Class"]).eq("DN3"), exp["a_minus_c"]),
                               ("C - A", txt(d["Sub Class"]).eq("DN3") & ~d["_class"], exp["c_minus_a"]),
                               ("C (DN3)", txt(d["Sub Class"]).eq("DN3"), exp["dn3"])):
            if int(m.sum()) != want:
                fail(f"`08`'s published partition moved: {label} = {int(m.sum())}, record says {want}")
        tiers = {r["label"]: r["neurons"] for r in R.out if r["block"] == "tier"}
        got = tuple(tiers[k] for k in ("1: named type", "2: Class only", "3: Sub Class only",
                                       "4: unresolvable"))
        if got != exp["tiers"]:
            fail(f"tier census {got}, expected {exp['tiers']}")
        if tiers["tiers 1+2+3"] != len(d):
            fail(f"tiers sum to {tiers['tiers 1+2+3']}, not {len(d)}")
        idx = cfg["_index"]
        sel = (txt(idx["Class"]).eq(CLOCK_CLASS)
               | txt(idx["Sub Class"]).isin(BANC_CLOCK_SUB_CLASSES))
        basis = set(idx.index[sel])
        if basis != set(d.bodyId):
            fail(f"`14`'s basis no longer reproduces the roster: index {len(basis)} vs "
                 f"roster {len(d)} -- a different population is being counted")
        census.update({"class": int(d["_class"].sum()), "sub_class_any": int(d["_sub"].sum()),
                       "sub_class": {str(k): int(v) for k, v in
                                     txt(d["Sub Class"]).loc[txt(d["Sub Class"]).ne("")]
                                     .value_counts().items()},
                       "fine_typed": int(d["_fine_typed"].sum()),
                       "fine_annotated": int(d["_fine_annot"].sum()),
                       "curated_names_resolved": int(d.loc[d["_named"], "type"].nunique()),
                       "tiers": {k: v for k, v in tiers.items() if k != "tiers 1+2+3"},
                       "a_and_c": int((d["_class"] & txt(d["Sub Class"]).eq("DN3")).sum()),
                       "c_minus_a": int((txt(d["Sub Class"]).eq("DN3") & ~d["_class"]).sum())})
    else:
        if set(txt(d["is_native"])) - {"true", "false"}:
            fail(f"unexpected is_native values {sorted(set(txt(d['is_native'])))}")
        if int((d["_named"] ^ d["_class"]).sum()):
            fail("is_native no longer equals the curated male-CNS clock names -- the name tier has "
                 "two definitions and they disagree")
        for label, got, want in (
                ("claimed", int(d.mapper_status.eq("claimed").sum()), exp["claimed"]),
                ("pooled", int(d.mapper_status.eq("pooled").sum()), exp["pooled"]),
                ("fine typed", int(d["_fine_typed"].sum()), exp["fine_typed"]),
                ("fine typed and claimed",
                 int((d["_fine_typed"] & d.mapper_status.eq("claimed")).sum()),
                 exp["fine_typed_and_claimed"]),
                ("mapped-only", int((~d["_fine_typed"]).sum()), exp["mapped_only"])):
            if got != want:
                fail(f"{label} counts {got}, expected {want}")
        if int((d["_fine_typed"] & ~d.mapper_status.eq("claimed")).sum()):
            fail("a named neuron is not a claim: the chain 52 subset 204 subset 219 has broken")
        if int((d["_named"] ^ d["_mapped"]).sum()):
            fail("fafb_clock_type is no longer filled on exactly the native rows")
        mv = txt(d["fafb_mapped_type"]).str.contains(";", regex=False)
        if int(mv.sum()) != exp["multi_valued"]:
            fail(f"{int(mv.sum())} multi-valued cells, expected {exp['multi_valued']}")
        if int((mv & txt(d["custom_annotation"]).eq("")).sum()):
            fail("a multi-valued cell has no curated pick")
        if int(txt(d["match_annotation"]).ne("").sum()
               + txt(d["custom_annotation"]).isin(DISPOSITION_TOKENS).sum()):
            fail("a BANC disposition token appeared in the male-CNS roster "
                 "(match_annotation, or custom_annotation where a type belongs)")
        census.update({"fine_typed": int(d["_fine_typed"].sum()),
                       "fine_typed_and_claimed": int((d["_fine_typed"]
                                                      & d.mapper_status.eq("claimed")).sum()),
                       "mapped_only": int((~d["_fine_typed"]).sum()),
                       "multi_valued_cells": int(mv.sum()),
                       "native_type_census": {str(k): int(v) for k, v in
                                              d.loc[d["_named"], "type"].value_counts().items()},
                       "curated_names_resolved": int(d.loc[d["_named"], "type"].nunique())})
    return census


def banc_index() -> pd.DataFrame:
    i = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet")
    i["bodyId"] = i.bodyId.astype(str)
    return i.set_index("bodyId")


def record_md(vols: list[str], census: dict, tables: dict, written: dict, gates: list,
              inputs: dict) -> str:
    b, m = census.get("BANC"), census.get("MCNS")
    L = ["# 29 — annotation breakdown",
         "",
         f"- **Run**: {datetime.now():%Y-%m-%d %H:%M}, `analysis/29_annotation_breakdown.py "
         f"--volumes {','.join(vols)}`",
         "- **Question**: how much of each volume's clock population is *named*, how much is only "
         "Class / Sub Class (BANC) or only mapped (male-CNS), and how the categories overlap when "
         "one neuron sits in several at once.",
         "- **Datasets / versions**: `banc_v888` (roster and its own index), `male-cns:v1.0` "
         "(roster). No mapper call, so no claim number is produced or restated.",
         "- **Bases**: `16`'s rosters (BANC 213 rows, male-CNS 219). Name sets from "
         "`user_data/banc_clock_type_set.csv` (14 names) and "
         "`user_data/mcns_native_clock_types.csv` (10), resolved through `08.curated_ids()`.",
         "- **Parameters**: "
         f"`SUB_CLASS_ADMITS = {SUB_CLASS_ADMITS}` is the article's formula for *fine annotated*; "
         "fine typed is derived structurally from it (a curated name not merely inherited from its "
         "own Sub Class label), never as a second hand-written name list. Index columns read for "
         "coverage: `Class`, `Sub Class`, `type`, `status`, `proofread` and "
         + ", ".join(f"`{c}`" for c in OTHER_NAME_LAYERS)
         + f", probed with `{NAME_LAYER_PROBE.pattern}` — anchored for the layer test, unanchored "
           "for the outside-population sweep, which is what surfaces LN-DN1/LN-DN2. CSVs are "
           "written `lineterminator=\"\\n\"` (§5), and there is no `--stamp`: these are "
           "plain-named deliverables beside their source roster.",
         "- **Inputs by digest**: "
         + "; ".join(f"`{k}` `{v['sha256'][:12]}…`" for k, v in sorted(inputs.items())),
         "- **Gates that must pass before anything is written** (" + str(len(gates)) + "): "
         + "; ".join(g.replace("\n", " ") for g in gates),
         ""]
    for v in vols:
        t = tables[v].frame()
        L += [f"## {v}", "",
              "| block | label | neurons | rule |", "| --- | --- | --- | --- |"]
        L += [f"| {r.block} | {r.label} | {r.neurons} | `{r.rule}` |" for r in t.itertuples()]
        L += [""]
    if b:
        L += ["## Reading",
              "",
              f"- BANC's three annotation levels overlap: Class {b['class']}, Sub Class "
              f"{b['sub_class_any']} across {len(b['sub_class'])} labels ({b['sub_class']['DN3']} of "
              f"them DN3), fine annotated {b['fine_annotated']}. Only the `combination` and `tier` "
              "blocks are disjoint.",
              "- **The ladder is two steps, not three.** `fine annotated − Class = 0`: all 64 named "
              "neurons also carry `circadian_neuron`, so 64 named / 98 Class-only / 51 "
              "Sub-Class-only closes the 213 with no residue.",
              "- The 51 are the s-CPDN3 block BANC's Class column never reaches (CB1011/CB1338/"
              "CB1770/CB1791/CB3252/SMP217/SMP229) -- `08`'s C − A, reproduced.",
              "- 143 of the 149 neurons BANC leaves accession-named are named by the FAFB mapping "
              "(s-CPDN3A-E 125, DN1pC-E 14, l-CPDN3 2, DN2 2), and 6 (all SMP217) have no fine name "
              "from either source. No other BANC naming layer offers a *curated* clock name to any "
              "of them -- the only two hits are hemibrain's `auto:` propagations (auto:DN1pA on "
              "SLP463, auto:LNd on aMe13), and both disagree with the mapper's own name.",
              "- BANC's own index flags 6 of the 213 `NOT_AN_DN`, 6 `UNROOTED`, 25 not proofread -- "
              "quality of the trace, not of the annotation, and reported as coverage.",
              "- `DN1-l` (2) and `LN-DN1`/`LN-DN2` (1/5) are clock-named in BANC but outside the "
              "population entirely, so a breakdown from this roster cannot see them.",
              ""]
    if m:
        L += ["## Reading (male-CNS)",
              "",
              f"- One inclusion chain: {m['fine_typed']} fine typed ⊂ {m['mapper_status']['claimed']}"
              f" claimed ⊂ {m['rows']} population. `fine typed − claimed = 0`, gated.",
              "- Its roster has no Class/Sub Class columns, so the 3-level shape is BANC-only; the "
              "male-CNS half is a 2-set census plus the per-name census of the 10 curated names.",
              f"- {m['multi_valued_cells']} neurons are named by two FAFB types and all "
              f"{m['multi_valued_cells']} carry the curator's pick, so nothing here depends on "
              "reading a `;` cell's first token (AGENTS.md §9).",
              ""]
    L += ["## Decisions",
          "- The formula *fine annotated = fine typed + Sub Class ∈ {LPN, APDN3}* is implemented "
          "structurally (a name not merely inherited from its Sub Class label) and then gated equal "
          "to the curated 14 names, so a curation edit surfaces instead of drifting.",
          "- `Sub Class == ''` is published as its own label (18 neurons) rather than dropped: the "
          "labels must sum to the population for the census to be checkable.",
          "- BANC's other naming layers, `status` and `proofread` are coverage, not annotation; a "
          "partly filled layer (malecns_cell_type on 80/213) can never carry a basis.",
          "- The basis is `16`'s 213-row roster, not `27`'s 196. Measured on the 196 the same tests "
          "read Class 149, DN3 117, fine annotated 63, LPN 6, and DN1p/APDN3/LNd/DN1a/blank "
          "unchanged -- if the article later quotes a validated-basis breakdown, that is a second "
          "run with its own basis named.",
          "", "## Next",
          "- Nothing is owed here: the counts are reproducible from the committed rosters, and "
          "`run_manifest.json` holds the gate values.",
          "- If a figure wants one number for \"BANC names its clock neurons\", it is 64 of 213 "
          "(30.0%) -- or 207 of 213 once the mapper's names are allowed to count as identity.",
          f"- Files: {', '.join(w['path'] for w in written.values())}.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="gate and print, write nothing")
    ap.add_argument("--volumes", default="BANC,MCNS")
    args = ap.parse_args()
    be.use_drocat()
    vols = [v.strip().upper() for v in args.volumes.split(",") if v.strip()]
    for v in vols:
        if v not in VOL:
            raise SystemExit(f"[29] unknown volume {v!r}; choose from {sorted(VOL)}")
    print(f"[29] volumes {vols} | populations from `16` | name sets from user_data via 08")

    idx = banc_index() if "BANC" in vols else None
    if idx is not None:
        print(f"[29] read banc_v888 index: {len(idx)} neurons")
    tables, census, inputs, names = {}, {}, {}, {}
    for v in vols:
        cfg = VOL[v]
        src = be.PROJECT / cfg["roster"]
        inputs[cfg["roster"]] = {"sha256": sha256(src), "rows": cfg["rows"]}
        d = pd.read_csv(src, dtype=str, keep_default_na=False)
        d["bodyId"] = d.bodyId.astype(str)
        cfg["_index"] = idx
        R, by_name = build(v, d, cfg, idx)
        t = R.frame()
        census[v] = gate(v, d, cfg, R)
        names[v] = [{k: r[k] for k in ("column", "value", "group", "neurons")} for r in by_name]
        tables[v] = R
        print(f"[29] {v}: {len(t)} count rows | blocks "
              f"{json.dumps({str(k): int(x) for k, x in t.block.value_counts().items()})}")
        print(f"[29] {v} gates passed: {json.dumps(census[v], sort_keys=True)}")
        for r in t.itertuples():
            print(f"     {r.block:<11} {r.label:<52} {r.neurons:>4}")

    if args.dry_run:
        print("[29] --dry-run: nothing written")
        return 0

    written = {}
    for v, R in tables.items():
        dest = be.PROJECT / ROSTER_DIR / VOL[v]["out"]
        moved = be.archive_superseded(dest) if dest.is_file() else None
        R.frame().to_csv(dest, index=False, lineterminator="\n")
        after = sha256(be.PROJECT / VOL[v]["roster"])
        if after != inputs[VOL[v]["roster"]]["sha256"]:
            raise SystemExit(f"[29] {VOL[v]['roster']} changed under this run -- refusing to "
                             f"certify a population this run edited")
        written[v] = {"path": str(dest.relative_to(be.PROJECT)), "rows": len(R.frame()),
                      "columns": COLS, "bytes": dest.stat().st_size, "sha256": sha256(dest),
                      "superseded_to": (str(moved.relative_to(be.PROJECT)) if moved else None),
                      "roster_after": after}
        if moved:
            print(f"[29] previous {dest.name} -> {moved.relative_to(be.PROJECT)}")
        print(f"[29] {written[v]['rows']} rows -> {dest.relative_to(be.PROJECT)}")

    sets_path = be.PROCESSED / f"{be.PRODUCER}-annotation_breakdown_sets.json"
    sets_path.parent.mkdir(parents=True, exist_ok=True)
    sets_doc = {"written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "population": {v: VOL[v]["rows"] for v in tables},
                "volumes": {v: R.sets for v, R in tables.items()}}
    sets_path.write_text(json.dumps(sets_doc, indent=1) + "\n", encoding="utf-8")
    print(f"[29] {sum(len(R.sets) for R in tables.values())} neuron sets -> "
          f"{sets_path.relative_to(be.PROJECT)} ({sets_path.stat().st_size} B)")

    record = be.new_record(f"{be.PRODUCER}-annotation-breakdown")
    man = {
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "command": f"python analysis/29_annotation_breakdown.py --volumes {','.join(vols)}",
        "outputs": written,
        "inputs": inputs,
        "index_read": {"path": "datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet",
                       "neurons": (int(len(idx)) if idx is not None else None),
                       "columns_used": ["Class", "Sub Class", "type", "status", "proofread"]
                       + OTHER_NAME_LAYERS},
        "census": census,
        "sets_sidecar": {"path": str(sets_path.relative_to(be.PROJECT)),
                         "entries": {v: len(R.sets) for v, R in tables.items()},
                         "bytes": sets_path.stat().st_size, "sha256": sha256(sets_path),
                         "why": "`30`'s plate reads THE SET behind each published count from here "
                                "rather than re-deriving the rule; a second reader of the same "
                                "prose is how 06's note and 11's reader drifted apart (AGENTS.md §7)"},
        "curated_names_resolved": names,
        "gates": [
            "roster rows == unique bodyIds == the published population (213 BANC / 219 male-CNS)",
            "BANC: the article's fine-annotated formula == banc_clock_type_set.csv's 14 names via "
            "08.curated_ids() (64 == 64), XOR-tested so neither side can drift alone",
            "BANC: fine annotated − Class == 0, so the name tier is a strict subset of Class",
            "BANC: the 8 exclusive combination cells sum to exactly 213 with "
            "'none of the three' == 0",
            "BANC: 08's published partition reproduced (Class 162, DN3 133, A∩C 82, A−C 80, C−A 51)",
            "BANC: Class ∪ Sub Class {DN3, APDN3, LPN} over the index == the roster's 213 bodyIds",
            "BANC: the only clock names any OTHER index layer offers for an accession-named row are "
            "hemibrain's 2 `auto:` propagations; a curated one in any layer refuses the run",
            "male-CNS: fine typed − claimed == 0, and fafb_clock_type filled on exactly the 52",
            "male-CNS: every multi-valued fafb_mapped_type cell carries a curated pick",
            "roster digests re-checked after writing, so a breakdown cannot certify a population it "
            "silently edited",
        ],
        "limits": [
            "these counts are ANNOTATION depth, not adoption: mapper_status stays `15`/`16`'s basis "
            "and no claim number is restated",
            "the `category` rows overlap by design (a neuron can be counted under Class, a Sub Class "
            "label and fine annotated at once); only `combination` and `tier` are disjoint, and "
            "every row carries the column test that made it",
            "BANC's `Sub Class == ''` (18) is a value in the census, not missing data",
            "coverage rows read BANC's index by bodyId, so they are `banc_v888`'s columns, not "
            "`16`'s roster; a partly filled layer is reported as fill, never as a basis",
            "there is no male-CNS coverage equivalent: its roster carries no Class/Sub Class column, "
            "and the 167 mapped-only neurons' own names are not judged here",
            "the basis is `16`'s 213, not `27`'s 196; on the validated population these tests read "
            "149 / 117 / 63 / LPN 6 with DN1p, APDN3, LNd, DN1a and the blank unchanged",
            "no DROCAT pipeline module ran here: the counts come from `16`'s committed rosters, "
            "user_data/ and one parquet read of `banc_v888`'s index, so the dirty flag in "
            "provenance.json records the tree this script sat on, not a module behind a number",
        ],
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(
        record_md(vols, census, tables, written, man["gates"], inputs), encoding="utf-8")
    be.write_provenance(record)
    print(f"[29] record -> {record.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
