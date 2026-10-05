#!/usr/bin/env python
"""37: assign a side to BANC's side-unannotated clock neurons by skeleton-populated density, validated on the labeled neurons.

Question
    `36` left BANC's `unclassified` neurons out of every symmetry denominator because the volume's
    own `Soma side` column is empty for them (their `root_position_nm` is None, which is what the
    index's side derivation needs). Their skeletons are cached. Can the skeleton's populated
    density along the left-right axis assign each of them a side — with the rule derived and
    VALIDATED on the labeled left/right neurons' own density distributions, so the assignment
    carries its measured error, not a hope?

Method
    1. Every roster neuron's cached skeleton (`morphology.find_similar_raw_cache('banc_v888')
       .load_skeleton`, DROCAT's own loader — never reimplemented) gives its node-x distribution.
    2. A single left-right threshold is FIT on the labeled neurons: the node-x quantile that
       maximises agreement between the majority-side rule ("left if ≥ 50 % of a neuron's skeleton
       nodes sit left of the threshold") and each neuron's own `Soma side` label.
    3. VALIDATION, reported not assumed: in-sample accuracy; a 50/50 split-half cross-validation
       (threshold fit on one half, accuracy on the other, both directions averaged); and the
       density separation between the labeled classes (mean ± sd of left_frac per true label).
    4. The fitted rule assigns the unclassified neurons; confidence = the distance of their
       left_frac from the 0.5 boundary (|2·left_frac − 1|), with the node count stated — a
       124-node skeleton is a thinner density than a 4,822-node one and the file says so.

Outputs
    `data/symmetry_per-type/BANC_unclassified_side_assignment.csv` — one row per unclassified
    neuron: `bodyId,type,n_nodes,left_frac,assigned_side,confidence`; the validation statistics
    live in `records/<date>_<producer>-banc-unclassified-side-assignment/
    {side_assignment_manifest.json, record.md, provenance.json}`

Usage: python analysis/37_banc_unclassified_side_assignment.py [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

ROSTER_CSV = "data/clock_native_and_mapper/BANC_native_and_mapper.csv"
BANC_INDEX = be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet"
OUT_CSV = be.PROJECT / "data" / "symmetry_per-type" / "BANC_unclassified_side_assignment.csv"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def left_fracs(neurons: dict[str, object], threshold: float) -> dict[str, float]:
    out = {}
    for bid, n in neurons.items():
        x = n.nodes.x.to_numpy()
        out[bid] = float((x < threshold).mean())
    return out


def accuracy_at(fracs: dict[str, float], labels: dict[str, str], t: float) -> float:
    ok = sum(1 for b, lab in labels.items()
             if ("left" if fracs[b] >= 0.5 else "right") == lab)
    return ok / len(labels)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="run the fit, the validation and the assignment; write nothing")
    args = ap.parse_args()
    print(f"[37] dry_run={args.dry_run}")

    roster = pd.read_csv(be.PROJECT / ROSTER_CSV, dtype=str, keep_default_na=False)
    idx = pd.read_parquet(BANC_INDEX, columns=["bodyId", "type", "Soma side", "root_position_nm"])
    idx["bodyId"] = idx.bodyId.astype(str)
    sub = idx[idx.bodyId.isin(set(roster.bodyId))].copy()
    labeled = sub[sub["Soma side"].isin(["left", "right"])]
    unclassified = sub[sub["Soma side"].fillna("") == ""]
    print(f"[37] roster neurons: {len(sub)} = {len(labeled)} labeled "
          f"({(labeled['Soma side']=='left').sum()}L/{(labeled['Soma side']=='right').sum()}R) "
          f"+ {len(unclassified)} unclassified")

    from morphology import find_similar_raw_cache
    cache = find_similar_raw_cache("banc_v888", project_root="../", verbose=False)

    def load_all(ids: list[str]) -> dict[str, object]:
        neurons = {}
        for bid in ids:
            n = cache.load_skeleton(bid)
            if n is None or len(n.nodes) == 0:
                raise SystemExit(f"[37] no cached skeleton nodes for {bid} -- the density method "
                                 "needs every neuron's skeleton; render/fetch it first")
            neurons[bid] = n
        return neurons

    t0 = time.time()
    labeled_neurons = load_all(sorted(labeled.bodyId))
    uncls_neurons = load_all(sorted(unclassified.bodyId))
    print(f"[37] skeletons loaded for {len(labeled_neurons)} labeled + "
          f"{len(uncls_neurons)} unclassified in {time.time()-t0:.1f}s")

    labels = dict(zip(labeled.bodyId, labeled["Soma side"]))
    xs = np.concatenate([n.nodes.x.to_numpy() for n in labeled_neurons.values()])
    candidates = np.unique(np.quantile(xs, np.linspace(0.35, 0.65, 301)))
    node_sorted = {bid: np.sort(n.nodes.x.to_numpy()) for bid, n in labeled_neurons.items()}

    def agreement(t: float, orient: str) -> int:
        # direct: label 'left' = most nodes left of t; inverted: label 'left' = most nodes right of t
        ok = 0
        for bid, lab in labels.items():
            xsorted = node_sorted[bid]
            frac_le = np.searchsorted(xsorted, t, side="right") / len(xsorted)
            side = ("left" if frac_le >= 0.5 else "right") if orient == "direct" \
                else ("right" if frac_le >= 0.5 else "left")
            if side == lab:
                ok += 1
        return ok

    # the fit determines BOTH the threshold and the axis-to-label orientation, from the labels
    best_t, best_acc, orientation = None, -1.0, None
    for orient in ("direct", "inverted"):
        for t in candidates:
            acc = agreement(t, orient)
            if acc > best_acc:
                best_acc, best_t, orientation = acc, float(t), orient
    print(f"[37] fitted threshold {best_t:.0f} nm, orientation {orientation} -> labeled "
          f"agreement {best_acc}/{len(labels)} = {best_acc/len(labels):.4f}")

    def side_frac(n) -> float:
        # the labelled side's density share under the fitted orientation
        frac_le = float((n.nodes.x.to_numpy() < best_t).mean())
        return frac_le if orientation == "direct" else 1.0 - frac_le

    fracs = {bid: side_frac(n) for bid, n in labeled_neurons.items()}
    # validation 1: split-half cross-validation (fit on one half, score on the other, both ways)
    rng = np.random.default_rng(20261006)
    bids = sorted(labels)
    cv_scores = []
    for rep in range(200):
        rng.shuffle(bids)
        half_a, half_b = bids[:len(bids)//2], bids[len(bids)//2:]
        # fit threshold on half A (coarse grid: node-x quantiles of A's neurons)
        def fit_and_score(train: list[str], test: list[str]) -> float:
            xt = np.concatenate([node_sorted[b] for b in train])
            cands = np.unique(np.quantile(xt, np.linspace(0.35, 0.65, 81)))
            best_t2, best2, best_o2 = None, -1.0, None
            for orient in ("direct", "inverted"):
                for t in cands:
                    ok = 0
                    for b in train:
                        xs2 = node_sorted[b]
                        frac_le = np.searchsorted(xs2, t, side="right") / len(xs2)
                        side = ("left" if frac_le >= 0.5 else "right") if orient == "direct" \
                            else ("right" if frac_le >= 0.5 else "left")
                        if side == labels[b]:
                            ok += 1
                    if ok > best2:
                        best2, best_t2, best_o2 = ok, float(t), orient
            ok = 0
            for b in test:
                xs2 = node_sorted[b]
                frac_le = np.searchsorted(xs2, best_t2, side="right") / len(xs2)
                side = ("left" if frac_le >= 0.5 else "right") if best_o2 == "direct" \
                    else ("right" if frac_le >= 0.5 else "left")
                if side == labels[b]:
                    ok += 1
            return ok / len(test)

        cv_scores.append(fit_and_score(half_a, half_b))
        cv_scores.append(fit_and_score(half_b, half_a))
    cv_mean, cv_min = float(np.mean(cv_scores)), float(np.min(cv_scores))
    print(f"[37] split-half CV over 200 shuffles: mean {cv_mean:.4f}, worst {cv_min:.4f}")

    # validation 2: the density separation between the labeled classes
    fl = [fracs[b] for b in bids if labels[b] == "left"]
    fr = [fracs[b] for b in bids if labels[b] == "right"]
    separation = {"left_labeled_side_frac": {"mean": round(float(np.mean(fl)), 4),
                                             "sd": round(float(np.std(fl)), 4)},
                  "right_labeled_side_frac": {"mean": round(float(np.mean(fr)), 4),
                                              "sd": round(float(np.std(fr)), 4)}}
    print(f"[37] labeled density separation (label-side share): left-labeled "
          f"{separation['left_labeled_side_frac']['mean']:.3f}"
          f"±{separation['left_labeled_side_frac']['sd']:.3f}, right-labeled "
          f"{separation['right_labeled_side_frac']['mean']:.3f}"
          f"±{separation['right_labeled_side_frac']['sd']:.3f}")

    # apply to the unclassified
    rows = []
    for bid, n in sorted(uncls_neurons.items()):
        frac = side_frac(n)
        side = "left" if frac >= 0.5 else "right"
        rows.append({"bodyId": bid, "type": unclassified.set_index("bodyId").type[bid],
                     "n_nodes": len(n.nodes), "assigned_side_density": round(frac, 4),
                     "assigned_side": side,
                     "confidence": round(abs(2 * frac - 1), 4)})
    out = pd.DataFrame(rows)
    print("[37] assignments:")
    print(out.to_string(index=False))
    if args.dry_run:
        print("[37] --dry-run: nothing written")
        return 0

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)

    record = be.new_record(f"{be.PRODUCER}-banc-unclassified-side-assignment")
    man = {
        "stamp": time.strftime("%Y%m%d_%H%M%S"),
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(OUT_CSV.relative_to(be.PROJECT)),
                   "sha256": sha256(OUT_CSV), "rows": len(out)},
        "inputs": {ROSTER_CSV: sha256(be.PROJECT / ROSTER_CSV),
                   "banc_v888_allneurons_neuron_df.parquet": sha256(BANC_INDEX),
                   "skeleton_cache": "cache/banc_v888/skeletons/raw_skeletons "
                                     f"({len(labeled_neurons) + len(uncls_neurons)} skeletons read "
                                     "via morphology.find_similar_raw_cache)"},
        "method": {
            "feature": "share of a neuron's cached-skeleton nodes left of a left-right threshold",
            "threshold_fit": f"{best_t:.0f} nm, the node-x quantile maximising agreement with the "
                             f"labeled `Soma side` on all {len(labels)} labeled neurons",
            "orientation": f"{orientation}: the fit determined the axis-to-label mapping from the "
                           "labels themselves. The raw x axis runs OPPOSITE to the index's "
                           "`Soma side` labels (labeled-left neurons hold their density at high x) "
                           "— which is exactly what validating on the labeled distributions is "
                           "for; no orientation was assumed",
            "validation": {
                "labeled_agreement_in_sample": round(best_acc / len(labels), 4),
                "split_half_cv_mean": round(cv_mean, 4),
                "split_half_cv_worst_of_400": round(cv_min, 4),
                "density_separation": separation,
            },
        },
        "assignments": out.to_dict("records"),
        "limits": [
            "the threshold is FIT on the labeled neurons, so the in-sample agreement is an upper "
            "bound; the split-half CV is the honest error estimate",
            "a neuron whose arbor crosses the midline genuinely lowers its own confidence: "
            "confidence = |2*left_frac - 1|, and the node count is stated beside it",
            "36 consumes this file for the empty-`Soma side` neurons only; the labeled neurons' "
            "sides stay the volume's own annotation",
        ],
    }
    (record / "side_assignment_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                          encoding="utf-8")
    be.write_provenance(record)
    print(f"[37] wrote {OUT_CSV.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
