"""Find Driver Lines tab: dataset-aware query box + coverage-aware selector.

Covers the plan
(`_plan/plan-nb-find-lines-dataset-aware-queries.md` §6) UI contract:

* the dataset input is a multi-select with an exclusive '(all)' indicator;
* the run payload sends the dataset list (or None for '(all)') and routes
  to the expanded tool with the expansion toggle on;
* history is recorded with per-value dataset provenance like the
  Cross-Dataset tab;
* coverage from the persisted snapshot disables unhosted datasets
  (advisory) and annotates the aligned releases;
* unavailable-dataset runs warn (notification path) but never block.
"""

import asyncio
import json
import sys
import threading
import time
import types
from pathlib import Path

import pytest
from nicegui import Client
from nicegui.page import page

PROJECT_ROOT = Path(__file__).resolve().parents[2]
for entry in (str(PROJECT_ROOT), str(PROJECT_ROOT / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import src.neuronbridge_coverage as nbc  # noqa: E402
import ui.history_store as hs  # noqa: E402
import ui.type_suggestions as ts  # noqa: E402
from ui.components.output_panel import OutputPanel  # noqa: E402
from ui.config import DATASETS  # noqa: E402
from ui.tabs.nb_find_lines import _ALL_DATASETS  # noqa: E402


@pytest.fixture
def isolated_history(tmp_path, monkeypatch):
    monkeypatch.setattr(hs, "_HISTORY_PATH", tmp_path / "neuron_history.json")
    return hs


@pytest.fixture
def coverage_isolated(tmp_path, monkeypatch):
    """Point the coverage snapshot store at a tmp dir; stub the background
    refresh so tab builds stay network-free."""
    root = tmp_path / "nb-cache"
    monkeypatch.setattr(nbc, "default_cache_root", lambda: root)
    monkeypatch.setattr(
        nbc, "refresh",
        lambda datasets, **kwargs: False)
    return root


def _write_snapshot(root, datasets_payload):
    path = root / nbc.SNAPSHOT_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "nb_version": "v3_10_0",
        "created_at": "2026-09-15T00:00:00+00:00",
        "datasets": datasets_payload,
    }), encoding="utf-8")


def _mock_output_panel_run(monkeypatch, returncode=0):
    captured = []

    async def fake_run(self, runner, tool_name, constructor_params,
                       method_name, method_params=None, output_dir=None):
        captured.append({
            "tool_name": tool_name,
            "constructor_params": constructor_params,
            "method_params": method_params,
        })
        return {"returncode": returncode, "files": [], "duration": 0,
                "cancelled": False, "output_folder": None}

    monkeypatch.setattr(OutputPanel, "run", fake_run)
    monkeypatch.setattr(OutputPanel, "set_running", lambda self, value: None)
    monkeypatch.setattr(OutputPanel, "set_status",
                        lambda self, status, color="grey": None)
    monkeypatch.setattr(OutputPanel, "clear", lambda self: None)
    monkeypatch.setattr(OutputPanel, "show_files",
                        lambda self, files, output_dir=None: None)
    monkeypatch.setattr(OutputPanel, "log",
                        lambda self, message, level="stdout": None)
    return captured


def _chip_input(client, label):
    return next(
        element for element in client.elements.values()
        if getattr(element, "chip_input", None) is not None
        and element.chip_input._props.get("label") == label
    )


def _dataset_selector(client):
    return next(
        element for element in client.elements.values()
        if type(element).__name__ == "Select"
        and "Datasets" in str(element._props.get("label", ""))
    )


def _click_run(client, label):
    button = next(
        element for element in client.elements.values()
        if type(element).__name__ == "Button"
        and getattr(element, "text", "") == label
    )
    click = next(
        listener for listener in button._event_listeners.values()
        if listener.type == "click"
    )
    handler = click.handler.__closure__[0].cell_contents
    result = handler()
    if asyncio.iscoroutine(result):
        asyncio.run(result)


def _build_tab(url):
    client = Client(page(url))
    with client:
        from ui.tabs.nb_find_lines import create_nb_find_lines_tab
        create_nb_find_lines_tab()
    return client


# ---------------------------------------------------------------------------
# selector shape + defaults
# ---------------------------------------------------------------------------

