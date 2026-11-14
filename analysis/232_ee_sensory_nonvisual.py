#!/usr/bin/env python
"""232 — the non-visual sensory share of the two-layer E→E clock input.

Question
    Of the E→E (L2→L1→clock, both hops ACh) input to the clock, how much
    comes from **sensory** sources other than vision, and which modalities
    and types carry it?

Inputs
    data/clock-upstream-2hop/hypothesis_inhibition_wrap/tables/
        14_ee_input_by_type.csv      (187: L2 E→E routes by upstream type)
        15_ee_input_by_category.csv  (187: published category shares)

Outputs
    data/clock-upstream-2hop/hypothesis_inhibition_wrap/tables/
        16_ee_sensory_nonvisual_by_modality.csv
        17_ee_sensory_nonvisual_by_type.csv
    records/<date>_type_mapper-ee-sensory-nonvisual/
        record.md, run_manifest.json, provenance.json

Method
    Display/aggregation pass over `187`'s `14` table; no path is recounted.
    A row is non-visual sensory when its cell_class (FAFB, else MCNS) is a
    sensory modality (hygro/thermo/olfactory/gustatory/mechano/proprio/
    auditory/nociceptive/unknown_sensory) or its superclass is
    sensory/vnc_sensory/olfactory, and it is not visual. Modality is the
    cell_class; weights are the FAFB/MCNS/mean path_weight of `14`.

Rule
    The published `sensory_other` category undercounts this set: MCNS maps
    `cb_sensory` to `central`, so several thermo/hygro/ORN/gustatory types
    are `central` there. This cut uses the modality cell_class, which is
    consistent across volumes, and is a superset of `sensory_other`.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import drocat_backend as be  # noqa: E402

OUT = ROOT / "data" / "clock-upstream-2hop" / "hypothesis_inhibition_wrap"
TABLES = OUT / "tables"
SRC = TABLES / "14_ee_input_by_type.csv"
CAT = TABLES / "15_ee_input_by_category.csv"
SRC208 = (ROOT / "data" / "clock-paths-32types" / "module-summary"
          / "all-excitatory-proportions" / "tables"
          / "module_io_all_excitatory_proportions.csv")
SENSORY_MODULES = ["thermo_hygro", "sensory_ascending"]

MODALITY = {
    "hygrosensory": "humidity (HRN)",
    "thermosensory": "temperature (TRN)",
    "olfactory": "olfaction (ORN)",
    "gustatory": "gustation (LB/PhG)",
    "unknown_sensory": "unknown sensory",
    "mechanosensory": "mechanosensory",
    "proprioceptive": "proprioceptive",
    "auditory": "auditory",
    "nociceptive": "nociceptive",
}
SENSORY_SUPER = {"sensory", "vnc_sensory", "olfactory"}


def log(*a):
    print("[232]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[232] {msg}")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def main():
    t = pd.read_csv(SRC)
    cc = t.cell_class_FAFB.fillna(t.cell_class_MCNS).fillna("")
    sc = t.superclass_FAFB.fillna(t.superclass_MCNS).fillna("")
    cat = t.category_FAFB.fillna(t.category_MCNS)
    total = float(t.path_weight_mean.sum())

    is_sens = (cc.isin(MODALITY) | sc.isin(SENSORY_SUPER))
    is_sens &= ~cat.eq("visual") & ~cc.eq("visual")
    s = t[is_sens].copy()
    s["modality"] = cc[is_sens].map(MODALITY).fillna("sensory (unspecified)")
    s["share_of_EE"] = s.path_weight_mean / total

    # gate: every published sensory_other row (non-visual) must be present
    pub = t[cat.eq("sensory_other")]
    missing = set(pub.upstream_key) - set(s.upstream_key)
    if missing:
        fail(f"published sensory_other rows missing: {sorted(missing)}")

    by_type = s.sort_values("path_weight_mean", ascending=False)[
        ["upstream_key", "modality", "category_FAFB", "category_MCNS",
         "superclass_FAFB", "cell_class_FAFB", "cell_class_MCNS",
         "path_weight_FAFB", "path_weight_MCNS", "path_weight_mean",
         "n_neurons_mean", "routes_FAFB", "routes_MCNS", "share_of_EE"]]
    by_mod = (s.groupby("modality")
              .agg(n_types=("upstream_key", "count"),
                   w_FAFB=("path_weight_FAFB", "sum"),
                   w_MCNS=("path_weight_MCNS", "sum"),
                   w_mean=("path_weight_mean", "sum"))
              .sort_values("w_mean", ascending=False).reset_index())
    by_mod["share_of_EE"] = by_mod.w_mean / total

    # Source-based recount (clock-paths-32types): attribute the whole path to
    # its sensory source, so sensory relayed via central ACh neurons counts.
    t208 = pd.read_csv(SRC208)
    inp = t208[t208.direction == "input"]
    tot_exc = float(inp.all_excitatory_paths.sum())
    tot_shared = float(inp.denominator_shared_paths.sum())
    s208 = inp[inp.module.isin(SENSORY_MODULES)]
    se = float(s208.all_excitatory_paths.sum())
    ss = float(s208.denominator_shared_paths.sum())
    prop = pd.DataFrame([
        {"denominator": "all-excitatory input paths", "sensory": se,
         "total": tot_exc, "share": se / tot_exc},
        {"denominator": "shared input paths", "sensory": ss,
         "total": tot_shared, "share": ss / tot_shared},
    ])

    TABLES.mkdir(parents=True, exist_ok=True)
    p_mod = TABLES / "16_ee_sensory_nonvisual_by_modality.csv"
    p_type = TABLES / "17_ee_sensory_nonvisual_by_type.csv"
    p_prop = TABLES / "18_sensory_source_proportion.csv"
    by_mod.to_csv(p_mod, index=False)
    by_type.to_csv(p_type, index=False)
    prop.to_csv(p_prop, index=False)
    log(f"modality rows {len(by_mod)}; type rows {len(by_type)}; "
        f"sensory mean {s.path_weight_mean.sum():.1f} "
        f"({100*s.path_weight_mean.sum()/total:.2f}% of E→E); "
        f"source-based {100*se/tot_exc:.2f}% of all-excitatory input, "
        f"{100*ss/tot_shared:.2f}% of shared input")

    record = be.new_record("type_mapper-ee-sensory-nonvisual")
    be.preserve_prior_manifest(record)
    be.write_provenance(record)
    prov = be.provenance()
    run_manifest = {
        "stamp": "v1",
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "non-visual sensory share of the two-layer E→E input",
        "method": "187 14 table; cell_class modality / sensory superclass, "
                  "excluding visual; superset of published sensory_other",
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size} for p in (SRC, CAT, SRC208)],
        "outputs": [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in (p_mod, p_type, p_prop)],
        "provenance": prov,
        "total_EE_mean": total,
        "sensory_mean": float(s.path_weight_mean.sum()),
        "sensory_share": float(s.path_weight_mean.sum() / total),
        "source_based": json.loads(prop.to_json(orient="records")),
        "by_modality": json.loads(by_mod.to_json(orient="records")),
    }
    (record / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    top = "; ".join(
        f"{r.upstream_key} {r.path_weight_mean:,.0f}"
        for r in by_type.head(6).itertuples())
    mods = "; ".join(
        f"{r.modality} **{100*r.share_of_EE:.2f}%**"
        for r in by_mod.itertuples())
    rec = [
        f"# 232 — non-visual sensory E→E input  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Of the two-layer E→E (L2→L1→clock, both ACh) input "
        "to the clock, how much is sensory other than vision?",
        "",
        "**Method.** Aggregation over `187`'s `14_ee_input_by_type.csv`; a "
        "row is non-visual sensory by its modality cell_class or sensory "
        "superclass. No path recounted.",
        "",
        f"**Result.** Two-layer E→E (L2 cell_class): non-visual sensory = "
        f"**{s.path_weight_mean.sum():,.1f} mean weight = "
        f"{100*s.path_weight_mean.sum()/total:.2f}%** of the E→E total "
        f"({total:,.1f}). By modality: {mods}. Top types: {top}. "
        f"**Source-based recount (clock-paths-32types, `208`):** attributing "
        f"whole paths to their sensory source (thermo_hygro + "
        f"sensory_ascending), sensory = **{se:,.0f}/{tot_exc:,.0f} = "
        f"{100*se/tot_exc:.2f}%** of all-excitatory input and "
        f"**{ss:,.0f}/{tot_shared:,.0f} = {100*ss/tot_shared:.2f}%** of shared "
        f"input — far above the two-layer label because sensory relayed via "
        f"central ACh neurons is counted as central there (`233`).",
        "",
        "**Outputs.** `tables/16_ee_sensory_nonvisual_by_modality.csv`, "
        "`tables/17_ee_sensory_nonvisual_by_type.csv`, "
        "`tables/18_sensory_source_proportion.csv`.",
        "",
        "**Caveats.** The published `sensory_other` category undercounts "
        "this set (MCNS maps cb_sensory to central); this cut uses the "
        "modality cell_class and is a superset. Thermo/hygro dominate; "
        "anatomy, not physiology.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/232_ee_sensory_nonvisual.py`; source `187`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()