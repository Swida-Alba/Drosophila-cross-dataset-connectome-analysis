# 253 — selected split-GAL4 driver-line table

Run: 2026-11-14 21:19:52

Question: render the user's hand-picked driver lines (`data/NB_clock-lines/user_selection.xlsx`, last synced from the Desktop 2026-11-14) as a research-article-quality table.

Script: `analysis/253_nb_selected_lines_table.py`

Inputs: the stored workbook + `selected/selected_lines.csv` (drift cross-check) + the split-GAL4 screen + `docs/type_order.md` (canonical order).

Result: `data/NB_clock-lines/user_selection_table/user_selection_table.png/.svg` — a booktabs table as one continuous canonical-order sequence printed in balanced left/right parts (split after APDN3a, row 16 of 32), 32 types, 27 types with a selection and 96 (type, line) pairs. Types with no selection: DN1pE, APDN3d, s-CPDN3c1, s-CPDN3d1, s-CPDN3d2. Normalization is identical to `217`. The workbook is authoritative: drift vs the delivered `selected_lines.csv` is +0/-0 pairs (the `selected/` PDFs lag the workbook). The SVG carries real Arial text at 5 pt on an A4 portrait page (PPT-safe).

Next: none pending.