class TestDatasetSelector:
    def test_multi_select_with_all_indicator_and_all_default(
        self, isolated_history, coverage_isolated
    ):
        client = _build_tab("/nbfl-selector-default")
        selector = _dataset_selector(client)
        assert selector._props.get("multiple") is True
        assert _ALL_DATASETS in selector.options
        assert "(all) — search everywhere" == selector.options.get(_ALL_DATASETS)
        assert list(selector.value) == [_ALL_DATASETS]

    def test_release_upgrade_notice_never_renders_in_the_tab(
        self, isolated_history, coverage_isolated
    ):
        # NeuronBridge hosts male-cns:v0.9 data, so the selector's
        # "newer release" recommendation has nothing to offer here and
        # is opted out entirely.
        client = _build_tab("/nbfl-no-release-notice")
        assert not any(
            element._props.get("data-testid") == "dataset-release-notice"
            for element in client.elements.values()
        )

    def test_all_exclusivity_handler(self, isolated_history, coverage_isolated):
        client = _build_tab("/nbfl-all-exclusive")
        selector = _dataset_selector(client)

        # The exclusivity callback is registered via on_value_change and
        # normally fires from the websocket; invoke it directly here.
        handler = selector._change_handlers[-1]

        def _transition(value):
            """Sync the tracked previous selection, then apply the change."""
            handler(types.SimpleNamespace(args=None, sender=selector))
            selector.value = value
            handler(types.SimpleNamespace(args=None, sender=selector))

        # Establish '(all)' as the current selection, then pick a dataset:
        # the newest addition wins and '(all)' is dropped.
        selector.value = [_ALL_DATASETS]
        handler(types.SimpleNamespace(args=None, sender=selector))
        selector.value = [_ALL_DATASETS, "hemibrain:v1.2.1"]
        handler(types.SimpleNamespace(args=None, sender=selector))
        assert selector.value == ["hemibrain:v1.2.1"]

        # From a dataset selection, picking '(all)' drops the datasets.
        _transition(["hemibrain:v1.2.1", _ALL_DATASETS])
        assert selector.value == [_ALL_DATASETS]


# ---------------------------------------------------------------------------
# coverage-aware selector
# ---------------------------------------------------------------------------

