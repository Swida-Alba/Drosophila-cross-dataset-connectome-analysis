"""Dataset type-name pools for the neuron-input auto-suggest.

Suggestion entries are ``(value, hint)`` pairs so the dropdown can render the
matched name with a gray hint of the searched column (for bodyId matches the
hint is the corresponding instance). Pools are read from LOCAL dataset files
only — ``neuron_indexes/<dataset>/neuron_index.parquet`` first, supplemented
by the ``datasets/<dataset>`` neuron tables when the index is incomplete —
and cached per (dataset, file mtime); the server is never contacted, so a
dataset that has not been pulled yet simply yields no suggestions (except the
bundled datasets whose indexes ship with the repository).
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import OrderedDict
from pathlib import Path
import re
import threading
from typing import Dict, List, Optional, Sequence, Tuple

from .config import PROJECT_ROOT
from .dataset_service import dataset_to_folder, folder_to_dataset
from .search_logic import (
    filter_candidate_entries as _shared_filter_candidate_entries,
    match_search_pools,
)

try:
    from src.neuron_index_builder import (
        is_search_cache_compatible,
        metadata_candidates,
        metadata_columns,
        priority_metadata_columns,
        read_metadata_projection,
        search_cache_path,
        viewer_search_columns,
    )
except ImportError:
    from neuron_index_builder import (
        is_search_cache_compatible,
        metadata_candidates,
        metadata_columns,
        priority_metadata_columns,
        read_metadata_projection,
        search_cache_path,
        viewer_search_columns,
    )

# (value, hint) — the hint is the searched column name, except for bodyId
# matches where it is the corresponding instance.
Entry = Tuple[str, str]

_DATASETS_DIR = PROJECT_ROOT / "datasets"
_INDEX_DIR = PROJECT_ROOT / "neuron_indexes"

_POOL_CACHE: Dict[tuple, Dict[str, List[Entry]]] = {}
_POOL_CACHE_LOCK = threading.RLock()
_METADATA_TABLE_CACHE: Dict[tuple, Tuple[int, List[Path]]] = {}
_BODYID_KIND_CACHE: Dict[int, tuple] = {}
_PREWARM_LOCK = threading.Lock()
_PREWARM_STARTED = False

# Columns whose distinct values become suggestion pools (hint = column name).
_TYPE_COLUMNS = ("type", "instance")
_EMPTY_POOLS: Dict[str, List[Entry]] = {}


def _valid_text(value) -> Optional[str]:
    """Return a useful display/search string, or ``None`` for a null value."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.casefold() in {
        "nan", "none", "null", "<na>", "<null>",
    }:
        return None
    return text


def _body_id_entries(body_ids, instances) -> List[Entry]:
    """Build bodyId suggestions with the corresponding instance as hint."""
    body_entries = []
    for body_id, instance in zip(body_ids, instances):
        body_id_text = _valid_text(body_id)
        if body_id_text is None:
            continue
        # Parquet files inferred from spreadsheet exports can represent an
        # integer identifier as ``123.0``. Normalize only that safe suffix so
        # selecting the suggestion verifies against the canonical bodyId.
        if re.fullmatch(r"\d+\.0+", body_id_text):
            body_id_text = body_id_text.split(".", 1)[0]
        hint = _valid_text(instance) or "bodyId"
        body_entries.append((body_id_text, hint))
    return sorted(set(body_entries))


def _clean(values) -> List[str]:
    """Deduplicated, sorted, non-empty string values from a column."""
    seen = set()
    out = []
    for v in values:
        if v is None:
            continue
        s = str(v).strip()
        if not s or s.lower() in ("nan", "none", "null", "<na>", "<null>"):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return sorted(out)


def _clean_split(values) -> List[str]:
    """Like :func:`_clean`, but also splits comma-joined cells.

    Datasets such as FlyWire FAFB store several alternative type names in
    one ``additional_type(s)`` cell (``'vDeltaB, vDeltaC, ...'``).  A
    combined cell is never a real neuron name, so every part becomes its
    own suggestion entry instead of offering the raw joined string.
    """
    expanded: List[str] = []
    for v in values:
        if v is None:
            continue
        s = str(v)
        if "," in s:
            expanded.extend(part.strip() for part in s.split(","))
        else:
            expanded.append(s)
    return _clean(expanded)


