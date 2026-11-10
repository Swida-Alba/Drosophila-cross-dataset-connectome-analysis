#!/usr/bin/env python
"""245 — pack the `5thsLNv_LNd6` separation validation into one self-contained
folder, and write the kept unstripped overall weighted-Jaccard as a vispath heatmap.

Question
    The user (2026-11-10) asks to (a) combine the in+out LLR as the headline and
    judge whether that is reasonable, (b) drop the threshold=15 point, (c) keep
    the unstripped overall weighted-Jaccard 4x4 and write it with the vispath
    heatmap backend (the UI lane only renders jaccard/cosine/rank_union pages, so
    weighted_jaccard had a CSV but no heatmap), and (d) save the whole
    `5thsLNv_LNd6` validation under `data/5thsLNv_LNd6-validation/`.

    (a)+(b) are implemented in `244` (combined llr_combined.csv, gated to equal
    the curation at every threshold 1-10; THRESHOLDS without 15).  This script
    does (c)+(d): it renders the weighted-Jaccard matrix through DROCAT's
    `VisConnMatInteractive` and packs the 243/244 deliverables into the
    validation folder with a top-level README.

Inputs
    data/profiling_and_comparison/figures/5thslnv_lnd6_similarity_matrix/  (243)
    data/profiling_and_comparison/figures/5thslnv_lnd6_full_partner_llr/   (244)
    data/raw/profiling/profiling_*5thsLNv_LNd6_*/bodyid_level/results/
        bodyid_similarity_weighted_jaccard_overall.csv                    (UI run)

Outputs
    data/5thsLNv_LNd6-validation/
      README.md
      weighted_jaccard_overall.csv
      weighted_jaccard_overall_vispath_heatmap.html
      similarity_matrix/   (copy of 243)
      full_partner_llr/    (copy of 244)
    records/<date>_type_mapper-5thslnv-lnd6-validation-folder/
      record.md, provenance.json, run_manifest.json

Gates
    the weighted-Jaccard matrix is symmetric with unit diagonal; the vispath
    page exists, is above the size floor and carries the metric name; every
    copied file's digest equals its source; output digests recorded.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be  # noqa: E402

be.use_drocat()
sys.path.insert(0, str(be.VISPATH))
from vispath_pkg.vispath import VisConnMatInteractive  # noqa: E402

OUT = be.PROJECT / "data" / "5thsLNv_LNd6-validation"
SIM = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "5thslnv_lnd6_similarity_matrix")
LLR = (be.PROJECT / "data" / "profiling_and_comparison" / "figures"
       / "5thslnv_lnd6_full_partner_llr")
MCNS_HUE = "#1f77b4"


def fail(m):
    raise SystemExit(f"[245] {m}")


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def find_ui_run():
    cands = [p for p in (be.RAW / "profiling").glob("profiling_*5thsLNv_LNd6_*")
             if (p / "bodyid_level" / "results"
                 / "bodyid_similarity_weighted_jaccard_overall.csv").is_file()]
    if not cands:
        fail("no UI run with a weighted_jaccard_overall matrix")
    return max(cands, key=lambda p: p.stat().st_mtime)


def render_weighted_jaccard(mat, page):
    page.parent.mkdir(parents=True, exist_ok=True)
    VisConnMatInteractive(
        cmat=mat, filename=str(page),
        title="5thsLNv_LNd6 - unstripped overall weighted Jaccard (male-cns:v1.0)",
        matrices_dict=None, showfig=False, verbose=False,
        init_clustered=False,
        color_scale=[[0, "#ffffff"], [1, MCNS_HUE]],
        zmin=0.0, zmax=1.0,
        metric_name="weighted Jaccard",
        square_cells=True, inline_plotly=True,
        margin_left=230, margin_bottom=170,
        init_width=1100, init_height=950,
        cell_value_decimals=3, cell_value_ignore="0",
        cell_value_integers_bare=True)
    if not page.is_file() or page.stat().st_size < 100_000:
        fail(f"vispath heatmap missing/too small: {page}")
    text = page.read_text(encoding="utf-8", errors="ignore")
    if "weighted Jaccard" not in text:
        fail("vispath page lacks the metric name")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    junk = OUT / ".DS_Store"
    if junk.exists():
        junk.unlink()
    run = find_ui_run()
    src_csv = (run / "bodyid_level" / "results"
               / "bodyid_similarity_weighted_jaccard_overall.csv")
    mat = pd.read_csv(src_csv, index_col=0)
    a = mat.to_numpy(float)
    if not np.allclose(np.diag(a), 1.0) or not np.allclose(a, a.T):
        fail("weighted-jaccard matrix not symmetric/unit-diagonal")
    mat.to_csv(OUT / "weighted_jaccard_overall.csv")
    render_weighted_jaccard(mat, OUT / "weighted_jaccard_overall_vispath_heatmap.html")

    copied = {}
    for src, dst in ((SIM, OUT / "similarity_matrix"), (LLR, OUT / "full_partner_llr")):
        if not src.is_dir():
            fail(f"missing producer folder {src}")
        shutil.copytree(src, dst, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".DS_Store"))
        for p in sorted(src.rglob("*")):
            if p.is_file():
                q = dst / p.relative_to(src)
                if sha256(p) != sha256(q):
                    fail(f"copy digest mismatch {q}")
                copied[str(q.relative_to(OUT))] = sha256(q)

    write_readme(run, mat)
    record = be.new_record("type_mapper-5thslnv-lnd6-validation-folder")
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    outputs = {str(p.relative_to(OUT)): sha256(p)
               for p in sorted(OUT.rglob("*"))
               if p.is_file() and p.name != ".DS_Store"}
    manifest = {
        "script": "analysis/245_5thslnv_lnd6_validation_folder.py",
        "stamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "ui_run": str(run.relative_to(be.PROJECT)),
        "validation_folder": str(OUT.relative_to(be.PROJECT)),
        "weighted_jaccard_source": str(src_csv.relative_to(be.PROJECT)),
        "copied_from": {"similarity_matrix": str(SIM.relative_to(be.PROJECT)),
                        "full_partner_llr": str(LLR.relative_to(be.PROJECT))},
        "outputs": outputs,
        "same_folder_previous_run": prior,
        "gates": ["weighted-jaccard symmetric/unit-diagonal",
                  "vispath page size + metric-name gate",
                  "every copied file digest equals source"],
    }
    (record / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    be.write_provenance(record)
    write_record(record, run)
    print(f"[245] wrote {OUT.relative_to(be.PROJECT)} and {record.name}")
    print(f"[245] {len(outputs)} files; weighted-jaccard heatmap rendered via vispath")
    return 0


def write_readme(run, mat):
    ids = list(mat.index)
    lines = [
        "# `5thsLNv_LNd6` separation validation (male-CNS)",
        "",
        "The four male-CNS `5thsLNv_LNd6` neurons are settled 12254+13531 -> "
        "`5th-LNv` and 11901+14633 -> `LNd_CRY+_ITP+`: the L pair (13531, 14633) "
        "by morphology (visual review), the R pair (12254, 11901) by "
        "connectivity. This folder bundles the connectivity validation.",
        "",
        "## Headline: full-partner combined LLR (`full_partner_llr/`)",
        "Each R neuron is scored on ALL its partners (no top-25) by "
        "LLR = sum_t share_r(t)*log2((p_t+eps)/(q_t+eps)) against the L-anchor "
        "templates; the in and out bit scores are ADDED (combined). At >=3: "
        "12254 +0.187 -> 5th-LNv, 11901 -0.384 -> LNd. The combined sign equals "
        "the curation at every threshold 1-10.",
        "",
        "**Is combining in+out reasonable?** Yes. Each direction is scored on "
        "its own partner set with its own templates, and log-evidence adds; "
        "this is not pooling the partner vectors (which would mix two different "
        "partner sets). Empirically the combined sign is threshold-invariant "
        "over 1-10 even where a single direction flips, so combining stabilizes "
        "the assignment. Caveat: the two directions are not strictly "
        "independent (a type present in both contributes twice), so treat the "
        "combined bits as a decision statistic, not a calibrated probability; "
        "per-direction scores are kept alongside.",
        "",
        "## The 4x4 similarity matrices (`similarity_matrix/`)",
        "The UI lane (Similarity > Connectivity > Comparison, top_k=25/top_m=5/"
        ">=3/both) 4x4 matrices, plus the version with the L-pair and R-pair "
        "shared partner types stripped. Two PPT-safe 3x5 grids (5 metrics x 3 "
        "directions).",
        "",
        "## Kept unstripped overall weighted Jaccard",
        "`weighted_jaccard_overall.csv` is the UI lane's unstripped overall "
        "weighted-Jaccard 4x4; `weighted_jaccard_overall_vispath_heatmap.html` "
        "is the same matrix rendered through DROCAT's vispath heatmap backend "
        "(the UI report only renders jaccard/cosine/rank_union, so this page is "
        "written here). Axes: " + ", ".join(ids) + ".",
        "",
        "## Provenance / reproduce",
        f"UI run: `{run.relative_to(be.PROJECT)}`. Producers: "
        "`analysis/243_5thslnv_lnd6_similarity_matrix.py`, "
        "`analysis/244_5thslnv_lnd6_full_partner_llr.py`, then "
        "`analysis/245_5thslnv_lnd6_validation_folder.py` to repack. "
        f"DROCAT `{be.provenance()['drocat_sha'][:8]}`, "
        f"dirty={be.provenance()['drocat_dirty']}.",
    ]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_record(record, run):
    text = f"""# 2026-11-10 — `245`: pack the `5thsLNv_LNd6` validation + vispath weighted-Jaccard

