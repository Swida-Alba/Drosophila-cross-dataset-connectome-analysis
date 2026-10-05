#!/usr/bin/env python
"""31: the annotation tiers of both volumes -- admission columns, admission partition, granularity.

Question
    `29` counted each annotation level separately and published the overlaps. The article's reading
    of the same roster is a tier ladder, and it is a different ladder in each volume.

    * **male-CNS** -- three tiers partition 219: **52 typed** (its own curated clock names),
      **152 map-claimed** (adopted by a FAFB clock flow, no native name), **15 map-reached** (in an
      involved type's pool, not adopted). The 52 are all inside the 204 claims, so the ladder never
      has to say "both".
    * **BANC** -- two partitions of the same 213, on two different axes:
      - `admission`: 82 `Class AND Sub Class 'DN3'`, 80 `Class, not DN3`, 51 `DN3, no Class`, 0
        neither. Sums to 213 because `14`'s basis is Class ∪ DN3 ∪ APDN3 ∪ LPN and every APDN3/LPN
        row also carries the Class.
      - `granularity`: 66 annotated, 14 coarse DN1p, 127 coarse DN3, 6 unmapped.

    Two of those numbers depend on a stated choice, and the rule column says which:
    **66 is not `29`'s 64** -- it is the curated 14 names (64) plus the 2 `SLP463` neurons the FAFB
    mapper calls `DN2`, so it mixes an annotation with a mapping result deliberately; and **127 is
    133 minus the 6 unmapped** `SMP217`, which are lifted into their own tier.

    It also answers a question the roster cannot: do the 5 `Sub Class == 'APDN3'` neurons no flow
    adopts (LMTe01 x4, LTe71 x1) have bodyId-level evidence? `witness_declined` reads `15`'s pair
    rows to show that the all-valid union names all 5 while `claimed_body_ids` names none -- which is
    exactly what `16`'s `evidence_reached` means. On the tier ladder they land in **annotated**, not
    coarse: `user_data/banc_clock_type_set.csv` counts `LMTe01`/`LTe71` as clock names, so their fine
    identity comes from BANC's own curation and the decline is on the claim axis only.

Inputs
    `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv` (`16`) -- the rosters.
    `user_data/banc_clock_type_set.csv` / `mcns_native_clock_types.csv` through `08.curated_ids()`.
    `data/clock_mapped/fafb_clock_to_banc_v888.csv` (`15`) -- witness only. Its id cells are
        `;`-joined while `01`'s own export writes Python set literals: a comma split on `15` returns
        1 id where there are 4, which is how this run's first probe misread the LMTe01 pair.

Outputs
    `data/clock_native_and_mapper/{BANC,MCNS}_annotation_tiers.csv` -- one row per count.
    `data/processed/<producer>-annotation_tier_sets.json` -- the bodyIds behind each count, so a
        later plate consumes the set rather than re-deriving the rule (`30` reads `29`'s sidecar).
    `records/<date>_<producer>-annotation-tiers/{record.md, run_manifest.json, provenance.json}`

Usage: python analysis/31_annotation_tiers.py [--dry-run] [--volumes BANC,MCNS]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

be.use_drocat()
_spec = importlib.util.spec_from_file_location("sets08",
                                               be.ANALYSIS / "08_banc_clock_sets_vs_mapped.py")
_p08 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p08)

ROSTER_DIR = "data/clock_native_and_mapper"
CLOCK_CLASS = "circadian_neuron"
DN3, DN1P, APDN3 = "DN3", "DN1p", "APDN3"
PAIR_TABLE = "data/clock_mapped/fafb_clock_to_banc_v888.csv"
DECLINED_TYPES = ["LMTe01", "LTe71"]
COLS = ["tier", "label", "rule", "neurons", "pct_of_population", "n_type_names", "type_names",
        "fafb_names", "mapper_named", "curator_coded", "note"]

VOL = {
    "BANC": {"roster": f"{ROSTER_DIR}/BANC_native_and_mapper.csv",
             "out": "BANC_annotation_tiers.csv", "curation": "banc_clock_type_set.csv",
             "dataset_name": "banc_v888", "rows": 213},
    "MCNS": {"roster": f"{ROSTER_DIR}/MCNS_native_and_mapper.csv",
             "out": "MCNS_annotation_tiers.csv", "curation": "mcns_native_clock_types.csv",
             "dataset_name": "male-cns:v1.0", "rows": 219},
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def txt(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).replace({"None": "", "nan": "", "NaN": ""})


def census(s: pd.Series) -> str:
    return ";".join(f"{k} {v}" for k, v in sorted(s.value_counts().items()))


def ids_of(cell: str) -> set:
    """Accept `15`'s ';'-joined cells and `01`'s Python set literals alike."""
    return {x.strip().strip("'\"{} ") for x in str(cell).replace(",", ";").split(";") if x.strip()}


class Rows:
    """Rows for one volume's tier CSV.

    `group` names a partition: rows sharing one must be disjoint and sum to the population. BANC
    carries two groups on two axes (`admission`, `granularity`), male-CNS one (`tiers`). Rows with no
    group -- the overlapping `t0` admission counts, the pooled subset of the pooled tier -- are
    published beside them and never summed: a gate that counted those would either fail on correct
    data or be weakened until it passed.
    """

    def __init__(self, total: int):
        self.out, self.total, self.sets = [], total, []

    def add(self, tier: str, label: str, rule: str, mask: pd.Series, d: pd.DataFrame,
            note: str = "", group: str | None = None) -> int:
        sub = d[mask]
        n = int(mask.sum())
        names = sorted(set(txt(sub["type"])))
        mapped = txt(sub["fafb_mapped_type"])
        self.out.append({"tier": tier, "label": label, "rule": rule, "neurons": n,
                         "pct_of_population": round(100.0 * n / self.total, 1),
                         "n_type_names": len(names), "type_names": ";".join(names),
                         "fafb_names": census(mapped.loc[mapped.ne("")]),
                         "mapper_named": int((mapped != "").sum()),
                         # either column a person wrote in: a type, or since 2026-10-05 the
                         # revalidation token that lives beside it
                         "curator_coded": int((txt(sub["custom_annotation"]).ne("")
                                               | txt(sub["match_annotation"]).ne("")).sum()),
                         "note": note, "_group": group})
        self.sets.append({"tier": tier, "label": label, "rule": rule, "neurons": n,
                          "partition": group, "body_ids": sorted(str(b) for b in sub.bodyId)})
        return n


def build_banc(d: pd.DataFrame, cfg: dict, R: Rows) -> dict:
    named, _ = _p08.curated_ids(d, cfg["curation"], dataset_name=cfg["dataset_name"])
    d["_named"] = d.bodyId.isin(named)
    A = txt(d["Class"]).eq(CLOCK_CLASS)
    C = txt(d["Sub Class"]).eq(DN3)
    P = txt(d["Sub Class"]).eq(DN1P)
    unmapped = txt(d["fafb_mapped_type"]).eq("")
    dn2 = txt(d["fafb_mapped_type"]).eq("DN2")
    annotated = d["_named"] | dn2
    # counted here rather than asserted in prose: `29`'s note learned this the same week
    rejected = txt(d["match_annotation"]).ne("")
    corrected = rejected & txt(d["custom_annotation"]).ne("")

    R.add("t0", f"Class == '{CLOCK_CLASS}'", f"Class == '{CLOCK_CLASS}'", A, d,
          note="an admission column, not a partition: it overlaps Sub Class 'DN3' on 82 neurons")
    R.add("t0", f"Sub Class == '{DN3}'", f"Sub Class == '{DN3}'", C, d,
          note="exact match; `contains('DN3')` returns 145 by sweeping in APDN3 (AGENTS.md §0)")
    R.add("t0", f"Sub Class == '{DN1P}'", f"Sub Class == '{DN1P}'", P, d,
          note="inside Class on every row, so it adds no admission; split further in t2")
    R.add("t0", "union of the two admission columns",
          f"Class == '{CLOCK_CLASS}' OR Sub Class == '{DN3}'", A | C, d,
          note=f"== the {len(d)}-row roster: every APDN3/LPN row also carries the Class, so `14`'s "
               "four-column union and this two-column one are the same set")

    R.add("t1", "Class AND Sub Class 'DN3'", f"Class == '{CLOCK_CLASS}' AND Sub Class == '{DN3}'",
          A & C, d, group="admission", note="`08`'s A ∩ C")
    R.add("t1", "Class, not 'DN3'", f"Class == '{CLOCK_CLASS}' AND Sub Class != '{DN3}'", A & ~C, d,
          group="admission", note="`08`'s A − C: the LNv / DN1 / LNd / LPN / APDN3 side")
    R.add("t1", "'DN3', no Class", f"Sub Class == '{DN3}' AND Class != '{CLOCK_CLASS}'", C & ~A, d,
          group="admission", note="`08`'s C − A: the s-CPDN3 block the Class column never reaches. "
                                  "Measured: all 51 have an empty Class, so `!= 'circadian_neuron'` "
                                  "and `== ''` are the same set on this roster")
    R.add("t1", "neither", f"Class != '{CLOCK_CLASS}' AND Sub Class != '{DN3}'", ~A & ~C, d,
          group="admission", note="0 rows: the two columns cover the population between them "
                                  "(the roster's only Class values are 'circadian_neuron' and blank)")

    R.add("t2", "annotated (64 named + 2 DN2)",
          "type in banc_clock_type_set.csv (14 names) OR fafb_mapped_type == 'DN2'", annotated, d,
          group="granularity",
          note="MIXES two sources on purpose: 64 are BANC's own names, 2 are SLP463 typed by the "
               "FAFB mapper. `29`'s annotation-only figure is 64; the difference is exactly those 2. "
               "Inside the 64 sit the 5 declined APDN3-subclass neurons (LMTe01 x4, LTe71 x1): the "
               f"curation counts those accession names as clock types, so they land here and NOT in "
               f"coarse DN3. {int((annotated & rejected).sum())} rows also carry a revalidation token "
               f"in match_annotation, {int((annotated & corrected).sum())} of them corrected by eye to "
               "a type the mapper did not claim")
    R.add("t2", "coarse DN1p (no DN1pA/B name)",
          f"Sub Class == '{DN1P}' AND NOT annotated", P & ~annotated, d, group="granularity",
          note="SMP530/SMP537/SMP539/SMP532a/SMP532b: BANC's own names stop at DN1pA/B, so the "
               "DN1pC/D/E identity comes only from fafb_mapped_type")
    R.add("t2", "coarse DN3 (mapped, not unmapped)",
          f"Sub Class == '{DN3}' AND NOT annotated AND fafb_mapped_type != ''",
          C & ~annotated & ~unmapped, d, group="granularity",
          note=f"133 'DN3' minus the {int((C & unmapped).sum())} unmapped = 127: the s-CPDN3 A-E "
               "block plus aMe13 (l-CPDN3). 'Coarse' means the identity arrives as a FAFB letter. "
               f"{int((C & ~annotated & ~unmapped & rejected).sum())} rows here carry a revalidation "
               f"token, {int((C & ~annotated & ~unmapped & corrected).sum())} of them corrected by eye")
    R.add("t2", "unmapped (SMP217)", f"Sub Class == '{DN3}' AND fafb_mapped_type == ''", C & unmapped,
          d, group="granularity",
          note="the only neurons with no fine identity from either source; each carries the "
               "curator's custom_annotation s-CPDN3A, an assignment rather than an annotation")
    return {"named": int(d["_named"].sum()), "annotated": int(annotated.sum()),
            "dn2_extra": int((annotated & ~d["_named"]).sum()),
            "unmapped_dn3": int((C & unmapped).sum()), "dn3": int(C.sum()),
            "rejected": int(rejected.sum()), "corrected": int(corrected.sum()),
            "rejected_in_annotated": int((annotated & rejected).sum()),
            "rejected_in_coarse_dn3": int((C & ~annotated & ~unmapped & rejected).sum())}


def build_mcns(d: pd.DataFrame, cfg: dict, R: Rows) -> dict:
    named, _ = _p08.curated_ids(d, cfg["curation"], dataset_name=cfg["dataset_name"])
    typed = txt(d["is_native"]).eq("true")
    claimed = d.mapper_status.eq("claimed")
    pooled = d.mapper_status.eq("pooled")
    multi = pooled & txt(d["fafb_mapped_type"]).str.contains(";", regex=False)

    R.add("t1", "typed (native clock name)", "is_native == 'true'", typed, d, group="tiers",
          note="male-CNS has no Class/Sub Class columns in `16`'s roster, so its name tier IS its "
               "native clock curation. Gated equal to the bodyIds `08.curated_ids()` resolves from "
               "user_data/mcns_native_clock_types.csv, so the rule and the curation cannot drift")
    R.add("t2", "map-claimed (no native name)",
          "mapper_status == 'claimed' AND is_native != 'true'", claimed & ~typed, d,
          group="tiers", note="adopted by a FAFB clock flow beyond the conventional nuclei -- "
                              "`13`'s B − M")
    R.add("t3", "map-reached (pool, not adopted)", "mapper_status == 'pooled'", pooled, d,
          group="tiers",
          note="in an involved type's pool and not adopted; all 15 are mapped-only, so this tier "
               "adds no named neuron. §9's '30 out-map members of in-map types' is the SOURCE side "
               "and is a different number")
    R.add("t3", "map-reached, named by two FAFB types",
          "mapper_status == 'pooled' AND fafb_mapped_type contains ';'", multi, d,
          note="a NESTED count, not a fourth tier: this row sits inside the 15 above. `105297` "
               "(SMP227) is the one pooled neuron whose cell names three letters, settled by the "
               "curator's pick in custom_annotation")
    return {"typed": int(typed.sum()), "claimed_only": int((claimed & ~typed).sum()),
            "pooled": int(pooled.sum()), "typed_not_claimed": int((typed & ~claimed).sum()),
            "typed_pooled": int((typed & pooled).sum()), "pooled_multi": int(multi.sum()),
            "curated": len(named), "typed_eq_curated": set(d.loc[typed, "bodyId"]) == set(named)}


def witness_declined(d: pd.DataFrame, annotated_ids: set) -> dict:
    """`15`'s pair rows for the 5 declined APDN3-subclass neurons, and where `31`'s ladder puts them."""
    t = pd.read_csv(be.PROJECT / PAIR_TABLE, dtype=str, keep_default_na=False)
    sel = txt(d["Sub Class"]).eq(APDN3) & ~txt(d["type"]).eq(APDN3)
    five = set(d.loc[sel, "bodyId"])
    pairs = {}
    for _, r in t[t.target_type.isin(DECLINED_TYPES + [APDN3])].iterrows():
        valid, claimed = ids_of(r.valid_target_body_ids), ids_of(r.claimed_body_ids)
        pairs[f"{r.source_type}->{r.target_type}"] = {
            "valid_target_neurons": len(valid), "claimed_neurons": len(claimed),
            "valid_of_the_5": sorted(valid & five), "claimed_of_the_5": sorted(claimed & five),
            "pair_derivation": r.get("pair_derivation", "")}
    return {"n": len(five), "ids": sorted(five),
            "types": sorted(set(txt(d.loc[d.bodyId.isin(five), "type"]))),
            "mapper_status": sorted(set(txt(d.loc[d.bodyId.isin(five), "mapper_status"]))),
            "fafb_mapped_type": sorted(set(txt(d.loc[d.bodyId.isin(five), "fafb_mapped_type"]))),
            "sub_class": sorted(set(txt(d.loc[d.bodyId.isin(five), "Sub Class"]))),
            "named_by_banc_curation": len(five & annotated_ids),
            "tier": ("t2 'annotated (64 named + 2 DN2)' -- all 5, because the curation counts "
                     "LMTe01/LTe71 as clock names"
                     if five <= annotated_ids else "not the annotated tier"),
            "pairs": pairs}


def gate(vol: str, d: pd.DataFrame, R: Rows, extra: dict) -> dict:
    def fail(msg: str) -> None:
        raise SystemExit(f"[31] {vol}: {msg}")

    rows = {(r["tier"], r["label"]): int(r["neurons"]) for r in R.out}
    if len(d) != VOL[vol]["rows"] or d.bodyId.nunique() != len(d):
        fail(f"expected {VOL[vol]['rows']} unique rows, got {len(d)} / {d.bodyId.nunique()} ids")
    if len(rows) != len(R.out):
        fail("two counts share a (tier,label) key -- a reader could not tell them apart")
    groups: dict[str, list[dict]] = {}
    for r in R.sets:
        if r["partition"]:
            groups.setdefault(r["partition"], []).append(r)
    for g, members in sorted(groups.items()):
        got = sum(len(m["body_ids"]) for m in members)
        if got != len(d):
            fail(f"partition {g!r} sums to {got}, not {len(d)} -- a row is missing, doubled, or "
                 "not labelled into the group")
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                shared = set(a["body_ids"]) & set(b["body_ids"])
                if shared:
                    fail(f"partition {g!r}: {a['label']!r} and {b['label']!r} share "
                         f"{len(shared)} neurons")
        covered = set().union(*[set(m["body_ids"]) for m in members])
        if covered != set(d.bodyId):
            fail(f"partition {g!r} covers {len(covered)} neurons, not {len(d)}")
    print(f"[31] {vol}: partitions checked "
          + json.dumps({g: [m["neurons"] for m in ms] for g, ms in sorted(groups.items())}))

    if vol == "BANC":
        for what, got, want in (("Class", rows[("t0", f"Class == '{CLOCK_CLASS}'")], 162),
                                ("DN3", rows[("t0", f"Sub Class == '{DN3}'")], 133),
                                ("A∩C", rows[("t1", "Class AND Sub Class 'DN3'")], 82),
                                ("A−C", rows[("t1", "Class, not 'DN3'")], 80),
                                ("C−A", rows[("t1", "'DN3', no Class")], 51),
                                ("named", extra["named"], 64),
                                ("annotated", extra["annotated"], 66)):
            if got != want:
                fail(f"{what} = {got}, expected {want}")
        if extra["annotated"] != extra["named"] + extra["dn2_extra"]:
            fail("annotated != named + DN2 extras, so the 64/66 difference is not the 2 SLP463 rows")
        if rows[("t1", "neither")] != 0:
            fail("the two admission columns no longer cover the population")
        if rows[("t2", "coarse DN3 (mapped, not unmapped)")] + \
                rows[("t2", "unmapped (SMP217)")] != extra["dn3"]:
            fail("coarse DN3 + unmapped != Sub Class 'DN3'")
    else:
        for what, got, want in (("typed", extra["typed"], 52),
                                ("map-claimed", extra["claimed_only"], 152),
                                ("map-reached", extra["pooled"], 15)):
            if got != want:
                fail(f"{what} = {got}, expected {want}")
        if extra["typed_not_claimed"] or extra["typed_pooled"]:
            fail(f"typed is not inside the claims: {extra['typed_not_claimed']} not claimed, "
                 f"{extra['typed_pooled']} pooled")
        if not extra["typed_eq_curated"]:
            fail(f"the typed tier is not the curated name set ({extra['curated']} ids from "
                 "user_data/mcns_native_clock_types.csv) -- the ladder's top rung changed basis")
    return {"counts": {f"{k[0]}|{k[1]}": v for k, v in rows.items()},
            "partitions": {g: [m["neurons"] for m in ms] for g, ms in sorted(groups.items())},
            **extra}


def record_md(vols, census, out, written, declined, side) -> str:
    L = ["# 31 — annotation tiers",
         "",
         f"- **Run**: {datetime.now():%Y-%m-%d %H:%M}, `analysis/31_annotation_tiers.py --volumes "
         f"{','.join(vols)}`",
         "- **Question**: put both rosters on tier ladders -- the admission columns, the disjoint "
         "admission partition, and the granularity partition -- and check the requested numbers "
         "against the data before publishing them.",
         "- **Datasets / versions**: `banc_v888`, `male-cns:v1.0` (rosters from `16`); `15`'s pair "
         "table read only as a witness. No mapper call, so no claim number moves.",
         "- **Provenance**: `provenance.json` carries `drocat_dirty: true`, but no DROCAT code path "
         "ran -- three `pd.read_csv`: `16`'s two committed rosters and `15`'s committed pair table. "
         "The flag therefore certifies nothing about these numbers; the input digests in the "
         "manifest are the reproducibility contract.",
         "- **Outputs**: " + "; ".join(f"`{w['path']}` `{w['sha256'][:12]}…` ({w['rows']} rows)"
                                       for w in written.values())
         + f"; tier sets `{side.relative_to(be.PROJECT)}`",
         ""]
    for v in vols:
        L += [f"## {v}", "", "| tier | label | neurons | % | rule |", "| --- | --- | --- | --- | --- |"]
        L += [f"| {r['tier']} | {r['label']} | {r['neurons']} | {r['pct_of_population']} | "
              f"`{r['rule']}` |" for r in out[v].out]
        L += [""]
    if declined:
        pairs = json.dumps(declined["pairs"], sort_keys=True)
        L += ["## The 5 declined `Sub Class == 'APDN3'` neurons",
              "",
              f"- Who: {declined['n']} neurons, types {declined['types']}, all "
              f"`mapper_status == {declined['mapper_status']}` with "
              f"`fafb_mapped_type == {declined['fafb_mapped_type']}`.",
              "- **BodyId-level granularity: yes, on the expansion side.** Each has exactly one row "
              "in the `family`/`curated` cell's `expansion/target_matches.csv` — its own "
              "`target_type`, `primary_source_type` APDN3, `primary_in_branch True`, per-neuron "
              "`primary_jaccard` (0.238–0.343) and `primary_rank_union` (positive on 2 of 5), a "
              "`backward_topN_union` naming up to four rival FAFB APDN3 sources with their ranks, "
              "`n_scanned` 137,871, and morphology similarity on 4 of 5 (LTe71 has none).",
              "- **What is missing is an adjudication, not a resolution.** 0 rows in "
              "`validation/validation_results.csv` (223 adjudicated) and 0 in "
              "`validation/pool_categories.csv` (198 pool targets); not among the curator's 77 "
              "`unmatched` targets. They appear 23 times in `validation/examinees.csv` as "
              "`ahead_target_bodyId` — rival ahead of other candidates, never a candidate with a "
              "verdict.",
              f"- `15`'s pair rows explain `16` directly: {pairs}. So the all-valid union names all "
              "five and no adopted flow claims any — which is what `evidence_reached` means. The "
              "`APDN3→APDN3` pair carries the 7 adopted ones.",
              f"- **Where this run's ladder puts them**: {declined['tier']} "
              f"({declined['named_by_banc_curation']}/5 of the curated name set). Their fine "
              "identity is BANC's own curation, not the mapping, so they are not coarse — the "
              "decline is on the claim axis, not the annotation axis.",
              ""]
    L += ["## Numbers checked against the request",
          "- BANC t0/t1: 162, 133, 82, 80, 51 all reproduce; `neither` is 0, so the two admission "
          "columns cover the 213 between them.",
          "- BANC granularity: 66 / 14 / 127 / 6 sums to 213 and is pairwise disjoint, **but** 127 "
          "is `Sub Class == 'DN3'` (133) minus the 6 unmapped, and 66 is the curated 64 plus the 2 "
          "`SLP463` rows the mapper calls DN2. Both choices are in the rule column, and `29`'s "
          "annotation-only 64 stays published beside them.",
          "- male-CNS: 52 / 152 / 15 sums to 219, disjoint, and the 52 are all inside the 204 "
          "claims. One of the 15 pooled rows (`105297`) names three FAFB letters at once.", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--volumes", default="BANC,MCNS")
    args = ap.parse_args()
    vols = [v.strip().upper() for v in args.volumes.split(",") if v.strip()]
    for v in vols:
        if v not in VOL:
            raise SystemExit(f"[31] unknown volume {v!r}; choose from {sorted(VOL)}")
    print(f"[31] volumes {vols} | rosters from `16` | name sets from user_data via 08")

    out, census, inputs, declined = {}, {}, {}, {}
    for v in vols:
        cfg = VOL[v]
        src = be.PROJECT / cfg["roster"]
        inputs[cfg["roster"]] = {"sha256": sha256(src), "rows": cfg["rows"]}
        d = pd.read_csv(src, dtype=str, keep_default_na=False)
        d["bodyId"] = d.bodyId.astype(str)
        R = Rows(len(d))
        extra = build_banc(d, cfg, R) if v == "BANC" else build_mcns(d, cfg, R)
        if v == "BANC":
            ann = next(s["body_ids"] for s in R.sets if s["tier"] == "t2"
                       and s["label"].startswith("annotated"))
            declined = witness_declined(d, set(ann))
        census[v] = gate(v, d, R, extra)
        out[v] = R
        for r in R.out:
            print(f"     {r['tier']:<3} {r['label']:<38} {r['neurons']:>4}  {r['rule'][:58]}")

    if args.dry_run:
        print("[31] --dry-run: nothing written")
        return 0

    written = {}
    for v, R in out.items():
        dest = be.PROJECT / ROSTER_DIR / VOL[v]["out"]
        moved = be.archive_superseded(dest) if dest.is_file() else None
        pd.DataFrame(R.out, columns=COLS).to_csv(dest, index=False, lineterminator="\n")
        if sha256(be.PROJECT / VOL[v]["roster"]) != inputs[VOL[v]["roster"]]["sha256"]:
            raise SystemExit(f"[31] {VOL[v]['roster']} changed under this run -- refusing")
        written[v] = {"path": str(dest.relative_to(be.PROJECT)), "rows": len(R.out),
                      "columns": COLS, "bytes": dest.stat().st_size, "sha256": sha256(dest),
                      "superseded_to": (str(moved.relative_to(be.PROJECT)) if moved else None)}
        print(f"[31] {len(R.out)} rows -> {dest.relative_to(be.PROJECT)}")

    side = be.PROCESSED / f"{be.PRODUCER}-annotation_tier_sets.json"
    side.parent.mkdir(parents=True, exist_ok=True)
    side.write_text(json.dumps({"written_at": datetime.now(timezone.utc).isoformat(
        timespec="seconds"),
                                "volumes": {v: R.sets for v, R in out.items()}},
                               indent=1) + "\n", encoding="utf-8")
    print(f"[31] {sum(len(R.sets) for R in out.values())} tier sets -> "
          f"{side.relative_to(be.PROJECT)}")

    record = be.new_record(f"{be.PRODUCER}-annotation-tiers")
    # Derived, not asserted: the disposition counts used to be typed into the limits list, which is
    # how `29`'s note went stale the week the curator re-coded a neuron.
    b = census.get("BANC", {})
    tier_rej_note = (
        "a tier says how the identity ARRIVES, not whether the trace held: "
        f"{b.get('rejected_in_annotated', '?')} of the {b.get('annotated', '?')} annotated and "
        f"{b.get('rejected_in_coarse_dn3', '?')} of the 127 coarse DN3 rows carry a revalidation "
        f"token in match_annotation ({b.get('rejected', '?')} rows in all), and "
        f"{b.get('corrected', '?')} of those also carry a human-verified type -- `27` keeps those and "
        f"removes the other {b.get('rejected', 0) - b.get('corrected', 0)}"
        if b else "no BANC volume in this run, so no revalidation census to report")
    man = {"written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "command": f"python analysis/31_annotation_tiers.py --volumes {','.join(vols)}",
           "outputs": written, "inputs": inputs, "census": census,
           "tier_sets": {"path": str(side.relative_to(be.PROJECT)), "sha256": sha256(side),
                         "entries": {v: len(R.sets) for v, R in out.items()}},
           "declined_apdn3_witness": declined,
           "gates": ["roster rows == unique bodyIds == the published population",
                     "every named partition sums to the population, is pairwise disjoint by bodyId, "
                     "and covers it -- rows without a group are never summed",
                     "BANC: coarse DN3 + unmapped == Sub Class 'DN3' (127 + 6 == 133)",
                     "BANC: annotated == curated 64 + the 2 DN2 rows, the 2 disjoint from the 64",
                     "BANC: 08's published A 162 / C 133 / A∩C 82 / A−C 80 / C−A 51 reproduced",
                     "male-CNS: 52 + 152 + 15 == 219 disjoint, and typed ⊂ claimed (0 outside)",
                     "male-CNS: the typed tier is the curated name set bodyId-for-bodyId",
                     "a (tier,label) key may not repeat; the roster digest is re-checked after "
                     "writing"],
           "limits": ["granularity 'annotated' = 66 mixes an annotation (64 BANC names) with a "
                      "mapping result (2 SLP463 rows the mapper calls DN2); `29`'s 64 is the "
                      "annotation-only figure and stays published",
                      "granularity 'coarse DN3' = 127 only because the 6 unmapped SMP217 are lifted "
                      "into their own tier; the Sub Class column itself reads 133",
                      "'coarse' describes how the identity arrives (a FAFB letter, not a BANC name), "
                      "not the quality of the evidence -- that is per bodyId, see "
                      "declined_apdn3_witness",
                      "no claim number is restated here: 198/204 belong to `15`/`16` (§9)",
                      tier_rej_note,
                      "male-CNS 'map-reached' 15 are target-side pool members; §9's '30 clock "
                      "neurons are out-map members of in-map types' is the source side, a different "
                      "number and a different question"]
    }
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    (record / "record.md").write_text(record_md(vols, census, out, written, declined, side),
                                      encoding="utf-8")
    be.write_provenance(record)
    print(f"[31] record -> {record.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
