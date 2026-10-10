#!/usr/bin/env python
"""08: BANC's clock population defined four ways, compared panel by panel.

Question
    AGENTS.md §0's clock population reaches BANC through three of BANC's own columns and one
    curation, and the article needs to know where they agree:
      A  BANC annotates 162 neurons with ``Class == 'circadian_neuron'``.
      B  the type mapper claims 198 BANC bodyIds for FAFB's 242 ``circadian_clock`` neurons.
      C  BANC places 133 neurons in ``Sub Class == 'DN3'``, a clock lineage its ``Class`` column
         leaves unlabelled.
      D  a curation (``user_data/banc_clock_type_set.csv``) of the 14 conventional clock-nucleus
         ``type`` names — 64 neurons.
    A ∪ C is 213 neurons, and the page's headline is what that leaves out: **B ⊆ A ∪ C**, so the
    volume's own two definitions already cover every neuron the mapper claims — B − (A ∪ C) is
    empty, and A ∪ C is the same set as A ∪ B ∪ C. The A/C partition is plated in all three of its
    parts, and closes on the union: ``(A − C) ⊔ (A ∩ C) ⊔ (C − A)`` = 80 + 82 + 51 = 213.

Inputs
    ``datasets/banc_v888/banc_v888_allneurons_neuron_df.parquet`` (read through the DROCAT path,
    never copied here) for A, C and D's name resolution;
    ``data/processed/<producer>-clock_profile_groups.json`` (03's claim set, built with DROCAT's
    ``flow_is_claimed``) for B;
    ``user_data/banc_clock_type_set.csv`` for D — read-only input, and a **curation, not a BANC
    annotation** (AGENTS.md §0). The mapping CSV is read only to attribute each claimed neuron to
    its flow — its pool columns are NOT used as the claim set, because they union to 207
    (AGENTS.md §9).

Outputs
    ``records/<date>_<producer>-banc-clock-sets-<stamp>/``
        ``banc_clock_set_membership.csv``  one row per BANC neuron in A∪B∪C∪D (= A∪C, since D ⊆ A
        and B ⊆ A ∪ C):
            bodyId, BANC type/Class/Sub Class/cell_type/fafb_cell_type/status/region/proofread,
            ``in_A_native_circadian`` / ``in_B_mapped_from_FAFB_clock`` / ``in_C_banc_subclass_DN3`` /
            ``in_D_curated_clock_types``, ``belonged_set`` (the letters it is in, e.g. ``ABC``),
            and the FAFB clock type + flow that claimed it
        ``banc_clock_set_summary.csv``     per-type counts across the ``belonged_set`` codes
        ``banc_native_annotations.csv``    the 213 of A ∪ C with BANC's own three columns —
            ``banc_type`` / ``banc_Sub_Class`` / ``banc_Class`` — plus region, proofread and the
            in-A / in-C flags, sorted by Sub Class so each lineage block reads together. The
            ``Class`` column is empty on exactly the neurons only the lineage label reaches
        ``run_manifest.json`` / ``provenance.json``
    ``data/raw/skeleton_profiles/<producer>-banc-sets-<stamp>/<SET>.png``  12 panels, and a new
    LAST page on ``figures/<producer>-clock_profile_plate.pptx``.

Render parameters — the ones the plate settled on (AGENTS.md §7)
    banc_v888, tube mode, ``brain_mesh='native'`` with ``vnc_mesh=False`` and ``mesh_roi=[]``,
    BANC's own outline hue (#2CA02C) at ``04.MESH_ALPHA``, ``skip_synapse=True``, 1600x900
    viewport at scale 2, ``neuron_alpha=0.2`` as in the population page. Each set is drawn in ONE
    hue (its own), because the figure's job is the set comparison; the per-neuron types are in the
    CSV, not in the picture. All twelve panels share ONE crop box, so they are mutually comparable in
    scale and position — and that box is the dataset's own envelope, not the neurons: measured
    across sets3's fourteen profiles, every one returned the identical ``content_bbox`` whether the
    set held 9 or 213 neurons, so no set can widen it.

Page layout
    A4 portrait, **2-column grid**, captions under the panels. The stack 08 used until now centred
    each panel and hung its caption outside, which left ~52 mm of the page empty while the row
    height was pinned by the page's own height. The grid spends that width on a second column, so
    these 12 panels draw at **90.00 x 28.79 mm** over 6 rows — the identical panel size 10 panels
    get, because at two columns the width/aspect term binds before the page-height term until the
    7th row. Measured out of ``place()`` at this crop aspect: 10 → 90.00 x 28.79, bottom 216.97 mm;
    12 → 90.00 x 28.79, bottom 255.76; 14 → 86.62 x 27.71, bottom 287.00, exactly at the floor. A
    row is free up to 12 panels. The old stack would have given 14 panels only 65.6 x 21.0 mm.
    ``place()`` is the single source of that geometry: the deck page and the preview canvas are
    computed from the same slots, because the two formulas drifting apart is how a preview stops
    being evidence of the deck. Its ``overflows`` flag is a hard stop — it is what caught a first
    version of this function that forgot the last row's caption and planned a 294 mm page.

Silent failures gated here
    * A ``type`` or ``Sub Class`` name that resolves to 0 neurons is a hard stop, not an empty
      panel — BANC writes ``DN1pA``, not the ``DN1p_A`` a reader would guess, and ``contains`` on
      ``DN3`` would sweep in ``APDN3`` and make C 145.
    * Two panels with identical membership, or an empty panel, are refused before any rendering:
      ``A ∩ D ≡ D`` (D ⊆ A) and ``A ∪ B ∪ C ≡ A ∪ C`` (B ⊆ A ∪ C) are true of this data, so
      offering them as panels would draw the same picture twice on a page that is paying for it.
    * A relation the page *chose* not to draw is asserted, not remembered: ``B − (A ∪ C)`` is
      empty because B ⊆ A ∪ C, and ``relations_not_plated`` stops the run if that ever changes —
      a caption announcing an absence is only honest while the absence holds.
    * The preview font is asked whether it can actually draw ``∪ ∩ − —`` (Pillow's default is
      Aileron, which cannot: all four come back as one identical hollow box).
"""

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402

