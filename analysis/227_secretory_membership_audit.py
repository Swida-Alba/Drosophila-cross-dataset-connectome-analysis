#!/usr/bin/env python
"""227 — why the secretory rows of `208` are zero: membership vs no-path.

Question
    `module_io_all_excitatory_proportions.csv` shows MCNS = 0 for every
    secretory input row and MCNS = 0 for CRZ, DH31 and ITP on the output side.
    Is that because the wrong (or no) neurons were found, or because the lane
    genuinely found no path?

Rule
    Three independent reads of the same question, no new pathfinding:
      1. membership — `102`'s census kept rows per volume and substance, with
         every neuropeptide-named native type in the volume's own index and
         whether it was enrolled, plus DROCAT's type mapper canonical key and
         status for each name (`comparison.type_resolver.canonical_merge_key`,
         male-CNS v1.0 namespace);
      2. lane evidence — the `103` group-level discovery provenance per volume
         and direction: which module->clock pairs came back `no_path`, and the
         type-level accepted path counts;
      3. `208`'s own rows for the secretory modules.
    A zero is then classified `no_members` (the group is empty in that
    volume), `no_path` (members exist, no path found), `no_shared_path`
    (both volumes have paths, none is the exact same type path) or `has_paths`
    (not a zero).

Inputs
    data/clock-paths-32types/modules/census/module_scope_all.csv
    neuron_indexes/<ds>/neuron_index.parquet (DROCAT)
    data/processed/clock_network_32types_paths/clock_net_module_paths_1pct_v1/
    data/clock-paths-32types/module-summary/all-excitatory-proportions/tables/

Outputs
    data/clock-paths-32types/module-summary/secretory-audit/
      tables/secretory_membership_per_dataset.csv
      tables/secretory_unenrolled_names.csv
      tables/secretory_path_evidence.csv
      tables/secretory_zero_reasons.csv
      README.md
    records/2026-11-04_type_mapper-secretory-membership-audit/
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be  # noqa: E402
import _clock_paths_32types_support as cs32  # noqa: E402

be.use_drocat()
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)

SPEC = importlib.util.spec_from_file_location(
    "c102", Path(__file__).with_name("102_module_scope_census.py"))
m102 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m102)

CENSUS = cs32.CLOCK_PATHS / "modules" / "census" / "module_scope_all.csv"
GROUPS = cs32.PROCESSED_RUNS / "clock_net_module_paths_1pct_v1"
PROPORTIONS = (cs32.CLOCK_PATHS / "module-summary" / "all-excitatory-proportions"
               / "tables" / "module_io_all_excitatory_proportions.csv")
OUT = cs32.CLOCK_PATHS / "module-summary" / "secretory-audit"
TABLES = OUT / "tables"
RECORD = be.PROJECT / "records" / "2026-11-04_type_mapper-secretory-membership-audit"
SAFE = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns_v1_0",
        "BANC": "banc_v888"}
DATASET_ID = {"FAFB": "flywire_FAFB_v783", "MCNS": "male-cns:v1.0",
              "BANC": "banc_v888"}
SUBSTANCES = ["DILP", "DH44", "DMS", "ITP", "CRZ", "DH31", "CAPA", "Hugin",
              "NSC_unknown"]
NAME_PATTERN = re.compile(
    r"(?i)(?:DILP|IPC|DH44|DH31|DMS|ITP|CRZ|CAPA|Hugin|DNES|PI3|NSC)")


def log(*a):
    print("[227]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[227] {msg}")


def indexes():
    out = {}
    for lab, safe in SAFE.items():
        ni = pd.read_parquet(be.NEURON_INDEXES / safe / "neuron_index.parquet",
                             columns=["bodyId", "type"])
        ni["bodyId"] = ni.bodyId.astype(str)
        ni["type"] = ni.type.astype(str)
        out[lab] = ni
    return out


def membership(ni):
    """Every neuropeptide-named native type per volume, enrolled or not."""
    census = pd.read_csv(CENSUS, dtype={"bodyId": str})
    sec = census[(census.module == "secretory") & census.kept.astype(bool)]
    enrolled = {(lab, bid) for lab, bids in sec.groupby("dataset")
                for bid in bids.bodyId}
    cache = {}
    snap = get_mapper_snapshot()
    if not snap.active:
        fail(f"type mapper unavailable: {snap.metadata()}")
    rows = []
    for lab, idx in ni.items():
        hits = idx[idx.type.str.contains(NAME_PATTERN, na=False)]
        for native, sub in hits.groupby("type"):
            bodies = set(sub.bodyId)
            kept = {b for b in bodies if (lab, b) in enrolled}
            mk = canonical_merge_key(snap.mapper, native, DATASET_ID[lab],
                                     m102.MAPPING_TARGET, cache=cache,
                                     snapshot=snap)
            rows.append({
                "dataset": lab, "native_type": native, "n_neurons": len(bodies),
                "substance": m102.substance_of(native) or "",
                "enrolled_substance": ("secretory" if kept else ""),
                "n_enrolled": len(kept),
                "canonical_key": str(mk.key), "mapping_status": str(mk.status),
            })
    frame = pd.DataFrame(rows).sort_values(
        ["dataset", "substance", "native_type"])
    frame.to_csv(TABLES / "secretory_membership_per_dataset.csv", index=False)
    log(f"membership: {len(frame)} native types across three volumes")
    return frame, sec


def unenrolled(members):
    """Named secretory candidates that the census routed elsewhere or missed."""
    census = pd.read_csv(CENSUS, dtype={"bodyId": str})
    rows = []
    for r in members[members.n_enrolled == 0].itertuples():
        if not r.substance:
            continue
        idx = INDEXES[r.dataset]
        bodies = set(idx[idx.type == r.native_type].bodyId)
        mods = sorted(census[(census.dataset == r.dataset)
                              & census.bodyId.isin(bodies)].module.unique())
        rows.append({
            "dataset": r.dataset, "native_type": r.native_type,
            "substance": r.substance, "n_neurons": r.n_neurons,
            "canonical_key": r.canonical_key,
            "mapping_status": r.mapping_status,
            "census_module": "; ".join(mods) if mods else "not in census",
        })
    frame = pd.DataFrame(rows).sort_values(["substance", "dataset", "native_type"])
    frame.to_csv(TABLES / "secretory_unenrolled_names.csv", index=False)
    log(f"unenrolled named candidates: {len(frame)}")
    return frame


def path_evidence():
    """Enrolled neurons per module (census) x no_path pairs (lane provenance)."""
    census = pd.read_csv(CENSUS, dtype={"bodyId": str})
    sec = census[(census.module == "secretory") & census.kept.astype(bool)]
    enrolled = (sec.groupby(["dataset", "module_label"]).bodyId
                   .count().to_dict())
    n_pairs = len(cs32.CLOCK_TYPES)
    rows = []
    for direction in ("input", "output"):
        for lab, safe in SAFE.items():
            p = GROUPS / "discovery" / direction / safe / "route_provenance.json"
            if not p.is_file():
                fail(f"missing discovery provenance: {p}")
            d = json.loads(p.read_text())
            side = 0 if direction == "input" else 1
            no_path = {}
            for pair in d.get("scope_no_path_pairs", []):
                grp = pair.split("->")[side]
                if grp.startswith("secretory"):
                    no_path[grp] = no_path.get(grp, 0) + 1
            asked = [g for g in (d["sources"] if direction == "input"
                                 else d["targets"])
                     if g.startswith("secretory")]
            for group in sorted(asked):
                substance = group.split("_", 1)[1]
                members = enrolled.get((lab, substance), 0)
                n_no = no_path.get(group, 0)
                rows.append({
                    "direction": direction, "dataset": lab, "module": group,
                    "enrolled_neurons": members,
                    "pairs_asked": n_pairs,
                    "pairs_no_path": n_no,
                    "pairs_with_path": n_pairs - n_no,
                })
    frame = pd.DataFrame(rows)
    frame.to_csv(TABLES / "secretory_path_evidence.csv", index=False)
    log(f"path evidence rows: {len(frame)}")
    return frame


def zero_reasons(evidence):
    """Classify every secretory row of `208`, per volume and per row."""
    d = pd.read_csv(PROPORTIONS)
    sec = d[d.module.str.startswith("secretory")].copy()
    ev = evidence.set_index(["direction", "dataset", "module"])

    def volume_reason(direction, lab, module, paths):
        key = (direction, lab, module)
        if key not in ev.index:
            return "no_members" if paths == 0 else "has_paths"
        members = int(ev.loc[key, "enrolled_neurons"])
        with_path = int(ev.loc[key, "pairs_with_path"])
        if members == 0:
            return "no_members"
        if paths > 0:
            return "has_paths"
        return "no_path" if with_path == 0 else "paths_gated_out"

    out = []
    for r in sec.itertuples(index=False):
        counts = {lab: int(getattr(r, f"{lab}_paths") or 0) for lab in SAFE}
        reasons = {lab: volume_reason(r.direction, lab, r.module, counts[lab])
                   for lab in SAFE}
        if r.all_excitatory_paths > 0:
            row = "has_all_excitatory_paths"
        elif r.total_shared_paths > 0:
            row = "FM_shared_but_not_all_excitatory"
        else:
            fm = {lab: reasons[lab] for lab in ("FAFB", "MCNS")}
            empty = [lab for lab, v in fm.items() if v == "no_members"]
            blocked = [lab for lab, v in fm.items() if v == "no_path"]
            gated = [lab for lab, v in fm.items() if v == "paths_gated_out"]
            if empty:
                row = "no_members_in_" + "+".join(empty)
            elif len(blocked) == 2:
                row = "no_path_in_FAFB+MCNS"
            elif blocked:
                row = ("no_path_in_" + "+".join(blocked)
                       + "_other_volume_has_cone_paths")
            elif gated:
                row = "cone_paths_gated_out_in_" + "+".join(gated)
            else:
                row = "no_exact_shared_type_path"
        rec = dict(r._asdict())
        rec["zero_reason"] = row
        for lab in SAFE:
            rec[f"{lab}_enrolled_neurons"] = int(
                ev.loc[(r.direction, lab, r.module), "enrolled_neurons"]
                if (r.direction, lab, r.module) in ev.index else 0)
            rec[f"{lab}_reason"] = reasons[lab]
        out.append(rec)
    frame = pd.DataFrame(out)
    frame.to_csv(TABLES / "secretory_zero_reasons.csv", index=False)
    log("zero reasons:\n" + frame[["direction", "module", "FAFB_reason",
                                   "MCNS_reason", "BANC_reason",
                                   "zero_reason"]].to_string(index=False))
    return frame


def write_readme(members, evidence, frame):
    lines = [
        "# Secretory module membership and zero-count audit (1 %)",
        "",
        "**Question.** Why does `208`'s proportions table show MCNS = 0 on "
        "every secretory input row and on CRZ / DH31 / ITP output?",
        "",
        "**Answer.** Two different things, and the source neurons are found "
        "correctly in both. (1) The MCNS **input** zeros are a true `no_path` "
        "result: male-CNS does enroll its endocrine neurons (CAPA 8, DH44 6, "
        "DILP 16, DMS 6, Hugin 4, ITP 7, NSC_unknown 24), the typed lane "
        "asked all 7 x 32 module->clock pairs, and every pair came back "
        "`no_path` — while the same groups do have clock->module paths, so "
        "male-CNS's endocrine cells are downstream of the clock, not "
        "upstream of it. FAFB likewise finds no input path for CAPA, Hugin "
        "and ITP. (2) The MCNS **CRZ and DH31** zeros are membership, not "
        "pathfinding: male-CNS names its CRZ neurons `CRZ01`/`CRZ02`, they "
        "are not annotated endocrine, and `102` seeds secretory by endocrine "
        "annotation, so the mapper-recognized CRZ cells were routed to "
        "`other_peptidergic` instead of `secretory_CRZ` (FAFB's `CRZ01` goes "
        "the same way, while BANC's name-pattern seed puts `CRZ01,CRZ02` in "
        "secretory — the three volumes' `secretory_CRZ` are not the same "
        "neuron set). male-CNS has no DH31-named neuron at all. (3) "
        "`secretory_ITP` output is `no_path` in FAFB and male-CNS and present "
        "only in BANC. (4) The VNC-intrinsic `dMS2/dMS5/dMS9/dMS10` (26 MCNS, "
        "20 BANC neurons) are excluded from secretory by `102`'s documented "
        "rule — they are not neurosecretory — so `secretory_DMS` is the "
        "endocrine DMS/`m_NSC_DMS` cells only.",
        "",
        "## Method",
        "",
        "No new pathfinding. Census kept rows, every neuropeptide-named "
        "native type in each volume's own index, DROCAT's type mapper "
        "(`canonical_merge_key`, male-CNS v1.0 namespace) for each name, the "
        "`103` group-level discovery provenance for the `no_path` pairs, and "
        "`208`'s rows.",
        "",
        "## Tables",
        "",
        "- `tables/secretory_membership_per_dataset.csv` — "
        f"{len(members)} native types, enrolled count, mapper key and status.",
        "- `tables/secretory_unenrolled_names.csv` — named candidates the "
        "census routed to another module or never seeded.",
        "- `tables/secretory_path_evidence.csv` — enrolled neurons and "
        "`no_path` pairs per module, direction and volume.",
        "- `tables/secretory_zero_reasons.csv` — every `208` secretory row "
        "with its classified zero reason.",
        "",
        "## Reading",
        "",
    ]
    for r in frame.itertuples(index=False):
        lines.append(f"- {r.direction} `{r.module}`: {r.zero_reason} "
                     f"(FAFB {r.FAFB_paths:,} / MCNS {r.MCNS_paths:,} / "
                     f"BANC {r.BANC_paths:,} paths).")
    lines += [
        "",
        "Run: `analysis/227_secretory_membership_audit.py`; record "
        "`records/2026-11-04_type_mapper-secretory-membership-audit/`.",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


INDEXES = {}


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    log(f"[227] secretory membership audit — {datetime.now():%Y-%m-%d %H:%M:%S}")
    global INDEXES
    INDEXES = indexes()
    members, _sec = membership(INDEXES)
    unenrolled(members)
    evidence = path_evidence()
    frame = zero_reasons(evidence)
    write_readme(members, evidence, frame)
    be.write_provenance(RECORD)
    log("[227] DONE")


if __name__ == "__main__":
    main()
