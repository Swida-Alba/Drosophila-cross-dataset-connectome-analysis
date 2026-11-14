#!/usr/bin/env python
"""251 — combined connectivity similarity of the 21 clock types, per dataset.

Question
    The 21-type Jaccard pages (73's `jaccard_21types/`) show a single metric.
    This script writes their combined-metric counterparts: for each of FAFB,
    MCNS and BANC, a 21x21 type-average page with

        S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3

    the same "combined connectivity" metric as the 32-type bodyId / inter-type
    pages (workspace 248) and the s-CPDN3 bodyId example
    (`data/clock_validated_32types/figures/MCNS_sCPDN3_bodyid_heatmap.html`).

Inputs
    The live 21-type profiling run (73's TYPE_RUN):
        intra_dataset/<safe>/results/
            type_avg_bodyid_similarity_jaccard_overall.csv
            type_avg_bodyid_similarity_rank_corr_union_overall.csv
            type_avg_bodyid_similarity_cosine_overall.csv
    These are the same type-average matrices the three Jaccard pages use. S is
    linear in the three metrics, so combining the type averages equals
    averaging the bodyId-level S over the same pair sets (the UI Similarity >
    Connectivity convention: off-diagonal = all cross-type bodyId pairs,
    diagonal = distinct within-type bodyId pairs). rank_union is the raw signed
    Spearman on [-1, 1], mapped to [0, 1] by (R + 1) / 2.

Outputs
    data/profiling_and_comparison/figures/combined_21types/
        combined_21types_<VOL>_heatmap.html   (3 pages)
        <VOL>_type_avg_combined.csv           (3 matrices)
        README.md
    records/<date>_type_mapper-combined-21types/
        record.md, run_manifest.json, provenance.json

Style (mirrors the three Jaccard pages; user 2026-11-13)
    docs/type_order.md order with APDN3/l-CPDN3 swapped so APDN3+s-CPDN3A-E is
    contiguous; a solid frame around that block; NO expansion iframe; a
    #FAFAFA (RGB 250,250,250) -> dataset blended top ramp (80% theme + 20%
    Jaccard red), zmin 0 / zmax 1, square cells, clustering UI hidden.

Gates — refuse rather than publish
    21x21 with the documented labels on both axes; the Jaccard component
    reproduces the published jaccard_21types/<VOL>_type_avg_jaccard.csv; S is
    symmetric, finite and within [0, 1]; every page is above the hollow-page
    floor, names all 21 types, carries the frame and embeds no iframe; README
    and record present.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()

# Reuse 73's rendering recipe so the combined pages are byte-for-byte styled
# like the three Jaccard pages (same _heatmap, frame script, order and ramp).
_spec = importlib.util.spec_from_file_location(
    "m251_73", be.ANALYSIS / "73_custom_figures.py")
M73 = importlib.util.module_from_spec(_spec)
sys.modules["m251_73"] = M73
_spec.loader.exec_module(M73)

OUT = be.PROJECT / "data" / "profiling_and_comparison" / "figures" / "combined_21types"
JAC_DIR = be.PROJECT / "data" / "profiling_and_comparison" / "figures" / "jaccard_21types"
VOLUMES = M73.VOLUMES
TYPE_RUN = M73.TYPE_RUN
COMBINED_LABELS = M73.COMBINED_LABELS
JACCARD_RED = M73.JACCARD_RED
BLEND = M73._blend_linear
BRAIN_MESH_HEX = M73.p04.BRAIN_MESH_HEX
THEME_KEY = {"MCNS": "MCNS", "FAFB": "FAFB", "BANCv888": "BANC"}
SOURCE_METRIC = {"jaccard": "jaccard", "rank_union": "rank_corr_union",
                 "cosine": "cosine"}
ZERO_COLOR = "#FAFAFA"  # RGB 250,250,250 — the user's 0-endpoint (2026-11-13)
MIN_HTML_BYTES = M73.MIN_HTML_BYTES


def fail(msg: str):
    raise SystemExit(f"[GATE FAIL] {msg}")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_type_avg(safe: str, metric: str) -> pd.DataFrame:
    path = (TYPE_RUN / "intra_dataset" / safe / "results"
            / f"type_avg_bodyid_similarity_{SOURCE_METRIC[metric]}_overall.csv")
    if not path.is_file():
        fail(f"missing type-average matrix: {path}")
    return pd.read_csv(path, index_col=0)


def main():
    print(f"[251] combined 21-type connectivity — {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"[251] formula: S = (Jaccard + (rank_union + 1)/2 + cosine)/3")
    print(f"[251] 0-endpoint {ZERO_COLOR}; profiling run {TYPE_RUN.name}")
    OUT.mkdir(parents=True, exist_ok=True)
    order = M73._type_order()
    display, start = M73._type_display(order)
    print(f"[251] display order (APDN3/l-CPDN3 swapped): {display}")

    pages = {}
    for dataset, safe, abbrev in VOLUMES:
        mats = {m: _load_type_avg(safe, m)
                for m in ("jaccard", "rank_union", "cosine")}
        for metric, frame in mats.items():
            if set(frame.index) != set(order) or len(frame) != 21:
                fail(f"{abbrev}/{metric}: labels differ from the documented 21")
            if list(frame.index) != list(frame.columns):
                fail(f"{abbrev}/{metric}: row/column order differs")
        # Align the three metrics cell-wise before combining.
        j = mats["jaccard"].reindex(index=display, columns=display)
        r = mats["rank_union"].reindex(index=display, columns=display)
        c = mats["cosine"].reindex(index=display, columns=display)
        for metric, frame in (("jaccard", j), ("rank_union", r), ("cosine", c)):
            if frame.isna().any().any():
                fail(f"{abbrev}/{metric}: NaN after reindex")

        # The Jaccard component must reproduce the published Jaccard page's
        # matrix exactly — this ties the combined page to the three files the
        # user named.
        published = pd.read_csv(JAC_DIR / f"{abbrev}_type_avg_jaccard.csv",
                                index_col=0)
        if not np.allclose(j.to_numpy(float), published.to_numpy(float),
                           atol=1e-6, rtol=0):
            fail(f"{abbrev}: Jaccard component differs from the published "
                 f"jaccard_21types/{abbrev}_type_avg_jaccard.csv")

        s = (j.to_numpy(float) + (r.to_numpy(float) + 1.0) / 2.0
             + c.to_numpy(float)) / 3.0
        combined = pd.DataFrame(s, index=display, columns=display)
        if not np.isfinite(s).all():
            fail(f"{abbrev}: combined S has a non-finite value")
        if not np.allclose(s, s.T, atol=1e-9):
            fail(f"{abbrev}: combined S is not symmetric")
        if s.min() < -1e-9 or s.max() > 1.0 + 1e-9:
            fail(f"{abbrev}: combined S outside [0,1]: "
                 f"{s.min():.4f}..{s.max():.4f}")
        combined = combined.clip(0.0, 1.0)

        csv = OUT / f"{abbrev}_type_avg_combined.csv"
        combined.to_csv(csv)
        top = BLEND(BRAIN_MESH_HEX[THEME_KEY[abbrev]], JACCARD_RED, 0.2)
        scale = ((0.0, ZERO_COLOR), (1.0, top))
        html = M73._heatmap(
            combined, OUT, f"combined_21types_{abbrev}",
            "combined connectivity", color_scale=scale, zmin=0.0, zmax=1.0,
            extra_html=M73._frame_script(start, len(COMBINED_LABELS)),
            title=f"{abbrev} — 21-type combined connectivity "
                  "(type-average bodyIds)")
        text = html.read_text(encoding="utf-8", errors="ignore")
        if "iframe" in text.lower():
            fail(f"{abbrev}: combined page embeds an iframe (should not)")
        if "__applyTypeFrame" not in text:
            fail(f"{abbrev}: frame script absent from the page")
        if ZERO_COLOR.lower() not in text.lower():
            fail(f"{abbrev}: {ZERO_COLOR} 0-endpoint absent from the page")
        for typ in display:
            if typ not in text:
                fail(f"{abbrev}: type {typ!r} absent from the page")

        off = s.copy()
        np.fill_diagonal(off, np.nan)
        diag = np.diag(s)
        pages[dataset] = {
            "abbrev": abbrev,
            "html": str(html.relative_to(be.PROJECT)),
            "csv": str(csv.relative_to(be.PROJECT)),
            "shape": list(combined.shape),
            "bytes": html.stat().st_size,
            "sha256": sha256(html),
            "csv_sha256": sha256(csv),
            "color_top": top,
            "zero_color": ZERO_COLOR,
            "diagonal_min": float(np.nanmin(diag)),
            "diagonal_max": float(np.nanmax(diag)),
            "offdiagonal_min": float(np.nanmin(off)),
            "offdiagonal_max": float(np.nanmax(off)),
            "offdiagonal_mean": float(np.nanmean(off)),
            "frame": [start, len(COMBINED_LABELS)],
        }
        print(f"[251] {abbrev}: diag {np.nanmin(diag):.3f}..{np.nanmax(diag):.3f}, "
              f"off {np.nanmin(off):.3f}..{np.nanmax(off):.3f} "
              f"(mean {np.nanmean(off):.3f}), top {top}, "
              f"{html.stat().st_size:,} B")

    readme = [
        "# Combined connectivity similarity — 21 clock types",
        "",
        "The combined-metric counterparts of the three `jaccard_21types/` "
        "pages. Each cell is the type-average bodyId **combined connectivity "
        "similarity**",
        "",
        "    S = (Jaccard + (rank_union + 1) / 2 + cosine) / 3",
        "",
        "the same metric as the 32-type combined inter-type pages and the "
        "s-CPDN3 bodyId example. Jaccard and cosine are on [0, 1]; rank_union "
        "is the raw signed Spearman on [-1, 1], mapped to [0, 1] by "
        "(R + 1) / 2, so S is on [0, 1].",
        "",
        "| dataset | heatmap | matrix |",
        "|---|---|---|",
    ]
    for dataset, _safe, abbrev in VOLUMES:
        info = pages[dataset]
        readme.append(f"| {dataset} | `{Path(info['html']).name}` | "
                      f"`{Path(info['csv']).name}` |")
    readme += [
        "",
        "Source: the live 21-type profiling run "
        f"`{TYPE_RUN.relative_to(be.PROJECT)}`, "
        "`type_avg_bodyid_similarity_{jaccard,rank_corr_union,cosine}_overall.csv` "
        "— the same type-average matrices the three Jaccard pages use. S is "
        "linear, so combining the type averages equals averaging the "
        "bodyId-level S over the same pair sets (off-diagonal = all cross-type "
        "bodyId pairs; diagonal = distinct within-type bodyId pairs).",
        "",
        "Layout mirrors the Jaccard pages: `docs/type_order.md` order with "
        "**APDN3 and l-CPDN3 swapped** so APDN3 + s-CPDN3A-E is contiguous, a "
        "solid frame around that block, square cells, clustering UI hidden, "
        "and **no expansion iframe**. The ramp runs **#FAFAFA (RGB "
        "250,250,250) at 0** → the dataset blended top (80% theme + 20% "
        "Jaccard red) at 1, on a fixed 0–1 domain.",
        "",
        f"Blended tops: MCNS `{pages['male-cns:v1.0']['color_top']}`, "
        f"FAFB `{pages['flywire_FAFB_v783']['color_top']}`, "
        f"BANC `{pages['banc_v888']['color_top']}`.",
        "",
        "BANC connectivity is reference only. Generated by "
        "`analysis/251_combined_21types.py`; see the run record for hashes "
        "and provenance.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(readme), encoding="utf-8")

    record = be.new_record("type_mapper-combined-21types")
    manifest = {
        "written_at": f"{datetime.now():%Y-%m-%dT%H:%M:%S}",
        "script": "analysis/251_combined_21types.py",
        "question": "combined connectivity similarity of the 21 clock types, "
                    "per dataset — the combined-metric counterparts of the "
                    "three jaccard_21types pages",
        "formula": "S = (Jaccard + (rank_union + 1)/2 + cosine)/3",
        "metric_label": "combined connectivity",
        "averaging": "type-average bodyId matrices from the profiling run "
                     "(UI Similarity > Connectivity convention); S linear, so "
                     "equal to averaging bodyId-level S over the same pairs",
        "rank_union": "raw signed Spearman on [-1,1], mapped via (R+1)/2",
        "profiling_run": str(TYPE_RUN.relative_to(be.PROJECT)),
        "type_order": order,
        "display_order": display,
        "display_order_note": "docs/type_order.md with APDN3 and l-CPDN3 "
                              "swapped so APDN3 + s-CPDN3A-E is contiguous",
        "zero_color": ZERO_COLOR,
        "zero_color_note": "RGB 250,250,250 at 0 (user 2026-11-13), matching "
                           "vispath's native empty-cell paint",
        "color_scale": "#FAFAFA -> dataset blended top (80% theme + 20% "
                       "Jaccard red), zmin 0 / zmax 1",
        "frame": [start, len(COMBINED_LABELS)],
        "iframe": False,
        "pages": pages,
        "gates": [
            "21x21 with the documented labels on both axes",
            "the Jaccard component reproduces the published "
            "jaccard_21types/<VOL>_type_avg_jaccard.csv",
            "combined S symmetric, finite, within [0,1]",
            "every page above the hollow-page floor and names all 21 types",
            "every page carries the solid frame and embeds no iframe",
            "every page uses #FAFAFA at 0",
            "README and record present",
        ],
        "outputs": {
            str(p.relative_to(OUT)): {"bytes": p.stat().st_size,
                                      "sha256": sha256(p)}
            for p in sorted(OUT.rglob("*")) if p.is_file()
        },
    }
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[251] figures: {OUT}")
    print(f"[251] record: {record}")
    print("[251] ALL GATES GREEN")


if __name__ == "__main__":
    main()