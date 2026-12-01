# 253 — selected split-GAL4 driver-line table

Run: 2026-11-17 14:24:31

Question: render the user's hand-picked driver lines (`data/NB_clock-lines/user_selection.xlsx`, last synced from the Desktop 2026-11-17) as a research-article-quality table.

Script: `analysis/253_nb_selected_lines_table.py`

Inputs: the stored workbook + `selected/selected_lines.csv` (drift cross-check) + the split-GAL4 screen + `docs/type_order.md` (canonical order).

Result: `data/NB_clock-lines/user_selection_table/user_selection_table.png/.svg` — a booktabs table as one continuous canonical-order sequence printed in balanced left/right parts (split after APDN3a, row 16 of 32), 32 types, 27 types with a selection and 96 (type, line) pairs. Types with no selection: DN1pE, APDN3d, s-CPDN3c1, s-CPDN3d1, s-CPDN3d2. Normalization is identical to `217`. The workbook is authoritative: drift vs the delivered `selected_lines.csv` is +0/-0 pairs (the `selected/` PDFs lag the workbook). The SVG carries real Arial text at 5 pt on an A4 portrait page (PPT-safe), regrouped after writing into two layers — `<g id="table-rules">` (6 rules in the two-part layout) and `<g id="table-text">` (150 objects), each element keeping its own id so single cells stay selectable. **49 lines the user bolded as type-specific lead their cells and are drawn in bold Arial runs (18 types affected)** — read from the workbook's rich-text runs, since `openpyxl` `data_only=True` drops formatting. `user_selection_table.csv` gained `specific` + `n_bold` columns. The shared renderer `_publication_table.py` grew `Column.bold_key`, which draws a cell as per-line (text, bold) segments and wraps it in bold metrics (conservative); rows without `bold_key` data keep the original single-text path, so `254` is unaffected.

Next: none pending.