class TestCoverageAwareSelector:
    def test_persisted_snapshot_disables_unhosted_and_notes_aligned(
        self, isolated_history, coverage_isolated
    ):
        _write_snapshot(coverage_isolated, {
            "banc_v626": {
                "status": "unavailable",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
            "male-cns:v1.0": {
                "status": "aligned",
                "hosted_version": "male-cns:v0.9",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
        })
        client = _build_tab("/nbfl-coverage-disable")
        selector = _dataset_selector(client)

        assert selector._drocat_nb_unavailable == ["banc_v626"]
        disable_prop = selector._props.get(":option-disable", "")
        assert "banc_v626" in disable_prop

        labels = [
            element.text for element in client.elements.values()
            if getattr(element, "text", "") and "NeuronBridge coverage" in str(getattr(element, "text"))
        ]
        assert labels, "coverage caption should be visible"
        assert "banc_v626" in labels[0]
        assert "male-cns:v1.0 → male-cns:v0.9" in labels[0]

    def test_missing_snapshot_disables_nothing(
        self, isolated_history, coverage_isolated
    ):
        client = _build_tab("/nbfl-coverage-empty")
        selector = _dataset_selector(client)
        assert getattr(selector, "_drocat_nb_unavailable", []) == []


# ---------------------------------------------------------------------------
# run payload + history
# ---------------------------------------------------------------------------

class TestRunPayloadAndHistory:
    def test_run_routes_to_expanded_tool_with_dataset_list(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        captured = _mock_output_panel_run(monkeypatch)
        pools = {
            "hemibrain:v1.2.1": {"type": [("Tm4", "type")]},
            "male-cns:v1.0": {"type": [("Tm4", "type"), ("L2", "type")]},
        }
        monkeypatch.setattr(ts, "get_dataset_pools", lambda ds: pools.get(str(ds), {}))

        client = _build_tab("/nbfl-run-expanded")
        selector = _dataset_selector(client)
        selector.value = ["hemibrain:v1.2.1", "male-cns:v1.0"]
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["Tm4"])
        _click_run(client, "Find Driver Lines")

        assert captured, "run should have been invoked"
        run_info = captured[0]
        assert run_info["tool_name"] == "nb_find_lines_expanded"
        params = run_info["method_params"]
        assert params["dataset"] == ["hemibrain:v1.2.1", "male-cns:v1.0"]
        assert params["expand_names"] is True
        assert params["coverage_datasets"] == DATASETS
        assert params["queries"] == ["Tm4"]
        # Full is the default output detail; the match-cache default comes
        # from Settings (off unless the user re-enables it).
        assert params["keep_per_match_csv"] is True
        assert params["cleanup_source_images"] is False
        assert params["compact_keep_last_n"] == 1
        assert run_info["constructor_params"]["use_cache"] is False

        # History: scoped to the selection, per-value provenance from the
        # exact local-pool membership (Tm4 resolves in both pools).
        assert hs.recent() == ["Tm4"]
        assert hs.datasets_of("Tm4") == [
            "hemibrain:v1.2.1", "male-cns:v1.0"]

    def test_all_run_sends_none_and_records_unscoped(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        captured = _mock_output_panel_run(monkeypatch)
        client = _build_tab("/nbfl-run-all")
        selector = _dataset_selector(client)
        selector.value = [_ALL_DATASETS]
        # A pattern chip resolves in no local pool, so with '(all)' it must
        # stay unscoped (visible in every dataset's history list).  A
        # numeric chip, in contrast, resolves through the real bundled
        # bodyId pools and carries exactly those datasets.
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["PPL.*"])
        _click_run(client, "Find Driver Lines")

        params = captured[0]["method_params"]
        assert params["dataset"] is None

        assert hs.recent() == ["PPL.*"]
        assert hs.datasets_of("PPL.*") == []

    def test_contains_mode_records_the_chip_not_the_pattern(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        """Match by = Contains sends `.*aMe12.*` to the backend; history must
        keep the chip the user typed, because a history chip is re-inserted
        verbatim (NB-UI-07)."""
        captured = _mock_output_panel_run(monkeypatch)
        pools = {"male-cns:v1.0": {"type": [("aMe12", "type")]}}
        monkeypatch.setattr(ts, "get_dataset_pools", lambda ds: pools.get(str(ds), {}))

        client = _build_tab("/nbfl-run-contains-mode")
        _dataset_selector(client).value = ["male-cns:v1.0"]
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["aMe12"])
        match_by = next(
            element for element in client.elements.values()
            if type(element).__name__ == "Select"
            and element._props.get("label") == "Match by"
        )
        match_by.set_value("contains")
        _click_run(client, "Find Driver Lines")

        # The pattern still reaches the backend...
        assert captured[0]["method_params"]["queries"] == [".*aMe12.*"]
        # ...while history keeps the chip, with its resolved dataset badge.
        assert hs.recent() == ["aMe12"]
        assert hs.datasets_of("aMe12") == ["male-cns:v1.0"]

    def test_expansion_toggle_off_routes_to_the_plain_tool(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        captured = _mock_output_panel_run(monkeypatch)
        client = _build_tab("/nbfl-run-plain")
        toggle = next(
            element for element in client.elements.values()
            if getattr(element, "_props", {}).get("id") == "checkbox-nb-expand-names"
        )
        toggle.value = False
        selector = _dataset_selector(client)
        selector.value = ["hemibrain:v1.2.1"]
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["Tm4"])
        _click_run(client, "Find Driver Lines")

        run_info = captured[0]
        assert run_info["tool_name"] == "nb_find_lines"
        assert "expand_names" not in run_info["method_params"]
        assert "coverage_datasets" not in run_info["method_params"]

    def test_compact_output_detail_flips_the_flags(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        captured = _mock_output_panel_run(monkeypatch)
        client = _build_tab("/nbfl-run-compact")
        detail = next(
            element for element in client.elements.values()
            if type(element).__name__ == "Toggle"
        )
        detail.value = "compact"
        selector = _dataset_selector(client)
        selector.value = ["hemibrain:v1.2.1"]
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["Tm4"])
        _click_run(client, "Find Driver Lines")

        params = captured[0]["method_params"]
        assert params["keep_per_match_csv"] is False
        assert params["cleanup_source_images"] is True


def test_settings_default_nb_use_cache_off_by_default():
    from ui.config import DEFAULTS, DEFAULT_SETTING_SPECS

    assert DEFAULTS["nb_use_cache"] is False
    spec = DEFAULT_SETTING_SPECS["nb_use_cache"]
    assert spec["kind"] == "bool"
    assert "NeuronBridge" in spec["label"]


# ---------------------------------------------------------------------------
# pre-run coverage notices (NB-UI-01): an expanded run must say what it skips
# ---------------------------------------------------------------------------

class TestCoverageNotices:
    @staticmethod
    def _snapshot(payload):
        return nbc.CoverageSnapshot.from_dict({
            "nb_version": "v3_10_0",
            "created_at": "2026-09-15T00:00:00+00:00",
            "datasets": payload,
        })

    def _mixed(self):
        return self._snapshot({
            "male-cns:v1.0": {
                "status": "exact",
                "hosted_version": "male-cns:v1.0",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
            "banc_v888": {
                "status": "unavailable",
                "evidence": ["404"],
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
            "mushroombody": {
                "status": "unknown",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
        })

    def test_expanded_run_says_what_will_be_skipped(self):
        from ui.tabs.nb_find_lines import coverage_notices

        notices = coverage_notices(
            ["male-cns:v1.0", "banc_v888", "mushroombody"], self._mixed(),
            expand=True)

        assert len(notices) == 1
        notice = notices[0]
        assert "will be skipped" in notice
        assert "banc_v888" in notice and "not hosted" in notice
        assert "mushroombody" in notice and "unverified" in notice
        assert "male-cns:v1.0" not in notice

    def test_ordinary_run_keeps_the_searching_anyway_text(self):
        from ui.tabs.nb_find_lines import coverage_notices

        notices = coverage_notices(
            ["male-cns:v1.0", "banc_v888", "mushroombody"], self._mixed(),
            expand=False)

        joined = "\n".join(notices)
        assert "searching it anyway" in joined
        assert "will be skipped" not in joined

    def test_nothing_to_report_when_every_dataset_is_covered(self):
        from ui.tabs.nb_find_lines import coverage_notices

        snapshot = self._snapshot({
            "male-cns:v1.0": {
                "status": "exact",
                "hosted_version": "male-cns:v1.0",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
        })
        assert coverage_notices(["male-cns:v1.0"], snapshot, expand=True) == []

    def test_all_unverified_scope_stays_silent(self):
        from ui.tabs.nb_find_lines import coverage_notices

        snapshot = self._snapshot({
            "mushroombody": {
                "status": "unknown",
                "checked_at": "2026-09-15T00:00:00+00:00",
            },
        })
        # Nothing is covered, so the run takes the ordinary path: the
        # dataset is attempted, not skipped.
        assert coverage_notices(["mushroombody"], snapshot, expand=True) == []

    def test_missing_snapshot_notifies_nothing(self):
        from ui.tabs.nb_find_lines import coverage_notices

        assert coverage_notices(["male-cns:v1.0"], None, expand=True) == []


class TestCoverageRefreshLatch:
    """The refresh latch records a successful probe, not an attempt
    (NB-UI-10)."""

    @pytest.fixture(autouse=True)
    def _reset_latch(self, monkeypatch):
        from ui.tabs import nb_find_lines as tab

        monkeypatch.setattr(tab, "_COVERAGE_REFRESH_STARTED", False)
        monkeypatch.setattr(tab, "_COVERAGE_REFRESH_COOLDOWN_UNTIL", 0.0)
        return tab

    def test_offline_refresh_is_retried_after_the_cooldown(self, _reset_latch):
        tab = _reset_latch
        assert tab.coverage_refresh_allowed(now=1000.0)

        # The offline shape: refresh() returns quietly with nb_version=None.
        offline = nbc.CoverageSnapshot.from_dict({
            "nb_version": None,
            "created_at": None,
            "datasets": {"male-cns:v1.0": {"status": "unknown"}},
        })
        assert tab.coverage_probed(offline) is False
        tab.note_coverage_refresh_outcome(tab.coverage_probed(offline), now=1000.0)

        assert not tab.coverage_refresh_allowed(now=1000.0)
        assert not tab.coverage_refresh_allowed(now=1059.0)
        assert tab.coverage_refresh_allowed(now=1060.0)

    def test_probed_refresh_latches_for_the_process(self, _reset_latch):
        tab = _reset_latch
        probed = nbc.CoverageSnapshot.from_dict({
            "nb_version": "v3_10_0",
            "created_at": "2026-09-15T00:00:00+00:00",
            "datasets": {"male-cns:v1.0": {"status": "exact"}},
        })
        assert tab.coverage_probed(probed) is True
        tab.note_coverage_refresh_outcome(tab.coverage_probed(probed), now=1000.0)

        assert not tab.coverage_refresh_allowed(now=1000.0)
        assert not tab.coverage_refresh_allowed(now=10_000_000.0)

    def test_crashed_worker_counts_as_a_failed_attempt(self, _reset_latch):
        tab = _reset_latch
        assert tab.coverage_probed(False) is False
        tab.note_coverage_refresh_outcome(tab.coverage_probed(False), now=500.0)
        assert not tab.coverage_refresh_allowed(now=500.0)
        assert tab.coverage_refresh_allowed(now=560.0)

    # -- the wiring, not just the helpers: the WORKER records the outcome --

    @staticmethod
    def _build_and_wait_for_worker(monkeypatch, url, refresh):
        """Build the tab with ``refresh`` stubbed; return ``(tab, event)``
        with ``event`` set once the worker thread has recorded its outcome."""
        from ui.tabs import nb_find_lines as tab

        recorded = threading.Event()
        real_note = tab.note_coverage_refresh_outcome

        def _spy(probed, now=None):
            real_note(probed, now)
            recorded.set()

        monkeypatch.setattr(nbc, "refresh", refresh)
        monkeypatch.setattr(tab, "note_coverage_refresh_outcome", _spy)
        _build_tab(url)
        return tab, recorded

    def test_unprobed_worker_releases_the_latch_without_a_poll(
        self, _reset_latch, isolated_history, coverage_isolated, monkeypatch
    ):
        """The real offline shape is a snapshot with ``nb_version=None``. The
        poll used to treat only ``False`` and an exhausted budget as
        finished, so this result kept it ticking for the whole 120 s budget
        — and a page closed before that left the latch set for the rest of
        the process."""
        offline = nbc.CoverageSnapshot.from_dict({
            "nb_version": None,
            "created_at": None,
            "datasets": {
                dataset: {"status": "unknown"} for dataset in DATASETS},
        })
        tab, recorded = self._build_and_wait_for_worker(
            monkeypatch, "/nbfl-latch-unprobed-worker",
            lambda datasets, **kwargs: offline)

        assert recorded.wait(10.0), "the worker never recorded an outcome"
        assert tab._COVERAGE_REFRESH_STARTED is False
        assert not tab.coverage_refresh_allowed()  # inside the cooldown
        assert tab.coverage_refresh_allowed(now=time.monotonic() + 61.0)

    def test_crashed_worker_releases_the_latch_without_a_poll(
        self, _reset_latch, isolated_history, coverage_isolated, monkeypatch
    ):
        def _unreachable(datasets, **kwargs):
            raise ConnectionError("simulated unreachable NeuronBridge")

        tab, recorded = self._build_and_wait_for_worker(
            monkeypatch, "/nbfl-latch-crashed-worker", _unreachable)

        assert recorded.wait(10.0), "the worker never recorded an outcome"
        assert tab._COVERAGE_REFRESH_STARTED is False
        assert tab.coverage_refresh_allowed(now=time.monotonic() + 61.0)

    def test_probed_worker_latches_without_a_poll(
        self, _reset_latch, isolated_history, coverage_isolated, monkeypatch
    ):
        probed = nbc.CoverageSnapshot.from_dict({
            "nb_version": "v3_10_0",
            "created_at": "2026-09-15T00:00:00+00:00",
            "datasets": {
                "male-cns:v1.0": {
                    "status": "exact",
                    "hosted_version": "male-cns:v1.0",
                    "checked_at": "2026-09-15T00:00:00+00:00",
                },
            },
        })
        tab, recorded = self._build_and_wait_for_worker(
            monkeypatch, "/nbfl-latch-probed-worker",
            lambda datasets, **kwargs: probed)

        assert recorded.wait(10.0), "the worker never recorded an outcome"
        assert tab._COVERAGE_REFRESH_STARTED is True
        assert tab._COVERAGE_REFRESH_COOLDOWN_UNTIL == 0.0
        assert not tab.coverage_refresh_allowed(now=time.monotonic() + 10 ** 6)

    def test_fallback_import_returns_the_module(self, monkeypatch):
        """The old fallback imported a non-existent attribute `coverage`."""
        import sys

        from ui.tabs import nb_find_lines as tab

        monkeypatch.setitem(sys.modules, "src.neuronbridge_coverage", None)
        coverage = tab._coverage_module()
        assert hasattr(coverage, "load_snapshot")
        assert hasattr(coverage, "STATUS_UNKNOWN")


# ---------------------------------------------------------------------------
# Image Download is two sources, not a master switch (NB-UI-08), and the
# format list has to contain what its hint promises (NB-UI-09)
# ---------------------------------------------------------------------------

def _labelled_controls(client):
    controls = {}
    for element in client.elements.values():
        props = getattr(element, "_props", {})
        label = props.get("label")
        if label:
            controls.setdefault(label, element)
        text = getattr(element, "text", None)
        if isinstance(text, str) and text:
            controls.setdefault(text, element)
    return controls


class TestImageDownloadSources:
    def test_first_source_is_labelled_from_neuronbridge(
        self, isolated_history, coverage_isolated
    ):
        controls = _labelled_controls(_build_tab("/nbfl-image-sources"))
        assert "From NeuronBridge" in controls
        assert "From FlyLight" in controls
        # The old label claimed to be the master switch for all images.
        assert "Download Images" not in controls
        assert controls["From NeuronBridge"].value is False
        assert controls["From FlyLight"].value is True

    def test_summaries_are_disabled_when_no_source_is_checked(
        self, isolated_history, coverage_isolated
    ):
        controls = _labelled_controls(_build_tab("/nbfl-image-summaries"))
        pdf = controls["PDF Summary"]
        pptx = controls["PPTX Summary"]
        assert pdf.enabled and pptx.enabled  # From FlyLight is on by default

        controls["From FlyLight"].set_value(False)
        assert not pdf.enabled and not pptx.enabled

        controls["From NeuronBridge"].set_value(True)
        assert pdf.enabled and pptx.enabled

    def test_image_formats_offer_every_format_the_hint_promises(
        self, isolated_history, coverage_isolated
    ):
        from src.flylight_downloader import FILE_FORMATS

        controls = _labelled_controls(_build_tab("/nbfl-image-formats"))
        formats = controls["Image Formats"]
        # G2: the list is the downloader's own vocabulary, not a second copy.
        assert list(formats.options) == [
            key for key in FILE_FORMATS if key != "all"]
        assert list(formats.value) == ["png", "jpg"]

    def test_selected_formats_and_default_source_reach_the_run(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        captured = _mock_output_panel_run(monkeypatch)
        client = _build_tab("/nbfl-image-formats-payload")
        controls = _labelled_controls(client)
        controls["Image Formats"].set_value(["h5j", "json"])
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["Tm4"])
        _click_run(client, "Find Driver Lines")

        params = captured[0]["method_params"]
        assert params["image_formats"] == ["h5j", "json"]
        # NB-UI-08: renaming the control changed no run behaviour — the
        # untouched default is still a FlyLight download.
        assert params["download_images"] == "flylight"

    def test_no_source_records_no_summary_request(
        self, isolated_history, coverage_isolated, monkeypatch
    ):
        """Both sources off: nothing downloads, so the run must not record a
        summary that its (still checked, but disabled) checkbox appears to
        ask for — the summaries are built from downloaded images."""
        captured = _mock_output_panel_run(monkeypatch)
        client = _build_tab("/nbfl-no-source-payload")
        controls = _labelled_controls(client)
        controls["From FlyLight"].set_value(False)
        assert controls["PDF Summary"].value is True  # checked, yet disabled
        _chip_input(client, "EM Neurons (bodyId, type, or instance)").add_values(
            ["Tm4"])
        _click_run(client, "Find Driver Lines")

        params = captured[0]["method_params"]
        assert params["download_images"] is None
        assert params["summary_format"] is None
        assert params["download_img_for_top_n_lines"] is None