_SPEC04 = importlib.util.spec_from_file_location("render04", be.ANALYSIS / "04_export_clock_profiles.py")
p04 = importlib.util.module_from_spec(_SPEC04); _SPEC04.loader.exec_module(p04)
_SPEC05 = importlib.util.spec_from_file_location("plate05", be.ANALYSIS / "05_profile_plate_pptx.py")
p05 = importlib.util.module_from_spec(_SPEC05); _SPEC05.loader.exec_module(p05)

DATASET = "banc_v888"
CURATION = "banc_clock_type_set.csv"
#: The deck-page title is also how this script finds its own page to replace, and how the canvas
#: labels itself. One constant, so the two cannot drift apart the way 06's note and 11's reader did.
PAGE_TITLE = "BANC clock: its own annotation vs the FAFB mapping"

#: Order reads as an argument: the four definitions, the union that covers the mapping, the two
#: agreements, the A/C partition, then the residues that say where BANC and the mapping part.
SETS = ("A_native", "B_mapped", "C_DN3", "D_curated",
        "A_or_C", "A_and_B",
        "A_and_C", "AC_not_B",
        "A_minus_C", "C_minus_A",
        "B_only", "A_only")
SET_HUE = {"A_native": "#1F77B4", "B_mapped": "#D62728", "C_DN3": "#8C564B",
           "D_curated": "#17BECF", "A_or_C": "#393B79",
           "A_and_B": "#2CA02C", "A_and_C": "#C44E52",
           "A_minus_C": "#F7B64F", "C_minus_A": "#8C4A73",
           "AC_not_B": "#D67F0E",
           "B_only": "#9467BD", "A_only": "#E377C2"}
#: The caption names the KIND of definition, not just the letter: A is a BANC annotation, B is the
#: mapper's claim, C is a BANC column, D is this repo's curation (AGENTS.md §0).
SET_LABEL = {"A_native": "A — annotation: BANC Class 'circadian_neuron'",
             "B_mapped": "B — mapper claim: FAFB circadian_clock → BANC",
             "C_DN3": "C — column: BANC Sub Class 'DN3'",
             "D_curated": "D — curation: 14 clock type names (user_data)",
             "A_or_C": "A ∪ C — the two BANC definitions together, and they cover B",
             "A_and_B": "A ∩ B — annotation and mapping agree",
             "A_and_C": "A ∩ C — native class that is DN3",
             "AC_not_B": "(A ∪ C) − B — named or DN3, mapping declined",
             "A_minus_C": "A − C — native class, not DN3",
             "C_minus_A": "C − A — DN3 lineage, no native class",
             "B_only": "B − A — mapped only",
             "A_only": "A − B — native only"}

#: Fallback for a font that cannot draw the set operators (see caption_font). PIL's built-in bitmap
#: font has no glyphs for them and substitutes a hollow box silently — measured: "A ∩ B — both"
#: came out "A B∩B both" historically, and on Pillow 11/Aileron ∪ ∩ − — all render as ONE identical
#: box. The deck's own text boxes are unaffected (PowerPoint has the glyphs); only the canvas needs it.
ASCII_SUBSTITUTE = {"—": "-", "−": "-", "∩": "&", "∪": "|"}

# Grid constants. Page size and margins come from 05, never retyped: this page must stay on the
# same sheet as the plate underneath it.
GUTTER_MM, ROW_GAP_MM, CAPTION_H_MM, PANEL_CAP_GAP_MM, H_CAP_MM = 6.0, 3.0, 7.0, 0.8, 34.0


def curated_ids(d, path=CURATION, dataset_name=DATASET):
    """Set D: the exact `column == value` rows a person curated, with the per-name census.

    The per-name id lists come back too, so a consumer (analysis/13) never re-derives the
    definition — one file, one matcher, one table.
    """
    f = be.USER_DATA / path
    if not f.is_file():
        raise SystemExit(f"[08] {f} is missing — the curated set has no definition (AGENTS.md §3: "
                         f"user_data is input, scripts never write it)")
    t = pd.read_csv(f, dtype=str, keep_default_na=False)
    ids, rows = set(), []
    for _, x in t.iterrows():
        col, val = x["column"].strip(), x["value"].strip()
        if col not in d.columns:
            raise SystemExit(f"[08] {f.name}: column {col!r} is not a column of {dataset_name} "
                             f"({list(d.columns)})")
        got = set(d.loc[d[col].astype(str) == val, "bodyId"])
        if not got:
            raise SystemExit(f"[08] {f.name}: {col} == {val!r} resolves to 0 neurons in "
                             f"{dataset_name}. These volumes spell clock names differently than a "
                             f"reader guesses (BANC writes DN1pA, not DN1p_A); refusing rather than "
                             f"quietly plating a missing nucleus.")
        ids |= got
        rows.append({"column": col, "value": val, "group": x["group"], "neurons": len(got),
                     "bodyIds": sorted(got)})
    return ids, rows


