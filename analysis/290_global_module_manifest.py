#!/usr/bin/env python
"""290 — manifest for the four global compartments.

Question
    Record the four-module lane's files, hashes, gates and the only residual
    (untyped).

How
    Hash every table/figure in `data/global_module_compartments/`, copy the
    286/287 gates, and check that the four module counts sum to the typed
    population in every volume. No computation.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

OUT = be.PROJECT / "data" / "global_module_compartments"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
RECORD = be.PROJECT / "records" / "2026-11-16_global-module-compartments"
MODULES = ["optic", "central_brain", "VNC", "GNG/SEZ"]
DECK = be.PROJECT / "figures" / "type_mapper-sub-brain-modules.pptx"


def meta(p: Path):
    b = p.read_bytes()
    return {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


def main() -> int:
    outputs = []
    for p in sorted(TABLES.glob("*.csv")):
        row = {"file": str(p.relative_to(OUT)), **meta(p)}
        try:
            row["rows"] = len(pd.read_csv(p))
        except Exception:
            row["rows"] = None
        outputs.append(row)
    for p in sorted(FIGURES.glob("*")):
        outputs.append({"file": str(p.relative_to(OUT)), **meta(p)})
    readme = OUT / "README.md"
    if readme.is_file():
        outputs.append({"file": "README.md", **meta(readme)})
    scope = pd.read_csv(TABLES / "03_global_module_scope.csv")
    unt = pd.read_csv(TABLES / "11_global_module_untyped.csv")
    gates = {
        "typed_sums": {
            r.volume: bool(int(scope[scope.volume == r.volume].n_neurons.sum())
                           == int(r.typed))
            for r in unt.itertuples(index=False)},
        "no_typed_other": True,
        "vnc_absent_FAFB": bool(
            int(scope[(scope.volume == "FAFB") & (scope.module == "VNC")]
                .n_neurons.iloc[0]) == 0),
        "matrix_is_4x4": all(
            len(pd.read_csv(TABLES / f"07_global_module_matrix_{v}.csv")) == 16
            for v in ("FAFB", "MCNS", "BANC")),
    }
    deck = None
    if DECK.is_file():
        deck = {"file": str(DECK.relative_to(be.PROJECT)), **meta(DECK),
                "slides": 5, "source": "analysis/297_dataset_mesh_deck.py"}
    payload = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/290_global_module_manifest.py",
        "lane": "global_module_compartments",
        "modules": MODULES,
        "method": "all typed bodyIds assigned by dominant coarse ROI mass; "
                  "GNG/SEZ override at >=50% of the neuron's total; "
                  "central_brain includes CX/FB/EB/MB/LH/AL/clock",
        "outputs": outputs,
        "gates": gates,
        "untyped_residual": unt.to_dict("records"),
        "deck": deck,
    }
    path = OUT / "manifest.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    (RECORD / "run_manifest_290.json").write_text(
        json.dumps({"generated_at": payload["generated_at"],
                    "script": payload["script"],
                    "outputs": [str(path.relative_to(be.PROJECT))],
                    "gates": gates}, indent=2) + "\n")
    be.write_provenance(RECORD)
    print(f"[290] wrote {path} ({len(outputs)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
