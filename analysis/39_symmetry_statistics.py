#!/usr/bin/env python
"""39: the statistics of the symmetry among the three datasets, per page basis, with post-hoc tests.

Question
    `36`/`37` published each type's left/right symmetry for the page 1-3 populations of MCNS, FAFB
    and BANC. Do the three DATASETS differ in how symmetric their clock populations are — and
    which pairs differ? Within a page basis the 21 types are the SAME types across the three
    datasets, so this is a repeated-measures design (21 blocks x 3 conditions), and the values are
    bounded in [0, 1] and skewed — the non-parametric route is the honest one: **Friedman** as the
    omnibus test per basis, **Wilcoxon signed-rank** on the paired differences as the post-hoc
    with **Holm** correction, **Kendall's W** as the effect size, and Shapiro-Wilk reported to
    show why ANOVA was not used. The zero-difference policy is scipy's `wilcox` (exact zeros are
    dropped and the usable n is reported beside every p).

Outputs
    `data/symmetry_per-type/symmetry_statistics.csv` — one row per test:
    `page,test,comparison,n_used,statistic,p_raw,p_holm_within,p_holm_global,kendall_w,note`
    (`38` marks the within-basis Holm p values on the swarm figure)
    `records/<date>_<producer>-symmetry-statistics/{statistics_manifest.json, record.md,
    provenance.json}`

Usage: python analysis/39_symmetry_statistics.py [--dry-run]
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
from scipy.stats import friedmanchisquare, shapiro, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

SYMMETRY_DIR = be.PROJECT / "data" / "symmetry_per-type"
OUT_CSV = be.PROJECT / "data" / "symmetry_per-type" / "symmetry_statistics.csv"
VOLS = ("MCNS", "FAFB", "BANC")
PAGES = ("page1", "page2", "page3")
PAIRS = (("MCNS", "FAFB"), ("MCNS", "BANC"), ("FAFB", "BANC"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def holm(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni step-down over a family; returns the adjusted p values in input order."""
    order = np.argsort(pvals)
    m = len(pvals)
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, pvals[i] * (m - rank)))
        adjusted[i] = running
    return adjusted


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true",
                    help="run every test and print the table; write nothing")
    args = ap.parse_args()
    print(f"[39] dry_run={args.dry_run}")

    sym = {v: pd.read_csv(SYMMETRY_DIR / f"{v}_symmetry_per_type.csv", dtype=str,
                          keep_default_na=False)
           for v in VOLS}
    rows: list[dict] = []
    global_family: list[tuple[str, float]] = []  # (label, p_raw) over every post-hoc, for Holm-global

    for page in PAGES:
        wide = pd.DataFrame(
            {v: sym[v].loc[sym[v].page == page].set_index("type").symmetry.astype(float)
             for v in VOLS}).dropna()
        if len(wide) != 21 or wide.index.duplicated().any():
            raise SystemExit(f"[39] {page}: the type x dataset matrix is not 21 unique types "
                             f"({len(wide)} rows)")

        # normality, reported to justify the non-parametric route
        for v in VOLS:
            w, p = shapiro(wide[v])
            rows.append({"page": page, "test": "Shapiro-Wilk (justification)", "comparison": v,
                         "n_used": len(wide), "statistic": round(float(w), 4),
                         "p_raw": float(p), "p_holm_within": "", "p_holm_global": "",
                         "kendall_w": "",
                         "note": "non-normal expected; values bounded in [0, 1]"})

        stat, p = friedmanchisquare(*[wide[v] for v in VOLS])
        kendall_w = float(stat) / (len(wide) * (len(VOLS) - 1))
        rows.append({"page": page, "test": "Friedman omnibus", "comparison": " / ".join(VOLS),
                     "n_used": len(wide), "statistic": round(float(stat), 4), "p_raw": float(p),
                     "p_holm_within": "", "p_holm_global": "", "kendall_w": round(kendall_w, 4),
                     "note": "repeated measures over the 21 types; Kendall's W = chi2/(N(k-1))"})
        print(f"[39] {page}: Friedman chi2={stat:.3f}, p={p:.4g}, Kendall's W={kendall_w:.3f}")

        # sensitivity: Kruskal-Wallis + Dunn's test treat the three datasets as INDEPENDENT
        # samples and ignore the type matching -- the design-correct answer is Friedman, and this
        # block exists to show how much that choice matters (expected: similar omnibus, wider
        # post-hoc inference from the lost pairing)
        kw_stat, kw_p = __import__("scipy.stats", fromlist=["kruskal"]).kruskal(
            *[wide[v] for v in VOLS])
        rows.append({"page": page, "test": "Kruskal-Wallis omnibus (sensitivity)",
                     "comparison": " / ".join(VOLS), "n_used": len(wide),
                     "statistic": round(float(kw_stat), 4), "p_raw": float(kw_p),
                     "p_holm_within": "", "p_holm_global": "", "kendall_w": "",
                     "note": "ignores the type matching; Friedman is the design-correct test"})
        pooled = pd.concat([wide[v] for v in VOLS])
        group_of = pd.Series([v for v in VOLS for _ in range(len(wide))], index=pooled.index)
        ranks = pooled.rank()
        n_total = len(pooled)
        tie_counts = ranks.value_counts()
        tie_sum = float(sum((t ** 3 - t) for t in tie_counts if t > 1))
        mean_rank = ranks.groupby(group_of).mean()
        zvals = {}
        for a, b in PAIRS:
            se = np.sqrt(((n_total * (n_total + 1) - tie_sum) / (12 * (n_total - 1)))
                         * (1 / len(wide[a]) + 1 / len(wide[b])))
            z = (mean_rank[a] - mean_rank[b]) / se
            from scipy.stats import norm
            p_dunn = 2 * norm.sf(abs(z))
            zvals[(a, b)] = p_dunn
        dunn_within = holm([zvals[p_] for p_ in PAIRS])
        for (a, b), p_h in zip(PAIRS, dunn_within):
            rows.append({"page": page, "test": "Dunn post-hoc (sensitivity)",
                         "comparison": f"{a} vs {b}", "n_used": len(wide),
                         "statistic": "", "p_raw": round(float(zvals[(a, b)]), 6),
                         "p_holm_within": round(p_h, 6), "p_holm_global": "",
                         "kendall_w": "",
                         "note": "z on pooled ranks with tie correction, Holm within basis; "
                                 "sensitivity only"})
        print(f"[39]   KW sensitivity: chi2={kw_stat:.3f}, p={kw_p:.4g}; Dunn within-Holm "
              + ", ".join(f"{a}/{b} p={p_h:.3g}" for (a, b), p_h in zip(PAIRS, dunn_within)))

        raw = []
        details = []
        for a, b in PAIRS:
            diff = (wide[a] - wide[b]).to_numpy()
            n_dropped = int((diff == 0).sum())
            res = wilcoxon(wide[a], wide[b], zero_method="wilcox", alternative="two-sided")
            raw.append(float(res.pvalue))
            details.append((a, b, res.statistic, res.pvalue, len(wide) - n_dropped, n_dropped))
        within = holm(raw)
        for (a, b, statistic, p_raw, n_used, n_dropped), p_h in zip(details, within):
            label = f"{a} vs {b}"
            rows.append({"page": page, "test": "Wilcoxon signed-rank (post-hoc)",
                         "comparison": label, "n_used": n_used,
                         "statistic": round(float(statistic), 4), "p_raw": p_raw,
                         "p_holm_within": round(p_h, 6), "p_holm_global": "",
                         "kendall_w": "",
                         "note": f"{n_dropped} zero-difference pair(s) dropped; Holm within the "
                                 "basis's 3 comparisons"})
            global_family.append((f"{page}: {label}", p_raw))
            print(f"[39]   {label}: n={n_used}, p_raw={p_raw:.4g}, Holm(within)={p_h:.4g}")

    adjusted_global = holm([p for _, p in global_family])
    lookup = {label: adj for (label, _), adj in zip(global_family, adjusted_global)}
    for r in rows:
        if r["test"].startswith("Wilcoxon"):
            r["p_holm_global"] = round(lookup[f"{r['page']}: {r['comparison']}"], 6)

    out = pd.DataFrame(rows, columns=["page", "test", "comparison", "n_used", "statistic",
                                      "p_raw", "p_holm_within", "p_holm_global", "kendall_w",
                                      "note"])
    print("[39] -- table --")
    print(out[[c for c in ("page", "test", "comparison", "p_raw", "p_holm_within",
                           "p_holm_global") if c in out.columns]].to_string(index=False))

    if args.dry_run:
        print("[39] --dry-run: nothing written")
        return 0

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)

    record = be.new_record(f"{be.PRODUCER}-symmetry-statistics")
    man = {
        "stamp": time.strftime("%Y%m%d_%H%M%S"),
        "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output": {"path": str(OUT_CSV.relative_to(be.PROJECT)), "rows": len(out),
                   "sha256": sha256(OUT_CSV)},
        "inputs": {f"{v}_symmetry_per_type.csv": sha256(SYMMETRY_DIR / f"{v}_symmetry_per_type.csv")
                   for v in VOLS},
        "design": "within each page basis, the same 21 types in all three datasets -> repeated "
                  "measures; Friedman omnibus + Wilcoxon signed-rank post-hoc (scipy zero_method "
                  "'wilcox': exact-zero differences dropped, usable n reported) + Holm within each "
                  "basis's 3 comparisons and a global Holm over all 9; Kendall's W effect size; "
                  "Shapiro-Wilk reported as the ANOVA refusal",
        "families": "p_holm_within: 3 comparisons per page; p_holm_global: the 9 Wilcoxon post-hoc "
                    "tests one family; the figure (38) marks p_holm_within. The Kruskal-Wallis / "
                    "Dunn rows are a SENSITIVITY analysis: the three datasets' types are matched, "
                    "so the design-correct primary is Friedman + Wilcoxon",
        "not_claimed": "a descriptive statistic of the published populations, not a claim about "
                       "biological symmetry; the types are matched across datasets but the "
                       "populations are different bases (claims/roster/validated)",
    }
    (record / "statistics_manifest.json").write_text(json.dumps(man, indent=2) + "\n",
                                                     encoding="utf-8")
    be.write_provenance(record)
    print(f"[39] wrote {OUT_CSV.relative_to(be.PROJECT)} | record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
