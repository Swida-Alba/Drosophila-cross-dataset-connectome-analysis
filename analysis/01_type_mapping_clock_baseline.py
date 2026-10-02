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
      ``mapping_<src>_<tgt>_<scope>_<stamp>.csv``     extended bridge table
      ``mapping_network_type_<tgt>_<scope>_<stamp>.html``    bridge graph
      ``mapping_network_linker_<tgt>_<scope>_<stamp>.html``  linker resolution
    ``records/<date>_<producer>-baseline/`` (deliverable run; the producer is
    stamped as ``type_mapper`` in ``run_summary.json``)
      ``provenance.json`` (DROCAT sha/branch/dirty + interpreter) and
      ``run_summary.json`` (the counts quoted in ``record.md``, per route scope).

Versions
    Source set: ``cell_type='circadian_clock'`` in flywire_FAFB_v783 — 242
    neurons / 21 distinct ``type`` values (AGENTS.md §0; Zandawala et al. 2024,
    Nat Commun). Match mode: ``exact`` (NOT ``contains``, which would also
    match BANC's differently-spelled ``circadian_neuron`` label and add rows).

Route scope (`--scope`, DROCAT ``_compute_type_mapping(..., route_scope=...)``)
    ``curated`` (the default, and the basis every published number here carries:
    B 198 / MCNS 204) or ``full`` — the complete parallel mode, all datasets licensed as
    connectors, whose claim/reach figures legitimately differ (§full-map, re-ratified
    2026-10-01). Because the two are different measurements and not two generations of one
    measurement, the **scope is written into every filename**: ``mapping_<src>_<tgt>_<scope>_<stamp>.csv``.
    Without that label a full-map export would sort *after* the curated ones by name, and
    `08`/`13` — which take the newest export, deliberately — would read page 3 and page 4 off
    a different mode. Those two scripts now filter on the label and say what they skipped.
    The unlabeled 2026-09-28 generation is the curated one that `15` pins.
"""

import argparse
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
SCOPES = ("curated", "full")
# the published claim bases, asserted against rather than trusted (AGENTS.md §9)
PUBLISHED_CLAIMS = {"banc_v888": 198, "male-cns:v1.0": 204}


def parse_scopes(pairs):
    """`--scope curated` for both targets, or `--scope FAFB-to-MCNS=full` per target."""
    out = {k: "curated" for k in TARGETS}
    for item in pairs or []:
        if "=" in item:
            folder, _, scope = item.partition("=")
            if folder not in out:
                raise SystemExit(f"[01] --scope names an unknown target {folder!r}; "
                                 f"use {sorted(out)}")
        else:
            folder, scope = None, item
        if scope not in SCOPES:
            raise SystemExit(f"[01] --scope {scope!r} is not one of {list(SCOPES)}")
        if folder:
            out[folder] = scope
        else:
            out = {k: scope for k in out}
    return out


def claim_report(flows, pools, tgt):
    """The claim set on DROCAT's own rule -- `flow_is_claimed`, not the `mapping_status`
    label -- plus the reach union, so the two modes are comparable on the same basis as §9."""
    from comparison.mapping_visualization import flow_is_claimed, mapping_pool_key

    claimed_t, claimed_s, disclosure_t = set(), set(), set()
    claimed_rows = 0
    for flow in flows:
        key = mapping_pool_key(SRC, tgt, flow.get("source_type"), flow.get("foreign_type"))
        pool = pools.get(key) or {}
        tb = {int(b) for b in (pool.get("target_body_ids") or [])}
        sb = {int(b) for b in (pool.get("source_body_ids") or [])}
        if flow_is_claimed(flow):
            claimed_rows += 1
            claimed_t |= tb
            claimed_s |= sb
        else:
            disclosure_t |= tb
    return {"claimed_flows": claimed_rows, "claim_set_target_bodyIds": len(claimed_t),
            "claim_set_source_bodyIds": len(claimed_s),
            "pool_union_target_bodyIds": len(claimed_t | disclosure_t),
            "disclosure_only_target_bodyIds": len(disclosure_t - claimed_t)}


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scope", action="append", metavar="FOLDER=SCOPE|SCOPE",
                    help="route scope for one target (`FAFB-to-MCNS=full`) or for both "
                         "(`full`); default curated everywhere")
    ap.add_argument("--stamp", default=None, help="export stamp; default now")
    args = ap.parse_args(argv)
    scopes = parse_scopes(args.scope)

    be.use_drocat()
    from ui.components.type_mapping_panel import _compute_type_mapping
    from comparison.mapping_visualization import (
        build_bridges_csv,
        render_bridge_linker_html,
        render_mapping_network_html,
    )

    print(f"[01] seed={SEED} query={QUERY!r} match_mode={MODE!r}")
    print(f"[01] route scope per target: {json.dumps(scopes)}")
    print(f"[01] datasets={[SRC, *TARGETS.values()]}")
    print(f"[01] DROCAT={be.DROCAT}")

    # one mapper call per scope: route_scope is a whole-run switch, so mixing it across the
    # two targets means two computations, and they must not be conflated into one outcome
    outcomes, compute_s = {}, 0.0
    for scope in sorted({s for s in scopes.values()}):
        targets = [TARGETS[f] for f, s in scopes.items() if s == scope]
        started = time.time()
        outcomes[scope] = _compute_type_mapping([QUERY], [SRC, *targets], MODE,
                                               route_scope=scope)
        compute_s += time.time() - started
        print(f"[01] {scope}: computed {len(targets)} target(s) in {time.time() - started:.1f} s")

    stamp = args.stamp or time.strftime("%Y%m%d_%H%M%S")
    # one folder per run: two exports on the same day are two measurements, and the
    # second must not overwrite the first's run_summary.json (it did, on 2026-10-02)
    record = be.new_record(f"{be.PRODUCER}-baseline-{stamp}")
    summary = {
        "stamp": stamp,
        "produced_by": "type_mapper",
        "match_mode": MODE,
        "compute_seconds": round(compute_s, 1),
        "pairs": {},
        "drocat_dirty": be.provenance()["drocat_dirty"],
    }
    warnings = []

    for folder_name, tgt in TARGETS.items():
        scope = scopes[folder_name]
        outcome = outcomes[scope]
        flows = outcome["pair_flows"].get((SRC, tgt)) or []
        pools = outcome["pools"]
        orphans = outcome.get("orphans") or {}
        out_dir = be.RAW / "type_mapping" / folder_name / "type_mapper_results"
        out_dir.mkdir(parents=True, exist_ok=True)
        foreign = tgt.replace(":", "_")
        written = {}

        csv_text = build_bridges_csv(flows, pools=pools, extended=True)
        if not csv_text:
            print(f"[01] {tgt}: empty bridge table, skipping")
            continue
        csv_path = out_dir / f"mapping_{SRC}_{foreign}_{scope}_{stamp}.csv"
        csv_path.write_text(csv_text, encoding="utf-8")
        written["csv"] = csv_path.name

        graph = render_mapping_network_html(
            flows, pools=pools, orphans=orphans.get((SRC, tgt)))
        if graph:
            path = out_dir / f"mapping_network_type_{foreign}_{scope}_{stamp}.html"
            path.write_text(graph, encoding="utf-8")
            written["network_type_html"] = path.name

        linker = render_bridge_linker_html(
            flows, source_dataset=SRC, target_dataset=tgt, pools=pools)
        if linker:
            path = out_dir / f"mapping_network_linker_{foreign}_{scope}_{stamp}.html"
            path.write_text(linker, encoding="utf-8")
            written["network_linker_html"] = path.name

        claims = claim_report(flows, pools, tgt)
        summary["pairs"][folder_name] = {
            "target_dataset": tgt, "route_scope": scope, "files": written,
            "flows": len(flows), **claims, **summarize(flows, pools),
        }
        print(f"[01] {folder_name} [{scope}]: {written}")
        print(f"     flows {len(flows)} | claimed flows {claims['claimed_flows']} | "
              f"claim set {claims['claim_set_target_bodyIds']} target / "
              f"{claims['claim_set_source_bodyIds']} source | pool union "
              f"{claims['pool_union_target_bodyIds']}")
        if scope == "curated" and tgt in PUBLISHED_CLAIMS:
            want, got = PUBLISHED_CLAIMS[tgt], claims["claim_set_target_bodyIds"]
            if want != got:
                warnings.append(f"{folder_name}: a curated re-run now claims {got}, the "
                                f"published basis is {want} -- `15`/`16` still read the pinned "
                                f"generation, so nothing published moved")
            else:
                summary["pairs"][folder_name]["matches_published_basis"] = True

    for w in warnings:
        print(f"[01] WARNING {w}")
    summary["warnings"] = warnings
    be.write_provenance(record)
    (record / "run_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"[01] computed in {compute_s:.1f}s; record -> {record.name}")
    print(json.dumps({k: {"route_scope": v["route_scope"],
                          "claim_set_target_bodyIds": v["claim_set_target_bodyIds"],
                          "pool_union_target_bodyIds": v["pool_union_target_bodyIds"],
                          "rows": v["rows"], "target_types": v["target_types"]}
                      for k, v in summary["pairs"].items()}, indent=2))
    return 0 if summary["pairs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
