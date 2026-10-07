# 2026-10-07 — `41` re-run: the shared render path, and the view now frames itself

**Not a new question.** Two follow-ups to
`records/2026-10-06_type_mapper-smp227-validated-network/`, both forced by `42`
(`records/2026-10-07_type_mapper-expanded-cpdn3-network/`):

1. **`41`'s render-and-gate path became importable.** `render_network` (DROCAT's
   `vispath_pkg.VisualizePath`, headless), `gate_payload` (the rendered payload),
   `bake_view_state` (§2.20's `apply_on_load`) and `gate_view` (headless Chrome over the filed
   bytes) were extracted out of `main()` so `42` calls the same code — two copies of a render path
   is how two figures drift apart. **Proved behaviour-preserving before anything else ran:** the
   re-run's file is byte-identical to the committed one modulo the render stamp
   (`20261006_231108` → `20261007_000533`, both 1,940,063 bytes, and the baked state compares
   `==`), and the browser gate reproduced the same numbers.
2. **The view now fits itself, and the gate measures position.** The template's init centres the
   *model origin*, not the authored box, so `41`'s 9-node view was visible only because its box is
   small — `42`'s 31-node view opened **clipped at the left edge** (pan.x 50.5 against a box
   spanning model x ∈ [−707.5, 707.5]) while every size-based check passed. `bake_view_state` now
   appends a fit step that waits for the baked positions and then runs
   `cy.resize(); cy.fit(elements, 60)` — the viewer's own Fit action — and `gate_view` asserts the
   **rendered** bounding box lies inside the canvas, not merely that the model box would fit.
   Re-filed view: `sha256 b8e0c5930acf…`, opening at **zoom 2.18** with the rendered box
   120..1200 × 62..760 inside 1320 × 822 (before the change it sat at the authored 1.0, small and
   off-centre). Inspected as an image: `SMP227 → 6 neurons → s-CPDN3B / s-CPDN3D`, legend
   `FAFB (2)` / `MCNS (7)`.
3. **A rounding bug in the shared solve.** `round(0.84806, 4) = 0.8481` overshot its own fit by
   0.05 px and the gate refused a correct figure; the solve now truncates and the canvas
   comparison carries 1 px of tolerance.

The previous bytes of both views are in `archive/2026-10-07_superseded/` (per §3, superseded rather
than overwritten). DROCAT `26ac79b`, **dirty including `vispath.py`**, so the grade is unchanged
from 2026-10-06: a working figure, quotable only after a committed-head re-run.


---

## Grade update, later the same day

Re-run twice more after this was written: on `26ac79b` (still dirty) and then on **`9382ed8` with a
clean working tree** — `provenance.json` now reads `drocat_dirty: false`, so §5's objection is
discharged and this view is quotable. Live view `sha256 72d92b8b3f2b…` (re-run again on `f1ebc7e`, still clean; `d8ac1400c96f…` was the `9382ed8` generation); the edge list is the same
`c797d4e96ebe…` bytes throughout, and every gate reproduced the numbers above. The `43` copies
generated from it are in `records/2026-10-07_type_mapper-rerender-network-views/`.