def _pools_from_frame(frame) -> Dict[str, List[Entry]]:
    import polars as pl

    cols = set(frame.columns)
    pools: Dict[str, List[Entry]] = {}
    for col in _TYPE_COLUMNS:
        if col not in cols:
            continue
        values = frame[col].cast(pl.Utf8, strict=False).to_list()
        pools[col] = [(v, col) for v in _clean_split(values)]
    for col in priority_metadata_columns(frame.columns):
        if col in pools or col in ("bodyId", "type", "instance"):
            continue
        values = frame[col].cast(pl.Utf8, strict=False).to_list()
        pools[col] = [(v, col) for v in _clean_split(values)]
    if "bodyId" in cols:
        body_ids = frame["bodyId"].cast(pl.Utf8, strict=False).to_list()
        instances = (
            frame["instance"].cast(pl.Utf8, strict=False).to_list()
            if "instance" in cols else [None] * len(body_ids)
        )
        pools["bodyId"] = _body_id_entries(body_ids, instances)
    return pools


def _sidecar_index_pools(
    index: Path,
    schema_columns: Sequence[str],
) -> Optional[Dict[str, List[Entry]]]:
    import polars as pl

    sidecar = search_cache_path(index)
    if not sidecar.is_file():
        return None
    try:
        if sidecar.stat().st_mtime_ns < index.stat().st_mtime_ns:
            return None
        search_frame = pl.read_parquet(sidecar)
        if not is_search_cache_compatible(search_frame, schema_columns):
            return None
        names = search_frame.filter(pl.col("search_column") != "bodyId")
        values_by_column = {
            (column[0] if isinstance(column, tuple) else column):
                frame.get_column("search_value").to_list()
            for column, frame in names.partition_by(
                "search_column", as_dict=True
            ).items()
        }
        pools: Dict[str, List[Entry]] = {}
        for column in viewer_search_columns(schema_columns):
            if column == "bodyId":
                continue
            pools[column] = [
                (value, column)
                for value in _clean_split(values_by_column.get(column, []))
            ]
        identity_columns = [
            column for column in ("bodyId", "instance")
            if column in schema_columns
        ]
        identity = pl.read_parquet(index, columns=identity_columns)
        identity_pools = _pools_from_frame(identity)
        if "bodyId" in identity_pools:
            pools["bodyId"] = identity_pools["bodyId"]
        return pools
    except Exception:
        return None


def _index_pools(folder: str) -> Optional[Dict[str, List[Entry]]]:
    """Pools from neuron_indexes/<folder>/neuron_index.parquet (None when absent)."""
    index = _INDEX_DIR / folder / "neuron_index.parquet"
    if not index.exists():
        return None
    try:
        import polars as pl

        schema_columns = pl.scan_parquet(index).collect_schema().names()
        pools = _sidecar_index_pools(index, schema_columns)
        if pools is not None:
            return pools
        selected_columns = [
            column for column in (
                "bodyId", "type", "instance",
                *priority_metadata_columns(schema_columns),
            )
            if column in schema_columns
        ]
        frame = pl.read_parquet(
            index,
            columns=list(dict.fromkeys(selected_columns)),
        )
        return _pools_from_frame(frame)
    except Exception:
        return None


def _index_has_search_projection(folder: str) -> bool:
    """Whether the index already contains the pulled metadata fields."""
    index = _INDEX_DIR / folder / "neuron_index.parquet"
    if not index.exists():
        return False
    try:
        import polars as pl

        columns = set(pl.scan_parquet(index).collect_schema().names())
        tables = _metadata_tables(folder)
        if tables:
            # The pulled metadata is authoritative.  If it is newer than the
            # index, use it until the normal pull pipeline rebuilds the index;
            # otherwise a newly pulled type could remain invisible to input
            # suggestions.
            if index.stat().st_mtime_ns < tables[0].stat().st_mtime_ns:
                return False
            expected = viewer_search_columns(metadata_columns(tables[0]))
            # An identity-only index may still cover every column name while
            # containing only a partial set of rows.  Keep the table fallback
            # for that legacy shape; generated rich indexes have at least one
            # promoted taxonomy field.
            return (
                len(expected) > 3
                and set(expected).issubset(columns)
            )

        # With no local source table to compare, only a canonical search
        # projection can be trusted.  Arbitrary operational columns do not
        # make a legacy connection index rich.
        return len(viewer_search_columns(columns)) > 3
    except Exception:
        return False


