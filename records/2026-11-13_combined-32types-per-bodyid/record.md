# 254 — 32-type per-bodyId combined table + annotation figure

Run: 2026-11-13 16:25:49

Question: expand the 32-type membership into per-bodyId rows like the 21-type `67` table, then render it as an article table.

Script: `analysis/254_combined_32types_per_bodyid.py`

Result: `data/clock_validated_32types/combined_32types_per-bodyId.csv` — 252 rows, 32 canonical-order blocks padded to max(FAFB,MCNS,BANC), 684 filled bodyId cells (242/245/197). The per-type `combined_32types_per-dataset.csv` is untouched (downstream lanes parse it); every block column was gated equal to both the LabelMapper cell and that per-type cell. Figure: `figures/annotation_table_per-bodyId/` — 4 paginated booktabs pages, 5 pt Arial real-text SVG + 300 dpi PNG on A4 portrait.

Next: none pending.
