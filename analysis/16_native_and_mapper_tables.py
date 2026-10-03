#!/usr/bin/env python
"""16: native clock annotation + mapper status, one row per neuron, per target volume.

Question
    For each volume, which neurons are clock neurons **by its own annotation**, which does the
    FAFB mapping **reach**, and how far does it reach? One row per neuron, carrying the native
    columns plus `is_native`, `mapper_status` and `fafb_mapped_type`.

`fafb_mapped_type` is the **mapper's** answer: every FAFB clock type that maps this neuron, which is
the union of `15`'s `claimed_body_ids` (who adopted it) and `15`'s `valid_target_body_ids` (who maps
it on any supported bridge). The union matters because `03` resolves a double claim by *partitioning*
it -- it moves each of male-CNS's seven conflicted neurons to one type so the 204 claim set stays a
set of disjoint groups -- and a table printed from the claims alone would read as though the mapper
had never hesitated. `s-CPDN3C` and `s-CPDN3D` both validly map `42274`/`94735`/`124307`, and
`5th-LNv` and `LNd_CRY+_ITP+` both validly map all four `5thsLNv_LNd6` neurons, so those cells now say
so; where a person settled the conflict it shows in `custom_annotation`, and a claimed row naming more
than one type with no annotation is refused. `mapper_status` is unchanged by all this: the tiers stay
`03`'s claim basis, so the published counts (198 / 204) do not move.

`mapper_status` -- three tiers, defined on DROCAT's own decision and verified against published
numbers rather than assumed:

  claimed            the neuron is in an **adopted flow's** pool -- `03`'s claim set, the only
                     basis AGENTS.md §9 allows behind "the mapping maps something". 198 / 204.
  pooled             not claimed, but it sits in the pool of a pair the decision DID adopt
                     (that pair claims other neurons). BANC 2, male-CNS 15.
  evidence_reached   not claimed, and reached only through pairs the decision never adopted --
                     disclosure flows. BANC 7, male-CNS 0.

  The three are disjoint and their union is exactly the export's pool union: 207 BANC / 219
  male-CNS, which is §9's published pool basis. BANC's 2 + 7 are checked against
  `data/type_mapping/banc_only_clock_neurons.csv` -- the nine A-B neurons `10` published --
  and against its stated causes (7 on unadopted flows: LMTe01 4, LTe71 1, CB3767 2; 2 inside an
  adopted flow whose pool excludes their bodyId: CB3508, l-LNv). A tier boundary that does not
  reproduce that decomposition is a bug, and this script says so and stops.

  Note what the tiers are NOT keyed on: the export's `mapping_status` is a derivation label, not
  the adoption verdict (`flow_is_claimed` asks only whether the target is in
  `mapping_target_types`), and 139 of BANC's 198 claimed neurons sit on rows it labels
  `valid_split_evidence`. Adoption here comes from `15`'s `claimed_body_ids`.

Inputs
    `data/clock_native/{banc_clock_annotated.csv, mcns_native_clock.csv}` (`14`),
    `data/clock_mapped/fafb_clock_to_{banc_v888,mcns_v1_0}.csv` (`15`),
    `data/type_mapping/banc_only_clock_neurons.csv` (`10`, the verification target),
    `user_data/banc_mapped_type_annotations.csv` and `user_data/mcns_{double_claimed_assignments,
    mapped_type_annotations}.csv` (hand assignments; the FAFB clock type set they are checked against
    is re-derived from `neuron_indexes/flywire_FAFB_v783/neuron_index.parquet`, not restated), and for
    BANC only `user_data/tmvev_banc_unmatched_annotations.csv` (`22`'s curator revalidation of the 77
    `unmatched` pool targets).

What `custom_annotation` can hold, and why that matters downstream
    Two kinds of value share this column: a **settled FAFB clock type** (a person's assignment, or for
    male-CNS `24`'s allocation letter), and -- since 2026-10-04 -- a **disposition token** recording
    that the curator revalidated a claimed neuron's mapping and rejected it: `unmatched_fragments` (the
    9 coded `f`), `unmatched_soma_location` (the 4 coded `s`), `unmatched_excluded` (the 4 coded `x`).
    A token is not a type, so `settled_type()` returns blank for those rows with basis
    `curator_invalidated` rather than treating the token as a letter, the §0-membership gate lets the
    three tokens through and refuses any other non-type value, and a neuron cannot carry both kinds at
    once. `27` removes exactly these 17 rows from the validated population, and `21` plates them on the
    mapper's own type. BANC's 6 `SMP217` assignments stay the only type-valued annotations here.

Outputs
    `data/clock_native_and_mapper/{BANC,MCNS}_native_and_mapper.csv`
    `records/<date>_native-and-mapper-clock-tables/{record.md, run_manifest.json, provenance.json}`

Versions
    targets `banc_v888` and `male-cns:v1.0`; source `flywire_FAFB_v783`; mode `exact`.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

VOLUMES = {
    "BANC": {
        "native": "data/clock_native/banc_clock_annotated.csv",
        "mapped": "data/clock_mapped/fafb_clock_to_banc_v888.csv",
        "target_dataset": "banc_v888",
        # the volume's own index, so a neuron the mapping brings in still carries its own
        # annotation instead of a blank -- is_native says whether that annotation makes it clock
        "index": lambda: (lambda d: d[["bodyId", "type", "instance", "Class", "Sub Class"]])(
            pd.read_parquet(be.DATASETS / "banc_v888"
                            / "banc_v888_allneurons_neuron_df.parquet")),
        "expect": {"claimed": 198, "pooled": 2, "evidence_reached": 7, "pool_union": 207},
        "cross_check": "data/type_mapping/banc_only_clock_neurons.csv",
        "page3_check": True,
        # six assignments, all of them for `SMP217` -- the neurons no FAFB clock flow mentions at
        # all. They are extra-mapper by definition (see the gate in build()), and 17 of BANC's 23
        # ambiguous neurons still carry no decision, which stays the finding reported in the census
        "custom": ["user_data/banc_mapped_type_annotations.csv"],
    },
    "MCNS": {
        "native": "data/clock_native/mcns_native_clock.csv",
        "mapped": "data/clock_mapped/fafb_clock_to_mcns_v1_0.csv",
        "target_dataset": "male-cns:v1.0",
        "index": lambda: (lambda d: d[["bodyId", "type", "instance"]])(
            pd.read_parquet(be.NEURON_INDEXES / "male-cns_v1_0" / "neuron_index.parquet")),
        "expect": {"claimed": 204, "pooled": 15, "evidence_reached": 0, "pool_union": 219},
        "cross_check": None,
        "page3_check": False,
        "custom": ["user_data/mcns_double_claimed_assignments.csv",
                   # the second file annotates what the mapping left unresolved and is NOT an input
                   # to 03's claim set -- adopting 105297 into the claims would move B from 204
                   "user_data/mcns_mapped_type_annotations.csv"],
    },
}


def split(cell):
    return [s for s in str(cell).split(";") if s]


#: The three dispositions `22`'s BANC revalidation writes into `custom_annotation`, keyed by the
#  curator's own code in `user_data/tmvev_banc_unmatched_annotations.csv`. They are NOT FAFB clock
#  types: the column then says "a person invalidated this neuron's mapping", not "a person settled it
#  on type X" -- which is why `settled_type()` returns blank for them instead of treating the token
#  as a letter. `27` is the consumer that removes exactly these rows from the validated population.
DISPOSITIONS = {"f": "unmatched_fragments", "s": "unmatched_soma_location",
                "x": "unmatched_excluded"}
#: which volume's roster carries dispositions, and from which curated file
DISPOSITION_SOURCE = {"BANC": "user_data/tmvev_banc_unmatched_annotations.csv"}


def dispositions(vol):
    """bodyId -> disposition token, for the neurons the curator revalidated and rejected.

    The curated file codes the 77 `unmatched` pool targets of one TM VEV cell; only a non-empty
    `unmatched_annotation` is a rejection, and the 60 empty ones are kept on the curator's stated
    reason -- the same reading `27` gates. An unknown code refuses rather than being dropped or kept
    silently, and a neuron coded twice with two different codes refuses too.
    """
    rel = DISPOSITION_SOURCE.get(vol)
    if not rel:
        return {}, {}
    f = be.PROJECT / rel
    if not f.is_file():
        raise SystemExit(f"[16] {rel} is named as the disposition source but does not exist")
    cur = pd.read_csv(f, dtype=str, keep_default_na=False)
    need = {"target_bodyId", "unmatched_annotation", "annotation_definition", "pool_category"}
    if not need <= set(cur.columns):
        raise SystemExit(f"[16] {rel} lacks {sorted(need - set(cur.columns))}")
    if set(cur.pool_category) != {"unmatched"}:
        raise SystemExit(f"[16] {rel}: pool_category holds {sorted(set(cur.pool_category))}, not only "
                         "`unmatched` -- the annotation file was meant to dispose of that pool alone")
    out, clash = {}, {}
    for r in cur.itertuples():
        code = str(r.unmatched_annotation).strip()
        if not code:
            continue
        if code not in DISPOSITIONS:
            raise SystemExit(f"[16] {rel}: unknown curator code {code!r} -- 16 knows only "
                             f"{sorted(DISPOSITIONS)}")
        b, tok = str(r.target_bodyId).strip(), DISPOSITIONS[code]
        if b in out and out[b] != tok:
            clash[b] = (out[b], tok)
            continue
        out[b] = tok
    if clash:
        raise SystemExit(f"[16] {rel}: one neuron carries two dispositions: "
                         f"{sorted(clash.items())[:3]}")
    return out, {tok: sum(1 for v in out.values() if v == tok) for tok in sorted(set(out.values()))}


def settled_type(annotation, mapped):
    """The ONE FAFB clock type a neuron resolves to, and which column decided it: `(value, basis)`.

    `fafb_mapped_type` is the mapper's whole answer and may name two types; the settled letter is
    `custom_annotation`, never the first token of a `;` cell. That token is a sort artifact: on today's
    tables it would print `s-CPDN3C` for the three `SMP227` neurons the curator settled to `s-CPDN3D`,
    and `5th-LNv` for two of the four `5thsLNv_LNd6` neurons settled to `LNd_CRY+_ITP+` -- measured 5 of
    the 8 multi-valued cells disagree with their own first token. `26`/`27` publish this as a column, so
    the rule lives here with the two columns it reads (AGENTS.md §9).

    bases: `curated` an annotation decided it (a person's assignment, or `24`'s allocation letter) |
    `mapper_unique` no annotation and the mapper named exactly one type | `ambiguous` two or more named
    and nothing has settled it, so the value is empty and the count is what a figure must not drop |
    `none` named by nothing and annotated with nothing | `curator_invalidated` the annotation is a
    DISPOSITION token, so the neuron's mapping was revalidated and rejected: no type is settled for it,
    and `27` is the table that drops those rows.
    """
    a = str(annotation).strip()
    types = sorted(set(split(mapped)))
    if a in set(DISPOSITIONS.values()):
        return "", "curator_invalidated"
    if a:
        if types and a not in types:
            raise ValueError(f"settled pick {a!r} is not one of the FAFB types the mapper named "
                             f"for this neuron ({types})")
        return a, "curated"
    if len(types) == 1:
        return types[0], "mapper_unique"
    return "", "ambiguous" if types else "none"


_CLOCK_TYPES = None


def fafb_clock_types():
    """AGENTS.md §0's 21 FAFB clock `type` values, re-derived from the index rather than restated --
    a curated annotation that names a type outside this set is a typo or a different vocabulary, and
    the gate below refuses it."""
    global _CLOCK_TYPES
    if _CLOCK_TYPES is None:
        d = pd.read_parquet(be.NEURON_INDEXES / "flywire_FAFB_v783" / "neuron_index.parquet",
                            columns=["type", "cell_type"])
        _CLOCK_TYPES = frozenset(d[d.cell_type == "circadian_clock"]["type"].dropna().astype(str))
    return _CLOCK_TYPES


def custom_map(cfg):
    """bodyId -> the FAFB clock type a person assigned where the mapper left more than one.

    Two curated files feed this, and they mean different things: the double-claim assignments are
    an input to `03` (they moved the claim set), the mapped-type annotations are not (B stays 204).
    A bodyId named by both must be named the same type by both.
    """
    out, src = {}, {}
    for rel in cfg.get("custom") or []:
        f = be.PROJECT / rel
        if not f.is_file():
            raise SystemExit(f"[16] {rel} is named as a custom source but does not exist")
        cur = pd.read_csv(f, dtype=str, keep_default_na=False)
        need = {"bodyId", "assigned_fafb_type"}
        if not need <= set(cur.columns):
            raise SystemExit(f"[16] {rel} lacks {sorted(need - set(cur.columns))}")
        for r in cur.itertuples():
            b, v = str(r.bodyId).strip(), str(r.assigned_fafb_type).strip()
            if b in out and out[b] != v:
                raise SystemExit(f"[16] {b}: curated sources disagree ({out[b]} vs {v})")
            out[b] = v
            src.setdefault(b, []).append(rel.split("/")[-1])
    return out, src


def tiers(cfg, mapped):
    """claimed / pooled / evidence_reached, plus the FAFB type names behind each."""
    claimed, by_type = set(), {}
    adopted_pairs = set()
    for _, r in mapped.iterrows():
        ids = split(r.claimed_body_ids)
        if ids:
            adopted_pairs.add((r.source_type, r.target_type))
        for i in ids:
            claimed.add(i)
            by_type.setdefault(i, []).append(r.source_type)
    pooled_map, evidence_map = {}, {}
    for _, r in mapped.iterrows():
        pair = (r.source_type, r.target_type)
        for i in split(r.pool_target_body_ids):
            if i in claimed:
                continue
            bucket = pooled_map if pair in adopted_pairs else evidence_map
            bucket.setdefault(i, []).append(r.source_type)
    status = {i: "claimed" for i in claimed}
    for i in pooled_map:
        status.setdefault(i, "pooled")
    for i in evidence_map:
        status.setdefault(i, "evidence_reached")
    # Merge, do not overwrite. The dict-unpack form of this line let evidence_map replace
    # pooled_map wholesale, so a neuron mentioned by three pools -- two adopted, one not --
    # printed only the non-adopted type. male-CNS 105297 (SMP227_R) is that case: s-CPDN3B and
    # s-CPDN3D claim other neurons and mention it, s-CPDN3C claims nothing and mentions it, and
    # the row read "s-CPDN3C" alone.
    fafb = {}
    for src in (by_type, pooled_map, evidence_map):
        for i, v in src.items():
            fafb.setdefault(i, []).extend(v)
    return status, fafb, {"adopted_pairs": len(adopted_pairs), "pairs": len(mapped)}


def build(vol, cfg):
    native = pd.read_csv(be.PROJECT / cfg["native"], dtype=str, keep_default_na=False)
    mapped = pd.read_csv(be.PROJECT / cfg["mapped"], dtype=str, keep_default_na=False)
    native_cols = list(native.columns)
    if native_cols[0] != "bodyId":
        raise SystemExit(f"[16] {cfg['native']}: first column is {native_cols[0]!r}, not bodyId")
    idx = cfg["index"]()
    idx["bodyId"] = idx.bodyId.astype(str)
    # NaN and "" are the same fact here -- an unannotated neuron -- but the parquet says NaN while
    # the CSV says "". Without this the agreement check below reports 51 disagreements on Class,
    # which is exactly the count of BANC's unannotated rows, not a real conflict.
    idx = idx.fillna("").astype(str)
    own = idx.set_index("bodyId").to_dict("index")
    native_ids = set(native.bodyId)
    status, fafb, meta = tiers(cfg, mapped)
    custom, custom_src = custom_map(cfg)
    disp, disp_census = dispositions(vol)
    both = sorted(set(custom) & set(disp))
    if both:
        raise SystemExit(f"[16] {vol}: {len(both)} neurons carry BOTH a settled FAFB type and a "
                         f"curator disposition ({both[:5]}) -- one invalidates the mapping the other "
                         "resolves, so the column would say two things at once")
    for b in disp:
        custom[b] = disp[b]
        custom_src.setdefault(b, []).append(DISPOSITION_SOURCE[vol].split("/")[-1])
    # the mapper's own answer, before any curator settled a double claim: `15`'s all-valid union
    # names a neuron in BOTH rows when two FAFB clock types map it. `claimed_body_ids` cannot show
    # that, because `03`'s override partitions each double claim to one type so the per-type groups
    # stay a partition -- which is why the male-CNS table used to print `s-CPDN3D` alone for
    # 42274/94735/124307 while `s-CPDN3C -> SMP227` validly maps them too.
    valid = {}
    for _, r in mapped.iterrows():
        for i in split(r.valid_target_body_ids):
            valid.setdefault(i, set()).add(r.source_type)
    for b, types in valid.items():
        fafb.setdefault(b, [])
        have = set(fafb[b])
        if have != (have | types):
            fafb[b] = sorted(have | types)
    #: a neuron the mapper mapped for two FAFB clock types at once. `15` gates that male-CNS's set of
    #  these is exactly `03`'s curated-override roster, so here it is the witness that a claimed row
    #  naming more than one type is a real double claim and not a joined-up accident.
    double_claims = {b: sorted(t) for b, t in valid.items() if len(t) > 1}
    # a neuron the mapper validly mapped that no pool mentions would be missing from the table's
    # universe (which is native rows + the pool-derived tiers), so its mapped type would be dropped
    # with it. Measured 0 in both directions; this refuses rather than publish a silent omission.
    lost = sorted(b for b in valid if b not in status and b not in native_ids)
    if lost:
        raise SystemExit(f"[16] {vol}: {len(lost)} neurons are in a pair's all-valid target union "
                         f"but in no pool and in no native row (first: {lost[:5]}) -- the universe "
                         "below would drop them")
    # the mapper's own ambiguity: which FAFB clock types' pools mention each neuron, adopted or not
    reached = {}
    for _, r in mapped.iterrows():
        for i in split(r.pool_target_body_ids):
            reached.setdefault(i, set()).add(r.source_type)
    ambiguous = {i: sorted(v) for i, v in reached.items() if len(v) > 1}
    universe = sorted(native_ids | set(status))

    # A native row's own annotation must agree with the volume's index: `14` read that index, so a
    # disagreement means one of the two moved and the table would carry two answers at once.
    sample = next(iter(own.values())) if own else {}
    shared = [c for c in native_cols[1:] if c in sample]
    nat = native.set_index("bodyId")
    clash = {}
    for c in shared:
        bad = sum(1 for b in nat.index if str(own.get(b, {}).get(c, "")) != str(nat[c][b]))
        if bad:
            clash[c] = bad
    if clash:
        raise SystemExit(f"[16] {vol}: native table and the {cfg['target_dataset']} index "
                         f"disagree on {clash} -- regenerate 14 before 16")

    by_id = native.set_index("bodyId").to_dict("index")
    rows = []
    for b in universe:
        n = by_id.get(b, {})
        o = own.get(b, {})
        row = {"bodyId": b}
        for c in native_cols[1:]:
            # native rows keep 14's value; a mapped-only neuron still carries its own annotation
            row[c] = n.get(c, "") if b in native_ids else str(o.get(c, ""))
        row["is_native"] = str(b in native_ids).lower()
        row["mapper_status"] = status.get(b, "not_mapped")
        row["fafb_mapped_type"] = ";".join(sorted(set(fafb.get(b, []))))
        row["custom_annotation"] = custom.get(b, "")
        rows.append(row)
    out = pd.DataFrame(rows)
    # sorted by the FAFB clock type that reached each neuron, then by the volume's own `type`, so the
    # table reads as source type -> target cluster -> neuron; a multi-type cell sorts on its joined
    # string, and the neurons no flow reached sort last rather than to the top of an alphabetical sort
    out = (out.assign(_unreached=out.fafb_mapped_type.eq(""))
              .sort_values(["_unreached", "fafb_mapped_type", "type", "instance", "bodyId"])
              .drop(columns="_unreached").reset_index(drop=True))
    missing = out[out.type.astype(str).eq("") & out.is_native.eq("false")]
    counts = out.mapper_status.value_counts().to_dict()
    counts["rows_without_own_type"] = len(missing)
    problems = []
    # a custom annotation must be one of the types the mapper actually reached this neuron with,
    # and where it exists it must be what fafb_mapped_type now carries (03 applied it) -- a value
    # that matches neither would silently rewrite the mapping
    for r in out[out.custom_annotation != ""].itertuples():
        reach = reached.get(r.bodyId, set())
        if r.custom_annotation in set(DISPOSITIONS.values()):
            # A disposition is a verdict on the mapping, not a type: it may only sit on a neuron the
            # mapper actually reached (otherwise there is no mapping to invalidate), and it must not
            # be one of the types, or the column would read as a settled letter
            if r.custom_annotation in fafb_clock_types():
                problems.append(f"{r.bodyId}: disposition {r.custom_annotation!r} is also a FAFB clock "
                                "type name, so the two readings cannot be told apart")
            if not reach and not r.fafb_mapped_type:
                problems.append(f"{r.bodyId}: disposition {r.custom_annotation!r} on a neuron no FAFB "
                                "clock flow reached -- there is no mapping here to invalidate")
            continue
        if r.custom_annotation not in fafb_clock_types():
            problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} is not one of "
                            f"the {len(fafb_clock_types())} FAFB clock types of AGENTS.md §0")
        if not reach:
            # Nothing reached this neuron, so any assignment is extra-mapper by definition -- that is
            # BANC's six SMP217. Legitimate, but it must be the not_mapped tier and the mapped-type
            # cell must be empty, or the file is rewriting what the mapper said.
            if r.mapper_status != "not_mapped" or r.fafb_mapped_type:
                problems.append(f"{r.bodyId}: annotated {r.custom_annotation!r} with no FAFB type "
                                f"reaching it, yet mapper_status={r.mapper_status!r} and "
                                f"fafb_mapped_type={r.fafb_mapped_type!r}")
            continue
        if r.custom_annotation not in reach:
            problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} is not one of "
                            f"the FAFB types whose pool reached it {sorted(reach)}")
        if r.mapper_status == "claimed":
            # 03 applied the curated assignment, so the neuron is claimed -- but it may be claimed by
            # the mapper for TWO FAFB clock types and resolved to one, and this column now shows the
            # mapper's answer rather than only the resolution. The annotation must therefore be one
            # of the mapped types, and when the mapper said one thing the two must read the same.
            types = r.fafb_mapped_type.split(";")
            if len(types) > 1 and not r.custom_annotation:
                problems.append(f"{r.bodyId}: claimed for {types} by the mapper's own all-valid "
                                "union and carries no custom_annotation -- the published table "
                                "would show a double claim nobody settled (03's override and "
                                "user_data/mcns_double_claimed_assignments.csv must resolve it)")
            if r.custom_annotation not in types:
                problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} is not one "
                                f"of the claimed FAFB types {types} -- 03's partition and 15's "
                                "all-valid union no longer describe the same claim")
            if len(types) > 1 and not double_claims.get(r.bodyId):
                problems.append(f"{r.bodyId}: a claimed row names {len(types)} FAFB types but 03's "
                                "override does not list it as a settled double claim")
            if len(types) == 1 and r.custom_annotation != r.fafb_mapped_type:
                problems.append(f"{r.bodyId}: custom_annotation {r.custom_annotation!r} != "
                                f"fafb_mapped_type {r.fafb_mapped_type!r}")
        elif r.custom_annotation not in r.fafb_mapped_type.split(";"):
            # pooled / evidence_reached rows list every type that reached them, so the annotation
            # must be one of that set rather than equal to it
            problems.append(f"{r.bodyId} ({r.mapper_status}): custom_annotation "
                            f"{r.custom_annotation!r} is not among fafb_mapped_type "
                            f"{r.fafb_mapped_type!r}")
    # A claimed row naming two FAFB clock types is the mapper's own double claim, and the table is
    # only readable if a person settled it -- so it must carry a custom_annotation. This is its own
    # gate rather than a clause of the annotation loop above, because that loop iterates the ANNOTATED
    # rows: a missing annotation is invisible there, which is exactly the hole this closes.
    unresolved = out[out.fafb_mapped_type.str.contains(";") & out.mapper_status.eq("claimed")
                     & out.custom_annotation.eq("")]
    if len(unresolved):
        problems.append(
            f"{len(unresolved)} claimed row(s) name more than one FAFB clock type and carry no "
            f"custom_annotation ({[(r.bodyId, r.fafb_mapped_type) for r in unresolved.itertuples()][:4]})"
            " -- the table would publish a double claim nobody resolved; settle it in "
            "user_data/mcns_double_claimed_assignments.csv (which 03 applies to the claim sets) or "
            "user_data/mcns_mapped_type_annotations.csv")
    # `not_mapped` means no flow reached the neuron, so the all-valid union cannot name one either --
    # BANC's six SMP217 and male-CNS's mapped-only rows keep an empty cell here, and the letters those
    # six carry stay a `user_data/` curation rather than a mapper answer.
    named_unreached = out[out.mapper_status.eq("not_mapped") & out.fafb_mapped_type.ne("")]
    if len(named_unreached):
        problems.append(f"{len(named_unreached)} not_mapped rows name a FAFB clock type "
                        f"({list(named_unreached.bodyId)[:4]}) -- a pair's all-valid union reached a "
                        "neuron no pool mentions, so the tiers and the type column disagree about who "
                        "mapped it")
    counts["unresolved_double_claims"] = len(unresolved)
    # Rival pools are not rival answers. If a target volume's own cluster name always lands on one
    # FAFB type, the "ambiguity" above is two flows mentioning the same pool and the decision taking
    # each cluster once -- corroborated. A name that DOES split is the real problem, so it is
    # reported rather than refused: 5thsLNv_LNd6 legitimately splits (the name conflates two groups)
    # and SMP227 splits because the mapper disagreed with itself.
    named = out[out.fafb_mapped_type != ""]
    per_name = named.groupby("type").fafb_mapped_type.nunique()
    counts["mapper_ambiguous_neurons"] = len(ambiguous)
    counts["double_claimed_neurons"] = len(double_claims)
    counts["mapped_type_cells_naming_two_or_more"] = int(
        (out.fafb_mapped_type.str.count(";") > 0).sum())
    counts["double_claimed_cells"] = {
        b: {"fafb_mapped_type": out.loc[out.bodyId == b, "fafb_mapped_type"].iloc[0],
            "custom_annotation": out.loc[out.bodyId == b, "custom_annotation"].iloc[0],
            "mapper_status": out.loc[out.bodyId == b, "mapper_status"].iloc[0],
            "type": out.loc[out.bodyId == b, "type"].iloc[0]}
        for b in sorted(double_claims, key=int)}
    counts["cluster_names_split_across_fafb_types"] = {
        n: named[named.type == n].fafb_mapped_type.value_counts().to_dict()
        for n in per_name[per_name > 1].index}
    counts["ambiguous_with_custom_annotation"] = sum(
        1 for i in ambiguous if custom.get(i))
    counts["custom_annotations_written"] = int((out.custom_annotation != "").sum())
    # two kinds of value live in this column now, and the table has to say which is which: a settled
    # FAFB type, or the curator's disposition on a mapping that failed revalidation. `27` removes
    # exactly the disposition rows, so its census is checked against this one rather than restated.
    counts["custom_annotations_are_dispositions"] = int(
        out.custom_annotation.isin(set(DISPOSITIONS.values())).sum())
    if disp:
        counts["dispositions_by_token"] = disp_census
        wrong_tier = sorted(out.loc[out.custom_annotation.isin(set(DISPOSITIONS.values()))
                                    & out.mapper_status.eq("not_mapped"), "bodyId"])
        if wrong_tier:
            problems.append(f"{len(wrong_tier)} disposition rows are tiered not_mapped "
                            f"({wrong_tier[:4]}) -- a curator rejection belongs on a neuron a flow "
                            "did reach")
    # the annotated rows the mapper says nothing about -- reported so the table cannot be read as
    # "every annotation is a mapper result"
    counts["custom_annotations_without_mapper_evidence"] = int(sum(
        1 for b in out.loc[out.custom_annotation != "", "bodyId"] if not reached.get(b)))
    if len(missing):
        problems.append(f"{len(missing)} mapped rows carry no {vol} type/instance "
                        f"({list(missing.bodyId)[:4]}) -- the volume's index does not name them")
    for tier, want in cfg["expect"].items():
        got = counts.get(tier, 0) if tier != "pool_union" else int(out.mapper_status.ne(
            "not_mapped").sum())
        if got != want:
            problems.append(f"{tier}: got {got}, published basis says {want}")
    if cfg["cross_check"]:
        nine = set(out.loc[out.mapper_status.isin(["pooled", "evidence_reached"]), "bodyId"])
        pub = set(pd.read_csv(be.PROJECT / cfg["cross_check"], dtype=str,
                              keep_default_na=False).bodyId.unique())
        if nine != pub:
            problems.append(f"the 2+7 non-claimed neurons != 10's published A-B nine "
                            f"{sorted(nine ^ pub)[:4]}")
    # The strongest check available: `08` published (A u C) - B = 15 for this volume, the native
    # clock neurons the mapping does not claim. Here that same population is every native row the
    # mapper did not claim, so the two must agree neuron for neuron -- not just in count.
    page3 = sorted(be.RECORDS.glob("*_type_mapper-banc-clock-sets-*/"
                                  "banc_clock_set_membership.csv")) if cfg["page3_check"] else []
    if page3:
        mm = pd.read_csv(page3[-1], dtype=str, keep_default_na=False)
        t = lambda c: mm[c].str.upper() == "TRUE"
        ac_not_b = set(mm.loc[(t("in_A_native_circadian") | t("in_C_banc_subclass_DN3"))
                              & ~t("in_B_mapped_from_FAFB_clock"), "bodyId"])
        here = set(out.loc[out.is_native.eq("true") & out.mapper_status.ne("claimed"), "bodyId"])
        if ac_not_b != here:
            problems.append(f"native-but-not-claimed is {len(here)} neurons here vs `08`'s "
                            f"{len(ac_not_b)} for (A u C) - B; differs on "
                            f"{sorted(ac_not_b ^ here)[:4]}")
        else:
            counts["page3_ac_not_b_agreement"] = len(here)
    if problems:
        raise SystemExit(f"[16] {vol}: mapper tiers do not reproduce the published bases -- "
                         + "; ".join(problems))
    meta.update({"custom_annotation_sources": custom_src,
                 "ambiguous_neurons": sorted(ambiguous),
                 "ambiguous_unannotated": sorted(i for i in ambiguous if not custom.get(i))})
    return out, native_cols, counts, meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    args = ap.parse_args()

    out_dir = be.PROJECT / "data" / "clock_native_and_mapper"
    out_dir.mkdir(parents=True, exist_ok=True)
    census = {}
    for vol, cfg in VOLUMES.items():
        df, native_cols, counts, meta = build(vol, cfg)
        path = out_dir / f"{vol}_native_and_mapper.csv"
        df.to_csv(path, index=False)
        both = int((df.is_native.eq("true") & df.mapper_status.ne("not_mapped")).sum())
        census[vol] = {"file": path.name, "rows": len(df), "target_dataset": cfg["target_dataset"],
                       "native_columns": native_cols, "mapper_status": counts,
                       "native_only": int((df.is_native.eq("true")
                                           & df.mapper_status.eq("not_mapped")).sum()),
                       "mapped_only": int((df.is_native.eq("false")).sum()),
                       "both": both, "union_of_native_and_mapped": len(df), **meta}
        print(f"[16] {vol}: {len(df)} rows = native {int(df.is_native.eq('true').sum())} "
              f"+ mapped-only {census[vol]['mapped_only']}; both {both}")
        print(f"     mapper_status {json.dumps(counts)} | tiers verified against the "
              f"published bases")
        amb = meta["ambiguous_neurons"]
        print(f"     mapper ambiguity: {len(amb)} neurons reached by >1 FAFB clock type, "
              f"{counts['ambiguous_with_custom_annotation']} annotated in "
              f"{len(set(sum(meta['custom_annotation_sources'].values(), [])))} source file(s)"
              + (f"; unannotated: {meta['ambiguous_unannotated']}"
                 if meta["ambiguous_unannotated"] else "")
              + f" | cluster names split across two FAFB types: "
              f"{json.dumps(counts['cluster_names_split_across_fafb_types']) or '{}'}")
        print(f"     the mapper's own multi-answer: {counts['double_claimed_neurons']} neurons named "
              f"by two FAFB clock types in 15's all-valid union, and "
              f"{counts['mapped_type_cells_naming_two_or_more']} cells now read two or more types "
              f"(curated picks in custom_annotation: "
              f"{sum(1 for v in counts['double_claimed_cells'].values() if v['custom_annotation'])})")

    record = be.new_record("native-and-mapper-clock-tables")
    man = {"stamp": args.stamp, "source_dataset": "flywire_FAFB_v783", "mode": "exact",
           "tier_definitions": {"claimed": "in 03's claim set (adopted flows)",
                                "pooled": "in an adopted pair's pool, not claimed",
                                "evidence_reached": "only in pools of pairs never adopted",
                                "not_mapped": "native annotation only; no mapper pool reached it"},
           "verified_against": {v: c["cross_check"] for v, c in VOLUMES.items() if c["cross_check"]},
           "census": census}
    (record / "run_manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[16] record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