def _metadata_tables(folder: str) -> List[Path]:
    """Find pulled neuron metadata using the shared builder ordering."""
    ds_dir = _DATASETS_DIR / folder
    if not ds_dir.is_dir():
        return []
    try:
        directory_mtime = ds_dir.stat().st_mtime_ns
    except OSError:
        return []
    key = (str(ds_dir), directory_mtime)
    with _POOL_CACHE_LOCK:
        cached = _METADATA_TABLE_CACHE.get(key)
    if cached is not None:
        return cached[1]
    candidates = metadata_candidates(folder_to_dataset(folder), _DATASETS_DIR)
    with _POOL_CACHE_LOCK:
        for old_key in [old_key for old_key in _METADATA_TABLE_CACHE
                        if old_key[0] == str(ds_dir)]:
            _METADATA_TABLE_CACHE.pop(old_key, None)
        _METADATA_TABLE_CACHE[key] = (directory_mtime, candidates)
    return candidates


def _table_pools(folder: str) -> Optional[Dict[str, List[Entry]]]:
    """Pools from the datasets/<folder> neuron tables (None when absent)."""
    ds_dir = _DATASETS_DIR / folder
    if not ds_dir.exists():
        return None
    candidates = _metadata_tables(folder)
    if not candidates:
        return None
    for table in candidates:
        try:
            frame = read_metadata_projection(table)
            if not {"bodyId", "type"}.issubset(frame.columns):
                continue
            return _pools_from_frame(frame)
        except Exception:
            continue
    return None


def _merge_pools(
    primary: Dict[str, List[Entry]],
    fallback: Dict[str, List[Entry]],
) -> Dict[str, List[Entry]]:
    """Supplement a cache pool with values from the local neuron table.

    The cache remains first: duplicate values keep its ordering and hint.
    Missing values from the table are appended so a partially populated
    connection index cannot hide valid names. BodyId hints are upgraded when
    the cache only has the generic ``bodyId`` label but the table knows the
    corresponding instance.
    """
    merged: Dict[str, List[Entry]] = {}
    for column in dict.fromkeys((*primary.keys(), *fallback.keys())):
        primary_entries = list(primary.get(column, []))
        fallback_entries = list(fallback.get(column, []))
        fallback_by_value = {value: hint for value, hint in fallback_entries}
        entries: List[Entry] = []
        seen = set()
        for value, hint in primary_entries:
            if (column == "bodyId" and hint == "bodyId"
                    and fallback_by_value.get(value)
                    and fallback_by_value[value] != "bodyId"):
                hint = fallback_by_value[value]
            if value not in seen:
                entries.append((value, hint))
                seen.add(value)
        for value, hint in fallback_entries:
            if value not in seen:
                entries.append((value, hint))
                seen.add(value)
        if entries:
            if column == "bodyId":
                entries.sort(key=lambda entry: entry[0])
            merged[column] = entries
    return merged


def _remember_bodyid_kind(folder: str, pools: Dict[str, List[Entry]]) -> None:
    entries = pools.get("bodyId", [])
    digit_only = bool(entries) and all(str(value).isdigit() for value, _ in entries)
    with _POOL_CACHE_LOCK:
        for key in [key for key, entry in _BODYID_KIND_CACHE.items()
                    if entry[0] == folder]:
            _BODYID_KIND_CACHE.pop(key, None)
        _BODYID_KIND_CACHE[id(pools)] = (folder, pools, digit_only)


def _bodyid_kind(pools: Dict[str, List[Entry]]) -> Optional[bool]:
    entry = _BODYID_KIND_CACHE.get(id(pools))
    return entry[2] if entry is not None and entry[1] is pools else None