def load_sets():
    d = pd.read_parquet(be.DATASETS / "banc_v888" / "banc_v888_allneurons_neuron_df.parquet")
    d["bodyId"] = d.bodyId.astype(str)
    d["pf"] = d.proofread.astype(str).str.upper().str.startswith("TRUE")
    A = set(d.loc[d.Class == "circadian_neuron", "bodyId"])

    sc = d["Sub Class"].astype(str)
    C = set(d.loc[sc == "DN3", "bodyId"])
    # The contains-vs-exact trap, printed rather than remembered: AGENTS.md §0's own lesson, in a
    # new column. `contains("DN3")` would make C 145.
    near = {v: int((sc == v).sum()) for v in sorted(set(sc.unique())) if "DN3" in v}

    D, d_names = curated_ids(d)
    # D takes BANC's LPN lineage as CB1215 + PV7c11 because BANC has no `LPN` type. That is only
    # equivalent to Sub Class == 'LPN' while no third name joins it — measure it, don't assume it.
    by_type = set(d.loc[d.type.astype(str).isin(["CB1215", "PV7c11"]), "bodyId"])
    by_sub = set(d.loc[sc == "LPN", "bodyId"])
    if by_type != by_sub:
        raise SystemExit(f"[08] the LPN definition drifted: names {sorted(by_type - by_sub)} vs "
                         f"Sub Class {sorted(by_sub - by_type)} — update {CURATION} deliberately")

    groups = json.loads((be.PROCESSED / f"{be.PRODUCER}-clock_profile_groups.json")
                        .read_text(encoding="utf-8"))["groups"]
    B = {str(b) for v in groups.values() for b in v["FAFB-to-BANC"]}
    census = {"DN3_subclass_values": near, "lpn_equivalence": {"by_names": len(by_type),
                                                               "by_Sub_Class": len(by_sub)}}
    return d, A, B, C, D, groups, d_names, census


def curated_export(paths, who):
    """The newest **curated** mapping export, refusing to read set B off another mode.

    `01` writes its route scope into the filename (`mapping_<src>_<tgt>_curated_<stamp>.csv`, and
    `..._full_...` for the full-map parallel mode). Sorted by name a `full` file lands *last*, so a
    plain `glob(...)[-1]` would quietly re-define set B on the full-map universe — a different
    measurement, not a newer one. The scope filter is load-bearing, and what it drops is printed
    rather than swallowed (AGENTS.md §7: a silent skip is how a stale file becomes the live one).
    """
    kept, dropped = [], []
    for p in sorted(paths):
        (dropped if "_full_" in p.name else kept).append(p)
    for p in dropped:
        print(f"[{who}] skipping a full-map export, which is not set B's basis: {p.name}")
    if not kept:
        raise SystemExit(f"[{who}] no curated mapping export among {len(list(paths))} file(s)")
    return kept[-1]


def claim_map(groups, csv_path, key="FAFB-to-BANC"):
    """Which FAFB clock type and which flow each claimed target neuron came from."""
    by_id = {}
    for tname, v in groups.items():
        for b in v[key]:
            by_id.setdefault(str(b), []).append(tname)
    flows = {}
    f = Path(csv_path)
    if f.is_file():
        m = pd.read_csv(f, dtype=str, keep_default_na=False)
        for _, x in m.iterrows():
            ids = x.target_body_ids.strip("{}")
            for i in (s.strip() for s in ids.split(",") if s.strip()):
                flows.setdefault(i, []).append(
                    f"{x.source_type}->{x.target_type}[{x.mapping_status}]")
    return by_id, flows


def gate_panels(sets, order=SETS):
    """Refuse an empty or a duplicated panel — both are invisible in the output, not loud."""
    empty = [k for k in order if not sets[k]]
    dup = [(a, b) for i, a in enumerate(order) for b in order[i + 1:] if sets[a] == sets[b]]
    if empty or dup:
        raise SystemExit(
            "[08] refusing to plate a page that cannot be read:\n"
            + "\n".join(f"   EMPTY      {k}" for k in empty)
            + "\n".join(f"   DUPLICATE  {a} == {b} ({len(sets[a])} neurons drawn twice)" for a, b in dup)
            + "\n   (A ∩ D ≡ D and A ∪ B ∪ C ∪ D ≡ A ∪ B ∪ C are properties of THIS data — add the "
              f"set to SETS only with a panel that differs, and check the counts in the census above.)")
    return {"empty": empty, "duplicates": [[a, b] for a, b in dup]}


def build_sets(A, B, C, D):
    AC = A | C
    return {"A_native": A, "B_mapped": B, "C_DN3": C, "D_curated": D,
            "A_or_C": AC, "A_and_B": A & B, "A_and_C": A & C, "AC_not_B": AC - B,
            "A_minus_C": A - C, "C_minus_A": C - A,
            "B_only": B - A, "A_only": A - B}


