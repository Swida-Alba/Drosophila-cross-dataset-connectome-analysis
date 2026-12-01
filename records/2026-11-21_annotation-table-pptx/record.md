# 318 — the 32-type annotation table as an editable PPTX deck

Run: 2026-11-21 14:34:05

Question: render the `254` per-bodyId annotation table as a PowerPoint deck in the style of `data/NB_clock-lines/user_selection_table/user_selection_table_vertical.pptx` (A4 portrait, booktabs, Arial, native editable table), compacted into three pages.

Script: `analysis/318_annotation_table_pptx.py`

Result: `data/clock_validated_32types/figures/annotation_table_per-bodyId/annotation_table_32types.pptx` — 3 slides (86 / 83 / 83 rows; 8 pt rows), each a native 7-column table with one type label per block (blank continuation cells, no merges), no fills or vertical rules, 1.1 pt top/bottom rules, 0.55 pt header rule, 0.3 pt block rules; 5 pt Arial body, 12/8/7.5 pt title/subtitle/footnote. The CSV is unchanged and its sha was gated against `254`'s record. Read-back gates: 3 slides, header labels exact, 684 filled bodyId cells (242/245/197), A4 portrait. The earlier four-page deck is preserved at `archive/2026-11-21_annotation-table-deck-3pages/data/clock_validated_32types/figures/annotation_table_per-bodyId/annotation_table_32types.pptx` when its hash differs from this output.

Next: none pending.