def _folder_pools(folder: str) -> Dict[str, List[Entry]]:
    # Cache key covers every local source file's mtime so a rebuilt index
    # or an updated dataset table invalidates the pools.
    sources = []
    index = _INDEX_DIR / folder / "neuron_index.parquet"
    if index.exists():
        sources.append((str(index), index.stat().st_mtime_ns))
    tables = _metadata_tables(folder)
    for p in tables:
        sources.append((str(p), p.stat().st_mtime_ns))
    key = ("pools", folder, tuple(sorted(sources)))
    with _POOL_CACHE_LOCK:
        cached = _POOL_CACHE.get(key)
    if cached is not None:
        return cached
    index_pools = _index_pools(folder)
    if index_pools is not None and _index_has_search_projection(folder):
        # The generated rich index already contains the pulled metadata; do
        # not scan a 500+ MiB CSV again just to rebuild identical value pools.
        pools = index_pools
    else:
        table_pools = _table_pools(folder)
        # A legacy connection cache may be complete for bodyIds but only
        # partial for names. Supplement it instead of letting it mask the
        # full local table; otherwise valid names such as ``aMe12`` disappear.
        if index_pools is not None and table_pools is not None:
            source_is_newer = bool(
                index.exists()
                and tables
                and index.stat().st_mtime_ns < tables[0].stat().st_mtime_ns
                and len(viewer_search_columns(metadata_columns(tables[0]))) > 3
            )
            # Once the pulled table changes, it is authoritative for both
            # additions and removals.  Merging an old index would preserve
            # deleted names and make suggestions disagree with the source.
            pools = table_pools if source_is_newer else _merge_pools(
                index_pools, table_pools
            )
        elif index_pools is not None:
            pools = index_pools
        else:
            pools = table_pools
    if pools is None:
        pools = _EMPTY_POOLS
    with _POOL_CACHE_LOCK:
        cached = _POOL_CACHE.get(key)
        if cached is not None:
            return cached
        for old_key in [old_key for old_key in _POOL_CACHE
                        if old_key[1] == folder]:
            _POOL_CACHE.pop(old_key, None)
        _POOL_CACHE[key] = pools
        _remember_bodyid_kind(folder, pools)
    return pools


def get_dataset_pools(dataset: str) -> Dict[str, List[Entry]]:
    """``{column: [(value, hint), ...]}`` for one dataset; {} when nothing
    is available locally (dataset not pulled / no local tables)."""
    if not dataset:
        return _EMPTY_POOLS
    return _folder_pools(dataset_to_folder(str(dataset)))


def prewarm_suggestion_catalogs(datasets: Optional[Sequence[str]] = None) -> None:
    """Build local suggestion catalogs once, outside the UI event loop."""
    global _PREWARM_STARTED
    with _PREWARM_LOCK:
        if _PREWARM_STARTED:
            return
        _PREWARM_STARTED = True
    if datasets is None:
        from .config import DATASETS
        datasets = DATASETS

    def _worker():
        for dataset in datasets:
            try:
                pools = get_dataset_pools(str(dataset))
                if pools:
                    match_suggestions("a", pools, limit=1)
            except Exception:
                continue

    threading.Thread(
        target=_worker,
        name="drocat-suggestion-prewarm",
        daemon=True,
    ).start()


def suggestion_pool(datasets: Sequence[str]) -> Dict[str, List[Entry]]:
    """Union of per-dataset pools (cross-dataset tab): same column keys,
    values deduplicated across datasets."""
    merged: Dict[str, List[Entry]] = {}
    for ds in datasets:
        for col, entries in get_dataset_pools(ds).items():
            seen = {v for v, _ in merged.get(col, [])}
            merged[col] = merged.get(col, []) + [
                e for e in entries if e[0] not in seen
            ]
    return merged


def dataset_suggestions(
    text: str,
    dataset: Optional[str],
    search_columns: str = "auto",
    *,
    limit: Optional[int] = None,
) -> List[Entry]:
    """Resolve an input's suggestions from one dataset's shared pool."""
    return match_suggestions(
        text,
        get_dataset_pools(dataset or ""),
        search_columns,
        limit=limit,
    )


def datasets_suggestions(
    text: str,
    datasets: Sequence[str],
    search_columns: str = "auto",
    *,
    limit: Optional[int] = None,
) -> List[Entry]:
    """Resolve suggestions across selected datasets with shared semantics."""
    return match_suggestions(
        text,
        suggestion_pool(list(datasets or [])),
        search_columns,
        limit=limit,
    )


