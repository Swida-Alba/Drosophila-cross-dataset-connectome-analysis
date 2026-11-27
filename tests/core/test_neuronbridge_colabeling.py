"""Regression tests for NeuronBridge top-N and score-cutoff semantics."""

from pathlib import Path

import pandas as pd

import neuronbridge_finder as neuronbridge_finder_module
from neuronbridge_finder import NeuronBridgeFinder


class _DummyClient:
    version = "test-version"


def _finder(tmp_path, monkeypatch):
    monkeypatch.setattr(neuronbridge_finder_module, "NBClient", _DummyClient)
    return NeuronBridgeFinder(
        cache_folder=str(tmp_path / "cache"),
        verbose=False,
        max_workers=1,
    )


def _matches():
    rows = []
    for line, scores in (("L1", [100.0, 40.0, 30.0, 20.0]),
                         ("L2", [90.0, 45.0, 35.0, 25.0])):
        for index, score in enumerate(scores, start=1):
            rows.append({
                "bodyId": f"{line}-{index}",
                "dataset": "flywire_FAFB_v783",
                "instance": f"{line}-instance-{index}",
                "type": f"{line}_T{index}",
                "status": "",
                "score": score,
                "image_id": f"image-{line}-{index}",
                "lm_sample": f"sample-{line}",
                "match_type": "cds",
                "library": "FlyWire_FAFB_v783",
            })
    frame = pd.DataFrame(rows)
    return {
        line: frame[frame["bodyId"].str.startswith(f"{line}-")].reset_index(drop=True)
        for line in ("L1", "L2")
    }


def test_expression_matrix_filters_after_top_n_retrieval(tmp_path, monkeypatch):
    finder = _finder(tmp_path, monkeypatch)
    frames = _matches()

    def fake_line_to_neuron(line_name, match_type="cds", top_n=-1):
        result = frames[line_name].copy()
        return result.head(top_n) if top_n > 0 else result

    monkeypatch.setattr(finder, "line_to_neuron", fake_line_to_neuron)

    _, expression, line_neurons, labeling_info = finder._calculate_mutual_information(
        lines=["L1", "L2"],
        queried_types=[],
        match_type="cds",
        top_n=3,
        min_score=50.0,
    )

    # Top-N is applied first and the raw per-line table keeps all three rows,
    # including the two rows below the cutoff.
    assert len(line_neurons["L1"]) == 3
    assert line_neurons["L1"]["score"].tolist() == [100.0, 40.0, 30.0]
    assert line_neurons["L1"]["_passes_min_score"].tolist() == [True, False, False]

    # Only score-qualified rows contribute to aggregate expression outputs.
    assert list(expression.columns) == ["FAFB_L1_T1", "FAFB_L2_T1"]
    assert expression.loc["L1", "FAFB_L1_T1"] == 100.0
    assert expression.loc["L2", "FAFB_L2_T1"] == 90.0
    assert set(labeling_info["type"]) == {"L1_T1", "L2_T1"}


def test_colabeling_writes_cutoff_warning_notes(tmp_path, monkeypatch):
    finder = _finder(tmp_path, monkeypatch)
    frames = _matches()

    def fake_line_to_neuron(line_name, match_type="cds", top_n=-1):
        result = frames[line_name].copy()
        return result.head(top_n) if top_n > 0 else result

    monkeypatch.setattr(finder, "line_to_neuron", fake_line_to_neuron)
    monkeypatch.setattr(finder, "_save_dataset_categorized_files", lambda *args, **kwargs: None)

    results = finder.analyze_colabeling(
        lines=["L1", "L2"],
        top_n_neurons=3,
        similarity_methods=["jaccard"],
        output_dir=str(tmp_path / "output"),
        generate_report=False,
        visualize=False,
        min_score=50.0,
        min_type_avg_score=0.0,
    )

    assert all(len(frame) == 3 for frame in results["line_neurons"].values())
    notes = next(Path(tmp_path / "output").glob("NB-colabeling_*/user_warning_notes.txt"))
    text = notes.read_text(encoding="utf-8")
    assert "expression_matrix.csv" in text
    assert "top-N (3)" in text


# ---------------------------------------------------------------------------
# Expression-matrix CSVs are data outputs; the report must only link what the
# run actually wrote (NB-UI-03).
# ---------------------------------------------------------------------------

def _install_fake_vispath(monkeypatch):
    """Register a fake ``vispath_pkg`` that writes a stub HTML per heatmap."""
    import sys
    import types

    class VisConnMatInteractive:
        def __init__(self, df, filename=None, title=None, **kwargs):
            if filename:
                Path(filename).parent.mkdir(parents=True, exist_ok=True)
                Path(filename).write_text("<html>fake heatmap</html>", encoding="utf-8")

    module = types.ModuleType("vispath_pkg")
    module.VisConnMatInteractive = VisConnMatInteractive
    monkeypatch.setitem(sys.modules, "vispath_pkg", module)


