#!/usr/bin/env python
"""102 — module scope census for the clock input/output path campaign.

Question
    Which bodyIds implement each requested sensory, modulatory, secretory,
    EB/FB and descending module in FAFB, male-CNS and BANC; which canonical
    labels are conserved (3 volumes), shared (2) or unique (1); and which
    bodyId belongs to exactly one module under the plan's exclusive
    precedence?

Inputs
    neuron_indexes/<ds>/neuron_index.parquet
    data/clock_native/fafb_circadian_clock.csv
    data/clock_validated_expanded/MCNS_validated_245.csv
    data/clock_validated_expanded/BANC_validated_198.csv
    DROCAT comparison.type_resolver canonical_merge_key (male-CNS v1.0)

Outputs
    data/clock-paths/modules/census/module_seed_census.csv
    data/clock-paths/modules/census/module_scope_<module>.csv
    data/clock-paths/modules/census/dropped_unique_<module>.csv
    data/clock-paths/modules/census/module_label_support.csv
    data/clock-paths/modules/census/module_overlap.csv
    data/clock-paths/modules/census/module_summary.csv
    data/clock-paths/modules/census/excluded_unresolved.csv
    records/<date>_type_mapper-module-scope-census/

Rule
    One primary module per bodyId, assigned by the precedence
    EB/FB > secretory > amine > descending > thermo/hygro > visceral >
    sensory ascending > other peptidergic. The sleep module is removed:
    ER5/ER2 -> EB, AstA1 -> other peptidergic. Conservation is
    classified on a module label: the canonical key for amines, thermo,
    visceral, sensory ascending, serotonin and other peptidergic; the
    substance group for secretory; the PFR/PFG/OA family for octopamine/
    tyramine; the seven DN families for descending; EB uses the ER family,
    FB the mapper/normalized FAFB family, and AstA1 is an other-peptidergic
    type. Only conserved and shared labels are run.
    Unique labels are written to the dropped table with their bodyIds.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _clock_network_support as cs  # noqa: E402
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from comparison.type_resolver import (  # noqa: E402
    canonical_merge_key, get_mapper_snapshot)

DATASETS = {
    "FAFB": ("flywire_FAFB_v783", "flywire_FAFB_v783"),
    "MCNS": ("male-cns:v1.0", "male-cns_v1_0"),
    "BANC": ("banc_v888", "banc_v888"),
}
LABELS = ["FAFB", "MCNS", "BANC"]
MAPPING_TARGET = "male-cns:v1.0"
UNKNOWN_TYPES = {"", "unknown", "nan", "none", "na", "n/a", "unclear"}
DIRECTIONS = {"input": "module -> clock", "output": "clock -> module",
              "both": "both directions"}
PRECEDENCE = {
    "EB": 0,
    "FB": 0,
    "secretory": 1,
    "dopamine": 2,
    "octopamine_tyramine": 2,
    "serotonin": 2,
    "descending": 4,
    "thermo_hygro": 5,
    "visceral": 6,
    "sensory_ascending": 7,
    "other_peptidergic": 8,
}
CENSUS = cs.CLOCK_PATHS / "modules" / "census"

SECRETORY_SEEDS = {
    "FAFB": dict(field="super_class", values=["endocrine"]),
    "MCNS": dict(field="superclass",
                 values=["cb_endocrine", "vnc_endocrine"]),
    # Case-sensitive: `m_NSC_DMS` is an NSC, while the VNC-intrinsic
    # `dMS2`/`dMS5`/`dMS9`/`dMS10` are not neurosecretory and are excluded.
    "BANC": dict(field="type",
                 pattern=r"(?:NSC|DILP|IPC|DH44|DMS|ITP|CRZ|Hugin|CAPA)"),
}
DESCENDING_SEEDS = {
    "FAFB": dict(field="super_class", values=["descending"]),
    "MCNS": dict(field="superclass", values=["descending_neuron"]),
    "BANC": dict(field="super_class", values=["descending"]),
}
THERMO_SEEDS = {
    "FAFB": dict(field="cell_class",
                 values=["thermosensory", "hygrosensory"]),
    "MCNS": dict(field="class", values=["thermosensory", "hygrosensory"]),
    "BANC": dict(field="Function", values=["thermosensory", "hygrosensory"]),
}
VISCERAL_SEEDS = {
    # The nerve proxy also carries NSCs, motor axons and gustatory neurons;
    # keep only the native pharyngeal sensory groups.
    "FAFB": dict(field="type",
                 pattern=r"(?i)^(?:accessory_)?pharyngeal_nerve_sensory_group"),
    "MCNS": dict(field="subclass", values=["pharyngeal sensillum"]),
    "BANC": dict(field="Function",
                 values=["visceral_mechanosensation",
                         "visceral_chemosensation"]),
}
SENSORY_ASCENDING_SEEDS = {
    # FAFB's `ascending` is the brain-side counterpart; it is a candidate
    # pool, not a clean sensory roster. Only labels shared with MCNS/BANC
    # survive the support gate.
    "FAFB": dict(field="super_class", values=["ascending"]),
    "MCNS": dict(field="superclass", values=["sensory_ascending"]),
    "BANC": dict(field="super_class", values=["sensory_ascending"]),
}
AMINE_SEEDS = {
    "dopamine": {
        "FAFB": dict(field="type", pattern=r"^(?:PAM|PPL|PAL0[123])"),
        "MCNS": dict(field="type", pattern=r"^(?:PAM|PPL|PAL0[123])"),
        "BANC": dict(field="type", pattern=r"^(?:PAM|PPL|PAL0[123])"),
    },
    "octopamine_tyramine": {
        "FAFB": dict(field="type", pattern=r"^(?:OA-|PFR|PFG)"),
        "MCNS": dict(field="type", pattern=r"^(?:OA-|PFR|PFG)"),
        "BANC": dict(field="type", pattern=r"^(?:OA-|PFR|PFG)"),
    },
    "serotonin": {
        "MCNS": dict(field="consensusNt", values=["serotonin"]),
        "BANC": dict(field="Verified NT type", values=["serotonin"]),
    },
}
EB_SEEDS = {
    lab: dict(field="type", pattern=r"^(?:ER\d|EB)") for lab in LABELS
}
FB_SEEDS = {
    lab: dict(field="type", pattern=r"^(?:FB|CB\.FB)") for lab in LABELS
}
PEPTIDE_SEEDS = {
    lab: dict(field="type",
              pattern=r"(?i)^(?:AstA|AstC|NPF|sNPF|ITP|PDF|DH31|DH44|"
                      r"CRZ|Hugin|Tk|LK|Mip|Proc|Nplp|FMRFa)")
    for lab in LABELS
}
SECRETORY_SUBSTANCES = [
    "DILP", "DH44", "DMS", "ITP", "CRZ", "DH31", "CAPA", "Hugin",
    "NSC_unknown",
]
DN_FAMILIES = ["DNge", "DNpe", "DNg", "DNp", "DNd", "DNc", "DN_other"]


def log(*a):
    print(*a, flush=True)


def is_untyped(value):
    return str(value or "").strip().lower() in UNKNOWN_TYPES


def substance_of(native_type):
    t = str(native_type).strip()
    u = t.upper()
    if "DILP" in u or u.startswith("IPC"):
        return "DILP"
    if "DH44" in u:
        return "DH44"
    if "DMS" in u or u.startswith("DMS") or u.startswith("_DMS"):
        return "DMS"
    if "DH31" in u:
        return "DH31"
    if "ITP" in u:
        return "ITP"
    if "CRZ" in u:
        return "CRZ"
    if "CAPA" in u:
        return "CAPA"
    if "HUGIN" in u:
        return "Hugin"
    if (u.startswith("DNES") or u.startswith("PI3")
            or "NSC" in u or u in ("M-NSC", "L-NSC")):
        return "NSC_unknown"
    return None


def dn_family(native_type):
    t = str(native_type).strip()
    if t.startswith("DNge"):
        return "DNge"
    if t.startswith("DNpe"):
        return "DNpe"
    if t.startswith("DNg"):
        return "DNg"
    if t.startswith("DNp"):
        return "DNp"
    if t.startswith("DNd"):
        return "DNd"
    if t.startswith("DNc"):
        return "DNc"
    return "DN_other"


def oat_label(canonical_key):
    k = str(canonical_key)
    if k.startswith("PFR"):
        return "PFR"
    if k.startswith("PFG"):
        return "PFG"
    return k


def select_mask(df, spec):
    field = spec["field"]
    if field not in df.columns:
        return pd.Series(False, index=df.index)
    s = df[field].where(df[field].notna()).astype(str)
    if spec.get("values") is not None:
        return s.isin([str(v) for v in spec["values"]])
    if spec.get("pattern") is not None:
        return s.str.contains(spec["pattern"], regex=True, na=False)
    if spec.get("contains") is not None:
        return s.str.contains(spec["contains"], case=False, regex=False,
                              na=False)
    if spec.get("nonnull"):
        return s.str.strip().str.len() > 0
    raise ValueError(f"selector has no condition: {spec}")


def load_indexes():
    frames, clock = {}, {}
    for lab, (_, safe) in DATASETS.items():
        d = pd.read_parquet(be.NEURON_INDEXES / safe
                            / "neuron_index.parquet")
        d["bodyId"] = d["bodyId"].astype(str)
        d["type"] = d["type"].where(d["type"].notna()).astype(str).str.strip()
        frames[lab] = d
    for lab, path in {
        "FAFB": cs.FAFB_CSV,
        "MCNS": cs.MCNS_CSV,
        "BANC": cs.BANC_CSV,
    }.items():
        ids = pd.read_csv(path, dtype=str)["bodyId"].astype(str)
        clock[lab] = set(ids)
    return frames, clock


def add_mapping(frames, mapper):
    cache = {}
    for lab, d in frames.items():
        types = sorted(set(d["type"]))
        table = {}
        for t in types:
            if is_untyped(t):
                table[t] = ("", "untyped")
                continue
            mk = canonical_merge_key(
                mapper, t, DATASETS[lab][0], MAPPING_TARGET, cache=cache)
            key = str(mk.key).strip()
            status = str(mk.status).strip()
            if key.lower() in UNKNOWN_TYPES:
                key = ""
            table[t] = (key, status)
        d["canonical_key"] = d["type"].map(lambda t: table[t][0])
        d["mapping_status"] = d["type"].map(lambda t: table[t][1])
    return frames


def type_key_of(module, native_type, canonical_key):
    """Type-level key for the page labels.

    EB: the ER family (strip the MCNS/BANC subtype suffix) so the FAFB
    family and the MCNS/BANC subdivisions can match. FB: the mapper key
    where it maps, else strip the FAFB CB. prefix and the instance digits.
    Other modules: the mapper canonical key unchanged.
    """
    key = str(canonical_key)
    if module == "EB":
        return re.sub(r"_[a-e]$", "", key)
    if module == "FB" and key.startswith("CB.FB"):
        return re.sub(r"\d+$", "", key[3:])
    return key


def base_rows(lab, df, spec, module, submodule, precedence, label_fn,
              filter_label=None):
    rows, audit = [], {
        "dataset": lab, "module": module, "submodule": submodule,
        "rule": spec.get("rule", spec["field"] + " selector"),
        "seed_rows": 0, "untyped_rows": 0, "unmapped_rows": 0,
        "clock_excluded_rows": 0, "typed_rows": 0, "labelled_rows": 0,
    }
    sub = df[select_mask(df, spec)]
    audit["seed_rows"] = len(sub)
    for r in sub.itertuples():
        if is_untyped(r.type):
            audit["untyped_rows"] += 1
            continue
        if not str(r.canonical_key).strip():
            audit["unmapped_rows"] += 1
            continue
        if str(r.bodyId) in CLOCK_IDS[lab]:
            audit["clock_excluded_rows"] += 1
            continue
        audit["typed_rows"] += 1
        label = label_fn(r.type, r.canonical_key)
        if filter_label is not None and label != filter_label:
            continue
        audit["labelled_rows"] += 1
        rows.append({
            "dataset": lab, "bodyId": str(r.bodyId),
            "module": module, "submodule": submodule,
            "native_type": str(r.type),
            "canonical_key": str(r.canonical_key),
            "mapping_status": str(r.mapping_status),
            "module_label": label,
            "type_key": type_key_of(module, r.type, r.canonical_key),
            "precedence": precedence,
        })
    return pd.DataFrame(rows), audit


def derived_rows(lab, df, ref_keys, module, submodule, precedence, label_fn,
                 source_note):
    rows = []
    sub = df[df["canonical_key"].isin(ref_keys)]
    for r in sub.itertuples():
        if is_untyped(r.type) or not str(r.canonical_key).strip():
            continue
        if str(r.bodyId) in CLOCK_IDS[lab]:
            continue
        label = label_fn(r.type, r.canonical_key)
        rows.append({
            "dataset": lab, "bodyId": str(r.bodyId),
            "module": module, "submodule": submodule,
            "native_type": str(r.type),
            "canonical_key": str(r.canonical_key),
            "mapping_status": str(r.mapping_status),
            "module_label": label,
            "type_key": type_key_of(module, r.type, r.canonical_key),
            "precedence": precedence,
        })
    audit = {
        "dataset": lab, "module": module, "submodule": submodule,
        "rule": source_note, "seed_rows": len(sub),
        "untyped_rows": 0, "unmapped_rows": 0,
        "clock_excluded_rows": 0,
        "typed_rows": len(sub), "labelled_rows": len(rows),
    }
    return pd.DataFrame(rows), audit


def build_candidates(frames):
    specs = [
        ("EB", "EB", EB_SEEDS, lambda t, k: type_key_of("EB", t, k), None),
        ("FB", "FB", FB_SEEDS, lambda t, k: type_key_of("FB", t, k), None),
        ("thermo_hygro", "thermo_hygro", THERMO_SEEDS,
         lambda t, k: k, None),
        ("sensory_ascending", "sensory_ascending", SENSORY_ASCENDING_SEEDS,
         lambda t, k: k, None),
        ("visceral", "visceral", VISCERAL_SEEDS,
         lambda t, k: k, None),
        ("dopamine", "dopamine", AMINE_SEEDS["dopamine"],
         lambda t, k: k, None),
        ("octopamine_tyramine", "octopamine_tyramine",
         AMINE_SEEDS["octopamine_tyramine"], lambda t, k: oat_label(k), None),
        ("serotonin", "serotonin", AMINE_SEEDS["serotonin"],
         lambda t, k: k, None),
        ("other_peptidergic", "other_peptidergic", PEPTIDE_SEEDS,
         lambda t, k: k, None),
    ]
    for substance in SECRETORY_SUBSTANCES:
        specs.append(("secretory", "secretory", SECRETORY_SEEDS,
                      lambda t, k: substance_of(t), substance))
    for family in DN_FAMILIES:
        specs.append(("descending", "descending", DESCENDING_SEEDS,
                      lambda t, k: dn_family(t), family))

    frames_out, audits = [], []
    for module, submodule, seeds, label_fn, filter_label in specs:
        mod_frames = []
        for lab in LABELS:
            if lab not in seeds:
                continue
            spec = dict(seeds[lab])
            spec.setdefault("rule", f"{lab} native selector")
            f, audit = base_rows(
                lab, frames[lab], spec, module, submodule,
                PRECEDENCE[module], label_fn, filter_label)
            mod_frames.append(f)
            audits.append(audit)
        if not mod_frames:
            continue
        base = pd.concat(mod_frames, ignore_index=True)

        if module == "serotonin" and not base.empty:
            # DPM is serotonergic but its BANC verified call is
            # `serotonin,gaba`; the exact-value selector above misses it.
            dpm_frames = []
            for lab in LABELS:
                f, audit = base_rows(
                    lab, frames[lab],
                    dict(field="type", values=["DPM"],
                         rule="DPM published serotonergic identity"),
                    module, submodule, PRECEDENCE[module], label_fn, None)
                dpm_frames.append(f)
                audits.append(audit)
            base = pd.concat([base] + dpm_frames, ignore_index=True)
            ref = set(base.loc[base["canonical_key"].str.len() > 0,
                              "canonical_key"])
            ff, audit = derived_rows(
                "FAFB", frames["FAFB"], ref, module, submodule,
                PRECEDENCE[module], label_fn,
                "derived: FAFB canonical key in MCNS+BANC serotonin labels")
            base = pd.concat([base, ff], ignore_index=True)
            audits.append(audit)
        if module == "visceral" and not base.empty:
            banc = base[base.dataset == "BANC"]
            ref = {k for k in banc["canonical_key"]
                   if k and not k.startswith("banc_v888:")}
            for lab in ("MCNS", "FAFB"):
                ff, audit = derived_rows(
                    lab, frames[lab], ref, module, submodule,
                    PRECEDENCE[module], label_fn,
                    f"derived: {lab} canonical key in BANC visceral labels")
                base = pd.concat([base, ff], ignore_index=True)
                audits.append(audit)
        frames_out.append(base.drop_duplicates(
            ["dataset", "bodyId", "module", "submodule", "module_label"]))
    return pd.concat(frames_out, ignore_index=True), audits


def assign(cand):
    ordered = cand.sort_values(
        ["dataset", "bodyId", "precedence", "module", "submodule"])
    assigned = ordered.drop_duplicates(["dataset", "bodyId"], keep="first")
    counts = (cand.groupby(["dataset", "bodyId"])
              .agg(candidate_modules=("module", lambda s: ";".join(
                       sorted(set(s)))),
                   candidate_submodules=("submodule", lambda s: ";".join(
                       sorted(set(s)))),
                   n_candidates=("module", "size"))
              .reset_index())
    overlap = counts[counts.n_candidates > 1].merge(
        assigned[["dataset", "bodyId", "module", "submodule",
                  "precedence"]],
        on=["dataset", "bodyId"], how="left")
    overlap = overlap.rename(columns={
        "module": "assigned_module", "submodule": "assigned_submodule"})
    overlap["reason"] = (
        "highest precedence: " + overlap["assigned_module"]
        + " (" + overlap["precedence"].astype(str) + ")")
    return assigned, overlap


def classify_support(assigned):
    rows, support_rows = [], []
    for (module, submodule), sub in assigned.groupby(["module", "submodule"]):
        if sub.empty:
            continue
        vols = (sub.groupby("module_label")["dataset"]
                .agg(lambda s: ";".join(sorted(set(s)))).to_dict())
        n = {k: (3 if len(set(v.split(";"))) == 3
                 else 2 if len(set(v.split(";"))) == 2 else 1)
             for k, v in vols.items()}
        for label, group in sub.groupby("module_label"):
            support = n[label]
            kind = {3: "conserved", 2: "shared", 1: "unique"}[support]
            for r in group.itertuples():
                rows.append({
                    "dataset": r.dataset, "bodyId": r.bodyId,
                    "module": module, "submodule": submodule,
                    "native_type": r.native_type,
                    "canonical_key": r.canonical_key,
                    "mapping_status": r.mapping_status,
                    "module_label": label,
                    "type_key": getattr(r, "type_key", r.canonical_key),
                    "volumes": vols[label],
                    "support": kind, "kept": support >= 2,
                    "drop_reason": ("" if support >= 2 else
                                    "module label present in 1 volume"),
                })
            support_rows.append({
                "module": module, "submodule": submodule,
                "module_label": label, "volumes": vols[label],
                "support": kind,
                "n_bodyIds": len(group),
                "n_FAFB": int((group.dataset == "FAFB").sum()),
                "n_MCNS": int((group.dataset == "MCNS").sum()),
                "n_BANC": int((group.dataset == "BANC").sum()),
                "native_types": ";".join(sorted(set(group.native_type))),
                "mapping_statuses": ";".join(sorted(
                    set(group.mapping_status))),
            })
    return pd.DataFrame(rows), pd.DataFrame(support_rows)


def summary(assigned, classified, cand):
    rows = []
    for (module, submodule), sub in classified.groupby(["module", "submodule"]):
        csub = cand[(cand.module == module) & (cand.submodule == submodule)]
        for lab in LABELS:
            d = sub[sub.dataset == lab]
            cand_n = int((csub.dataset == lab).sum())
            rows.append({
                "module": module, "submodule": submodule,
                "dataset": lab, "direction": DIRECTIONS[
                    "input" if module in (
                        "thermo_hygro", "sensory_ascending", "visceral",
                        "EB", "FB")
                    else "output" if module == "descending" else "both"],
                "precedence": PRECEDENCE[module],
                "candidate_bodyIds": cand_n,
                "assigned_bodyIds": len(d),
                "kept_bodyIds": int(d.kept.sum()),
                "dropped_unique_bodyIds": int((~d.kept).sum()),
                "kept_labels": d.loc[d.kept, "module_label"].nunique(),
                "conserved_labels": d.loc[
                    d.support == "conserved", "module_label"].nunique(),
                "shared_labels": d.loc[
                    d.support == "shared", "module_label"].nunique(),
                "unique_labels": d.loc[
                    d.support == "unique", "module_label"].nunique(),
                "volume_present": bool(d.kept.any()),
            })
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description="102 module scope census")
    ap.add_argument("--stamp", default="v1")
    args = ap.parse_args()
    log(f"[102] module scope census — {datetime.now():%Y-%m-%d %H:%M:%S}")
    global CLOCK_IDS
    frames, CLOCK_IDS = load_indexes()
    snap = get_mapper_snapshot()
    if not snap.loaded:
        cs.fail(f"type mapper unavailable: {snap.metadata()}")
    frames = add_mapping(frames, snap.mapper)
    cand, audits = build_candidates(frames)
    cand = cand.drop_duplicates(
        ["dataset", "bodyId", "module", "submodule", "module_label"])
    assigned, overlap = assign(cand)
    classified, label_support = classify_support(assigned)
    summ = summary(assigned, classified, cand)

    # Gates
    if assigned.duplicated(["dataset", "bodyId"]).any():
        cs.fail("a bodyId was assigned to more than one module")
    if set(assigned.dataset) - set(LABELS):
        cs.fail("unexpected dataset in assignment")
    for lab in LABELS:
        if set(assigned.loc[assigned.dataset == lab, "bodyId"]) & CLOCK_IDS[lab]:
            cs.fail(f"{lab}: a clock bodyId entered a module")
    dpm = classified[(classified.native_type == "DPM")]
    if len(dpm):
        if set(dpm.module) != {"serotonin"}:
            cs.fail(f"DPM assigned outside serotonin: {set(dpm.module)}")
    pal = classified[classified.native_type.isin(["PAL01", "PAL02", "PAL03"])]
    if len(pal) and set(pal.module) != {"dopamine"}:
        cs.fail(f"PAL assigned outside dopamine: {set(pal.module)}")
    if not (classified.loc[classified.support == "unique", "kept"] == False).all():
        cs.fail("a unique label is marked kept")
    if not (classified.loc[classified.support != "unique", "kept"] == True).all():
        cs.fail("a conserved/shared label is marked dropped")

    CENSUS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(audits).to_csv(CENSUS / "module_seed_census.csv", index=False)
    classified.to_csv(CENSUS / "module_scope_all.csv", index=False)
    for module, sub in classified.groupby("module"):
        sub.to_csv(CENSUS / f"module_scope_{module}.csv", index=False)
        sub[~sub.kept].to_csv(
            CENSUS / f"dropped_unique_{module}.csv", index=False)
    label_support.to_csv(CENSUS / "module_label_support.csv", index=False)
    overlap.to_csv(CENSUS / "module_overlap.csv", index=False)
    summ.to_csv(CENSUS / "module_summary.csv", index=False)

    conflicts = classified[classified.mapping_status == "conflict"].copy()
    if len(conflicts):
        conflicts = (conflicts.groupby(
            ["dataset", "module", "submodule", "native_type",
             "canonical_key", "module_label", "support", "kept"])
            .size().reset_index(name="n_bodyIds"))
    conflicts.to_csv(CENSUS / "module_mapping_conflicts.csv", index=False)

    # Unresolved exclusions and the audit findings that are not a bodyId row.
    excluded = []
    for a in audits:
        if a["untyped_rows"]:
            excluded.append({
                "dataset": a["dataset"], "module": a["module"],
                "submodule": a["submodule"], "kind": "untyped_seed",
                "n": a["untyped_rows"],
                "reason": "native type empty/Unknown; cannot map or pathfind",
            })
        if a["unmapped_rows"]:
            excluded.append({
                "dataset": a["dataset"], "module": a["module"],
                "submodule": a["submodule"], "kind": "unmapped_label",
                "n": a["unmapped_rows"],
                "reason": "canonical key empty; no cross-volume label",
            })
        if a["clock_excluded_rows"]:
            excluded.append({
                "dataset": a["dataset"], "module": a["module"],
                "submodule": a["submodule"], "kind": "clock_bodyId",
                "n": a["clock_excluded_rows"],
                "reason": "clock anchor excluded from module source/target",
            })
    excluded += [
        {"dataset": "FAFB/MCNS/BANC", "module": "sleep", "submodule": "removed",
         "kind": "scope_change", "n": 0,
         "reason": "sleep module removed 2026-10-26: ER5/ER2 -> EB, "
                   "AstA1 -> other_peptidergic; dFB/FB2* and EB R3/R4 "
                   "enter FB/EB as native types"},
        {"dataset": "BANC", "module": "serotonin", "submodule": "serotonin",
         "kind": "selector_caveat", "n": 225,
         "reason": "rows with serotonin as a co-transmitter or a different "
                   "primary call excluded; only exact Verified NT type "
                   "serotonin (88) plus DPM (2) are used"},
        {"dataset": "FAFB", "module": "visceral", "submodule": "visceral",
         "kind": "crosswalk_gap", "n": 170,
         "reason": "four native pharyngeal sensory group labels have no "
                   "MCNS/BANC canonical match; dropped as unique"},
    ]
    pd.DataFrame(excluded).to_csv(
        CENSUS / "excluded_unresolved.csv", index=False)

    runnable = summ[summ.volume_present].groupby(
        ["module", "submodule"]).size()
    not_runnable = sorted(set(
        zip(summ.module, summ.submodule)) - set(runnable.index))
    log("[102] assigned rows: " + ", ".join(
        f"{m} {len(g)}" for m, g in assigned.groupby("module")))
    log("[102] kept rows by submodule:")
    for (m, s), g in classified[classified.kept].groupby(
            ["module", "submodule"]):
        log(f"  {m}/{s}: {len(g)} bodyIds, "
            f"{g.module_label.nunique()} labels, "
            f"{g.dataset.nunique()} volumes")
    if not_runnable:
        log(f"[102] not runnable (no kept bodyIds): {not_runnable}")

    record = cs.write_record(
        f"{be.PRODUCER}-module-scope-census",
        {
            "script": "analysis/102_module_scope_census.py",
            "operation": "module scope census and exclusive assignment",
            "drocat_head": be.provenance()["drocat_sha"],
            "mapper": snap.metadata(),
            "precedence": PRECEDENCE,
            "counts": {
                "candidate_rows": len(cand),
                "assigned_rows": len(assigned),
                "overlap_bodyIds": len(overlap),
                "kept_bodyIds": int(classified.kept.sum()),
                "dropped_unique_bodyIds": int((~classified.kept).sum()),
                "runnable_submodules": [list(x) for x in runnable.index],
                "not_runnable_submodules": [list(x) for x in not_runnable],
            },
            "outputs": str(CENSUS.relative_to(be.PROJECT)),
        },
        record_md_lines=[
            f"# 102 — module scope census  ({datetime.now():%Y-%m-%d})",
            "",
            "**Question.** Which bodyIds implement each requested module,",
            "which labels are conserved/shared/unique, and which bodyId",
            "has exactly one primary module?",
            "",
            "**Scope.** The exclusive precedence is EB/FB > secretory NSCs",
            "> amines > descending DN families > thermo/hygro > visceral >",
            "sensory ascending > other peptidergic. The sleep module is",
            "removed (ER5/ER2 -> EB, AstA1 -> other peptidergic).",
            "Conservation is on the module label described in the script",
            "docstring; secretory conserves by substance, OA/TA by",
            "PFR/PFG/OA family, descending by DN family.",
            "",
            "**Findings.** Visceral has only one cross-volume label",
            "(`SNxx17`, MCNS+BANC); the FAFB/MCNS pharyngeal native labels",
            "are all single-volume and are in the dropped table. BANC",
            "serotonin uses exact `Verified NT type=serotonin` plus DPM;",
            "co-transmitter rows are excluded. dFB/FB2* and EB R3/R4 are",
            "now EB/FB native types; no sleep group remains.",
            "",
            "**Kept bodyIds.** " + "; ".join(
                f"{m}/{s} {len(g)}"
                for (m, s), g in classified[classified.kept].groupby(
                    ["module", "submodule"])),
            "",
            "**Dropped unique.** " + "; ".join(
                f"{m}/{s} {len(g)}"
                for (m, s), g in classified[~classified.kept].groupby(
                    ["module", "submodule"])),
            "",
            "**Not runnable.** " + (", ".join(
                f"{m}/{s}" for m, s in not_runnable) if not_runnable
                else "none"),
            "",
            "**Outputs.** `module_seed_census.csv`, `module_scope_*.csv`,",
            "`dropped_unique_*.csv`, `module_label_support.csv`,",
            "`module_overlap.csv`, `module_summary.csv`,",
            "`excluded_unresolved.csv`, `module_mapping_conflicts.csv`.",
        ])
    log(f"[102] record: {record}")
    log("[102] DONE")


if __name__ == "__main__":
    main()