**Question.** User: combine in+out (reasonable?), drop threshold 15, keep the
unstripped overall weighted Jaccard written via the vispath heatmap, and save the
validation in `data/5thsLNv_LNd6-validation/`.

**Done.** (a)+(b) live in `244`: combined in+out LLR is the headline and its sign
equals the curation at every threshold 1-10 (llr_combined.csv); THRESHOLDS no
longer includes 15. Combining is reasonable because per-direction log-evidence
adds (each scored on its own partner set, not pooled vectors) and empirically the
combined sign is threshold-invariant; caveat: directions are not strictly
independent, so combined bits are a decision statistic. (c) This script renders
the UI run's unstripped overall weighted-Jaccard 4x4
(`{run.relative_to(be.PROJECT)}`) through `VisConnMatInteractive` to
`weighted_jaccard_overall_vispath_heatmap.html` and keeps the CSV. (d) The 243 and
244 deliverables are copied (digest-verified) into `similarity_matrix/` and
`full_partner_llr/` under `data/5thsLNv_LNd6-validation/`, with a top-level README.

**Gates.** weighted-Jaccard symmetric/unit-diagonal; vispath page size + metric
name; every copied file digest equals its source.

**Files.** data/5thsLNv_LNd6-validation/ (README, weighted_jaccard_overall.csv,
weighted_jaccard_overall_vispath_heatmap.html, similarity_matrix/, full_partner_llr/);
this record + provenance + manifest.
"""
    (record / "record.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())