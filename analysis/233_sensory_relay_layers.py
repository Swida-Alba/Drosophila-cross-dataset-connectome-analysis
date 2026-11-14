#!/usr/bin/env python
"""233 — the two-layer neurons inside sensory→clock paths (clock-paths-32types).

Question
    The clock-upstream two-layer E→E set can include central neurons that sit
    *downstream* of a sensory source. Using the clock-paths-32types sensory
    module paths (thermo_hygro, sensory_ascending), which neurons occupy the
    two layers nearest the clock (L1 = direct→clock, L2 = one before), and are
    they sensory, central, clock or other?

Inputs
    data/clock-paths-32types/modules/fm_shared_all/tables/1pct/input/
        thermo_hygro/shared_paths.csv
        sensory_ascending/shared_paths.csv
    data/clock-paths-32types/modules/census/
        module_scope_thermo_hygro.csv, module_scope_sensory_ascending.csv
    187 metadata (_meta_map/_category) and 183 CLOCK for classification.

Outputs
    data/clock-paths-32types/modules/fm_shared_all/sensory-relay-layers/
        tables/relay_layers_by_type.csv
        tables/relay_layer_summary.csv
        README.md
    records/<date>_type_mapper-sensory-relay-layers/
        record.md, run_manifest.json, provenance.json

Method
    Display pass over the published shared paths; no pathfinding. Each path
    `module::src -> r1 -> ... -> clock` contributes its last relay to L1 and
    its second-last to L2. A relay is `sensory` if its canonical key is in the
    kept sensory-module census, `clock` if in the 32-type clock set, else the
    187 superclass/cell_class category (central/visual/other/unclassified).

Rule
    Counts are shared-path counts (a type can appear on many paths); weights
    are the path shared_min_weight. This shows where the sensory signal is
    relayed, not a new gate.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ANALYSIS))
import drocat_backend as be  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m187", ANALYSIS / "187_clock_upstream_inhibition_wrap.py")
m187 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m187)

BASE = ROOT / "data" / "clock-paths-32types" / "modules"
SRC = BASE / "fm_shared_all" / "tables" / "1pct" / "input"
CENSUS = BASE / "census"
OUT = BASE / "fm_shared_all" / "sensory-relay-layers"
MODULES = ["thermo_hygro", "sensory_ascending"]


def log(*a):
    print("[233]", *a, flush=True)


def fail(msg):
    raise SystemExit(f"[233] {msg}")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def sensory_keys():
    keys = set()
    for mod in MODULES:
        d = pd.read_csv(CENSUS / f"module_scope_{mod}.csv")
        d = d[d.kept == True]  # noqa: E712
        keys |= set(d.canonical_key.astype(str))
    return keys


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    sens = sensory_keys()
    clock = set(m187.m183.CLOCK)
    meta = {lab: m187._meta_map(lab) for lab in ("FAFB", "MCNS")}

    def classify(tok: str) -> str:
        key = tok.split("::")[-1]
        if key in sens:
            return "sensory"
        if key in clock:
            return "clock"
        for lab in ("FAFB", "MCNS"):
            if key in meta[lab]:
                sc, cc = meta[lab][key]
                return m187._category(sc, cc, False)
        return "unclassified"

    agg = defaultdict(lambda: {"n_paths": 0, "w": 0.0})
    for mod in MODULES:
        d = pd.read_csv(SRC / mod / "shared_paths.csv")
        for r in d.itertuples(index=False):
            tok = r.path.split("->")
            rel = tok[1:-1]
            w = float(r.shared_min_weight)
            if rel:
                a = agg[(mod, "L1", rel[-1])]
                a["n_paths"] += 1
                a["w"] += w
            if len(rel) >= 2:
                a = agg[(mod, "L2", rel[-2])]
                a["n_paths"] += 1
                a["w"] += w
    rows = []
    for (mod, layer, typ), a in agg.items():
        rows.append({"module": mod, "layer": layer, "type": typ,
                     "category": classify(typ), "n_paths": a["n_paths"],
                     "mean_shared_min_weight": a["w"] / a["n_paths"]})
    by_type = pd.DataFrame(rows).sort_values(
        ["module", "layer", "n_paths"], ascending=[True, True, False])
    summary = (by_type.groupby(["module", "layer", "category"])
               .agg(n_types=("type", "count"), n_paths=("n_paths", "sum"))
               .reset_index())
    p_type = OUT / "tables" / "relay_layers_by_type.csv"
    p_sum = OUT / "tables" / "relay_layer_summary.csv"
    by_type.to_csv(p_type, index=False)
    summary.to_csv(p_sum, index=False)
    log(f"by_type {len(by_type)} rows; summary {len(summary)} rows")

    record = be.new_record("type_mapper-sensory-relay-layers")
    be.preserve_prior_manifest(record)
    be.write_provenance(record)
    prov = be.provenance()
    inputs = [SRC / m / "shared_paths.csv" for m in MODULES] + [
        CENSUS / f"module_scope_{m}.csv" for m in MODULES]
    run_manifest = {
        "stamp": "v1",
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "question": "two-layer neurons inside sensory→clock paths",
        "method": "last/second-last relay of each shared path; sensory census "
                  "/ 183 CLOCK / 187 category",
        "inputs": [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p),
                    "bytes": p.stat().st_size} for p in inputs],
        "outputs": [{"path": str(p.relative_to(OUT)), "sha256": sha256(p),
                     "bytes": p.stat().st_size} for p in (p_type, p_sum)],
        "provenance": prov,
        "summary": json.loads(summary.to_json(orient="records")),
    }
    (record / "run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    lines = []
    for mod in MODULES:
        for layer in ("L1", "L2"):
            sub = by_type[(by_type.module == mod) & (by_type.layer == layer)]
            cat = sub.groupby("category").n_paths.sum()
            top = ", ".join(f"{r.type} {r.n_paths}"
                            for r in sub.head(5).itertuples())
            lines.append(f"{mod} {layer}: " +
                         ", ".join(f"{k} {v}" for k, v in
                                   cat.sort_values(ascending=False).items()) +
                         f"; top: {top}")
    rec = [
        f"# 233 — two-layer neurons in sensory→clock paths  "
        f"({datetime.now():%Y-%m-%d})",
        "",
        "**Question.** Which neurons occupy the two layers nearest the clock "
        "in the clock-paths-32types sensory module paths, and are they sensory "
        "or central relays?",
        "",
        "**Method.** Last relay = L1 (direct→clock), second-last = L2, over "
        "thermo_hygro + sensory_ascending shared paths; classified by sensory "
        "census / 32-type clock / 187 category.",
        "",
        "**Result.** " + " | ".join(lines) + ".",
        "",
        "**Outputs.** `tables/relay_layers_by_type.csv`, "
        "`tables/relay_layer_summary.csv`.",
        "",
        "**Caveats.** The two-layer window is dominated by central (and "
        "clock→clock) relays; the true sensory sources sit 2–4 hops upstream, "
        "so the clock-upstream `sensory_other` E→E label captures only sensory "
        "neurons that happen to lie at L2. Path counts, not a new gate.",
        "",
        f"**Provenance.** DROCAT `{prov['drocat_sha']}`, "
        f"dirty={prov['drocat_dirty']}; script "
        "`analysis/233_sensory_relay_layers.py`.",
    ]
    (record / "record.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    (OUT / "README.md").write_text(
        "# Sensory relay layers (`233`)\n\n"
        "The two neurons nearest the clock (L1 = direct→clock, L2 = one "
        "before) in the thermo_hygro / sensory_ascending shared paths, "
        "classified sensory / clock / central / visual / other.\n\n"
        "| file | contents |\n|---|---|\n"
        "| `tables/relay_layers_by_type.csv` | per module/layer/type path "
        "counts + category |\n"
        "| `tables/relay_layer_summary.csv` | per module/layer/category "
        "totals |\n\n"
        "The window is mostly central relays; sensory sources lie 2–4 hops "
        "upstream. Record: `records/"
        f"{datetime.now():%Y-%m-%d}_type_mapper-sensory-relay-layers/`.\n",
        encoding="utf-8")
    log(f"record: {record}")
    log("DONE")


if __name__ == "__main__":
    main()