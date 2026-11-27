"""Type-summary sort keys: one vocabulary, one fallback (NB-UI-04).

The "Sort By" dropdowns used to offer a ``type_avg_score`` key that no
type-summary path implemented — ``_create_type_summary``,
``_get_top_types_fallback`` and ``_get_type_scores`` each fell back to
``max_score`` without a word, so the control was dead.  These tests pin the
shared vocabulary and the fallback every branch now uses.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
for entry in (str(PROJECT_ROOT), str(PROJECT_ROOT / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import src.neuronbridge_finder as nbf  # noqa: E402
import src.neuronbridge_params as nbp  # noqa: E402


@pytest.fixture
def finder(monkeypatch):
    instance = nbf.NeuronBridgeFinder.__new__(nbf.NeuronBridgeFinder)
    # No dataset lookups: the count column is irrelevant to the ordering.
    monkeypatch.setattr(
        instance, "_get_type_count_in_dataset", lambda type_name, dataset: 0,
        raising=False)
    return instance


@pytest.fixture
def typed_df():
    """Raw neuron rows, as `_create_type_summary` receives them."""
    return pd.DataFrame({
        'bodyId': ['1', '2', '3', '4'],
        'type': ['A', 'A', 'B', 'C'],
        'score': [10, 30, 20, 5],
    })


@pytest.fixture
def labeled_df():
    """Type-level rows, as `_get_type_scores` / `_get_top_types_fallback`
    receive them."""
    return pd.DataFrame({
        'bodyId': ['1', '2', '3', '4'],
        'type_label': ['A', 'A', 'B', 'C'],
        'score': [10, 30, 20, 5],
    })


def test_engine_uses_the_shared_vocabulary():
    assert nbf.TYPE_SORT_KEYS == nbp.TYPE_SORT_KEYS
    assert nbf.DEFAULT_TYPE_SORT_KEY == nbp.TYPE_SORT_KEYS[0]
    assert nbf.VALID_SIMILARITY_METHODS == set(nbp.SIMILARITY_METHODS)


def test_every_key_is_a_type_summary_column(finder, typed_df):
    summary = finder._create_type_summary(
        typed_df, 'male-cns:v1.0', sort_by='max_score')
    for key in nbp.TYPE_SORT_KEYS:
        assert key in summary.columns, key


@pytest.mark.parametrize("key,expected", [
    ('max_score', {'A': 30, 'B': 20, 'C': 5}),
    ('median_score', {'A': 20.0, 'B': 20.0, 'C': 5.0}),
    ('Q3_score', {'A': 25.0, 'B': 20.0, 'C': 5.0}),
    ('Q1_score', {'A': 15.0, 'B': 20.0, 'C': 5.0}),
    ('avg_score', {'A': 20.0, 'B': 20.0, 'C': 5.0}),
])
def test_get_type_scores_implements_every_key(finder, labeled_df, key, expected):
    assert finder._get_type_scores(labeled_df, key) == pytest.approx(expected)


def test_unknown_sort_key_falls_back_to_the_documented_default(finder, labeled_df):
    """`type_avg_score` was the UI's dead option; it must behave exactly like
    the documented fallback rather than silently doing something else."""
    fallback = finder._get_type_scores(labeled_df, nbp.DEFAULT_TYPE_SORT_KEY)
    assert finder._get_type_scores(labeled_df, 'type_avg_score') == fallback
    assert finder._get_type_scores(labeled_df, 'nonsense') == fallback


def test_top_types_fallback_orders_by_each_key(finder, labeled_df):
    assert finder._get_top_types_fallback(labeled_df, sort_by='max_score')[0] == 'A'
    # avg_score ties A and B at 20; max_score still breaks the tie A-first.
    assert set(finder._get_top_types_fallback(labeled_df, sort_by='avg_score')) \
        == {'A', 'B', 'C'}
    assert finder._get_top_types_fallback(
        labeled_df, sort_by='type_avg_score')[0] == 'A'


@pytest.mark.parametrize("key,first", [
    # A's two scores are 10 and 30, B's single score is 20 — so the Q1 key
    # legitimately ranks B first. That is the point of the key.
    ('max_score', 'A'),
    ('median_score', 'A'),
    ('Q3_score', 'A'),
    ('Q1_score', 'B'),
    ('avg_score', 'A'),
])
def test_create_type_summary_orders_by_each_key(finder, typed_df, key, first):
    summary = finder._create_type_summary(
        typed_df, 'male-cns:v1.0', sort_by=key)
    assert list(summary['type'])[0] == first, key


def test_create_type_summary_dead_key_uses_the_fallback(finder, typed_df):
    # The dead UI option now lands on the documented fallback.
    fallback = finder._create_type_summary(
        typed_df, 'male-cns:v1.0', sort_by=nbp.DEFAULT_TYPE_SORT_KEY)
    dead = finder._create_type_summary(
        typed_df, 'male-cns:v1.0', sort_by='type_avg_score')
    assert list(dead['type']) == list(fallback['type'])
