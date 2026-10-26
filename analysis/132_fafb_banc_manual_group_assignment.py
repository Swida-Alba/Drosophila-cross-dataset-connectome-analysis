#!/usr/bin/env python
"""132 — fill the unmapped manual-group heatmap neurons.

Question
    Remove the explicit `unmapped` block from the FAFB/BANC manual-group
    heatmaps. Assign every unmapped FAFB neuron to its nearest manual group by
    combined connectivity similarity; then assign the unmapped BANC neurons
    through the FAFB->BANC mapper, using the completed FAFB group labels.

Method
    FAFB: for each unmapped neuron, mean combined similarity to the mapped
    members of each manual group; take the highest mean.
    BANC: find the mapper row(s) that contain the BANC bodyId (claimed first,
    then valid, then pool). The row's FAFB source type and bridge label give
    the FAFB fine counterpart neurons; their completed manual groups are
    counted. A unique/majority group wins. Ties use the BANC combined
    similarity to the BANC members already in the candidate groups (mapping
    remains the primary evidence). If no candidate has BANC members, the
    nearest BANC mapped group is the fallback.

Outputs (figures/bodyid_jaccard_apdn3_cpdn3ae/)
    bodyid_combined_manual_assigned_FAFB_heatmap.html
    bodyid_combined_manual_assigned_BANCv888_heatmap.html
    FAFB_bodyid_combined_manual_assigned_ordered.csv
    BANCv888_bodyid_combined_manual_assigned_ordered.csv
    FAFB_bodyid_combined_manual_assigned_order.csv
    BANCv888_bodyid_combined_manual_assigned_order.csv
    manual_group_assignment_filled.csv
    combined_manual_assigned_README.md

Dependency
    131's manual_group_assignment.csv and the 130 combined matrices must
    exist. All outputs are new; the explicit-unmapped 131 pages are preserved.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

PROJECT = Path(__file__).resolve().parents[1]
WS = PROJECT / "workspaces/mcns_combined_isolate_20261026"
DATA = WS / "data"
OUT_FIG = (PROJECT / "data/profiling_and_comparison/figures"
           / "bodyid_jaccard_apdn3_cpdn3ae")
BANC_MAP = PROJECT / "data/clock_mapped/fafb_clock_to_banc_v888.csv"
FAFB_NATIVE = PROJECT / "data/clock_native/fafb_circadian_clock.csv"
sys.path.insert(0, str(PROJECT))

import drocat_backend as be  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "m73_manual_fill", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(SPEC)
sys.modules["m73_manual_fill"] = M73
SPEC.loader.exec_module(M73)

MARGIN_THRESHOLD = 0.02


def fail(msg: str):
    raise SystemExit(f"[132 GATE FAIL] {msg}")


def ids(value) -> list[str]:
    if pd.isna(value) or str(value).strip() in ("", "nan"):
        return []
    return [x.strip() for x in str(value).split(";") if x.strip()]


def bridge_label(value: str) -> str:
    text = str(value)
    match = re.search(r"(?:flywireType|fafb_cell_type)\s+'([^']+)'", text)
    if match:
        return match.group(1)
    quoted = re.findall(r"'([^']+)'", text)
    return quoted[0] if quoted else ""


def cluster_block(sub: np.ndarray) -> list[int]:
    if len(sub) <= 2:
        return list(range(len(sub)))
    D = 1.0 - np.clip((sub + sub.T) / 2.0, 0.0, 1.0)
    np.fill_diagonal(D, 0.0)
    return leaves_list(linkage(squareform(D, checks=False),
                               method="average")).tolist()


def matrix_and_order(abbrev: str):
    matrix = pd.read_csv(
        OUT_FIG / f"{abbrev}_bodyid_combined_ordered.csv", index_col=0)
    matrix.index = matrix.index.map(str)
    matrix.columns = matrix.columns.map(str)
    order = pd.read_csv(
        OUT_FIG / f"{abbrev}_bodyid_combined_order.csv", dtype=str)
    order["axis_label"] = order["axis_label"].map(str)
    labels = order["axis_label"].tolist()
    matrix = matrix.reindex(index=labels, columns=labels)
    if not np.allclose(matrix, matrix.T, atol=1e-12):
        fail(f"{abbrev}: matrix is not symmetric")
    if not np.allclose(np.diag(matrix), 1.0, atol=1e-12):
        fail(f"{abbrev}: diagonal is not 1")
    return matrix, order, labels


def group_means(matrix: np.ndarray, labels: list[str],
                targets: list[str], assigned: dict[str, str],
                groups: list[str]) -> dict[str, float]:
    index = {axis: i for i, axis in enumerate(labels)}
    out = {}
    for group in groups:
        members = [index[a] for a in labels
                   if assigned.get(a) == group]
        if not members:
            continue
        rows = [index[a] for a in targets]
        out[group] = float(matrix[np.ix_(rows, members)].mean())
    return out


def main() -> int:
    base = pd.read_csv(OUT_FIG / "manual_group_assignment.csv", dtype=str,
                       keep_default_na=False)
    for dataset in ("FAFB", "BANCv888"):
        if dataset not in set(base["dataset"]):
            fail(f"manual_group_assignment.csv lacks {dataset}")
    annotations = pd.read_csv(DATA / "annotations.csv", dtype=str,
                              keep_default_na=False)
    group_order = list(dict.fromkeys(annotations["user_group"]))

    # FAFB: nearest manual group by mean combined similarity.
    fafb_matrix, fafb_order, fafb_labels = matrix_and_order("FAFB")
    fafb_meta = fafb_order.set_index("axis_label")
    fafb_rows = base[base["dataset"] == "FAFB"].set_index("axis_label")
    fafb_assigned = {
        a: fafb_rows.at[a, "manual_group"] for a in fafb_labels
        if fafb_rows.at[a, "status"] == "mapped"}
    fafb_unmapped = [a for a in fafb_labels
                     if fafb_rows.at[a, "status"] == "unmapped"]
    fafb_groups = [g for g in group_order
                   if any(v == g for v in fafb_assigned.values())]
    fafb_filled = dict(fafb_assigned)
    fafb_fill_rows = []
    for axis in fafb_unmapped:
        means = group_means(fafb_matrix.to_numpy(float), fafb_labels,
                            [axis], fafb_assigned, fafb_groups)
        ranked = sorted(means.items(), key=lambda kv: kv[1], reverse=True)
        if not ranked:
            fail("FAFB has no mapped group to use as nearest")
        best, best_mean = ranked[0]
        second, second_mean = ranked[1] if len(ranked) > 1 else ("", np.nan)
        fafb_filled[axis] = best
        fafb_fill_rows.append({
            "dataset": "FAFB", "axis_label": axis,
            "bodyId": axis.split("_")[0], "manual_group": best,
            "assignment_status": "FAFB combined nearest",
            "evidence": "mean combined similarity to mapped FAFB group",
            "mean_best": best_mean, "second_group": second,
            "second_mean": second_mean,
            "margin": best_mean - second_mean,
        })

    # Margin repair: some nearest assignments sit right on a block edge. For
    # a cell whose mean margin is under 0.02, use the 5-nearest-neighbour
    # group (all completed FAFB labels) as a local check. Move only when the
    # local group differs; this is recorded per cell.
    fafb_matrix_np = fafb_matrix.to_numpy(float)
    fafb_index = {axis: i for i, axis in enumerate(fafb_labels)}
    fill_by_axis = {row["axis_label"]: row for row in fafb_fill_rows}
    margin_reassignments = []
    for axis in fafb_unmapped:
        row = fill_by_axis[axis]
        margin = float(row["margin"])
        if not (margin < MARGIN_THRESHOLD):
            continue
        i = fafb_index[axis]
        neighbours = sorted(
            ((other, float(fafb_matrix_np[i, fafb_index[other]]))
             for other in fafb_labels if other != axis),
            key=lambda item: item[1], reverse=True)
        top5 = neighbours[:5]
        votes = Counter(fafb_filled[other] for other, _sim in top5)
        best_count = max(votes.values())
        tied = [group for group, count in votes.items()
                if count == best_count]
        if len(tied) > 1:
            tie_mean = {
                group: float(np.mean([sim for other, sim in top5
                                      if fafb_filled[other] == group]))
                for group in tied}
            local_group = max(tie_mean, key=tie_mean.get)
        else:
            local_group = tied[0]
        k10 = Counter(fafb_filled[other]
                      for other, _sim in neighbours[:10]).most_common(1)[0][0]
        single_nn_group = fafb_filled[neighbours[0][0]]
        if local_group == row["manual_group"]:
            continue
        previous = row["manual_group"]
        fafb_filled[axis] = local_group
        row["original_group"] = previous
        row["manual_group"] = local_group
        row["assignment_status"] = "FAFB margin kNN reassignment"
        row["evidence"] = (
            f"mean margin {margin:.4f} < {MARGIN_THRESHOLD}; "
            f"5-NN {local_group} {best_count}/5; 10-NN {k10}; "
            f"single NN {single_nn_group}")
        row["knn_group"] = local_group
        row["knn_votes"] = best_count
        row["single_nn_group"] = single_nn_group
        margin_reassignments.append({
            "axis_label": axis, "bodyId": axis.split("_")[0],
            "from_group": previous, "to_group": local_group,
            "mean_margin": margin, "knn5_group": local_group,
            "knn5_votes": best_count, "knn10_group": k10,
            "single_nn_group": single_nn_group,
        })
    pd.DataFrame(
        margin_reassignments,
        columns=["axis_label", "bodyId", "from_group", "to_group",
                 "mean_margin", "knn5_group", "knn5_votes",
                 "knn10_group", "single_nn_group"],
    ).to_csv(OUT_FIG / "fafb_margin_reassignments.csv", index=False)

    # Completed FAFB groups feed the BANC mapper transfer.
    fafb_group_counts = pd.Series(fafb_filled).value_counts().to_dict()

    # BANC: mapper row -> FAFB bridge group counts -> BANC assignment.
    banc_map = pd.read_csv(BANC_MAP, dtype=str)
    banc_map["bridge_label"] = banc_map["selected_bridge"].map(bridge_label)
    fafb_native = pd.read_csv(FAFB_NATIVE, dtype=str)
    fafb_native["fine_tokens"] = fafb_native["additional_type(s)"].fillna(
        "").astype(str)
    fafb_by_body = {a.split("_")[0]: a for a in fafb_labels}

    def fafb_fine_axes(source_type: str, bridge: str) -> list[str]:
        hit = fafb_native[fafb_native["type"] == source_type]
        hit = hit[hit.apply(
            lambda row: bridge == row["type"] or bridge in [
                t.strip() for t in row["fine_tokens"].split(",")],
            axis=1)]
        return [fafb_by_body[b] for b in hit["bodyId"].astype(str)
                if b in fafb_by_body]

    banc_matrix, banc_order, banc_labels = matrix_and_order("BANCv888")
    banc_meta = banc_order.set_index("axis_label")
    banc_rows = base[base["dataset"] == "BANCv888"].set_index("axis_label")
    banc_assigned = {
        a: banc_rows.at[a, "manual_group"] for a in banc_labels
        if banc_rows.at[a, "status"] == "mapped"}
    banc_unmapped = [a for a in banc_labels
                     if banc_rows.at[a, "status"] == "unmapped"]
    banc_groups = [g for g in group_order
                   if any(v == g for v in banc_assigned.values())]
    banc_filled = dict(banc_assigned)
    banc_fill_rows = []
    banc_matrix_np = banc_matrix.to_numpy(float)
    banc_index = {axis: i for i, axis in enumerate(banc_labels)}

    for axis in banc_unmapped:
        body = axis.split("_")[0]
        rows = pd.DataFrame()
        level = ""
        for field in ("claimed_body_ids", "valid_target_body_ids",
                      "pool_target_body_ids"):
            rows = banc_map[banc_map[field].apply(
                lambda x: body in ids(x))]
            if not rows.empty:
                level = field
                break
        if rows.empty:
            # No mapper row: nearest BANC group as a disclosed fallback.
            means = group_means(banc_matrix_np, banc_labels, [axis],
                                banc_assigned, banc_groups)
            best = max(means, key=means.get)
            banc_filled[axis] = best
            banc_fill_rows.append({
                "dataset": "BANCv888", "axis_label": axis,
                "bodyId": body, "manual_group": best,
                "assignment_status": "BANC nearest fallback",
                "evidence": "no FAFB->BANC mapper row; nearest BANC group",
                "mean_best": means[best], "second_group": "",
                "second_mean": np.nan, "margin": np.nan,
            })
            continue

        candidate_counts: dict[str, int] = {}
        row_notes = []
        for _, row in rows.iterrows():
            axes = fafb_fine_axes(row["source_type"], row["bridge_label"])
            if not axes:
                axes = [a for a in fafb_labels
                        if fafb_meta.at[a, "settled_label"]
                        == row["source_type"]]
                basis = "broad source type"
            else:
                basis = f"fine {row['bridge_label']}"
            groups = [fafb_filled[a] for a in axes if a in fafb_filled]
            for group in groups:
                candidate_counts[group] = candidate_counts.get(group, 0) + 1
            row_notes.append(
                f"{row['source_type']}->{row['target_type']} "
                f"({basis}; FAFB n={len(groups)})")
        if not candidate_counts:
            fail(f"{axis}: mapper rows but no FAFB group candidates")

        top_n = max(candidate_counts.values())
        top = [g for g, n in candidate_counts.items() if n == top_n]
        if len(top) == 1:
            chosen = top[0]
            status = "BANC mapping"
            method = (f"FAFB mapping majority {top_n}/"
                      f"{sum(candidate_counts.values())}")
        else:
            # Mapping tie: use BANC connectivity only among candidate groups
            # that already have mapped BANC members. All mapping candidates
            # are eligible, not only the tied top-count groups.
            tie_groups = [g for g in candidate_counts
                          if any(v == g for v in banc_assigned.values())]
            if not tie_groups:
                tie_groups = [g for g in banc_groups
                              if any(v == g for v in banc_assigned.values())]
            means = group_means(banc_matrix_np, banc_labels, [axis],
                                banc_assigned, tie_groups)
            if not means:
                fail(f"{axis}: mapping tie but no BANC group to break it")
            chosen = max(means, key=means.get)
            status = "BANC mapping + connectivity tie-break"
            counts_text = ", ".join(
                f"{g} {candidate_counts[g]}" for g in candidate_counts)
            method = ("FAFB mapping counts " + counts_text
                      + "; BANC nearest among " + "/".join(tie_groups)
                      + f" = {chosen}")
        banc_filled[axis] = chosen
        banc_fill_rows.append({
            "dataset": "BANCv888", "axis_label": axis,
            "bodyId": body, "manual_group": chosen,
            "assignment_status": status,
            "evidence": "; ".join(row_notes) + " | " + method,
            "mean_best": np.nan, "second_group": "",
            "second_mean": np.nan, "margin": np.nan,
        })

    if len(fafb_filled) != len(fafb_labels) or len(banc_filled) != len(
            banc_labels):
        fail("filled assignment does not cover the reference populations")

    # Build the filled assignment table.
    fill = pd.concat([
        pd.DataFrame(fafb_fill_rows),
        pd.DataFrame(banc_fill_rows),
    ], ignore_index=True) if (fafb_fill_rows or banc_fill_rows) else pd.DataFrame()
    original = base[base["status"] == "mapped"][
        ["dataset", "axis_label", "bodyId"]].copy()
    original["manual_group"] = [
        fafb_assigned.get(a) if ds == "FAFB" else banc_assigned.get(a)
        for ds, a in zip(original["dataset"], original["axis_label"])]
    original["assignment_status"] = "original fine/manual mapping"
    original["evidence"] = "131 manual_group_assignment.csv"
    original["mean_best"] = np.nan
    original["second_group"] = ""
    original["second_mean"] = np.nan
    original["margin"] = np.nan
    filled_all = pd.concat([original, fill], ignore_index=True)
    filled_all = filled_all.sort_values(
        ["dataset", "axis_label"]).reset_index(drop=True)
    filled_all.to_csv(OUT_FIG / "manual_group_assignment_filled.csv",
                      index=False)

    results = {}
    for abbrev, theme_key, order_df, labels, filled, matrix, order in (
            ("FAFB", "FAFB", fafb_order, fafb_labels, fafb_filled,
             fafb_matrix, fafb_order),
            ("BANCv888", "BANC", banc_order, banc_labels, banc_filled,
             banc_matrix, banc_order)):
        groups = [g for g in group_order
                  if any(v == g for v in filled.values())]
        ordered_labels = []
        block_info = []
        for group in groups:
            block_labels = [axis for axis in labels
                            if filled.get(axis) == group]
            if not block_labels:
                continue
            idxs = [labels.index(axis) for axis in block_labels]
            sub = matrix.to_numpy(float)[np.ix_(idxs, idxs)]
            block_order = [block_labels[i] for i in cluster_block(sub)]
            ordered_labels.extend(block_order)
            block_info.append((group, len(ordered_labels) - len(block_order),
                               len(block_order)))
        if len(ordered_labels) != len(labels):
            fail(f"{abbrev}: ordered {len(ordered_labels)} of {len(labels)}")
        idxs = [labels.index(axis) for axis in ordered_labels]
        ordered = matrix.to_numpy(float)[np.ix_(idxs, idxs)]
        csv = OUT_FIG / f"{abbrev}_bodyid_combined_manual_assigned_ordered.csv"
        order_csv = OUT_FIG / f"{abbrev}_bodyid_combined_manual_assigned_order.csv"
        pd.DataFrame(ordered, index=ordered_labels,
                     columns=ordered_labels).to_csv(csv)
        meta = order.set_index("axis_label")
        pd.DataFrame([
            {"order": i + 1, "axis_label": axis,
             "manual_group": filled[axis],
             "settled_label": meta.at[axis, "settled_label"],
             "native": meta.at[axis, "native"]}
            for i, axis in enumerate(ordered_labels)
        ]).to_csv(order_csv, index=False)

        left, bottom = M73.heatmap_margins(ordered_labels, ordered_labels)
        top = M73._blend_linear(M73.p04.BRAIN_MESH_HEX[theme_key],
                                M73.JACCARD_RED, 0.2)
        row_display = [(label if count >= 4 else "", start, count)
                       for label, start, count in block_info]
        col_display = [("", start, count)
                       for _label, start, count in block_info]
        html = M73._heatmap(
            pd.DataFrame(ordered, index=ordered_labels,
                         columns=ordered_labels),
            OUT_FIG, f"bodyid_combined_manual_assigned_{abbrev}",
            "Combined similarity (1/3 each)",
            color_scale=((0.0, "#FFFFFF"), (1.0, top)),
            blocks=(row_display, col_display), margin_left=left,
            margin_bottom=bottom, zmin=0.0, zmax=1.0,
            title=f"{theme_key} bodyId combined — filled manual groups")
        if html.stat().st_size < M73.MIN_HTML_BYTES:
            fail(f"{abbrev}: HTML below minimum")
        text = html.read_text(encoding="utf-8", errors="ignore")
        for label, _start, count in block_info:
            if count >= 4 and label not in text:
                fail(f"{abbrev}: HTML missing label {label}")
        results[abbrev] = {
            "html": html, "csv": csv, "order_csv": order_csv,
            "blocks": block_info,
            "counts": {g: sum(1 for v in filled.values() if v == g)
                       for g in groups},
        }
        print(f"[132] {abbrev}: {len(labels)} assigned; "
              f"{[(g, c) for g, _s, c in block_info]}")

    (OUT_FIG / "combined_manual_assigned_README.md").write_text(
        "# FAFB and BANC heatmaps — filled manual groups\n\n"
        "The explicit `unmapped` block of the 131 pages is removed. Unmapped "
        "FAFB neurons are assigned to the nearest manual group by mean "
        "combined connectivity; unmapped BANC neurons are assigned through "
        "the FAFB->BANC mapper rows, using the completed FAFB group labels. "
        "A BANC connectivity check is used only to break mapping ties, and "
        "is labelled as such in `manual_group_assignment_filled.csv`. "
        "Before the BANC transfer, FAFB nearest assignments with a mean "
        f"margin under {MARGIN_THRESHOLD} are checked against their "
        "5-nearest-neighbour group; a differing local group moves the cell "
        "and is recorded in `fafb_margin_reassignments.csv`.\n\n"
        "## FAFB blocks\n\n| block | n |\n|---|---:|\n"
        + "\n".join(f"| {g} | {c} |" for g, _s, c in results["FAFB"]["blocks"])
        + "\n\n## BANCv888 blocks\n\n| block | n |\n|---|---:|\n"
        + "\n".join(f"| {g} | {c} |" for g, _s, c in
                    results["BANCv888"]["blocks"])
        + "\n\n"
        "The 131 explicit-unmapped pages are preserved. The same caveats "
        "apply: the manual groups are type-level, FAFB/BANC populations "
        "differ from MCNS group sizes, and the mapping/cross-dataset transfer "
        "is not a one-to-one bodyId homolog call. `manual_group_assignment_"
        "filled.csv` records the original, nearest-FAFB and BANC-mapping "
        "assignments with evidence and, for FAFB, the mean margin.\n\n"
        "Files: `bodyid_combined_manual_assigned_FAFB_heatmap.html`, "
        "`bodyid_combined_manual_assigned_BANCv888_heatmap.html`, their "
        "ordered/order CSVs, `manual_group_assignment_filled.csv`, and "
        "`fafb_margin_reassignments.csv`.\n",
        encoding="utf-8")

    record = be.new_record("type_mapper-fafb-banc-manual-group-assignment")
    manifest = {
        "script": "analysis/132_fafb_banc_manual_group_assignment.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "inputs": {
            "base_assignment": str((OUT_FIG / "manual_group_assignment.csv")
                                   .relative_to(be.PROJECT)),
            "banc_mapper": str(BANC_MAP.relative_to(be.PROJECT)),
        },
        "fafb": {
            "original_mapped": len(fafb_assigned),
            "nearest_assigned": len(fafb_fill_rows),
            "margin_threshold": MARGIN_THRESHOLD,
            "margin_reassigned": len(margin_reassignments),
            "group_counts": results["FAFB"]["counts"],
        },
        "banc": {
            "original_mapped": len(banc_assigned),
            "mapping_assigned": len(banc_fill_rows),
            "status_counts": pd.Series(
                [r["assignment_status"] for r in banc_fill_rows]
            ).value_counts().to_dict(),
            "group_counts": results["BANCv888"]["counts"],
        },
        "outputs": {
            abbrev: {
                "html": str(results[abbrev]["html"].relative_to(be.PROJECT)),
                "matrix": str(results[abbrev]["csv"].relative_to(be.PROJECT)),
                "order": str(results[abbrev]["order_csv"].relative_to(
                    be.PROJECT)),
            }
            for abbrev in results
        },
        "gates": [
            "all FAFB and BANC reference bodyIds assigned",
            "FAFB nearest uses only mapped manual groups",
            "BANC mapper bodyId present in claimed/valid/pool rows",
            "BANC ties use BANC connectivity only among candidate groups",
            "HTML above minimum; displayed labels present",
        ],
        "caveats": [
            "FAFB nearest-group margins can be small; margin-repaired cells "
            "are listed in fafb_margin_reassignments.csv.",
            "BANC transfer is type/mapper-based, not one-to-one bodyId "
            "homology; tie-breaks are flagged.",
            "The explicit-unmapped 131 pages are unchanged.",
        ],
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n",
        encoding="utf-8")
    be.write_provenance(record)
    print(f"[132] record: {record}")
    print("[132] ALL GATES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