def relations_not_plated(A, B, C, D):
    """The relations this page does not draw, each asserted against the data rather than remembered.

    A panel is absent only because it cannot exist: B ⊆ A ∪ C, so `B − (A ∪ C)` is empty, and
    `A ∪ B ∪ C` is the same 213 neurons as the plated `A ∪ C`. If a future BANC release or a re-run
    mapping breaks either inclusion, this stops the run — a caption that announces an absence is
    only honest while the absence holds.
    """
    AC = A | C
    bad = []
    if B - AC:
        bad.append(f"B − (A ∪ C) is no longer empty ({len(B - AC)} neurons) — the page lost its "
                   f"headline, and that panel now has to be drawn")
    if (A | B | C) != AC:
        bad.append(f"A ∪ B ∪ C ({len(A | B | C)}) is no longer the set A ∪ C ({len(AC)}) — the "
                   f"union panel's caption is now wrong")
    if bad:
        raise SystemExit("[08] " + "; ".join(bad))
    return [{"relation": "B − (A ∪ C)", "n": 0,
             "because": "B ⊆ A ∪ C — every claimed neuron is either in BANC's own class or in its "
                        "DN3 lineage, so there is nothing left to draw"},
            {"relation": "A ∪ B ∪ C", "n": len(AC),
             "because": f"the identical set to the plated A ∪ C ({len(AC)} neurons)"}]


def caption_font(size=11):
    """A font for the preview canvas, and whether it can really draw the set operators.

    Asked, not assumed: load_default() on Pillow 11 is Aileron, whose ∪ ∩ − — are one identical
    hollow box, so a font-name list would lie. The test is whether two different operators come back
    as different bitmaps.
    """
    from PIL import ImageDraw, ImageFont
    cands = []
    try:
        import matplotlib
        cands.append(Path(matplotlib.__file__).parent / "mpl-data/fonts/ttf/DejaVuSans.ttf")
    except Exception:
        pass
    cands += [Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
              Path("/System/Library/Fonts/Helvetica.ttc"),
              Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]

    def ink(font, ch):
        # The probe canvas has to scale with the font: at a fixed 48x24 a size-80 ∪ and ∩ both fill
        # and overflow the box, come back identical, and the good TTF is rejected in favour of
        # load_default() -- measured when 30 asked for a panel-filling numeral and got 10 px text.
        side = max(48, int(size * 2.5))
        im = Image.new("L", (side, side), 255)
        ImageDraw.Draw(im).text((2, 2), ch, fill=0, font=font)
        return bytes(im.getdata())

    fallback = ImageFont.load_default()
    for p in cands:
        if not p.is_file():
            continue
        try:
            f = ImageFont.truetype(str(p), size)
        except Exception:
            continue
        if ink(f, "\u222A") != ink(f, "\u2229") and ink(f, "\u2229") != ink(f, "-"):
            return f, True, p.name
    return fallback, False, "load_default"


def label_for(name, unicode_ok, labels=SET_LABEL):
    lab = labels[name]
    if unicode_ok:
        return lab
    return "".join(ASCII_SUBSTITUTE.get(c, c) for c in lab)


def place(n, aspect, reserve=0):
    """The one source of page geometry for this figure — deck and canvas both use it.

    A row costs its panel PLUS its caption, and the last row's caption still has to fit: the height
    budget is `usable − CAPTION_H − (rows−1)*(CAPTION_H + ROW_GAP)` for `rows` panels. (The first
    version of this forgot that trailing caption and computed a 14-panel page at 294 mm on a 287 mm
    floor; `overflows` is what caught it.)

    `reserve` asks for extra empty cells — `analysis/13` has three panels and wants the fourth grid
    cell for a text block, which only exists if the row count already counts it.
    """
    usable = p05.PAGE_H_MM - p05.TOP_BAND_MM - p05.BOTTOM_MM
    col_w = (p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM - GUTTER_MM) / 2
    cells = n + reserve
    rows = math.ceil(cells / 2)
    h = min(H_CAP_MM, col_w / aspect,
            (usable - CAPTION_H_MM - (rows - 1) * (CAPTION_H_MM + ROW_GAP_MM)) / rows)
    w = h * aspect
    slots = []
    for i in range(cells):
        r, c = divmod(i, 2)
        x = p05.MARGIN_X_MM + c * (col_w + GUTTER_MM) + (col_w - w) / 2
        y = p05.TOP_BAND_MM + r * (h + CAPTION_H_MM + ROW_GAP_MM)
        slots.append({"x": x, "y": y, "w": w, "h": h, "cap_x": x, "cap_y": y + h + PANEL_CAP_GAP_MM,
                      "cap_w": w, "cap_h": CAPTION_H_MM - 1.5})
    bottom = p05.TOP_BAND_MM + (rows - 1) * (h + CAPTION_H_MM + ROW_GAP_MM) + h + CAPTION_H_MM
    return {"n": n, "reserve": reserve, "rows": rows, "h_mm": round(h, 2), "w_mm": round(w, 2),
            "col_w_mm": round(col_w, 2), "usable_mm": round(usable, 2),
            "bottom_mm": round(bottom, 2), "aspect": round(aspect, 4),
            "overflows": bottom > p05.PAGE_H_MM - p05.BOTTOM_MM + 1e-6, "slots": slots}


def page_title(slide):
    return next((s.text_frame.text for s in slide.shapes if s.has_text_frame), "") \
        .strip().split("\n")[0]


