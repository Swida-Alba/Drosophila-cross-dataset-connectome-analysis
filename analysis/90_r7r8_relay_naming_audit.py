#!/usr/bin/env python
"""90 — audit relay naming in the R7/R8→clock conservation merge.

Question
    The `89` strong merge compares type paths by exact native labels. Its
    conserved count (42 of 924 ≥2-volume paths) is low. Are relay labels
    aligned across FAFB / male-CNS / BANC, or is the merge comparing native
    spellings? What happens to path conservation under DROCAT's validity-
    aware cross-dataset type mapper?

Inputs
    data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_<ds>.csv   (`89`)
    DROCAT's comparison.type_resolver / CrossDatasetTypeMapper (male-CNS
    crosswalk), loaded through drocat_backend.

Outputs
    data/clock-paths/R7_R8-to-clock/tables/22_relay_type_mapping.csv
    data/clock-paths/R7_R8-to-clock/tables/22_path_conservation_by_naming.csv
    data/clock-paths/R7_R8-to-clock/tables/22_raw_conserved_consistency.csv
    records/<date>_<producer>-r7r8-relay-naming-audit/

Rule
    This is read-only with respect to `89`: it does not rewrite its tables
    or figures. R7/R8-family relay tokens are grouped to R7/R8 for the
    mapped comparison, matching the per-volume pages. The canonical
    namespace is male-CNS v1.0 (DROCAT's default merge namespace); clock
    targets already carry the 21 settled labels from the custom
    clock-only LabelMapper used by the path run.
"""
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)

TABLES = cs.PATH_TABLES
F7 = {"R7", "R7p", "R7y", "R7d", "R7_unclear"}
F8 = {"R8", "R8p", "R8y", "R8d", "R8_unclear"}
DATASETS = {
    "FAFB": ("flywire_FAFB_v783", "flywire_FAFB_v783"),
    "MCNS": ("male-cns_v1_0", "male-cns:v1.0"),
    "BANC": ("banc_v888", "banc_v888"),
}
LABELS = list(DATASETS)
CANON = "male-cns:v1.0"
CLOCK = set(cs.CLOCK_TYPES)
CONFIDENT = {"mapped", "native"}


def group_source(t):
    return "R7" if t in F7 else "R8" if t in F8 else t


def is_r7r8(t):
    return t in F7 or t in F8


def _group_source_path(p):
    toks = str(p).split("->")
    return "->".join([group_source(toks[0])] + toks[1:])


def load_paths():
    raw, mapped, confident = {}, {}, {}
    for lab, (safe, _ds) in DATASETS.items():
        d = pd.read_csv(
            TABLES / f"21_type_pruned_paths_{safe}.csv", dtype=str)
        raw[lab] = {_group_source_path(p) for p in d.native_path}
        mapped[lab] = set(d.path)
        confident[lab] = {
            r.path for r in d.itertuples(index=False)
            if str(r.all_relays_confident).lower() in ("true", "1")}
    return raw, mapped, confident


def map_types(paths, snap):
    """Per-volume type -> canonical key/status and path incidences."""
    cache = {}
    maps, incidences = {}, {}
    for lab, (safe, ds) in DATASETS.items():
        counts = Counter()
        for p in paths[lab]:
            seen = {group_source(t) for t in p.split("->")[1:-1]
                    if not is_r7r8(t)}
            counts.update(seen)
        maps[lab] = {}
        for t in sorted(counts):
            maps[lab][t] = canonical_merge_key(
                snap.mapper, t, ds, CANON,
                snapshot=snap, cache=cache)
        incidences[lab] = counts
    return maps, incidences


def mapped_path(toks, maps, lab):
    out = [group_source(toks[0])]
    statuses = []
    for t in toks[1:-1]:
        g = group_source(t)
        if is_r7r8(g):
            out.append(g)
            continue
        mk = maps[lab][g]
        key = mk.key
        if key in CLOCK:
            key = f"{lab}:{g}"
        elif group_source(key) in ("R7", "R8"):
            key = group_source(key)
        out.append(key)
        statuses.append(mk.status)
    out.append(toks[-1])
    return "->".join(out), statuses


def conservation(path_sets):
    present = {
        p: {lab for lab in LABELS if p in path_sets[lab]}
        for p in set().union(*path_sets.values())
    }
    cons = {p for p, d in present.items() if len(d) == 3}
    shared = Counter("+".join(lab for lab in LABELS if lab in d)
                     for p, d in present.items() if len(d) == 2)
    at_least_two = len(cons) + sum(shared.values())
    return {
        "conserved_paths": len(cons),
        "shared_paths": sum(shared.values()),
        "shared_FAFB_MCNS": shared.get("FAFB+MCNS", 0),
        "shared_FAFB_BANC": shared.get("FAFB+BANC", 0),
        "shared_MCNS_BANC": shared.get("MCNS+BANC", 0),
        "union_paths": len(present),
        "at_least_two_paths": at_least_two,
        "conserved_share": (len(cons) / at_least_two
                            if at_least_two else None),
    }, cons, present


