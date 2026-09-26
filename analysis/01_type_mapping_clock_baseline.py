#!/usr/bin/env python
"""01: how does the type mapper map the FAFB circadian clock population?

Question
    For the article's source population — every FAFB neuron annotated
    ``cell_type == 'circadian_clock'`` — what type-level mapping does DROCAT's
    cross-dataset type mapper produce against BANC v888 and the male CNS v1.0,
    and how much of each target vocabulary does it reach?

Inputs
    ``neuron_indexes/{flywire_FAFB_v783, banc_v888, male-cns_v1_0}/`` plus the
    mapper's warm snapshot and the ``datasets/*_allneurons_neuron_df`` crosswalk
    fallbacks. Fully local: no NeuPrint/CAVE call path is reachable from the
    mapper. Computed through
    ``ui.components.type_mapping_panel._compute_type_mapping`` — the same call
    the panel makes, so this script's exports are the UI's exports, not a
    re-implementation of them.

Outputs
    ``data/raw/type_mapping/FAFB-to-{BANC,MCNS}/type_mapper_results/``
      ``mapping_<src>_<tgt>_<stamp>.csv``            extended bridge table
      ``mapping_network_type_<tgt>_<stamp>.html``    bridge graph
      ``mapping_network_linker_<tgt>_<stamp>.html``  linker resolution
    ``records/<date>_<producer>-baseline/`` (deliverable run; the producer is
    stamped as ``type_mapper`` in ``run_summary.json``)
      ``provenance.json`` (DROCAT sha/branch/dirty + interpreter) and
      ``run_summary.json`` (the counts quoted in ``record.md``).

Versions
    Source set: ``cell_type='circadian_clock'`` in flywire_FAFB_v783 — 242
    neurons / 21 distinct ``type`` values (AGENTS.md §0; Zandawala et al. 2024,
    Nat Commun). Match mode: ``exact`` (NOT ``contains``, which would also
    match BANC's differently-spelled ``circadian_neuron`` label and add rows).
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SRC = "flywire_FAFB_v783"
TARGETS = {"FAFB-to-BANC": "banc_v888", "FAFB-to-MCNS": "male-cns:v1.0"}
QUERY = "circadian_clock"
MODE = "exact"
SEED = 0


def summarize(flows, pools):
    """Counts the record quotes, derived from the exported table itself."""
    import io

    import pandas as pd
    from comparison.mapping_visualization import build_bridges_csv

    text = build_bridges_csv(flows, pools=pools, extended=True)
    frame = pd.read_csv(io.StringIO(text), dtype=str)
    return {
        "rows": int(len(frame)),
        "source_types": int(frame["source_type"].nunique()),
        "target_types": int(frame["target_type"].nunique()),
        "source_neurons": int(frame["source_neurons"].astype(int).sum()),
        "target_neurons": int(frame["target_neurons"].astype(int).sum()),
        "mapping_status": {k: int(v) for k, v in
                           frame["mapping_status"].value_counts().items()},
        "relationship": {k: int(v) for k, v in
                         frame["relationship"].value_counts().items()},
        "csv_chars": len(text),
    }


def main() -> int:
    be.use_drocat()
    from ui.components.type_mapping_panel import _compute_type_mapping
    from comparison.mapping_visualization import (
        build_bridges_csv,
        render_bridge_linker_html,
        render_mapping_network_html,
    )

    print(f"[01] seed={SEED} query={QUERY!r} mode={MODE!r}")
    print(f"[01] datasets={[SRC, *TARGETS.values()]}")
    print(f"[01] DROCAT={be.DROCAT}")

    started = time.time()
    outcome = _compute_type_mapping([QUERY], [SRC, *TARGETS.values()], MODE)
    compute_s = time.time() - started

    flows_all = outcome["pair_flows"]
    pools = outcome["pools"]
    orphans = outcome.get("orphans") or {}
    stamp = time.strftime("%Y%m%d_%H%M%S")
    record = be.new_record(f"{be.PRODUCER}-baseline")
    summary = {
        "stamp": stamp,
        "produced_by": "type_mapper",
        "compute_seconds": round(compute_s, 1),
        "pairs": {},
        "drocat_dirty": be.provenance()["drocat_dirty"],
    }

    for folder_name, tgt in TARGETS.items():
        flows = flows_all.get((SRC, tgt)) or []
        out_dir = be.RAW / "type_mapping" / folder_name / "type_mapper_results"
        out_dir.mkdir(parents=True, exist_ok=True)
        foreign = tgt.replace(":", "_")
        written = {}

        csv_text = build_bridges_csv(flows, pools=pools, extended=True)
        if not csv_text:
            print(f"[01] {tgt}: empty bridge table, skipping")
            continue
        csv_path = out_dir / f"mapping_{SRC}_{foreign}_{stamp}.csv"
        csv_path.write_text(csv_text, encoding="utf-8")
        written["csv"] = csv_path.name

        graph = render_mapping_network_html(
            flows, pools=pools, orphans=orphans.get((SRC, tgt)))
        if graph:
            path = out_dir / f"mapping_network_type_{foreign}_{stamp}.html"
            path.write_text(graph, encoding="utf-8")
            written["network_type_html"] = path.name

        linker = render_bridge_linker_html(
            flows, source_dataset=SRC, target_dataset=tgt, pools=pools)
        if linker:
            path = out_dir / f"mapping_network_linker_{foreign}_{stamp}.html"
            path.write_text(linker, encoding="utf-8")
            written["network_linker_html"] = path.name

        summary["pairs"][folder_name] = {
            "target_dataset": tgt, "files": written,
            **summarize(flows, pools),
        }
        print(f"[01] {folder_name}: {written}")

    be.write_provenance(record)
    (record / "run_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"[01] computed in {compute_s:.1f}s; record -> {record.name}")
    print(json.dumps(summary["pairs"], indent=2))
    return 0 if summary["pairs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
