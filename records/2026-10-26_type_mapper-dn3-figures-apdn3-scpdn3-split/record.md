> Superseded by `2026-10-26_type_mapper-dn3-bodyid-vispath-split/`: the two-panel/type-mean pages were removed and replaced by vispath bodyId-only pages.

# 2026-10-26 — DN3 figures split into APDN3 and s-CPDN3

## Question

Update `data/clock_validated_31types/figures/` so APDN3 and s-CPDN3 are separate
files, two per dataset, each keeping both views; remove l-CPDN3 from the
figures.

## Method

- Per dataset, one **APDN3** file and one **s-CPDN3** file.
- Each file is one interactive Plotly page: bodyId combined-similarity
  heatmap on the left, type-mean heatmap on the right, shared 0–1 colour
  scale and block frames on the bodyId panel.
- APDN3 = APDN3a–d; s-CPDN3 = the 12 `s-CPDN3a1 … s-CPDN3e2` types.
  l-CPDN3 is excluded from every current figure.
- The old 17-type DN3 bodyId/type-mean pages were moved, not deleted, to
  `figures/archive_pre_split/`.

## Result

| dataset | file | cells | types | bytes | sha256 |
|---|---|---:|---:|---:|---|
| MCNS | `MCNS_APDN3_heatmap.html` | 12 | 4 | 4,859,920 | `73db188f8e0b…` |
| MCNS | `MCNS_sCPDN3_heatmap.html` | 159 | 12 | 7,251,281 | `4c4786d8b758…` |
| FAFB | `FAFB_APDN3_heatmap.html` | 12 | 4 | 4,861,332 | `5ae2414dd675…` |
| FAFB | `FAFB_sCPDN3_heatmap.html` | 157 | 12 | 7,419,610 | `ecabfc32f864…` |
| BANC | `BANC_APDN3_heatmap.html` | 12 | 4 | 4,859,093 | `62cddfada58e…` |
| BANC | `BANC_sCPDN3_heatmap.html` | 114 | 12 | 5,919,702 | `4ff7dc6e990d…` |

BANC s-CPDN3 has 114 scored cells: the CB3767 cell has no profile. All six
files are listed with hashes in `figures/split_manifest.json`; the folder
README documents the split and the archive.

## Gates — all green

- Six current files, two per dataset, each with both bodyId and type-mean
  panels.
- Every APDN3/s-CPDN3 type label is present in its file.
- The string `l-CPDN3` is absent from every current figure.
- Each HTML is above 1 MB.
- The old six DN3 pages are preserved under `archive_pre_split/`.

## Caveats

- The underlying `similarity/` matrices remain the full 17-type set with
  l-CPDN3; only the figures subset them. Re-deriving the split pages does not
  change any similarity value.
- APDN3 has only 12 bodyIds per dataset, so its bodyId panel is small and the
  type mean is 4 × 4.
- The split pages use a two-panel Plotly layout, not the old control-panel
  page; they retain hover and zoom.
