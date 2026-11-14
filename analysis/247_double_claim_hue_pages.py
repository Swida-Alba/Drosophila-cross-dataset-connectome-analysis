#!/usr/bin/env python
"""247 — re-render the 5thsLNv_LNd6 double-claim pages (7-8) with discriminative type hues.

Question
    The user (2026-11-11): on the validation-expansion deck the two double-claim types read as one
    ink — `5th-LNv` (#ffbb78) and `LNd_CRY+_ITP+` (#ff7f0e) are both orange. `04.TYPE_HUE_OVERRIDE`
    moves `5th-LNv` to `219`'s purple #9467bd (CIE76 dE 111.8 from the orange). `52` picks that up
    for the crop-scheme pages (11/14); this script rebuilds `45`'s two double-claim pages (7-8),
    which `45` can only APPEND (its dup gate refuses a re-run), so they need an in-place replace.

How
    Re-render the two double scenes through `45.scene_for` (neuron alpha 0.8, the overridden hues),
    rebuild the two pages with `22`'s builders exactly as `45` does, then REPLACE the old pages at
    their own indices: append the new two, drop the old two by title (`05.drop_pages`), and move the
    new two back to the recorded positions. Because two pages leave and two arrive at the same
    indices, every OTHER page keeps its position and its embedded pictures byte-identical; only
    previews 7-8 are redrawn (`28.preview_slide`).

Gates — refuse rather than write
    the two titles exist and are adjacent at the recorded indices; the population is `45`'s gated
    double-claim read; every other page's ordered picture digests unchanged; the two new pages embed
    exactly len(letters)+len(neurons) pictures; `05.check_geometry` clean; previews outside 7-8
    byte-identical; nothing written while the deck is open in PowerPoint.

Usage
    python analysis/247_double_claim_hue_pages.py [--stamp NAME] [--out-deck PATH] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import drocat_backend as be  # noqa: E402


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, be.ANALYSIS / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


A45 = load("expansion45_for247", "45_validation_expansion_pages.py")
A22, M05, A12 = A45.A22, A45.A05, A45.A12
M28 = load("validated_grid_for247", "28_validated_plate_and_grid.py")

DECK = be.FIGURES / f"{be.PRODUCER}-validation-expansion_banc03.pptx"
T_AGG, T_PORT = A45.TITLES["double_agg"], A45.TITLES["double_portraits"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d_%H%M%S"))
    ap.add_argument("--out-deck", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    deck = Path(args.out_deck).resolve() if args.out_deck else DECK
    scratch = bool(args.out_deck)

    d = A45.read_double_claim()          # gated read; hues already carry 04.TYPE_HUE_OVERRIDE
    print(f"[247] double claim {d['subject']}: letters {d['letters']} hues {d['hues']}")
    if args.dry_run:
        print(f"[247] would replace {T_AGG!r} + {T_PORT!r} in {deck.name}")
        return 0

    lock = deck.parent / f"~${deck.name}"
    if lock.is_file():
        raise SystemExit(f"[247] {lock.name} exists — close the deck in PowerPoint and re-run")

    out_root = be.RAW / "skeleton_profiles" / f"{be.PRODUCER}-double-hue-{args.stamp}"
    run_dir = be.PROCESSED / f"{be.PRODUCER}-double-hue-{args.stamp}"
    bytype, portraits = run_dir / "bytype", run_dir / "portraits"
    bytype.mkdir(parents=True, exist_ok=True)
    portraits.mkdir(parents=True, exist_ok=True)

    sc_agg, _p, agg_pngs = A45.scene_for(
        "MCNS", [d["groups"][k] for k in d["letters"]], d["letters"],
        [d["hues"][k] for k in d["letters"]], out_root / "MCNS", "layer",
        "double-claim-by-letter", args.stamp, False)
    ids = sorted(d["claimed_of"], key=lambda b: (d["letters"].index(d["claimed_of"][b]), int(b)))
    dlabels = [f"{d['claimed_of'][b]} {b}" for b in ids]
    sc_p, _q, p_pngs = A45.scene_for(
        "MCNS", [[b] for b in ids], dlabels, [d["hues"][d["claimed_of"][b]] for b in ids],
        out_root / "MCNS", "legend", "double-claim-per-neuron", args.stamp, False)
    cells = {}
    for k in d["letters"]:
        with Image.open(A45.match_png(agg_pngs, k)) as im:
            im.convert("RGB").save(bytype / f"{k}.png")
        cells[k] = bytype / f"{k}.png"
    crops = {}
    for b in ids:
        with Image.open(A45.match_png(p_pngs, f"{d['claimed_of'][b]} {b}")) as im:
            im.convert("RGB").save(portraits / f"px_{b}.png")   # whole-brain frame, as 45's default
        crops[b] = portraits / f"px_{b}.png"

    prov = be.provenance()
    grade = (f"pixels rendered here at neuron alpha {A45.NEURON_ALPHA:g}, 5th-LNv "
             f"{d['hues']['5th-LNv']} / LNd_CRY+_ITP+ {d['hues']['LNd_CRY+_ITP+']} "
             f"(04.TYPE_HUE_OVERRIDE) | DROCAT {str(prov['drocat_sha'])[:7]} "
             f"{'dirty' if prov['drocat_dirty'] else 'clean'}")
    census = ", ".join("%s %d" % (k, len(d["groups"][k])) for k in d["letters"])
    note_agg = (f"the four neurons 15 names for BOTH letters, one panel per letter holding the "
                f"neurons that letter CLAIMS ({census}) | the other letter's edge is drawn faint in "
                f"47's view, not here | {grade}")
    note_port = (f"one portrait per neuron, banded by the letter that claims it | every caption "
                 f"names the OTHER letter the mapper validly claims too (§9: named twice, claimed "
                 f"once) | whole-brain frame | {grade}")
    usable_w = A22.PAGE_W_MM - 2 * A22.MARGIN_X_MM
    for t, n in ((T_AGG, note_agg), (T_PORT, note_port)):
        f = A22.header_fits(usable_w, A22.TOP_BAND_MM - 5, t, n)
        if not f["fits"]:
            raise SystemExit(f"[247] header {t[:40]}… needs {f['need_mm']} mm — shorten the note")

    from pptx import Presentation
    prs = Presentation(str(deck))
    titles = M05.first_lines(prs)
    if T_AGG not in titles or T_PORT not in titles:
        raise SystemExit(f"[247] the deck lacks the double-claim pages — nothing to replace")
    i_agg, i_port = titles.index(T_AGG), titles.index(T_PORT)
    if i_port != i_agg + 1:
        raise SystemExit(f"[247] the double pages are not adjacent ({i_agg},{i_port})")
    n_before = len(prs.slides)
    pics_before = M05.page_pictures(prs)
    prev_dir = M05.preview_dir(deck)
    previews_before = {p.name: sha(p) for p in sorted(prev_dir.glob("*.png"))} \
        if prev_dir.is_dir() else {}

    blank = prs.slide_layouts[6]
    page = n_before + 1
    n_agg, _h, _pv = A22.build_bytype_deck(
        d["letters"], cells, {k: len(d["groups"][k]) for k in d["letters"]}, deck,
        title=T_AGG, note=note_agg, prs=prs, save=False, slide_start=page, column="MCNS")
    page += n_agg
    dbands = [{"heading": f"{k} - claims {len(d['groups'][k])} of the 4 "
                          f"(all 4 are named by both letters)",
               "hue": d["hues"][k],
               "items": [{"path": crops[b], "code": "", "group": k, "branch": d["subject"],
                          "banc_type": d["inst"][b], "body_id": b,
                          "correction": f" [also validly: {d['other'][b]}]"}
                         for b in d["groups"][k]]} for k in d["letters"]]
    dflat = [it for bd in dbands for it in bd["items"]]
    dgrid = (max(len(bd["items"]) for bd in dbands), 1)
    n_port, _cw, _ct, _pv2, _cell = A22.build_portrait_deck(
        dflat, deck, title=T_PORT, note=note_port, prs=prs, slide_start=page, save=False,
        grid=dgrid, bands=dbands, short={k: k for k in d["letters"]},
        hue={k: d["hues"][k] for k in d["letters"]})
    if n_agg != 1 or n_port != 1:
        raise SystemExit(f"[247] expected 1+1 pages, built {n_agg}+{n_port}")

    M05.drop_pages(prs, [T_AGG, T_PORT])
    id_list = prs.slides._sldIdLst
    els = list(id_list)
    new_agg, new_port = els[-2], els[-1]
    id_list.remove(new_agg)
    id_list.remove(new_port)
    id_list.insert(i_agg, new_agg)
    id_list.insert(i_port, new_port)

    staged = deck.with_name(deck.stem + ".staged.pptx")
    prs.save(str(staged))
    after = Presentation(str(staged))
    t_after, p_after = M05.first_lines(after), M05.page_pictures(after)
    if len(after.slides) != n_before:
        staged.unlink()
        raise SystemExit(f"[247] page count changed to {len(after.slides)}")
    if t_after[i_agg] != T_AGG or t_after[i_port] != T_PORT:
        staged.unlink()
        raise SystemExit("[247] the replaced pages did not land at their old indices")
    moved = [i + 1 for i in range(n_before)
             if i not in (i_agg, i_port) and p_after[i] != pics_before[i]]
    if moved:
        staged.unlink()
        raise SystemExit(f"[247] the replace changed other page(s) {moved}")
    want = len(d["letters"]) + len(dflat)
    got = len(p_after[i_agg]) + len(p_after[i_port])
    if got != want:
        staged.unlink()
        raise SystemExit(f"[247] the new pages embed {got} pictures for {want}")
    bad = M05.check_geometry(staged)
    if bad:
        staged.unlink()
        raise SystemExit(f"[247] geometry overruns: {bad[:3]}")

    archive = None
    if not scratch:
        archive = be.archive_superseded(deck)
        if archive and prev_dir.is_dir():
            apre = archive.parent / prev_dir.name
            apre.mkdir(parents=True, exist_ok=True)
            for p in sorted(prev_dir.glob("*.png")):
                shutil.copy2(p, apre / p.name)
    staged.replace(deck)
    live = Presentation(str(deck))
    M28.preview_slide(live.slides[i_agg], M05.preview_file(deck, i_agg + 1))
    M28.preview_slide(live.slides[i_port], M05.preview_file(deck, i_port + 1))
    gone = M05.prune_previews(deck, len(live.slides))
    for name, digest in previews_before.items():
        n = int(Path(name).stem)
        if n in (i_agg + 1, i_port + 1):
            continue
        now = prev_dir / name
        if not now.is_file() or sha(now) != digest:
            raise SystemExit(f"[247] the replace disturbed preview {name}")
    print(f"[247] replaced pages {i_agg + 1}-{i_port + 1} of {len(live.slides)}; {got} pictures; "
          f"other pages byte-identical; previews {i_agg + 1},{i_port + 1} redrawn, pruned {gone or []}")

    record = be.new_record(f"{be.PRODUCER}-double-claim-hue-pages"
                           + ("-probe-run" if scratch else ""))
    prior = be.preserve_prior_manifest(record, "run_manifest.json")
    manifest = {"script": "analysis/247_double_claim_hue_pages.py", "stamp": args.stamp,
                "run_kind": "PROBE — scratch" if scratch else "the deliverable run",
                "deck": {"path": M05.display_path(deck), "sha256": sha(deck)},
                "replaced": {"agg": i_agg + 1, "portraits": i_port + 1},
                "hues": d["hues"], "override": "04.TYPE_HUE_OVERRIDE (5th-LNv -> #9467bd)",
                "pictures": got, "scenes": [sc_agg.name, sc_p.name],
                "previews_redrawn": [i_agg + 1, i_port + 1], "previews_pruned": gone,
                "superseded": (M05.display_path(archive) if archive else None),
                "grade": {"composed_on": str(prov["drocat_sha"])[:7],
                          "drocat_dirty": bool(prov["drocat_dirty"])}}
    if prior:
        manifest["same_folder_previous_run"] = prior
    (record / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    be.write_provenance(record)
    print(f"[247] record -> {record.relative_to(be.PROJECT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())