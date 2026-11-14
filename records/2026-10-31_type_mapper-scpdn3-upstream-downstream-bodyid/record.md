# 2026-10-31 — s-CPDN3 bodyId upstream/downstream connectivity similarity

## Question

Where do the three canonical `{dataset}_sCPDN3_bodyid_heatmap.html` pages get
their matrix, and can the same bodyId-level similarity be written separately for
upstream and downstream connectivity with identical colours and outlines?

## Source trace

- `figures/{dataset}_sCPDN3_bodyid_heatmap.html` is the s-CPDN3 slice of
  `similarity/{dataset}_allclock_bodyid_combined.csv`, written by
  `200_build_32types_similarity.py` from the refined 32-type order.
- `154_31type_intertype_heatmaps.py` built that allclock matrix from the
  2026-10-18 individual profiles
  (`profiling_MCNS_FAFB_BANC_5th-LNv_etc_20261018_170625/profiles/<dataset>/individual/*_profile.json`).
- `145_clock_31types_dn3_similarity.py::score` computes
  `ProfileComparator.combined_score(..., direction='both')` and
  `S = (Jaccard + (rank_union + 1)/2 + cosine)/3`.
- The canonical page style is white → dataset blended top
  (MCNS `#536CA3`, FAFB `#F07310`, BANC `#579128`), z-domain 0–1, 13 type
  blocks, no per-cell outline.

## Method

`251_scpdn3_upstream_downstream_bodyid.py` reuses the same profiles, the same
sCPDN3 order (`figures/{dataset}_sCPDN3_bodyid_order.csv`) and the same formula,
but calls `combined_score` with `direction='upstream'` and `'downstream'`.
rank-union undefined values are set to 0, as in the canonical builder. Each
matrix is symmetric with unit diagonal. Pages use the same `_heatmap` call as
the canonical pages: same blended top, 0–1 domain, 13 type blocks, row block
labels only, and no per-cell outline.

## Results

| dataset | direction | cells | off-diagonal mean | off-diagonal range | matrix | page |
|---|---|---:|---:|---|---|---|
| MCNS | upstream | 159 | 0.125 | 0.022–0.785 | `similarity/MCNS_sCPDN3_bodyid_upstream.csv` | `figures/MCNS_sCPDN3_bodyid_upstream_heatmap.html` |
| MCNS | downstream | 159 | 0.114 | 0.019–0.837 | `similarity/MCNS_sCPDN3_bodyid_downstream.csv` | `figures/MCNS_sCPDN3_bodyid_downstream_heatmap.html` |
| FAFB | upstream | 157 | 0.134 | 0.020–0.881 | `similarity/FAFB_sCPDN3_bodyid_upstream.csv` | `figures/FAFB_sCPDN3_bodyid_upstream_heatmap.html` |
| FAFB | downstream | 157 | 0.120 | 0.017–0.899 | `similarity/FAFB_sCPDN3_bodyid_downstream.csv` | `figures/FAFB_sCPDN3_bodyid_downstream_heatmap.html` |
| BANC | upstream | 114 | 0.107 | 0.000–0.731 | `similarity/BANC_sCPDN3_bodyid_upstream.csv` | `figures/BANC_sCPDN3_bodyid_upstream_heatmap.html` |
| BANC | downstream | 114 | 0.098 | 0.000–0.739 | `similarity/BANC_sCPDN3_bodyid_downstream.csv` | `figures/BANC_sCPDN3_bodyid_downstream_heatmap.html` |

Manifest with page/matrix hashes:
`figures/scpdn3_upstream_downstream_manifest.json`.

## Gates — all green

- Both directions for all three datasets; 159/157/114 cells, exactly the
  canonical s-CPDN3 roster and order.
- All matrices symmetric with diagonal 1.0; 13 type blocks; no l-CPDN3.
- Every page carries the canonical white → blended-top scale, z-domain 0–1,
  and no per-cell outline.

## Caveats

- Upstream and downstream scores use one partner direction each; they are not
  interchangeable with the existing both-direction combined page.
- rank-union is set to 0 when undefined, matching the canonical builder.
- BANC connectivity is reference only.
- The record date is 2026-10-31; the pages are untracked data files under
  `clock-production/`.
