# 253 — selected split-GAL4 driver-line table

Run: 2026-11-13 16:25:46

Question: render the user's hand-picked driver lines (`data/NB_clock-lines/user_selection.xlsx`, copied from the Desktop 2026-11-13) as a research-article-quality table.

Script: `analysis/253_nb_selected_lines_table.py`

Inputs: the stored workbook + `selected/selected_lines.csv` (normalization gate) + `docs/type_order.md` (canonical order).

Result: `data/NB_clock-lines/user_selection_table/user_selection_table.png/.svg` — a booktabs table, 32 rows in canonical order grouped non-DN3/DN3, 27 types with a selection and 94 (type, line) pairs. Normalization is identical to `217` and gated pair-for-pair against the delivered selection. The SVG carries real Arial text at 5 pt on an A4 portrait page (PPT-safe).

Next: none pending.
