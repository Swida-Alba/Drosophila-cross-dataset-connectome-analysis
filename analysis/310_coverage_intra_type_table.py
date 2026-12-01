#!/usr/bin/env python
"""310 — coverage-sorted 20 types with intra-type bilateral connections.

Question
    Put the intra-type contralateral (L<->R) same-type connections of
    the 20 >300-synapse bilateral upstream types beside their coverage
    ranking in one table.

Inputs
    data/.../bilateral-upstream-300synpases/tables/03_coverage_vs_synapse_rank.csv
    data/.../bilateral-upstream-300synpases/tables/01_coverage_top20_bilateral_cells.csv
    data/.../bilateral-upstream-300synpases/intra_type/01_intra_type_contralateral_all_volumes.csv
    data/.../bilateral-upstream-300synpases/intra_type/02_intra_type_contralateral_fmshared.csv

Outputs
    data/.../bilateral-upstream-300synpases/coverage_intra_type/
      README.md
      01_coverage_with_intra_type.csv
      manifest.json
    records/2026-11-18_type_mapper-coverage-intra-type-table/

Rule
    Coverage columns are the 300-lane coverage ranking (strict bilateral
    cells). Intra-type columns are the 304 direct same-type pairs at
    >=3 synapses over **all neurons of the type**, split into contralateral
    (L->R / R->L), ipsilateral and unknown. The FM pattern uses FAFB+MCNS;
    BANC is an additional support volume. No BANC row is silent: a zero
    BANC count is either no connection or no BANC cells, and the BANC
    neuron count makes that distinction.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

ROOT = be.PROJECT
LANE = ROOT / "data" / "clock-upstream-2hop" / "bilateral-upstream-300synpases"
TABLES = LANE / "tables"
INTRA = LANE / "intra_type"
OUT = LANE / "coverage_intra_type"
RECORD = ROOT / "records" / "2026-11-18_type_mapper-coverage-intra-type-table"

COVER = TABLES / "03_coverage_vs_synapse_rank.csv"
FULL = TABLES / "01_coverage_top20_bilateral_cells.csv"
INTRA_ALL = INTRA / "01_intra_type_contralateral_all_volumes.csv"
INTRA_FM = INTRA / "02_intra_type_contralateral_fmshared.csv"
VOLUMES = ("FAFB", "MCNS", "BANC")


def log(*args):
    print(*args, flush=True)


def fail(message: str):
    raise SystemExit(f"[310 GATE FAIL] {message}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_volume_block(merged: pd.DataFrame, all_rows: pd.DataFrame,
                     volume: str) -> pd.DataFrame:
    part = all_rows[all_rows.dataset == volume]
    if len(part) != 20 or part.pre_key.nunique() != 20:
        fail(f"{volume}: expected 20 intra-type rows")
    keep = part[[
        "pre_key", "neurons", "same_type_pairs", "same_type_synapses",
        "contra_pairs", "contra_synapses", "contra_pair_share",
    ]].rename(columns={
        "pre_key": "key",
        "neurons": f"{volume}_neurons",
        "same_type_pairs": f"{volume}_same_type_pairs",
        "same_type_synapses": f"{volume}_same_type_synapses",
        "contra_pairs": f"{volume}_contra_pairs",
        "contra_synapses": f"{volume}_contra_synapses",
        "contra_pair_share": f"{volume}_contra_pair_share",
    })
    return merged.merge(keep, on="key", how="left")


def main() -> int:
    log(f"[310] coverage + intra-type table — {datetime.now():%Y-%m-%d %H:%M:%S}")
    OUT.mkdir(parents=True, exist_ok=True)
    RECORD.mkdir(parents=True, exist_ok=True)
    cover = pd.read_csv(COVER, dtype={"pre_key": str})
    full = pd.read_csv(FULL, dtype={"pre_key": str})
    all_rows = pd.read_csv(INTRA_ALL, dtype={"pre_key": str})
    fm = pd.read_csv(INTRA_FM, dtype={"pre_key": str})

    if len(cover) != 20 or cover.pre_key.nunique() != 20:
        fail("coverage table is not 20 unique types")
    if len(full) != 20 or full.pre_key.nunique() != 20:
        fail("coverage-full table is not 20 unique types")
    if set(cover.pre_key) != set(full.pre_key):
        fail("coverage tables disagree on the type set")
    if set(cover.pre_key) != set(fm.pre_key):
        fail("coverage and intra-type FM tables disagree on the type set")
    if set(all_rows.dataset) != set(VOLUMES):
        fail(f"intra-type volumes are {sorted(set(all_rows.dataset))}")
    if len(all_rows) != 60:
        fail(f"expected 60 intra-type rows, got {len(all_rows)}")

    merged = cover.rename(columns={
        "rank": "coverage_rank",
        "pre_key": "key",
        "pre_display_bilateral_cells": "type",
        "targets": "clock_targets",
        "synapses": "fm_mean_synapses",
        "published_coverage_rank": "coverage_rank_all65",
        "rank_synapses_300": "synapse_rank",
    })[[
        "coverage_rank", "key", "type", "clock_targets",
        "fm_mean_synapses", "coverage_rank_all65", "synapse_rank",
    ]]
    merged = merged.merge(
        full[["pre_key", "n_clock_types"]].rename(
            columns={"pre_key": "key", "n_clock_types": "clock_types"}
        ),
        on="key", how="left",
    )
    if merged.clock_types.isna().any():
        fail("a type has no clock-type count")
    for volume in VOLUMES:
        merged = add_volume_block(merged, all_rows, volume)

    fm_keep = fm.rename(columns={"pre_key": "key"})[[
        "key", "FM_mean_contra_synapses", "both_volumes",
        "FAFB_only", "MCNS_only", "none",
    ]]
    merged = merged.merge(fm_keep, on="key", how="left")
    if merged.FM_mean_contra_synapses.isna().any():
        fail("a type has no FM intra-type row")

    merged["FM_pattern"] = np.select(
        [
            merged.both_volumes,
            merged.FAFB_only,
            merged.MCNS_only,
            merged.none,
        ],
        ["both", "FAFB_only", "MCNS_only", "none"],
        default="",
    )
    if (merged.FM_pattern == "").any():
        fail("an FM pattern is unresolved")
    merged["all_three_contra"] = (
        (merged.FAFB_contra_pairs > 0)
        & (merged.MCNS_contra_pairs > 0)
        & (merged.BANC_contra_pairs > 0)
    )
    merged["any_volume_contra"] = (
        (merged.FAFB_contra_pairs > 0)
        | (merged.MCNS_contra_pairs > 0)
        | (merged.BANC_contra_pairs > 0)
    )
    merged["banc_only_contra"] = (
        (merged.FAFB_contra_pairs == 0)
        & (merged.MCNS_contra_pairs == 0)
        & (merged.BANC_contra_pairs > 0)
    )
    merged = merged.sort_values("coverage_rank").reset_index(drop=True)

    columns = [
        "coverage_rank", "key", "type", "clock_targets", "clock_types",
        "fm_mean_synapses", "synapse_rank", "coverage_rank_all65",
        "FAFB_neurons", "FAFB_contra_pairs", "FAFB_contra_synapses",
        "FAFB_contra_pair_share",
        "MCNS_neurons", "MCNS_contra_pairs", "MCNS_contra_synapses",
        "MCNS_contra_pair_share",
        "BANC_neurons", "BANC_contra_pairs", "BANC_contra_synapses",
        "BANC_contra_pair_share",
        "FM_mean_contra_synapses", "FM_pattern",
        "all_three_contra", "any_volume_contra", "banc_only_contra",
    ]
    merged = merged[columns]

    if list(merged.coverage_rank) != list(range(1, 21)):
        fail("coverage rank is not 1..20 after sorting")
    if merged.key.nunique() != 20:
        fail("duplicate type key")
    for volume in VOLUMES:
        zero = merged[f"{volume}_neurons"] == 0
        bad = merged[zero & (merged[f"{volume}_contra_pairs"] > 0)]
        if len(bad):
            fail(f"{volume}: contra pairs without neurons")
        if merged[f"{volume}_contra_pairs"].lt(0).any():
            fail(f"{volume}: negative contra pairs")
    if not np.allclose(
        merged.FM_mean_contra_synapses,
        (merged.FAFB_contra_synapses + merged.MCNS_contra_synapses) / 2,
        atol=1e-9,
    ):
        fail("FM mean contra synapses is not the FAFB/MCNS mean")
    expected_pattern = np.select(
        [
            (merged.FAFB_contra_pairs > 0) & (merged.MCNS_contra_pairs > 0),
            (merged.FAFB_contra_pairs > 0) & (merged.MCNS_contra_pairs == 0),
            (merged.FAFB_contra_pairs == 0) & (merged.MCNS_contra_pairs > 0),
            (merged.FAFB_contra_pairs == 0) & (merged.MCNS_contra_pairs == 0),
        ],
        ["both", "FAFB_only", "MCNS_only", "none"],
        default="",
    )
    if not (merged.FM_pattern.to_numpy() == expected_pattern).all():
        fail("FM pattern disagrees with the FAFB/MCNS contra pairs")
    for volume in VOLUMES:
        if merged[f"{volume}_contra_pairs"].isna().any():
            fail(f"{volume}: missing contra pair count")

    out_csv = OUT / "01_coverage_with_intra_type.csv"
    merged.to_csv(out_csv, index=False)

    fm_both = int((merged.FM_pattern == "both").sum())
    fm_fafb = int((merged.FM_pattern == "FAFB_only").sum())
    fm_mcns = int((merged.FM_pattern == "MCNS_only").sum())
    fm_none = int((merged.FM_pattern == "none").sum())
    all_three = int(merged.all_three_contra.sum())
    any_volume = int(merged.any_volume_contra.sum())
    banc_only = int(merged.banc_only_contra.sum())
    zero_banc = int((merged.BANC_neurons == 0).sum())
    if (fm_both, fm_fafb, fm_mcns, fm_none) != (10, 1, 3, 6):
        fail("FM pattern census changed")

    readme = [
        "# Coverage order with intra-type bilateral connections",
        "",
        "Coverage sorting of the 20 >300-synapse bilateral upstream types,",
        "with their same-type contralateral connections. Coverage is the",
        "strict-bilateral-cell scope; the intra-type counts are over **all",
        "neurons of the type** and use direct bodyId pairs at >=3 synapses.",
        "A contralateral pair is L->R or R->L; the FM columns use FAFB+MCNS,",
        "and BANC is an additional support volume.",
        "",
        f"- FM pattern: **{fm_both} both**, {fm_fafb} FAFB-only,",
        f"  {fm_mcns} MCNS-only, **{fm_none} none**.",
        f"- **{all_three}** types have contralateral same-type pairs in all",
        f"  three volumes; **{any_volume}** in at least one.",
        f"- **{banc_only}** type is BANC-only (SMP523: 1 pair / 3 synapses);",
        "  BANC adds no other FM-none type.",
        f"- {zero_banc} types have zero BANC neurons (SMP082, SMP338, aMe12);",
        "  their BANC zero is no-cell, not no-connection.",
        "",
        "| # | type | clock targets | clock types | FAFB contra | MCNS contra | BANC contra | FM pattern | all 3 |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in merged.itertuples(index=False):
        def val(volume):
            pairs = getattr(row, f"{volume}_contra_pairs")
            synapses = getattr(row, f"{volume}_contra_synapses")
            neurons = getattr(row, f"{volume}_neurons")
            if neurons == 0:
                return "no cells"
            return f"{int(pairs)} / {int(synapses):,}"
        readme.append(
            f"| {row.coverage_rank} | {row.type} | {row.clock_targets:g} | "
            f"{row.clock_types} | {val('FAFB')} | {val('MCNS')} | "
            f"{val('BANC')} | {row.FM_pattern} | "
            f"{'yes' if row.all_three_contra else ''} |"
        )
    readme += [
        "",
        "## Columns",
        "",
        "- `coverage_rank`, `clock_targets`, `clock_types`, `fm_mean_synapses`: the 300-lane coverage sort.",
        "- `synapse_rank`: rank by FM-mean bilateral synapses among the 20.",
        "- `coverage_rank_all65`: coverage rank in the full 65-type pool.",
        "- `<volume>_neurons`: all annotated neurons of the type in that volume.",
        "- `<volume>_contra_pairs`, `<volume>_contra_synapses`: same-type",
        "  contralateral pairs and their summed synapses.",
        "- `<volume>_contra_pair_share`: contralateral / all same-type pairs.",
        "- `FM_pattern`: `both`, `FAFB_only`, `MCNS_only` or `none` for FAFB+MCNS.",
        "- `all_three_contra`, `any_volume_contra`, `banc_only_contra`: derived flags.",
        "",
        "Inputs: `tables/03_coverage_vs_synapse_rank.csv`,",
        "`tables/01_coverage_top20_bilateral_cells.csv`,",
        "`intra_type/01_intra_type_contralateral_all_volumes.csv` and",
        "`intra_type/02_intra_type_contralateral_fmshared.csv`.",
        "Producer: `analysis/310_coverage_intra_type_table.py`.",
        "Record: `records/2026-11-18_type_mapper-coverage-intra-type-table/`.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")

    record = [
        "# 2026-11-18 — coverage order with intra-type bilateral connections",
        "",
        "## Question",
        "",
        "Add the intra-type bilateral (contralateral) connections of the",
        "20 >300-synapse bilateral upstream types to their coverage table.",
        "",
        "## Run",
        "",
        "- Script: `analysis/310_coverage_intra_type_table.py`",
        "- Inputs: the 300 coverage ranking, its full top-20 table, and the",
        "  304 intra-type contralateral tables.",
        "- Output: `coverage_intra_type/01_coverage_with_intra_type.csv`.",
        "",
        "## Main results",
        "",
        f"- FM pattern: {fm_both} both, {fm_fafb} FAFB-only, "
        f"{fm_mcns} MCNS-only, {fm_none} none.",
        f"- All three volumes: {all_three}; at least one: {any_volume}; "
        f"BANC-only: {banc_only} (SMP523).",
        f"- Zero BANC neurons: {zero_banc} types (SMP082, SMP338, aMe12).",
        "",
        "## Gates",
        "",
        "- 20 unique coverage rows, ranks 1–20, all keys matched.",
        "- 60 intra-type rows (20 types x 3 volumes); no missing volume.",
        "- FM pattern agrees with the FAFB/MCNS contra pair counts.",
        "- FM mean equals the mean of the FAFB and MCNS contra synapses.",
        "- No volume has contra pairs with zero neurons.",
        "",
    ]
    (RECORD / "record.md").write_text("\n".join(record), encoding="utf-8")
    be.write_provenance(RECORD)

    manifest = {
        "generated_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/310_coverage_intra_type_table.py",
        "rule": "coverage 300 + 304 intra-type contra; all type neurons; "
                "FM = FAFB+MCNS; BANC support",
        "inputs": [
            {
                "path": str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in (COVER, FULL, INTRA_ALL, INTRA_FM)
        ],
        "output": {
            "path": str(out_csv.relative_to(ROOT)),
            "bytes": out_csv.stat().st_size,
            "sha256": sha256(out_csv),
        },
        "gates": {
            "rows": 20,
            "fm_pattern": {
                "both": fm_both,
                "FAFB_only": fm_fafb,
                "MCNS_only": fm_mcns,
                "none": fm_none,
            },
            "all_three_contra": all_three,
            "any_volume_contra": any_volume,
            "banc_only_contra": banc_only,
            "banc_zero_neurons": zero_banc,
        },
        "provenance": be.provenance(),
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    (RECORD / "run_manifest_310.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    log(f"[310] wrote {out_csv}")
    log(f"[310] FM pattern both/F/M/none = "
        f"{fm_both}/{fm_fafb}/{fm_mcns}/{fm_none}; "
        f"all3={all_three}, any={any_volume}, BANC-only={banc_only}")
    log(merged[[
        "coverage_rank", "key", "clock_targets",
        "FAFB_contra_pairs", "MCNS_contra_pairs", "BANC_contra_pairs",
        "FM_pattern",
    ]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
