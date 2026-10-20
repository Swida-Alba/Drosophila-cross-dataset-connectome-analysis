# vector_v2 FAFB inflation — root cause and correction

**Date**: 2026-10-20 21:22 → 21:37 · **Status**: **fixed**; FAFB cache rebuilt,
morphology suite and vector pages regenerated. · **DROCAT**:
`98baf293` on `v4.5.0`, **`drocat_dirty: true`** (parallel edits in the shared
tree); this is a working result, not a clean-tree quotable one.

## Root cause

The FAFB vector cache is bundle-served: there are no local skeleton files.
`SkeletonVectorCacheV2.build()` fetched the 242 clock trees and vectorized them
through `_in_memory_vector_row` **before** any population bounds existed. At
that point `spatial_bounds()` returned `None`, so
`compute_spatial_histogram_abs` and `compute_spatial_profile_extras` returned
their zero fallback for every fetched row. The rows were written to the
pending cache. Later the bundle seeding established bounds and the whitener,
but the fetched rows kept **all-zero** `sh_*`, `rp_*` and `md_*` features.

Once the cache was standardized, those all-zero columns became a **constant
non-zero vector for every clock neuron**. Cosine similarity of a constant
vector with itself is 1.0, so the 96-bin histogram, 8 radial and 8 midline
profiles all contributed 1.0 to every pair; only the 12 ellipsoid dims varied.
That is why FAFB alone jumped to mean 0.655/0.842 while MCNS/BANC stayed
normal. It was not the side-midline: the shape block was unchanged and the
bounds were identical.

Evidence on the same 242 bodyIds:

| check | old cache | zero-spatial cache |
|---|---:|---:|
| shape block, standardized mean | 0.424 | 0.424 |
| spatial block, standardized mean | 0.456 | 0.904 |
| histogram sub-block cosine | 0.499 | **1.000** |
| radial profile sub-block cosine | 0.172 | **1.000** |
| midline profile sub-block cosine | 0.744 | **1.000** |
| clock rows with all-zero `sh/rp/md` | 0 | **242** |

## Fix (`98baf29`)

- `SkeletonVectorCacheV2.spatial_bounds()` now falls back to a 60-skeleton
  healed-bundle presample when no local files exist (`_fafb_bundle_bounds`),
  so bounds are established before fetched rows are vectorized.
- `_in_memory_vector_row` refuses to persist a row when bounds are still
  unavailable (no more silent zero spatial profiles).
- Regression test `test_fafb_bundle_bounds_fallback`; the morphology test
  file passes 53 tests.

The zero-spatial FAFB cache was archived to
`cache/flywire_FAFB_v783/find_similar/morphology/archive_20261020_v7_zero_spatial/`
and rebuilt to 1,500 rows (242 clock + 1,258 bundle sample; whitener
condition 9.94). All clock rows now have non-zero hist/profiles.

## Corrected results

Morphology suite `midline_v7c` (run `..._20261020_212314`, 204 MB) is
all-green. Six-label raw vector_v2 values on the corrected cache:

| volume | raw mean | raw range | L/R mean | row-z within/cross |
|---|---:|---:|---:|---:|
| MCNS | 0.290 | −0.349…0.968 | 0.614 | 1.15 / −0.23 |
| FAFB | **0.237** | −0.346…0.969 | **0.423** | 1.19 / −0.26 |
| BANC | 0.351 | −0.372…0.954 | 0.600 | 0.99 / −0.23 |

FAFB is now **lower** than MCNS and BANC, not higher. Its L/R mean improved
from 0.293 on the old cache to 0.423; the old-cache controlled pilot
(0.286 → 0.766) remains the clean estimate of the midline's own effect.
Absolute values differ between cache generations because the bundle sample
and refit whitener differ.

## Superseded

The FAFB raw pages and the first row-normalized pages generated at 20:48 /
21:06 (FAFB L/R 0.842) came from the zero-spatial cache and are superseded
by the 21:37 pages. The raw pages and the row-normalized pages were
regenerated from `midline_v7c`; values/orders in both are current.

## Caveats

- The shared DROCAT tree is dirty from a parallel session; this is a working
  result until the tree is clean.
- The floor tests and the floor/group vector_v2 series still use the
  2026-10-18 morphology matrices; a 71 + 73 floor rebuild remains.
- The 20:00/21:17 morphology runs are superseded historical generations; the
  21:23 run is current.

## Files

- DROCAT: `src/morphology.py`, `tests/core/test_morphology_v2.py` at `98baf29`.
- Cache archive: `cache/flywire_FAFB_v783/find_similar/morphology/archive_20261020_v7_zero_spatial/`.
- Current suite: `data/profiling_and_comparison/morphology_comparison_MCNS_FAFB_BANCv888_5th-LNv_..._20261020_212314/`.
- Pages: `figures/bodyid_vector_v2_apdn3_cpdn3ae/` and
  `figures/bodyid_vector_v2_rowz_apdn3_cpdn3ae/`.
