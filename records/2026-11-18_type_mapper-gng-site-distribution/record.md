# 2026-11-18 — GNG pre/postsynaptic site distribution (PRW041, SMP582)

## Question

PRW041 and SMP582 have neurites arborizing the gnathal ganglion
(GNG). Do they mainly receive inputs at GNG? MCNS and FAFB only.

## Run

- Script: `analysis/308_gng_site_distribution.py`
- Datasets: `flywire_FAFB_v783`, `male-cns_v1_0`
- FAFB: raw synapse table, pre coordinates for presynaptic sites
  and post coordinates for postsynaptic sites; FLYWIRE-transformed
  ROI meshes.
- MCNS: ROI count table (pre/post per ROI); `CentralBrain` is the
  total and GNG is a child of it.
- All annotated cells; the 300-lane strict-bilateral subset is a
  second scope.

## Main results

All annotated cells:

- FAFB PRW041 (CB1230), 5 cells: **21/1,138 postsynaptic sites in GNG (1.85%)**, 1/2,365 presynaptic (0.04%).
- FAFB SMP582 (SMP582), 2 cells: **0/1,213 postsynaptic sites in GNG (0.00%)**, 0/1,657 presynaptic (0.00%).
- MCNS PRW041 (PRW041), 6 cells: **63/2,377 postsynaptic sites in GNG (2.65%)**, 1/2,128 presynaptic (0.05%).
- MCNS SMP582 (SMP582), 2 cells: **0/2,537 postsynaptic sites in GNG (0.00%)**, 0/1,520 presynaptic (0.00%).

300 strict-bilateral subset:

- FAFB PRW041 (CB1230), 3 cells: **4/639 postsynaptic sites in GNG (0.63%)**, 1/1,419 presynaptic (0.07%).
- FAFB SMP582 (SMP582), 2 cells: **0/1,213 postsynaptic sites in GNG (0.00%)**, 0/1,657 presynaptic (0.00%).
- MCNS PRW041 (PRW041), 6 cells: **63/2,377 postsynaptic sites in GNG (2.65%)**, 1/2,128 presynaptic (0.05%).
- MCNS SMP582 (SMP582), 2 cells: **0/2,537 postsynaptic sites in GNG (0.00%)**, 0/1,520 presynaptic (0.00%).

The GNG compartment is input-biased for PRW041: 21/22 FAFB and
63/64 MCNS GNG sites are postsynaptic. It is still only ~2-3%
of all input; SMP582 has no GNG sites.
In FAFB the named input regions are PRW, SMP and FLA; in MCNS
the largest ROI-table rows are PENP/PRW/FLA (PRW041) and
SMP/SNP/PRW/FLA (SMP582). The MCNS rows overlap and are not
additive.

## Gates

- FAFB GNG mesh landmark CB0587 >50% inside GNG.
- FAFB coarse and fine partitions sum to the raw site totals.
- MCNS `CentralBrain` equals the neuron-table pre/post totals;
  GNG never exceeds CentralBrain; the top-level partition sums.
- No BANC row enters any output.

## Next steps

If this becomes a figure, the GNG fraction is small enough that
the axis must stay at 0-3%; a 0-100% axis would hide the result.