def dataset_aware_suggestions(
    text: str,
    datasets: Sequence[str],
    search_columns: str = "auto",
    *,
    limit: Optional[int] = None,
) -> List[Entry]:
    """Dataset-aware suggestions for the cross-dataset tab.

    Same staged matching semantics as :func:`datasets_suggestions`, but the
    gray hint carries both the matched column and the dataset it came from
    (``type · male-cns:v1.0``), restricted to the given (selected) datasets
    — the suggestion-list counterpart of the history list's dataset tags. A
    value matched in several datasets lists every matching dataset, keeping
    per-dataset categories when they differ
    (``type · male-cns:v1.0 · instance · hemibrain:v1.2.1``).
    """
    merged: Dict[str, List[Tuple[str, str]]] = {}
    for dataset in datasets:
        if not dataset:
            continue
        for value, hint in match_suggestions(
            text, get_dataset_pools(dataset), search_columns, limit=None
        ):
            merged.setdefault(value, []).append(
                (str(hint), str(dataset))
            )

    entries: List[Entry] = []
    for value, pairs in merged.items():
        # Group identical hints into one segment ("type · ds1, ds2") while
        # preserving the dataset order of first appearance.
        grouped: Dict[str, List[str]] = {}
        for hint, dataset in pairs:
            grouped.setdefault(hint, []).append(dataset)
        hint = " · ".join(
            f"{hint} · {', '.join(ds_list)}"
            for hint, ds_list in grouped.items()
        )
        entries.append((value, hint))
    if limit is not None:
        entries = entries[:limit]
    return entries


# ((dataset, pools id) -> (pools, columns, per-column sets, bodyId entries)).
# Keeping the pools object alive pins the id; one current generation per
# dataset is retained so an all-dataset pass cannot evict its own earlier work.
_MEMBERSHIP_LOOKUP_CACHE: "OrderedDict[tuple, tuple]" = OrderedDict()


def _membership_lookup(dataset: str, pools: Dict[str, List[Entry]]) -> tuple:
    key = (str(dataset), id(pools))
    entry = _MEMBERSHIP_LOOKUP_CACHE.get(key)
    if entry is None:
        columns = [
            column for column in viewer_search_columns(pools.keys())
            if column != "bodyId"
        ]
        body_entries = pools.get("bodyId", [])
        if _bodyid_kind(pools) is None:
            body_entries = sorted(body_entries, key=lambda entry: entry[0])
        entry = (
            pools,
            columns,
            {
                column: {v for v, _ in pools.get(column, [])}
                for column in columns
            },
            body_entries,
        )
        for old_key in [old_key for old_key in _MEMBERSHIP_LOOKUP_CACHE
                        if old_key[0] == str(dataset)]:
            _MEMBERSHIP_LOOKUP_CACHE.pop(old_key, None)
        _MEMBERSHIP_LOOKUP_CACHE[key] = entry
        while len(_MEMBERSHIP_LOOKUP_CACHE) > 64:
            _MEMBERSHIP_LOOKUP_CACHE.popitem(last=False)
    return entry


def _membership_pairs(
    values: Sequence[str],
    datasets: Sequence[str],
) -> Tuple[List[str], Dict[str, List[Tuple[str, str]]]]:
    """Return exact ``(hint, dataset)`` matches for a batch of history values."""
    wanted: List[str] = []
    seen: set = set()
    for value in values or []:
        text = str(value or "").strip()
        if text and text not in seen:
            seen.add(text)
            wanted.append(text)

    pairs: Dict[str, List[Tuple[str, str]]] = {}
    for dataset in datasets or []:
        if not dataset:
            continue
        pools = get_dataset_pools(str(dataset))
        if not pools:
            continue
        _pools, columns, sets, body_entries = _membership_lookup(
            str(dataset), pools)
        for value in wanted:
            if re.fullmatch(r"\d+(?:\.0+)?", value):
                key = (value.split(".", 1)[0]
                       if re.fullmatch(r"\d+\.0+", value) else value)
                index = bisect_left(
                    body_entries, key, key=lambda entry: entry[0]
                )
                if (index < len(body_entries)
                        and body_entries[index][0] == key):
                    pairs.setdefault(value, []).append(
                        (str(body_entries[index][1]), str(dataset)))
                continue
            if value in sets.get("type", set()):
                pairs.setdefault(value, []).append(("type", str(dataset)))
                continue
            for column in columns:
                if column != "type" and value in sets[column]:
                    pairs.setdefault(value, []).append(
                        (column, str(dataset)))
    return wanted, pairs


