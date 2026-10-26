> Intra-type order refined by `2026-10-26_type_mapper-dn3-intra-type-refinement/` (membership unchanged).

# 2026-10-26 — vispath bodyId heatmaps for APDN3 and s-CPDN3

## Question

Redraw the split DN3 figures with the vispath heatmap backend as before. Do
not merge bodyId and type-level views; remove the type-level separated figure.

## Method

- Six current pages, two per dataset: APDN3 bodyId and s-CPDN3 bodyId.
- Each is a single `analysis/73` → `VisConnMatInteractive` page with the
  combined-similarity ramp, block frames and type row labels.
- l-CPDN3 is excluded.
- Removed the six two-panel split files (bodyId + type mean) and the three
  archived type-mean pages. The three archived 17-type **bodyId** pages stay
  as history.
- Type-mean matrices remain as data in `similarity/`; no type-mean figure is
  current.

## Result

| dataset | file | cells | types | bytes | sha256 |
|---|---|---:|---:|---:|---|
| MCNS | `MCNS_APDN3_bodyid_heatmap.html` | 12 | 4 | 5,091,546 | `929df6f2f6c7…` |
| MCNS | `MCNS_sCPDN3_bodyid_heatmap.html` | 159 | 12 | 11,011,752 | `cf66aec813cc…` |
| FAFB | `FAFB_APDN3_bodyid_heatmap.html` | 12 | 4 | 5,093,178 | `e4a2904d5e39…` |
| FAFB | `FAFB_sCPDN3_bodyid_heatmap.html` | 157 | 12 | 11,095,102 | `472175d0e28a…` |
| BANC | `BANC_APDN3_bodyid_heatmap.html` | 12 | 4 | 5,090,690 | `8fd0d7fb824d…` |
| BANC | `BANC_sCPDN3_bodyid_heatmap.html` | 114 | 12 | 7,961,357 | `457ead58fb7c…` |

BANC s-CPDN3 has 114 scored cells (CB3767 has no profile). The folder README
and `split_manifest.json` list the current set; the archived 17-type bodyId
pages are under `archive_pre_split/`.

## Gates — all green

- Six vispath bodyId pages, two per dataset, each above 1 MB.
- Every APDN3/s-CPDN3 type label is present.
- `l-CPDN3` is absent from every current page.
- No type-mean figure remains current.
- The six two-panel files and the three type-mean archive pages are removed.

## Caveats

- The type-mean matrices still exist in `similarity/` because they are data,
  not figures; they can be re-rendered if needed.
- APDN3 has only 12 bodyIds per dataset, so its page is a small 12 × 12 map.
- Archived bodyId pages use the pre-split 17-type labels and are historical.