def main():
    print(f"[90] relay naming audit — {datetime.now():%Y-%m-%d %H:%M:%S}")
    raw, mapped89, confident89 = load_paths()
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"cross-dataset type mapper unavailable: {snap.metadata()}")
    print(f"[90] mapper: {snap.metadata()['source']} "
          f"version {snap.metadata()['version']}")
    maps, incidences = map_types(raw, snap)
    relay_sets = {lab: set(maps[lab]) for lab in LABELS}
    relay_all3 = set.intersection(*relay_sets.values())
    relay_union = set.union(*relay_sets.values())
    banc_status = Counter(m.status for m in maps["BANC"].values())

    status_rows = []
    for lab in LABELS:
        for t, mk in sorted(maps[lab].items()):
            status_rows.append({
                "dataset": lab, "native_type": t,
                "canonical_key": mk.key, "status": mk.status,
                "renamed": mk.key != t,
                "path_incidences": int(incidences[lab][t]),
            })
    status = pd.DataFrame(status_rows)
    cs.write_path_table("22_relay_type_mapping.csv", status)

    mapped, strict = {}, {}
    path_status_rows = []
    for lab in LABELS:
        mapped[lab] = set()
        strict[lab] = set(confident89[lab])
        coverage = Counter()
        for p in raw[lab]:
            mapped_p, sts = mapped_path(p.split("->"), maps, lab)
            mapped[lab].add(mapped_p)
            confident = all(s in CONFIDENT for s in sts)
            coverage["all_confident" if confident else "has_fallback"] += 1
        if mapped[lab] != mapped89[lab]:
            cs.fail(f"{lab}: audit mapping does not reproduce 89's mapped "
                    "path set")
        path_status_rows.append({
            "dataset": lab,
            "paths": len(raw[lab]),
            "all_relays_confident": coverage["all_confident"],
            "has_unmapped_evidence_only_or_conflict": coverage["has_fallback"],
            "mapped_unique_paths": len(mapped[lab]),
            "strict_unique_paths": len(strict[lab]),
        })
    coverage = pd.DataFrame(path_status_rows)

    results = []
    for basis, sets in (("raw_exact_strings", raw),
                        ("mapped_all_statuses", mapped),
                        ("mapped_confident_only", strict)):
        counts, cons, _present = conservation(sets)
        results.append({"basis": basis, **counts})
    result_df = pd.DataFrame(results)
    cs.write_path_table("22_path_conservation_by_naming.csv", result_df)

    # Which raw conserved paths survive a mapped comparison?
    _raw_counts, raw_cons, _ = conservation(raw)
    _mapped_counts, mapped_cons, _ = conservation(mapped)
    consistency = []
    for p in sorted(raw_cons):
        toks = p.split("->")
        mm = {lab: mapped_path(toks, maps, lab) for lab in LABELS}
        seqs = {lab: mm[lab][0] for lab in LABELS}
        consistency.append({
            "raw_conserved_path": p,
            "mapping_consistent": len(set(seqs.values())) == 1,
            "in_mapped_conserved": seqs["FAFB"] in mapped_cons,
            "FAFB_mapped": seqs["FAFB"],
            "MCNS_mapped": seqs["MCNS"],
            "BANC_mapped": seqs["BANC"],
            "FAFB_statuses": ";".join(mm["FAFB"][1]),
            "MCNS_statuses": ";".join(mm["MCNS"][1]),
            "BANC_statuses": ";".join(mm["BANC"][1]),
        })
    consistency = pd.DataFrame(consistency)
    cs.write_path_table("22_raw_conserved_consistency.csv", consistency)

    n_consistent = int(consistency.mapping_consistent.sum())
    n_raw = int(len(consistency))
    print(f"[90] raw conserved {n_raw}; mapping-consistent {n_consistent}")
    print(result_df.to_string(index=False))
    print(coverage.to_string(index=False))

    inconsistent = consistency[~consistency.mapping_consistent]
    example = inconsistent.iloc[0] if len(inconsistent) else None
    record = [
        f"# 90 — native-vs-mapped relay naming audit for the R7/R8→clock merge  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** `89` now maps every non-clock node with DROCAT's "
        "cross-dataset resolver. How different is the native-string basis "
        "from the mapped basis, and which raw conserved paths are name "
        "collisions rather than homologs?",
        "",
        "**Mapping used by the path run.** `89` keeps the custom clock-only "
        "`LabelMapper_clock_FAFB-MCNS-BANC.json` labels for the 21 clock "
        "targets (BANC: 44 native clock types → 21 settled), canonicalizes "
        "every other node through `canonical_merge_key`, and folds "
        "R7/R8-family relays into R7/R8. The `label_mapper_sha=99914b932bd3` "
        "in the lane manifest is the empty-map hash bug, not a sign that the "
        "clock mapping failed.",
        "",
        "**Audit mapper.** `comparison.type_resolver.canonical_merge_key` "
        "against the male-CNS v1.0 namespace, loaded from "
        f"`{snap.metadata()['source']}` (version "
        f"`{snap.metadata()['version']}`). The audit re-derives the mapped "
        "path set from the `native_path` column and verifies it equals "
        "`89`'s `path` column. This is a read-only comparison; it does not "
        "rewrite `89`.",
        "",
        "**Relay vocabulary.** "
        + "; ".join(
            f"{lab}: {len(maps[lab])} relay types, "
            + ", ".join(f"{k} {v}" for k, v in
                        sorted(Counter(m.status for m in maps[lab].values())
                               .items()))
            for lab in LABELS)
        + f". Only {len(relay_all3)} relay types are spelled identically in "
        f"all three volumes (union {len(relay_union)}).",
        "",
        "**Path coverage.** "
        + "; ".join(
            f"{r.dataset}: {r.all_relays_confident:,}/{r.paths:,} native-path "
            "rows (strongest realization per mapped path) with every "
            "non-source relay mapped/native"
            for r in coverage.itertuples())
        + f". `89`'s mapped paths: "
        + " / ".join(f"{lab} {len(mapped89[lab]):,}" for lab in LABELS)
        + ".",
        "",
        "**Conservation under the three bases.**",
        "",
        "| basis | conserved | shared-2 | FAFB+MCNS | FAFB+BANC | MCNS+BANC | "
        "≥2-volume | conserved share |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in result_df.itertuples():
        record.append(
            f"| `{r.basis}` | {r.conserved_paths} | {r.shared_paths} | "
            f"{r.shared_FAFB_MCNS} | {r.shared_FAFB_BANC} | "
            f"{r.shared_MCNS_BANC} | {r.at_least_two_paths} | "
            f"{r.conserved_share:.2%} |")
    record += [
        "",
        "**Raw conserved paths are not homolog-clean.** Only "
        f"**{n_consistent}/{n_raw}** exact-string conserved paths map to the "
        "same canonical path in all three volumes; the remaining "
        f"{n_raw - n_consistent} contain at least one renamed relay. "
        + (f"Example: `{example.raw_conserved_path}` maps to FAFB "
           f"`{example.FAFB_mapped}` but BANC `{example.BANC_mapped}`."
           if example is not None else "")
        + f" The native-string conserved set ({n_raw}) must not be quoted as "
        "a homolog-conserved set.",
        "",
        "**Why the mapped conserved share stays low.** Mapping aligns "
        "FAFB and male-CNS strongly (shared FAFB+MCNS paths rise from "
        f"{result_df.iloc[0].shared_FAFB_MCNS} to "
        f"{result_df.iloc[1].shared_FAFB_MCNS:,}), but BANC contributes "
        f"only {len(relay_sets['BANC'])} relay types, "
        f"{banc_status.get('unmapped', 0)} are unmapped and "
        f"{banc_status.get('conflict', 0)} conflict, and only "
        f"{int(coverage.loc[coverage.dataset == 'BANC', 'all_relays_confident'].iloc[0]):,}/"
        f"{int(coverage.loc[coverage.dataset == 'BANC', 'paths'].iloc[0]):,} "
        "BANC native paths have all relays confidently mapped. The three-way "
        "exact sequence is limited by BANC's relay repertoire and path "
        "coverage, not by clock target naming.",
        "",
        "**Decision.** `89` is now the mapped basis; the `91` network uses "
        "the FAFB+MCNS shared mapped paths. Keep status provenance in the "
        "tables and quote the confident-only count alongside the all-status "
        "sensitivity; the native-string count is retained only as the "
        "audit baseline.",
        "",
        f"**Provenance.** DROCAT `{be.provenance()['drocat_sha']}`, "
        f"branch `{be.provenance()['drocat_branch']}`, dirty "
        f"`{be.provenance()['drocat_dirty']}`.",
    ]
    manifest = {
        "script": "analysis/90_r7r8_relay_naming_audit.py",
        "operation": "read-only relay naming audit for 89",
        "drocat_head": be.provenance()["drocat_sha"],
        "inputs": [f"data/clock-paths/R7_R8-to-clock/tables/21_type_pruned_paths_{s}.csv"
                   for s, _ in DATASETS.values()],
        "mapper": snap.metadata(),
        "outputs": {
            "relay_types": "data/clock-paths/R7_R8-to-clock/tables/22_relay_type_mapping.csv",
            "conservation": "data/clock-paths/R7_R8-to-clock/tables/22_path_conservation_by_naming.csv",
            "consistency": "data/clock-paths/R7_R8-to-clock/tables/22_raw_conserved_consistency.csv",
        },
        "counts": {
            "raw": result_df.iloc[0].to_dict(),
            "mapped": result_df.iloc[1].to_dict(),
            "confident": result_df.iloc[2].to_dict(),
            "raw_conserved_mapping_consistent": n_consistent,
            "raw_conserved": n_raw,
            "relay_types": {lab: len(relay_sets[lab]) for lab in LABELS},
            "relay_types_all3": len(relay_all3),
            "relay_types_union": len(relay_union),
        },
    }
    rec = cs.write_record(
        f"{be.PRODUCER}-r7r8-relay-naming-audit", manifest,
        record_md_lines=record)
    print(f"[90] record: {rec}")
    print("[90] DONE")


if __name__ == "__main__":
    main()
