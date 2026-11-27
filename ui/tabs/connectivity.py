"""Connectivity Tab - Homolog finding and connectivity profile comparison.

Two sub-tabs share this page:
- Find Homolog: homolog-style connectivity search (Target = Source gives the
  intra-dataset similar-neuron search), with an optional morphological
  qualification (cross- and intra-dataset alike) of the visualized top
  matches.
- Comparison: profile existing neurons within and across datasets.
"""

from nicegui import ui

from ..config import (
    SIMILARITY_METRICS,
    get_tab_output_dir,
    get_user_default,
)
from ..components.common import (
    apply_filter_mode,
    checkbox_input,
    dataset_multi_selector,
    dataset_selector,
    dir_input,
    neuron_list_input,
    number_input,
    param_grid,
    section_header,
    select_input,
    tool_page,
)
from ..components.mapping_editor import custom_grouping_block
from ..components.output_panel import OutputPanel
from ..components.skeleton_visualization_settings import skeleton_visualization_settings
from ..runner import ScriptRunner
from ..type_suggestions import dataset_suggestions, datasets_suggestions


def _resolve_comparison_output_dir(value):
    """Resolve the path selected in the Comparison sub-tab before a run starts."""
    selected = str(value or "").strip()
    return selected or str(get_tab_output_dir("connectivity_profiling")).strip()