def _block_vispath(monkeypatch):
    """Force both vispath import attempts to fail (sys.modules entry of None)."""
    import sys

    monkeypatch.setitem(sys.modules, "vispath_pkg", None)


def _run_colabel(finder, tmp_path, monkeypatch, **overrides):
    frames = _matches()

    def fake_line_to_neuron(line_name, match_type="cds", top_n=-1):
        result = frames[line_name].copy()
        return result.head(top_n) if top_n > 0 else result

    monkeypatch.setattr(finder, "line_to_neuron", fake_line_to_neuron)
    monkeypatch.setattr(
        finder, "_save_dataset_categorized_files", lambda *args, **kwargs: None)

    params = {
        "lines": ["L1", "L2"],
        "top_n_neurons": 4,
        "similarity_methods": ["jaccard"],
        "output_dir": str(tmp_path / "output"),
        "generate_report": True,
        "visualize": False,
        "min_score": 0.0,
        "min_type_avg_score": 0.0,
    }
    params.update(overrides)
    finder.analyze_colabeling(**params)
    run_dir = next(Path(tmp_path / "output").glob("NB-colabeling_*"))
    return run_dir, (run_dir / "colabeling_report.html").read_text(encoding="utf-8")


def _assert_links_resolve(run_dir, report):
    import re

    hrefs = re.findall(r'href="([^"]+)"', report)
    assert hrefs, "report lists no output files"
    for href in hrefs:
        assert (run_dir / href.rstrip("/")).exists(), f"dead link: {href}"


def test_colabeling_keeps_expression_csvs_when_heatmaps_off(tmp_path, monkeypatch):
    """Heatmaps off must still write the two expression matrices."""
    _block_vispath(monkeypatch)
    finder = _finder(tmp_path, monkeypatch)

    run_dir, report = _run_colabel(finder, tmp_path, monkeypatch, visualize=False)

    assert (run_dir / "expression_matrix.csv").exists()
    assert (run_dir / "expression_matrix_viz.csv").exists()
    assert (run_dir / "expression_matrix_merged.csv").exists()
    assert (run_dir / "expression_matrix_merged_viz.csv").exists()
    # ...and no heatmap is claimed.
    assert not (run_dir / "expression_matrix.html").exists()
    assert "<iframe" not in report
    # The notice points at the file list, which the report prints after the
    # Visualizations section — so "below", never "above".
    notice_at = report.index("No interactive visualizations")
    assert "CSV outputs listed below" in report[notice_at:]
    assert "CSV outputs above" not in report
    assert notice_at < report.index("<h2>📁 Output Files</h2>")
    _assert_links_resolve(run_dir, report)


def test_colabeling_report_with_heatmaps_off_names_the_method(tmp_path, monkeypatch):
    """A Jaccard-only run reports on Jaccard, not on a matrix it never built."""
    _block_vispath(monkeypatch)
    finder = _finder(tmp_path, monkeypatch)

    run_dir, report = _run_colabel(finder, tmp_path, monkeypatch, visualize=False)

    assert "Binary Jaccard similarity &gt; 0.1" in report
    assert "colabeling_matrix_weighted_jaccard" not in report
    assert "colabeling_matrix_jaccard.csv" in report


def test_colabeling_report_embeds_only_written_heatmaps(tmp_path, monkeypatch):
    _install_fake_vispath(monkeypatch)
    finder = _finder(tmp_path, monkeypatch)

    run_dir, report = _run_colabel(finder, tmp_path, monkeypatch, visualize=True)

    assert 'src="expression_matrix.html"' in report
    assert 'src="colabeling_matrix_jaccard.html"' in report
    assert "colabeling_matrix_weighted_jaccard.html" not in report
    assert "Co-Labeling Similarity Matrix (Binary Jaccard)" in report
    _assert_links_resolve(run_dir, report)


def test_colabeling_compact_report_drops_pruned_links(tmp_path, monkeypatch):
    """Compact deletes two artifacts; the report must not advertise them."""
    _install_fake_vispath(monkeypatch)
    finder = _finder(tmp_path, monkeypatch)

    run_dir, report = _run_colabel(
        finder, tmp_path, monkeypatch, visualize=True, keep_per_match_csv=False)

    assert not (run_dir / "line_labeled_neurons").exists()
    assert not (run_dir / "distribution_data_by_neuron.csv").exists()
    assert "line_labeled_neurons/" not in report
    assert "distribution_data_by_neuron.csv" not in report
    assert "Output detail = Compact" in report
    _assert_links_resolve(run_dir, report)
