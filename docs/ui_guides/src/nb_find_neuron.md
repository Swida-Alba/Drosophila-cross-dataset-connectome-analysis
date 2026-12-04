---
title: Find EM Neurons
tag: NeuronBridge
tag_class: nb
page_title: Find EM Neurons (NeuronBridge)
---

Find EM neurons whose morphology matches a GAL4 / Split-GAL4 driver line.

  
  
## Quick start

1. Enter one or more <b>Driver Line Names</b> as chips — type a name and press Enter to commit it (e.g. <code>VT037867</code>, then <code>R10A06</code>, then <code>SS00731</code>).
2. Click <b>Find EM Neurons</b>.

  
## Inputs &amp; examples

  

<table>
  <tr><th>Line name</th><th>Type</th></tr>
  <tr><td><code>VT037867</code></td><td>VT GAL4 line</td></tr>
  <tr><td><code>R10A06</code></td><td>Gen1 GAL4 line</td></tr>
  <tr><td><code>SS00731</code></td><td>Split-GAL4 line</td></tr>
</table>

Each chip input takes <b>one line name at a time</b>: commit with Enter (or by leaving the field) and the whole typed text becomes one chip — commas and spaces inside a name are preserved, never treated as separators. The input keeps a Recent/Frequent history (recorded on successful queries), a live <i>N lines</i> count badge, a Clear button, and an Expand/Collapse toggle for long lists. Each line is processed independently.

  
## Parameters

  

<table>
  <tr><th>Parameter</th><th>Default</th><th>Meaning</th></tr>
  <tr><td>Algorithm</td><td>cds</td><td>cds, pppm, or both</td></tr>
  <tr><td>Top N Matches Per Line</td><td>50</td><td>Ranked matches retained per line; this count is applied before the score cutoff</td></tr>
  <tr><td>Score Cutoff</td><td>30000</td><td>Threshold for score-based annotations; top-N result files retain lower-scoring matches</td></tr>
  <tr><td>Visualize Top Neurons</td><td>on</td><td>Render top matches in 3D</td></tr>
  <tr><td>Visualize Top N</td><td>10</td><td>How many top matches to render (1–100) in the Advanced Visualization expansion</td></tr>
  <tr><td>Visualize By</td><td>type</td><td>Group visualizations by type or bodyId</td></tr>
  <tr><td>Sort By</td><td>max_score</td><td>Which score statistic of each labeled type orders the results: max_score, median_score, Q3_score, Q1_score or avg_score</td></tr>
  <tr><td>Profile PDF</td><td>on</td><td>Individual profile PDF for each visualized type, written to <code>individual_profiles/</code> inside each <code>plot-3d_*</code> folder. It is a child of <b>Visualize Top Neurons</b>: with that off, this switch and its <b>Profile Images Per Page (cols/rows)</b> (4/3) layout controls are disabled; the layout controls also stay disabled while this switch is off. Profile background follows the <b>Background</b> setting in the Advanced Visualization expansion. The PDF layout controls sit in Advanced Settings, next to the <b>Output Directory</b> (which inherits your saved default)</td></tr>
</table>

<div class="callout warn">
  Result visualizations default to <b>Skeleton Mode = line</b> for speed.
  For high-quality morphology, open <b>Visualization → Skeleton</b>, or
  select <b>tube</b> with the <b>fine</b> method and 95% simplification.
  The full render controls (modes, palettes, meshes, synapses, export)
  live in the tab's <b>Advanced Visualization</b> expansion.
</div>

  
The finder's parallelism is fixed at its backend default
(<code>max\_workers = 8</code>, <code>src/neuronbridge\_finder.py</code>)
for Find Neuron. The <b>Max Workers</b> control on Find Lines feeds that same
constructor argument, so it does drive the search itself; only FlyLight's
Max Workers is download-only.

  
## Output

  

<pre><code>{output_dir}/NB-find-neurons_SS01015_20260815_143937/
all_neurons.csv                       # combined matches across datasets
{line}_neurons.csv                    # all matches for the line
by_dataset/
  {line}_{dataset_folder}_neurons.csv   # per-dataset matches
  {line}_{dataset_folder}_types.csv     # per-dataset type aggregates
{line}_type_mapped.csv                # cross-dataset type mapping
labeling_distribution.html            # score distribution
user_warning_notes.txt                 # cutoff interpretation notes (when applicable)
parameters.json
plot-3d_{ABBREV}_{dataset_folder}/...  # 3D views (when Visualize Top N > 0)
  individual_profiles/...             # profile PNGs + PDF (when Profile PDF is on)</code></pre>

  
## Output detail

<b>Full</b> (default) keeps every exported file. <b>Compact</b> drops the bodyId-level match tables (<code>all\_neurons.csv</code>, <code>{line}\_neurons.csv</code>, <code>by\_dataset/\*\_neurons.csv</code>) once the per-dataset type summaries are written — every removal is audited in the run's <code>cleanup\_audit.json</code>. Type summaries, the type-mapped table, the distribution plot, and 3D renders always stay. The NeuronBridge match cache is off by default (<b>Settings → NeuronBridge Match Cache</b> re-enables it), so removed tables regenerate only by re-running the query.

  

<div class="callout info">
  <b>Exported run guide:</b> every successful run also writes
  <code>_UserGuide_please_read_me.html</code> into the run folder — a
  self-contained explanation of every output file, every table column, and
  any warnings recorded for the run. Format (html / txt / markdown /
  disabled) is set in Settings → Default Settings → Run Guide Format.
</div>