def dataset_aware_history_metadata(
    values: Sequence[str],
    datasets: Sequence[str],
    *,
    include_dataset_hints: bool = True,
) -> Tuple[Dict[str, Optional[str]], Dict[str, List[str]]]:
    """Resolve history hints and dataset badges in one membership pass."""
    wanted, pairs = _membership_pairs(values, datasets)
    hints: Dict[str, Optional[str]] = {}
    resolved: Dict[str, List[str]] = {}
    for value in wanted:
        entries = pairs.get(value, [])
        if include_dataset_hints:
            grouped: Dict[str, List[str]] = {}
            for hint, dataset in entries:
                grouped.setdefault(hint, []).append(dataset)
            hints[value] = " · ".join(
                f"{hint} · {', '.join(dataset_list)}"
                for hint, dataset_list in grouped.items()
            ) or None
        elif re.fullmatch(r"\d+(?:\.0+)?", value):
            hint = entries[0][0] if entries else None
            hints[value] = hint if hint and hint.casefold() != "bodyid" else None
        else:
            hints[value] = next(
                (hint for hint, _dataset in entries
                 if hint in {"type", "instance"}),
                None,
            )
        seen_datasets: set = set()
        ordered: List[str] = []
        for _hint, dataset in entries:
            if dataset not in seen_datasets:
                seen_datasets.add(dataset)
                ordered.append(dataset)
        if ordered:
            resolved[value] = ordered
    return hints, resolved


def dataset_aware_history_hints(
    values: Sequence[str],
    datasets: Sequence[str],
) -> Dict[str, Optional[str]]:
    """Suggestion-style gray hints for query-history rows."""
    hints, _resolved = dataset_aware_history_metadata(
        values, datasets, include_dataset_hints=True
    )
    return hints


def datasets_resolving(
    values: Sequence[str],
    datasets: Sequence[str],
) -> Dict[str, List[str]]:
    """Datasets whose local pools contain each value, in caller order."""
    _hints, resolved = dataset_aware_history_metadata(
        values, datasets, include_dataset_hints=False
    )
    return resolved


def filter_candidate_entries(
    text: str,
    candidates: Sequence[Entry],
) -> List[Entry]:
    """Narrow an existing candidate list with a case-sensitive prefix.

    This is intentionally smaller than :func:`match_suggestions`: it is the
    fast path used while a user appends characters to the same query. The
    caller must fall back to the full matcher when the query is not a strict
    continuation or this list produces no matches.
    """
    return _shared_filter_candidate_entries(text, candidates)


def match_suggestions(
    text: str,
    pools: Dict[str, List[Entry]],
    search_columns: str = "auto",
    limit: Optional[int] = 50,
    *,
    all_prefix_matches: bool = False,
) -> List[Entry]:
    """Match ``text`` against the pools with the backend's column priority.

    Matching follows :func:`ui.search_logic.search_plan` so the viewer and
    source/target input use exactly the same staged behavior:

    1. strict, case-sensitive prefixes;
    2. only when every applicable prefix stage is empty, a
       case-insensitive substring fallback.

    Numeric input is restricted to real bodyId values. String input tries the
    type prefix first and expands to bodyId/instance/taxonomy only when no
    type prefix exists. Set ``all_prefix_matches`` for a full-viewer-style
    result that includes every strict-prefix column at once, ordered by the
    same canonical priority. Explicit scopes search that column only.

    ``limit=None`` returns the complete candidate pool. The UI providers use
    this mode because the input component applies its own display limit after
    each continuation is narrowed; limiting here would make names outside
    the first page impossible to reach by typing more characters.
    """
    query = str(text).strip()
    scope = str(search_columns or "auto").strip().casefold()
    if (query and scope in {"auto", "bodyid"}
            and re.fullmatch(r"\d+", query)
            and _bodyid_kind(pools) is not None):
        entries = pools.get("bodyId", [])
        if entries:
            lower = bisect_left(entries, query, key=lambda entry: entry[0])
            upper = bisect_right(
                entries, query + "\U0010ffff", key=lambda entry: entry[0]
            )
            matches = entries[lower:upper]
            if matches:
                return matches[:limit] if limit is not None else matches
    return match_search_pools(
        text,
        pools,
        search_columns,
        limit,
        all_prefix_matches=all_prefix_matches,
        bodyid_digit_only=_bodyid_kind(pools),
    )


def entry_hint(value: str, pools: Dict[str, List[Entry]]) -> Optional[str]:
    """Column of a value in the pools (type/instance/bodyId priority), for
    labeling history entries; None when the value is not in any pool."""
    for col in ("type", "instance", "bodyId"):
        if any(v == str(value) for v, _ in pools.get(col, [])):
            return col
    return None