def own_slide(prs, title, tag="[08]"):
    """Return the slide this script owns with its shapes cleared, or append a new one.

    Editing in place, NOT drop-and-re-append. Removing a non-last slide and appending a fresh one
    hands python-pptx a partname it thinks is free, and that name can already belong to a slide
    still in the deck: measured on the 4-page deck, re-running 08 pointed BOTH page 3 and page 4 at
    `slide4.xml` and destroyed the male-CNS page's content. A deck whose pages share a part is
    structurally valid and opens fine, so nothing else would have noticed.
    """
    hits = [s for s in prs.slides if page_title(s) == title]
    if len(hits) > 1:
        raise SystemExit(f"{tag} {len(hits)} pages carry the title {title!r} — refusing to guess "
                         f"which one is mine")
    if not hits:
        return prs.slides.add_slide(prs.slide_layouts[6]), False
    slide = hits[0]
    for sh in list(slide.shapes):
        sh._element.getparent().remove(sh._element)
    for rid in [r for r, rel in list(slide.part.rels.items()) if "image" in rel.reltype]:
        slide.part.drop_rel(rid)          # otherwise every re-run leaves its media in the package
    return slide, True


def check_deck(prs, tag="[08]"):
    """Every page must be its own part, and every page must still have a title."""
    parts = [s.part.partname for s in prs.slides]
    dupes = {p for p in parts if parts.count(p) > 1}
    if dupes:
        raise SystemExit(f"{tag} pages share slide parts {sorted(str(d) for d in dupes)} — the "
                         f"deck is corrupt; restore it with git before writing again")
    blank = [i + 1 for i, s in enumerate(prs.slides) if not page_title(s)]
    if blank:
        raise SystemExit(f"{tag} pages {blank} have no title text box")
    return {"pages": len(parts), "slide_parts": [str(p) for p in parts]}