def create_connectivity_tab():
    # One runner per output panel: a shared runner would let a second run
    # clobber the first run's process handle (cancel would kill the wrong
    # process and orphan the other).
    similar_runner = ScriptRunner()
    comparison_runner = ScriptRunner()
    similar_output = OutputPanel(
        "Similarity Output", state_key="connectivity_similar"
    )
    comparison_output = OutputPanel(
        "Comparison Output", state_key="connectivity_comparison"
    )
    source_dataset = None
    datasets_select = None

    def _similar_suggest(text):
        dataset_name = source_dataset.value if source_dataset is not None else ""
        return dataset_suggestions(text, dataset_name, limit=None)

    def _comparison_suggest(text):
        selected = datasets_select.value if datasets_select is not None else []
        return datasets_suggestions(text, selected, limit=None)

    form_col, results_col = tool_page(
        "Connectivity",
        "Find homologs by connectivity profile and compare profiles "
        "within and across datasets.",
        icon="analytics",
        doc="connectivity.md",
    )

    with form_col:
        # Sub-tab switch: Find Homolog vs Comparison
        mode_value = {"value": "Find Homolog"}
        with ui.row().classes(
            "w-full items-center justify-between gap-8 px-2"
        ):
            similar_mode_button = ui.button("Find Homolog").props(
                "outline no-caps"
            ).classes("w-5/12")
            comparison_mode_button = ui.button("Comparison").props(
                "outline no-caps"
            ).classes("w-5/12")
            for button in (similar_mode_button, comparison_mode_button):
                button.style(
                    "min-height: 3.5rem; font-size: 1.1rem; "
                    "font-weight: 700;"
                )

        # ================= Find Homolog panel (homolog search) =================
        with ui.column().classes("w-full gap-1") as similar_panel:
            with ui.card().classes("w-full drocat-card").props(
                'id="card-connectivity-similar-datasets"'
            ):
                section_header("Datasets", "storage")
                with param_grid(2):
                    source_dataset = dataset_selector(
                        label="Source Dataset",
                        hint="Dataset where the source neuron lives.",
                        group_recommended=True,
                    )
                    target_dataset = dataset_selector(
                        label="Target Dataset",
                        default=get_user_default("default_target_dataset"),
                        hint="Dataset to search in. Set Target = Source for a "
                             "within-dataset (intra-dataset) similar-neuron "
                             "search.",
                        group_recommended=True,
                    )
                output_dir = dir_input(scope="find_homologs")

            with ui.card().classes("w-full drocat-card").props(
                'id="card-connectivity-similar-neurons"'
            ):
                section_header("Source Neuron", "search")
                source_input = neuron_list_input(
                    label="Source Neuron(s) (type or bodyId)",
                    show_filter=False,
                    show_upload=True,
                    suggestions=_similar_suggest,
                    available_neurons=lambda: source_dataset.value
                    if source_dataset is not None else "",
                    hint="Enter one or more neuron types, bodyIds, or "
                         "higher-category labels (e.g. cell class). All inputs "
                         "are expanded per type and aggregated into one grouped "
                         "output folder.",
                ).classes("drocat-fixed-neuron-input")

            with ui.card().classes("w-full drocat-card"):
                section_header("Search Parameters", "tune")
                with param_grid(3):
                    top_n = number_input("Top N Candidates", get_user_default("top_n"), 5, 100, hint="Number of top candidates to return.")
                    top_k = number_input("Top K Partners", get_user_default("top_k"), 5, 50, hint="Top K partners per direction for profile construction.")
                    top_m = number_input("Min Types (M)", get_user_default("top_m"), 3, 20, hint="Minimum unique partner types in profile.")
                with param_grid(2):
                    similarity_metric = select_input(
                        "Sort By", SIMILARITY_METRICS, get_user_default("similarity_metric"),
                        hint="Metric used ONLY for ordering the candidate list (top-N cut). "
                             "Selectable: jaccard (default, conservative — bounded [0,1], "
                             "never degenerate), rank_union, cosine. Every metric is still "
                             "computed by the backend; rank_corr is hidden because it is "
                             "unreliable at bodyId level (see BENCHMARK_RESULTS.md §6c).",
                    )
                with ui.row().classes("gap-4"):
                    use_fast = checkbox_input("Fast Search", get_user_default("fast_search"), hint="Use adjacency expansion for faster candidate discovery.")
                    vector_prefilter = checkbox_input("Vector Pre-filtering", get_user_default("vector_prefilter"), hint="Pre-filter candidates using vector cosine similarity.")
                    expand_2hop = checkbox_input(
                        "Include Untyped Partners",
                        get_user_default("expand_2hop"),
                        hint="Include partners without type annotations; "
                             "the profiler's 2-hop typed expansion is "
                             "applied separately and is on by default.")
                with param_grid(3):
                    min_synapse_threshold = number_input(
                        "Min Synapse Threshold", get_user_default("min_synapse_num"), 1, 100,
                        hint="Minimum synapse count for a connection to enter a profile.",
                    )
                    use_cache = checkbox_input(
                        "Use Cache", get_user_default("use_cache"),
                        hint="Cache profiles and connections locally for faster repeat searches.",
                    )
                    use_auto_type_mapping = checkbox_input(
                        "Auto Type Mapping", get_user_default("auto_type_mapping"),
                        hint="Resolve partner type names across datasets via the shared "
                             "resolver (licensed renames map, conflicts fail closed, "
                             "unmapped fall back to raw).",
                    )
                with ui.row().classes("w-full items-center gap-4"):
                    visualize = checkbox_input(
                        "Visualize Candidates",
                        True,
                        hint="Generate 3D skeleton visualizations of the top matches.",
                    )
                visualization_settings = skeleton_visualization_settings(
                    default_top_n=5,
                    top_n_label="Visualize Top N Candidates",
                    top_n_hint="Number of top candidates to render as 3D skeletons.",
                    default_visualize_by="type",
                    show_high_quality_warning=True,
                    # Similar searches render many candidates at once; do
                    # not pop the figure open unless the user asks for it.
                    default_show_fig=False,
                    dataset_provider=lambda: [
                        source_dataset.value,
                        target_dataset.value,
                    ],
                    dataset_watchers=[source_dataset, target_dataset],
                    card_id="card-connectivity-advanced-viz",
                )
                saveas = ui.input(
                    label="Save Folder Name (optional)",
                    placeholder="e.g., aMe12_similar",
                ).classes("w-full drocat-input").tooltip(
                    "Custom output folder name. Leave empty for the unified auto name "
                    "(homologs_<source_ds>_to_<target_ds>_<query>_<timestamp>)."
                )
                full_cache = checkbox_input(
                    "Pre-build Full Dataset Cache", False,
                    hint="Fetch connections for EVERY uncached neuron before searching. "
                         "Very slow on first use (can take hours); leave off to fetch only "
                         "the connections the search needs.",
                )

                # --- Morph qualification (cross-dataset; plan-morph-
                #     qualification-find-homolog.md). Off by default; applies
                #     to the visualized top-N only. ---
                morph_qualify = checkbox_input(
                    "Morph Qualification", False,
                    hint="Score the visualized top-N candidates against the "
                         "transformed query (production vector_v2, no NBLAST) "
                         "and gate them by a per-query null bar — the p95 of "
                         "200 seeded random target neurons. Candidates below "
                         "the bar are excluded from the 3D scene; the results "
                         "tables keep every row and gain morph columns. "
                         "Requires Visualize Candidates on and a supported "
                         "target (FAFB / male-cns / BANC); works for "
                         "cross-dataset and same-dataset (intra) runs alike.",
                )
                with ui.row().classes("w-full items-center gap-4"):
                    ui.label("Qualification mode") \
                        .classes("text-caption drocat-muted")
                    morph_mode = ui.select(
                        {'null': 'Null bar (per-query null p95 + offset)',
                         'mapping_ref':
                             'Mapping-referenced floor (floors v3)'},
                        value='null', with_input=False,
                    ).classes("w-72").tooltip(
                        "Mapping-referenced floors need a cross-dataset "
                        "pair (mapper branch pools); disabled when "
                        "Target = Source — the null bar applies.")
                with ui.row().classes("w-full items-center gap-4"):
                    ui.label("Null percentile level") \
                        .classes("text-caption drocat-muted")
                    morph_level = ui.select(
                        {95: 'p95 (default)', 90: 'p90', 75: 'p75',
                         99: 'p99'}, value=95, with_input=False,
                    ).classes("w-40")
                with ui.row().classes("w-full items-center gap-4"):
                    ui.label("Qualification bar offset above the null bar") \
                        .classes("text-caption drocat-muted")
                    morph_bar_offset = ui.slider(
                        min=0.0, max=0.2, step=0.01, value=0.0
                    ).props("label-always").classes("w-48")
                    morph_bar_offset_value = ui.label("0.00 (bar = null p95)")

                    def _sync_offset_label(_e=None):
                        off = float(morph_bar_offset.value or 0)
                        if str(morph_mode.value or 'null') == 'mapping_ref':
                            morph_bar_offset_value.set_text(
                                f"{off:.2f} (bar = pool baseline - offset)")
                        else:
                            lvl = int(morph_level.value or 95)
                            morph_bar_offset_value.set_text(
                                f"{off:.2f} (bar = null p{lvl})")

                    morph_bar_offset.on_value_change(_sync_offset_label)
                    morph_level.on_value_change(_sync_offset_label)
                    morph_mode.on_value_change(_sync_offset_label)
                    _sync_offset_label()
                morph_scope_warning = ui.label("").classes(
                    "text-caption text-amber-8").set_visibility(False)

                def _morph_option_guard(_e=None):
                    src = str(source_dataset.value or "")
                    tgt = str(target_dataset.value or "")
                    allowed = any(k in tgt.lower() for k in (
                        "fafb", "flywire", "banc", "male-cns", "malecns"))
                    cross = bool(src) and bool(tgt) and src != tgt
                    # Same-dataset (intra) runs qualify too — the identity
                    # chain; only the target family is restricted.
                    # mapping_ref needs a cross-dataset pair (mapper branch
                    # pools), so it greys out when Target = Source — and its
                    # value resets, so a greyed-out mapping_ref never reaches
                    # the run record as this run's mode.
                    morph_qualify.set_enabled(allowed)
                    morph_mode.set_enabled(allowed and cross)
                    if allowed and not cross and morph_mode.value == "mapping_ref":
                        morph_mode.value = "null"
                    if tgt and not allowed:
                        morph_scope_warning.set_text(
                            "Morph qualification supports FAFB, "
                            "male-cns and BANC targets only.")
                        morph_scope_warning.set_visibility(True)
                    else:
                        morph_scope_warning.set_visibility(False)

                source_dataset.on_value_change(_morph_option_guard)
                target_dataset.on_value_change(_morph_option_guard)
                _morph_option_guard()

        # ================= Comparison panel (profile comparison) =================
        with ui.column().classes("w-full gap-1") as comparison_panel:
            with ui.card().classes("w-full drocat-card").props(
                'id="card-connectivity-comparison-datasets"'
            ):
                section_header("Datasets", "storage")
                datasets_select = dataset_multi_selector(
                    label="Datasets to compare (select one or more)",
                    group_recommended=True,
                    hint="Select one or more datasets. One dataset with multiple thresholds "
                         "is also supported. Two or more datasets profile the same query in "
                         "each dataset (names mapped per dataset) and add within-dataset "
                         "(intra) plus across-dataset (inter, same neuron) comparisons. "
                         "The inter-dataset overview puts all queried neurons in rows and "
                         "dataset pairs in columns.",
                )
                comparison_output_dir = dir_input(scope="connectivity_profiling")

            with ui.card().classes("w-full drocat-card").props(
                'id="card-connectivity-comparison-neurons"'
            ):
                section_header("Query Neurons", "search")
                query_input = neuron_list_input(
                    label="Neurons to Compare",
                    placeholder="Type or upload CSV/TSV/Excel (e.g., aMe12, aMe10, aMe9)",
                    hint="Enter neuron types, bodyIds, or patterns (e.g. "
                         "aMe.*); one entry is enough — a single type still "
                         "compares its own neurons. Upload CSV/TSV/Excel for "
                         "large lists.",
                    suggestions=_comparison_suggest,
                    available_neurons=lambda: list(datasets_select.value or [])
                    if datasets_select is not None else [],
                    expands_group_labels=True,
                ).props('id=field-connectivity-comparison-query').classes(
                    "drocat-fixed-neuron-input")

            with ui.card().classes("w-full drocat-card"):
                section_header("Profile Construction", "build")
                with param_grid(3):
                    top_k_cmp = number_input(
                        "Top K Partners", get_user_default("top_k"), 5, 50,
                        hint="Number of top synaptic partners per direction to include in the profile.",
                    )
                    top_m_cmp = number_input(
                        "Min Unique Types (M)", get_user_default("top_m"), 3, 20,
                        hint="Minimum unique partner types. If top_k yields fewer, K is expanded.",
                    )
                    aggregation_level = select_input(
                        "Aggregation Level", ["type", "bodyid", "custom group"], "type",
                        hint="'type': each matched neuron type is one row — patterns like "
                             "'aMe.*' or name-filter inputs expand into their independent "
                             "types. 'bodyid': every individual neuron is one row, and the "
                             "matrices are filed under bodyid_level/ (with the per-type "
                             "average folded from them). "
                             "'custom group': rows come from the custom grouping card below.",
                    ).props('id=select-aggregation')

                # Custom grouping via the inline LabelMapper-format board:
                # rows at the 'custom group' level, tier-0 user labels in
                # type/bodyid modes.  The card is ALWAYS visible — it is the
                # only affordance for custom grouping / label mapping, and
                # hiding it until a mode/preset made the feature effectively
                # undiscoverable.
                custom_group_box = ui.card().classes("w-full drocat-card").props('id=card-custom-group')
                with custom_group_box:
                    section_header("Custom Groups (LabelMapper)", "group_work")
                    mapping_select, _grouper_card, resolve_grouping = custom_grouping_block(
                        label="Custom Grouping Preset",
                        hint="Groups from the history menu or defined inline for this query. "
                             "Each source-side group becomes one row of the comparison "
                             "matrix.",
                        tab_key="profiling",
                        datasets_provider=lambda: list(datasets_select.value or []),
                        watch_elements=[datasets_select],
                        query_inputs={"query": query_input},
                    )
                    ui.label(
                        "Groups are read from the grouping board's source mapping. "
                        "'Custom group' makes each label one comparison row (the neuron "
                        "query above is disabled). In 'type'/'bodyid' modes the labels act "
                        "as user labels: query chips naming a label resolve to its members "
                        "per dataset, and label identities are never re-resolved."
                    ).classes("text-caption drocat-muted")
                    group_partners_cmp = checkbox_input(
                        "Apply Groups to Partner Keys", False,
                        hint="Collapse the partner side of every profile through these "
                             "groups (weights summed per label) so the similarity is "
                             "computed over the group feature space instead of raw type "
                             "names. It folds the type-level partner keys at whatever "
                             "aggregation level the run ends up on — attaching a preset "
                             "forces the custom group level — while bodyId-level "
                             "matrices keep raw keys.",
                    )

                # --- Advanced Settings (kept at the bottom, in its own card) ---
                with ui.card().classes("w-full drocat-card").props(
                    'id="card-connectivity-advanced"'
                ):
                    with ui.expansion(
                        "Advanced Settings", icon="settings_suggest",
                    ).classes("w-full drocat-section-expansion"):
                        with ui.row().classes("gap-4"):
                            analyze_upstream = checkbox_input("Upstream", True, hint="Include presynaptic (input) partners in profile.")
                            analyze_downstream = checkbox_input("Downstream", True, hint="Include postsynaptic (output) partners in profile.")

                        ui.separator()
                        ui.label(
                            "All six similarity matrices are generated: overall, Jaccard, "
                            "weighted Jaccard, cosine, rank correlation, and rank-correlation "
                            "union (same metric set as the Find Homolog sub-tab). Overall "
                            "combines upstream and downstream connectivity."
                        ).classes("text-caption drocat-muted")
                        cluster_heatmap = checkbox_input(
                            "Generate Heatmaps", True,
                            hint="Create VisPath heatmaps for editing and Plotly heatmaps in the report.",
                        )
                        with param_grid(3):
                            min_synapse_threshold_cmp = number_input(
                                "Min Synapse Threshold", get_user_default("min_synapse_num"), 1, 100,
                                hint="Minimum synapse count for a connection to enter the profile.",
                            )
                            use_cache_cmp = checkbox_input(
                                "Use Cache", get_user_default("use_cache"),
                                hint="Cache profiles and connections locally for faster repeat comparisons "
                                     "(same setting as the Find Homolog panel above).",
                            )
                            skip_bodyid_level = select_input(
                                "BodyId-Level Computation", ["auto", "skip", "compute"], "auto",
                                hint="'auto': skip bodyId matrices only when >1000 bodyIds. "
                                     "'skip': type-level matrices only. 'compute': always include "
                                     "bodyId and type-average-bodyId matrices. A run left with a "
                                     "single comparison row keeps the bodyId pass whatever this "
                                     "says while it stays under the 1000-bodyId budget — its "
                                     "pooled cell is that row compared with itself.",
                            )
                        with ui.row().classes("gap-4"):
                            show_figures = checkbox_input(
                                "Show Figures", False,
                                hint="Open generated heatmaps in the browser.",
                            )
                        full_cache_cmp = checkbox_input(
                            "Pre-build Full Dataset Cache", False,
                            hint="Fetch connections for EVERY uncached neuron before comparing. "
                                 "Very slow on first use (can take hours); leave off to use the "
                                 "connections already cached.",
                        )

                def _sync_custom_group_state(e=None):
                    is_custom = str(
                        (e.value if e is not None else aggregation_level.value)
                        or "") == "custom group"
                    # Custom rows come from the grouping board; leaving the
                    # query box live would suggest its chips feed the matrix,
                    # and the board drops its "Add to Query" action for a
                    # disabled input.  The card itself is always visible.
                    query_input.set_input_enabled(not is_custom)

                _sync_custom_group_state()
                aggregation_level.on_value_change(_sync_custom_group_state)

    with results_col:
        with ui.column().classes("w-full gap-1") as similar_output_container:
            similar_output.create(run_label="Find Homologs", run_icon="play_arrow")
        with ui.column().classes("w-full gap-1") as comparison_output_container:
            comparison_output.create(run_label="Run Comparison", run_icon="play_arrow")

    def sync_mode():
        is_similar = mode_value["value"] == "Find Homolog"
        similar_panel.set_visibility(is_similar)
        comparison_panel.set_visibility(not is_similar)
        similar_output_container.set_visibility(is_similar)
        comparison_output_container.set_visibility(not is_similar)
        similar_mode_button.props(
            "color=primary" if is_similar else "color=grey-7"
        )
        comparison_mode_button.props(
            "color=grey-7" if is_similar else "color=primary"
        )

    def set_mode(value: str):
        mode_value["value"] = value
        sync_mode()

    similar_mode_button.on_click(lambda _event: set_mode("Find Homolog"))
    comparison_mode_button.on_click(lambda _event: set_mode("Comparison"))

    async def run_similar():
        source_vals = source_input.get_value()[1]
        sources = []
        seen = set()
        for value in source_vals or []:
            text = str(value).strip()
            if not text or text in seen:
                continue
            seen.add(text)
            sources.append(value)
        if not sources:
            ui.notify("Please enter at least one source neuron", type="warning")
            return

        similar_output.clear()
        similar_output.set_running(True)
        visualization_values = visualization_settings.values()
        if visualize.value:
            visualization_settings.warn_empty_custom_palettes()

        # Morph qualification is defined on the visualized set: without
        # visualization there is nothing to qualify (the plan's guard).
        morph_qualify_on = bool(morph_qualify.value)
        if morph_qualify_on and not visualize.value:
            ui.notify(
                "Morph qualification requires 'Visualize Candidates'; "
                "running without it.", type="warning")
            morph_qualify_on = False

        # Single combined run: pass the full list of source neurons so the
        # backend resolves each into its real types (coarse labels / other
        # string-column queries expand per type) and writes one output folder
        # grouped by query type.
        constructor_params = {
            "source": sources,
            "source_dataset": source_dataset.value,
            "target_dataset": target_dataset.value,
            "output_dir": output_dir.value,
            "top_n": int(top_n.value),
            "top_k": int(top_k.value),
            "top_m": int(top_m.value),
            "similarity_metric": similarity_metric.value,
            "vector_prefiltering": vector_prefilter.value,
            "include_untyped_partners": expand_2hop.value,
            "visualize_skeleton": visualize.value,
            "visualize_top_n": (
                visualization_values["visualize_top_n"]
                if visualize.value else 0
            ),
            "visualization_settings": visualization_values,
            "min_synapse_threshold": int(min_synapse_threshold.value),
            "use_cache": use_cache.value,
            "saveas": saveas.value.strip() or "",
            "use_auto_type_mapping": use_auto_type_mapping.value,
            "ensure_cache_complete": full_cache.value,
        }
        method_params = {
            "use_fast": use_fast.value,
            "morph_qualify": morph_qualify_on,
            "morph_bar_offset": float(morph_bar_offset.value or 0.0),
            "morph_mode": str(morph_mode.value or "null"),
            "morph_level": int(morph_level.value or 95),
        }

        try:
            result = await similar_output.run(
                similar_runner, "find_homologs", constructor_params,
                "find_homologs_multi", method_params=method_params,
                output_dir=output_dir.value,
            )
            if result.get("cancelled"):
                similar_output.set_status("Cancelled", "red")
                return
            succeeded = result.get("returncode") == 0
            similar_output.set_status(
                "Completed" if succeeded else "Failed",
                "green" if succeeded else "red",
            )
            if succeeded:
                from ..history_store import record as _record_history
                _record_history(
                    [str(s) for s in sources],
                    datasets=[source_dataset.value]
                    if source_dataset.value else [],
                )
            files = result.get("files", [])
            if files:
                similar_output.show_files(
                    list(files),
                    result.get("output_folder") or output_dir.value,
                )
        finally:
            similar_output.set_running(False)

    async def run_comparison():
        is_custom_group = aggregation_level.value == "custom group"
        mode, neurons = query_input.get_value()
        query = apply_filter_mode(neurons, mode)
        # Custom rows come from the grouping board, so an empty query box is
        # not a missing input — requiring one would make a disabled box
        # unrunnable.
        if not query and not is_custom_group:
            ui.notify("Please enter at least one neuron, type, or pattern",
                      type="warning")
            return

        selected_datasets = list(datasets_select.value or [])
        if not selected_datasets:
            ui.notify("Please select at least one dataset", type="warning")
            return

        skip_bodyid_param = {
            "auto": "auto",
            "skip": True,
            "compute": False,
        }.get(skip_bodyid_level.value, "auto")

        # Resolve the mapping (preset or inline) in EVERY aggregation mode:
        # 'custom group' rows come from it, and in type/bodyid modes it acts
        # as the tier-0 user-label mapper.  An empty board resolves to
        # (None, True), so the run simply proceeds without a mapper.
        mapping_path, mapping_ok = resolve_grouping()
        if not mapping_ok:
            return
        if is_custom_group and not mapping_path:
            ui.notify(
                "Define inline groups (or load them from the history menu) for "
                "the custom groups", type="warning")
            return

        # Determine direction from checkboxes
        if analyze_upstream.value and analyze_downstream.value:
            direction = 'both'
        elif analyze_upstream.value:
            direction = 'upstream'
        elif analyze_downstream.value:
            direction = 'downstream'
        else:
            ui.notify("Select upstream, downstream, or both", type="warning")
            return

        comparison_output.clear()
        comparison_output.set_running(True)
        try:

            # Keep the path selected in this sub-tab as the single source of truth
            # for both the backend constructor and the output-file scanner.  The
            # fallback matters when the input has not emitted its first browser
            # change event yet (for example, after opening the tab and clicking
            # Run immediately).
            output_path = _resolve_comparison_output_dir(comparison_output_dir.value)

            constructor_params = {
                "query": query,
                "datasets": selected_datasets,
                "output_dir": output_path,
                "top_k": int(top_k_cmp.value),
                "top_m": int(top_m_cmp.value),
                "min_synapse_threshold": int(min_synapse_threshold_cmp.value),
                "direction": direction,
                "generate_heatmaps": cluster_heatmap.value,
                "show_figures": show_figures.value,
                "verbose": True,
                "use_cache": use_cache_cmp.value,
                "aggregation_level": {
                    "type": "type",
                    "bodyid": "bodyid",
                    "custom group": "custom",
                }[aggregation_level.value],
                "skip_bodyId_level": skip_bodyid_param,
                "ensure_cache_complete": full_cache_cmp.value,
            }

            if is_custom_group:
                constructor_params["custom_mapping_file"] = mapping_path
            elif mapping_path:
                constructor_params["label_mapping_file"] = mapping_path
            if mapping_path and group_partners_cmp.value:
                constructor_params["group_partners_by_mapping"] = True

            result = await comparison_output.run(
                comparison_runner,
                "connectivity_profiling",
                constructor_params,
                "run",
                output_dir=output_path,
            )

            succeeded = result.get("returncode") == 0
            if result.get("cancelled"):
                comparison_output.set_status("Cancelled", "red")
            else:
                comparison_output.set_status(
                    "Completed" if succeeded else "Failed",
                    "green" if succeeded else "red",
                )
            # The comparison pipeline resolves the query before comparing
            # profiles, so a completed run means the queried chips are useful
            # history entries for the selected datasets — except in custom
            # group mode, where those chips were not what the run used.
            if succeeded and not is_custom_group:
                from ..history_store import record as _record_history
                # Raw chips, pre-pattern: `query` holds the mode's regex
                # patterns and history re-inserts chips verbatim (NB-UI-07).
                _record_history(
                    [str(v) for v in neurons],
                    datasets=list(selected_datasets),
                )

            files = result.get("files", [])
            if files:
                comparison_output.show_files(
                    list(files), result.get("output_folder") or output_path)
        finally:
            comparison_output.set_running(False)

    similar_output.run_button.on_click(run_similar)
    similar_output.cancel_button.on_click(similar_runner.cancel)
    comparison_output.run_button.on_click(run_comparison)
    comparison_output.cancel_button.on_click(comparison_runner.cancel)

    sync_mode()
