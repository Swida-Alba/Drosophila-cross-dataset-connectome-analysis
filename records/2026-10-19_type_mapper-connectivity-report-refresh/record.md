# 72 — connectivity reports re-emitted: inline Plotly, three metrics, one column

**Date**: 2026-10-19 13:32 → 13:33 · **Script**:
`analysis/72_reemit_connectivity_reports.py` ·
**DROCAT**: `d0114cd7f52d89d019c2361574a68450cd2df280` on `HEAD`
(clean worktree `/tmp/drocat_reports`) ·
**Grade**: **quotable** (report-only; no score or CSV touched).

## Question

Make the live connectivity reports self-contained (Plotly embedded in
`report.html` and every `report_<dataset>.html`) and reduce the visualizations
to jaccard, cosine and rank_union, one per row in a single column. The scores,
matrices and CSVs are settled; this is a presentation refresh.

## Method

For the live 54 21-type custom lane and the three 68 standalone connectivity
groups:

1. Moved the old report HTMLs, the root `plotly.min.js`, and the hidden
   metric heatmaps (`weighted_jaccard`, `rank_corr`) to
   `archive/2026-10-19_superseded-connectivity-reports/`.
2. Instantiated `ConnectivityProfileComparer` from each run's own
   `parameters.json` and loaded the saved type, bodyId and type-average
   matrices for the three report metrics from the CSVs. No profile extraction,
   no scoring, no cache write.
3. Called the updated `_generate_overall_report` in place. It embeds Plotly on
   the first non-empty heatmap card of each file, writes no external library,
   and uses `report_kit.append_report_metric_grid(columns=1)`.
4. Appended a README note that the report/VisPath heatmaps show three metrics
   while the CSV matrices retain all five.

## Reports

| run | levels | hub cards | per-dataset cards | report sizes (MB) |
| --- | ---: | ---: | ---: | --- |
| 54 21-type custom | 3 | 9 | 27 | 4.96 / 7.68 / 9.02 / 9.08 |
| 68 APDN3 | 2 | 9 | **18** | 4.94 / 5.05 / 5.05 / 5.05 |
| 68 s-CPDN3A-E | 3 | 9 | 27 | 4.94 / 6.04 / 6.86 / 6.90 |
| 68 s-CPDN3B/C/D | 3 | 9 | 27 | 4.94 / 5.52 / 5.81 / 5.86 |

APDN3's per-dataset reports carry 18 cards, not 27, because a single-label
tier-0 run has no intra type-level matrices; the report shows the bodyId and
type-average levels only. That is the run's existing shape, not a missing
refresh.

Each panel has exactly three cards — Jaccard, Cosine, Rank Correlation (Union)
— in one column. No Weighted Jaccard or plain Rank Correlation card remains.
Every report has:

- no `src='plotly.min.js'`;
- the inline Plotly bundle and `Plotly.newPlot`;
- the `metric-grid one-column` class;
- a non-trivial size (≥ 4.9 MB).

## Archive

`archive/2026-10-19_superseded-connectivity-reports/` holds **242 files,
445 MB**:

- the old report HTMLs (the 54 set was previously inline but five metrics; the
  68 sets referenced the external library);
- the root `plotly.min.js` of each run;
- every `weighted_jaccard` and `rank_corr` VisPath heatmap. No hidden metric
  heatmap remains in the live runs.

The archive is a render archive, not a tracked deliverable; the record pins
the old and new report hashes.

## Verification

Chrome, with each report copied **alone** to `/tmp` and opened via `file://`:

- 54 `report.html`: 9 cards, 9 Plotly graphs / 27 SVGs, 9 headings
  (Jaccard · Cosine · Rank Union × 3 directions), one-column class, **no
  external scripts**, no console messages.
- 68 A-E `report_male-cns_v1_0.html`: 27 cards, 27 Plotly graphs / 81 SVGs,
  no Weighted Jaccard heading, no external scripts, no console messages.

This proves the files no longer depend on a sibling library. The hub's links
to per-dataset files, CSV links and VisPath links remain `file://` sibling
links; the existing `open_report_in_chrome.command`/localhost launcher is
still the reliable navigation path, because the macOS TCC restriction is
separate from the Plotly dependency.

## Gates — all green (5)

One live 54 custom run and one run per 68 connectivity group; every report has
the inline bundle and no external script; every report has the one-column grid
and the expected 9/18/27 cards; no hidden metric card remains; the hidden
heatmaps and old reports are archived and the READMEs note the three-vs-five
split.

## Decisions

- **Report-only**, not a rerun: the saved matrices are the input, and the
  refreshed record pins the old/new report hashes. No score, CSV, profile or
  cache changed.
- The CSV matrices keep all five metrics; only the report and VisPath
  visualizations select three. The README note records the split.
- The 54 run's old reports were previously post-processed manually; this pass
  replaces them with the backend's canonical output. The 68 reports are now
  canonical too.
- The archive keeps the superseded renders on disk; nothing was deleted.
