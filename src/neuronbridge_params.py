"""Parameter vocabularies shared by the NeuronBridge engine and the UI.

The UI must offer exactly the values the engine implements.  These used to
live as literals on both sides and drifted: the "Sort By" dropdowns offered a
``type_avg_score`` key that every type-summary branch silently replaced with
``max_score``, so the control did nothing (NB-UI-04).

Keep this module stdlib-only.  It is the one thing both sides import, so it
must not drag in the 11k-line engine (`src/neuronbridge_finder.py` and its
pandas/matplotlib stack) just to read a tuple of column names — a tab would
then import the engine at page-build time, which is exactly the coupling that
let the two vocabularies drift apart unnoticed.
"""

from __future__ import annotations

from typing import Tuple

# Sort keys the type-summary paths understand, in display order.  The first
# entry is the fallback for an unrecognized key, and both UI dropdowns are
# built from this tuple.  Every key must be a column of the type-summary
# table (`NeuronBridgeFinder._create_type_summary`).
TYPE_SORT_KEYS: Tuple[str, ...] = (
    'max_score',
    'median_score',
    'Q3_score',
    'Q1_score',
    'avg_score',
)

#: Fallback used by every type-summary path for an unrecognized key.
DEFAULT_TYPE_SORT_KEY: str = TYPE_SORT_KEYS[0]

#: Co-labeling similarity methods the engine can compute, in display order.
SIMILARITY_METHODS: Tuple[str, ...] = (
    'jaccard',
    'weighted_jaccard',
    'rank_correlation',
)