def render_panel(ids, hue, out_dir, neuron_alpha, view, scale, dataset=DATASET,
                 mesh_hex="2CA02C"):
    """One scene holding `ids`, exported exactly the way 04/07 do it.

    `dataset` and `mesh_hex` are parameters, not constants, because `analysis/13` renders the same
    figure shape for male-CNS: forking this call would put two render paths in the repo and let them
    drift. They default to BANC's, so 08's own behaviour is unchanged. The mesh alpha follows the
    dataset through `04.mesh_alpha_for()` the same way the hue follows `mesh_hex`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    be.use_drocat()
    from visualize_skeleton import VisualizeSkeleton, export_individuals_from_html
    name = "clock set"
    kwargs = dict(
        dataset=dataset, token="", output_dir=str(out_dir),
        neuron_layers=[[int(i) for i in ids]], custom_layer_names=[name],
        neuron_colors=[hue], legend_mode="layer", skip_synapse=True,
        neuron_alpha=neuron_alpha, skeleton_mode="tube", synapse_mode="cone",
        brain_mesh="native", brain_mesh_color=p04.rgba(mesh_hex, p04.mesh_alpha_for(dataset)),
        vnc_mesh=False, mesh_roi=[], cache_neurons=True, cache_synapses=True,
        export_views=False, show_fig=False, verbose="simple",
        export_method="webdriver", export_scale=scale)
    t0 = time.time()
    VisualizeSkeleton(**kwargs).plot_neurons()
    pages = sorted(out_dir.glob("plot-3d_*/*.html"))
    if not pages:
        raise SystemExit(f"[08] {name}: no page HTML under {out_dir}")
    src = out_dir / "profiles"
    export_individuals_from_html(str(pages[-1]), output_dir=str(src), granularity="legend",
                                 views=["front"], scale=scale, width=view[0],
                                 height=view[1], auto_crop=False, verbose=False)
    wrote = sorted(src.glob("*.png"))
    if len(wrote) != 1:
        raise SystemExit(f"[08] expected one profile PNG, got {[p.name for p in wrote]}")
    with Image.open(wrote[0]) as im:
        if list(im.size) != [view[0] * scale, view[1] * scale]:
            raise SystemExit(f"[08] profile {im.size} != {view[0]*scale}x{view[1]*scale}")
    return wrote[0], round(time.time() - t0, 1)


def draw_preview(panels, sets, layout, path, order=SETS, labels=SET_LABEL, title=PAGE_TITLE,
                 note=None):
    """Render the page the way the deck holds it — INCLUDING the captions.

    05's preview canvas deliberately draws only the title line, but here the labels carry the set
    identity, its count and its kind of definition, so an unlabelled contact sheet cannot be
    reviewed at all. Geometry comes from `place()`, the same function the deck block uses.
    `order`/`labels`/`title`/`note` are parameters so `analysis/13` draws its page from this code;
    `note` is the text block that fills the grid's first unused cell.
    """
    from PIL import ImageDraw
    px = 8
    font, unicode_ok, font_name = caption_font(13)
    canvas = Image.new("RGB", (int(p05.PAGE_W_MM * px), int(p05.PAGE_H_MM * px)), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((12 * px, 4 * px), title, fill="black", font=font)
    for i, name in enumerate(order):
        s = layout["slots"][i]
        with Image.open(panels[name]) as im:
            canvas.paste(im.resize((int(s["w"] * px), int(s["h"] * px))),
                         (int(s["x"] * px), int(s["y"] * px)))
        draw.text((s["cap_x"] * px, s["cap_y"] * px),
                  f"{label_for(name, unicode_ok, labels)}   ({len(sets[name])} neurons)",
                  fill=(20, 20, 120), font=font)
    if note and len(layout["slots"]) > len(order):
        s = layout["slots"][len(order)]
        for j, line in enumerate(note):
            draw.text((s["cap_x"] * px, (s["y"] + 1.5) * px + j * 13), line, fill=(20, 20, 20),
                      font=font)
    canvas.save(path)
    rel = str(path.relative_to(be.PROJECT)) if path.is_relative_to(be.PROJECT) else str(path)
    return {"preview": rel, "caption_font": font_name, "unicode_operators": unicode_ok}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--neuron-alpha", type=float, default=0.2)
    ap.add_argument("--viewport", default="1600x900")
    ap.add_argument("--export-scale", type=int, default=2)
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--no-figures", action="store_true", help="data only, no rendering")
    ap.add_argument("--no-page", action="store_true", help="render panels, skip the deck")
    ap.add_argument("--skip-render", action="store_true",
                    help="rebuild the crop, page and record from this stamp's own raw profiles "
                         "(12 does the same); refuses if any panel is missing, so a run cannot "
                         "silently mix two generations of pixels")
    args = ap.parse_args()

    d, A, B, C, D, groups, d_names, census = load_sets()
    sets = build_sets(A, B, C, D)
    print(f"[08] A={len(A)} B={len(B)} C={len(C)} D={len(D)} | A∪C={len(A|C)} "
          f"(A∪B was {len(A|B)}, A∪B∪C {len(A|B|C)}) | A∩B={len(A&B)} A∩C={len(A&C)}")
    print(f"[08] residues B−A={len(B-A)} A−B={len(A-B)} (A∪C)−B={len((A|C)-B)}")
    not_plated = relations_not_plated(A, B, C, D)
    for x in not_plated:
        print(f"[08] not plated: {x['relation']} (n={x['n']}) — {x['because']}")
    print(f"[08] Sub Class values containing 'DN3': {census['DN3_subclass_values']} "
          f"(exact match keeps APDN3 out of C) | LPN: {census['lpn_equivalence']}")
    print("[08] set D by name: " + ", ".join(f"{r['value']}={r['neurons']}" for r in d_names))
    gate = gate_panels(sets)

    # The newest CURATED export, not a pinned stamp and not just the newest name: 01 re-stamps on
    # every run and the older generations get archived, so a hardcoded name would silently age out;
    # and since 01 labels its route scope, a full-map export must never be mistaken for a newer B.
    results = be.TYPE_MAPPING / "FAFB-to-BANC" / "type_mapper_results"
    export = curated_export(results.glob("mapping_flywire_FAFB_v783_banc_v888_*.csv"), "08")
    by_id, flows = claim_map(groups, export)
    print(f"[08] claiming flows from {export.name}")

    r = d.set_index("bodyId")
    rows = []
    for bid in sorted(A | B | C | D):
        rec = r.loc[bid]
        flags = {"A": bid in A, "B": bid in B, "C": bid in C, "D": bid in D}
        rows.append({
            "bodyId": bid,
            "banc_type": rec.type if pd.notna(rec.type) else "",
            "banc_Class": rec.Class if pd.notna(rec.Class) else "",
            "banc_Sub_Class": rec["Sub Class"] if pd.notna(rec["Sub Class"]) else "",
            "banc_cell_type": rec.cell_type if pd.notna(rec.cell_type) else "",
            "fafb_cell_type": rec.fafb_cell_type if pd.notna(rec.fafb_cell_type) else "",
            "status": rec.status if pd.notna(rec.status) else "",
            "region": rec.region if pd.notna(rec.region) else "",
            "proofread": bool(rec.pf),
            "in_A_native_circadian": flags["A"],
            "in_B_mapped_from_FAFB_clock": flags["B"],
            "in_C_banc_subclass_DN3": flags["C"],
            "in_D_curated_clock_types": flags["D"],
            "belonged_set": "".join(k for k in "ABCD" if flags[k]),
            "mapped_from_FAFB_clock_types": ";".join(sorted(set(by_id.get(bid, [])))),
            "claiming_flows": ";".join(sorted(set(flows.get(bid, [])))),
        })
    out = pd.DataFrame(rows)
    # The A/B relation is what the sets2 record published; those three counts must survive the new
    # axes, so they are checked here rather than eyeballed in the record afterwards.
    ab = {(x.in_A_native_circadian, x.in_B_mapped_from_FAFB_clock) for x in out.itertuples()}
    legacy = {"A_and_B": int(((out.in_A_native_circadian) & (out.in_B_mapped_from_FAFB_clock)).sum()),
              "B_only_mapped": int(((~out.in_A_native_circadian) & (out.in_B_mapped_from_FAFB_clock)).sum()),
              "A_only_native": int(((out.in_A_native_circadian) & (~out.in_B_mapped_from_FAFB_clock)).sum())}
    print(f"[08] A/B relation preserved: {legacy} (sets2 published 153/45/9); "
          f"{len(ab)} distinct A×B combinations present")

    record = be.new_record(f"{be.PRODUCER}-banc-clock-sets-{args.stamp}")
    deck = be.FIGURES / f"{be.PRODUCER}-clock_profile_plate.pptx"
    if not args.no_figures and not args.no_page and not deck.is_file():
        # Checked BEFORE the ~24 min of rendering: this script once spent all of it and
        # then died at the deck step because the file had been deleted underneath it.
        raise SystemExit(f"[08] {deck} is missing — restore it (git checkout) or re-run "
                         f"05 → 07 first; not rendering {len(SETS)} panels to fail at the end")

    csv_path = record / "banc_clock_set_membership.csv"
    out.to_csv(csv_path, index=False)
    summary = (out.assign(n=1)
                  .pivot_table(index=["mapped_from_FAFB_clock_types", "banc_type"],
                               columns="belonged_set", values="n", aggfunc="sum", fill_value=0)
                  .reset_index())
    summary.to_csv(record / "banc_clock_set_summary.csv", index=False)
    print(f"[08] {len(out)} rows -> {csv_path.name}; {len(summary)} type rows -> summary")

    # The 213 of A ∪ C with BANC's own three annotation columns, grouped so each lineage reads as
    # one block. Derived from `out` rather than re-read from the parquet, so the two tables cannot
    # disagree about who is in the set.
    ann = out[(out.in_A_native_circadian) | (out.in_C_banc_subclass_DN3)][
        ["bodyId", "banc_type", "banc_Sub_Class", "banc_Class",
         "in_A_native_circadian", "in_C_banc_subclass_DN3", "region", "proofread"]].copy()
    ann = ann.sort_values(["banc_Sub_Class", "banc_type", "bodyId"], kind="stable")
    ann_path = record / "banc_native_annotations.csv"
    ann.to_csv(ann_path, index=False)
    partition = ann.banc_Sub_Class.replace("", "(no Sub Class)").value_counts().to_dict()
    print(f"[08] {len(ann)} rows -> {ann_path.name}; Sub Class partition: {partition}")

    manifest = {"stamp": args.stamp, "dataset": DATASET,
                "neuron_alpha": args.neuron_alpha, "viewport": args.viewport,
                "brain_mesh_color": p04.rgba("2CA02C", p04.mesh_alpha("BANC")),
                "sets": {k: len(v) for k, v in sets.items()},
                "relations_not_plated": not_plated,
                "census": census, "curated_D_by_name": d_names,
                "jaccard_AB": round(len(A & B) / len(A | B), 4),
                "jaccard_AC": round(len(A & C) / len(A | C), 4),
                "jaccard_AD": round(len(A & D) / len(A | D), 4),
                "proofread_share": {k: round(float(r.loc[[i for i in v if i in r.index], "pf"].mean()), 3)
                                    for k, v in sets.items()},
                "membership_csv": csv_path.name, "panel_gate": gate,
                "annotations_csv": ann_path.name, "annotations_partition": partition,
                "annotations_unclassed": int((ann.banc_Class == "").sum()), "panels": {}}

    if args.no_figures:
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        print(f"[08] --no-figures: record -> {record.name}")
        return 0

    view = tuple(int(v) for v in args.viewport.lower().split("x"))
    root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-banc-sets-{args.stamp}"
    # A reuse pass must not lose the timings the render pass measured: they live only in this
    # manifest, and nulls would read as "not measured".
    prior = {}
    if (record / "run_manifest.json").is_file():
        try:
            prior = json.loads((record / "run_manifest.json").read_text(encoding="utf-8"))
            prior = {k: v.get("seconds") for k, v in (prior.get("panels") or {}).items()
                     if v.get("seconds")}
        except json.JSONDecodeError:
            prior = {}
    raw = {}
    for name in SETS:
        prior_png = root / name / "profiles" / "front_clock_set.png"
        if args.skip_render and prior_png.is_file():
            raw[name] = prior_png          # this stamp's own pixels, from the same DROCAT head
            manifest["panels"][name] = {"n": len(sets[name]), "seconds": prior.get(name),
                                        "reused_raw": True, "raw": str(prior_png)}
            continue
        if args.skip_render:
            raise SystemExit(f"[08] --skip-render: {prior_png} is missing — refusing to plate half a "
                             f"page from a re-render and half from an older run")
        png, secs = render_panel(sorted(sets[name]), SET_HUE[name], root / name,
                                 args.neuron_alpha, view, args.export_scale)
        raw[name] = png
        manifest["panels"][name] = {"n": len(sets[name]), "seconds": secs, "raw": str(png)}
        print(f"[08] {name:14s} n={len(sets[name]):3d} rendered in {secs}s")
    manifest["panels_reused"] = bool(args.skip_render)
    if args.skip_render:
        carried = [k for k in SETS if manifest["panels"][k]["seconds"]]
        print(f"[08] --skip-render: {len(SETS)} raw profiles reused from {root.name}; timings carried "
              f"forward for {len(carried)}/{len(SETS)} panels")
    else:
        # Written as soon as the render ends: a later gate failing (a crop, a layout overflow, a
        # deck problem) must not discard the per-panel timings this pass is the only holder of.
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")

    # one shared crop box across all the panels, so scale and position compare
    boxes = [p05.content_bbox(Image.open(p), threshold=p04.content_threshold("BANC"))
             for p in raw.values()]
    lo_r = min(b[1] for b in boxes); hi_r = max(b[3] for b in boxes)
    lo_c = min(b[0] for b in boxes); hi_c = max(b[2] for b in boxes)
    m = p05.CROP_MARGIN
    box = (max(lo_c - m, 0), max(lo_r - m, 0),
           min(hi_c + m, view[0] * args.export_scale), min(hi_r + m, view[1] * args.export_scale))
    panels = {}
    for name in SETS:
        p = root / f"{name}.png"
        with Image.open(raw[name]) as im:
            im.convert("RGB").crop(box).save(p)
        panels[name] = p
        manifest["panels"][name]["panel_px"] = list(Image.open(p).size)
        clipped = p05.check_clipped([p], threshold=p04.content_threshold("BANC"))
        manifest["panels"][name]["clipped"] = clipped
        print(f"[08] {name:14s} panel {Image.open(p).size} shared crop {box} "
              f"clip gate {clipped or 'clean'}")
    manifest["shared_crop_box"] = list(box)

    # place() needs the panel aspect, and every panel must share it — they are all cut from the one
    # box above. If that ever stops being true the layout would silently squish one picture.
    aspects = {tuple(Image.open(panels[k]).size) for k in SETS}
    if len(aspects) != 1:
        raise SystemExit(f"[08] panels are not all one size ({aspects}) — the shared crop broke")
    pw, ph = aspects.pop()
    layout = place(len(SETS), pw / ph)
    manifest["layout"] = layout
    print(f"[08] layout: {layout['rows']} rows x 2, panel {layout['w_mm']} x {layout['h_mm']} mm, "
          f"bottom {layout['bottom_mm']} of {layout['usable_mm'] + p05.TOP_BAND_MM} mm"
          + ("  OVERFLOWS" if layout["overflows"] else ""))
    if layout["overflows"]:
        raise SystemExit("[08] the grid does not fit the page — not writing a spilling figure")

    if args.no_page:
        # A labelled contact sheet beside the panels, so the set comparison can be
        # reviewed without touching the deck.
        manifest.update(draw_preview(panels, sets, layout, root / "preview.png"))
        (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                  encoding="utf-8")
        be.write_provenance(record)
        print(f"[08] --no-page: record -> {record.name}; preview -> {root/'preview.png'}")
        return 0

    from pptx import Presentation
    from pptx.util import Mm, Pt
    title = PAGE_TITLE
    prs = Presentation(str(deck))

    # Re-running 08 replaces ITS OWN page in place: the panel set is data this script owns, and a
    # change to it must not force a 05→07→13 rebuild or reorder the deck.
    slide, existed = own_slide(prs, title)
    dropped = 1 if existed else 0

    prov = be.provenance()
    head = slide.shapes.add_textbox(Mm(p05.MARGIN_X_MM), Mm(3), Mm(p05.PAGE_W_MM - 2 * p05.MARGIN_X_MM),
                                    Mm(20)).text_frame
    head.text = title
    head.paragraphs[0].font.size = Pt(14); head.paragraphs[0].font.bold = True
    para = head.add_paragraph()
    para.text = (f"One shared crop box and one shared scale, so the {len(SETS)} panels compare "
                 f"position as well as extent. Four definitions of BANC's clock population: "
                 f"A = its own Class annotation, B = the type mapper's claim set, C = its "
                 f"Sub Class 'DN3' lineage, D = a curation of 14 clock type names (this repo, not a "
                 f"BANC label). B ⊆ A ∪ C measured: B − (A ∪ C) = {len(B - (A | C))} neurons, so "
                 f"A ∪ C ({len(A | C)}) is also A ∪ B ∪ C — the volume's own two definitions already "
                 f"cover every neuron the mapper claims, which is why no B − (A ∪ C) panel exists. "
                 f"Each panel is one set, drawn in one hue; per-neuron types are in "
                 f"banc_clock_set_membership.csv. banc_v888 tube, native outline "
                 f"rgba(44,160,44,{p04.mesh_alpha('BANC')}), neuron alpha {args.neuron_alpha}. DROCAT "
                 f"{prov['drocat_sha'][:7]}{' (dirty tree — not quotable)' if prov['drocat_dirty'] else ''}.")
    para.font.size = Pt(8)

    font_pt = 7
    for i, name in enumerate(SETS):
        s = layout["slots"][i]
        slide.shapes.add_picture(str(panels[name]), Mm(s["x"]), Mm(s["y"]),
                                 width=Mm(s["w"]), height=Mm(s["h"]))
        cap = slide.shapes.add_textbox(Mm(s["cap_x"]), Mm(s["cap_y"]), Mm(s["cap_w"]),
                                       Mm(s["cap_h"])).text_frame
        cap.text = SET_LABEL[name]
        cap.paragraphs[0].font.size = Pt(font_pt)
        sub = cap.add_paragraph()
        sub.text = f"{len(sets[name])} neurons"
        sub.font.size = Pt(font_pt); sub.font.bold = True
    manifest["deck_structure"] = check_deck(prs)
    # matched by partname, not object identity: python-pptx hands out a fresh Slide wrapper on every
    # iteration, so `s is slide` would never be true after save()
    mine = str(slide.part.partname)
    page_no = [str(s.part.partname) for s in prs.slides].index(mine) + 1
    prs.save(str(deck))
    preview_path = p05.preview_file(deck, page_no)
    manifest.update(draw_preview(panels, sets, layout, preview_path))
    manifest["deck"] = str(deck.relative_to(be.PROJECT))
    manifest["deck_pages"] = len(list(prs.slides))
    manifest["deck_page_written"] = page_no
    manifest["dropped_own_page"] = dropped
    manifest["overflowing_shapes"] = p05.check_geometry(deck)
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                              encoding="utf-8")
    be.write_provenance(record)
    print(f"[08] {deck.name}: {manifest['deck_pages']} pages, preview {manifest['preview']}, "
          f"clip gate {[k for k,v in manifest['panels'].items() if v['clipped']] or 'clean'}, "
          f"overflow {manifest['overflowing_shapes'] or 'none'}, record -> {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
