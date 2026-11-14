"""Refine local alignment of the author's saved workflow HTML.

Input: data/DROCAT-workflow-viz/author_manual_network.html (read-only snapshot).
Outputs: refined HTML, author_current_layout.json, refinement CSV and run record.
Uses the author's native portable bundle; no connectome data or measurements.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import drocat_backend as be

OUT = be.PROJECT / 'data/DROCAT-workflow-viz'
SOURCE = OUT / 'author_manual_network.html'
text = SOURCE.read_text()
pattern = r'(<script\b[^>]*id="vispath-portable-state"[^>]*>)([\s\S]*?)(</script>)'
match = re.search(pattern, text)
if not match:
    raise ValueError('Author HTML has no native portable bundle')
bundle = json.loads(match[2])
state = bundle['state']
positions = {v['id']: dict(v['position']) for v in state['positions']}
original = {k: dict(v) for k, v in positions.items()}

# The latest author-edited positions are authoritative.

# The saved portable bundle is authoritative, including labels and styles.
labels = {}
for item in bundle['elements']:
    if item.get('group') == 'nodes':
        item['position'] = positions[item['data']['id']]
colors = {e['id']: e for e in state['colors']}
geometry = {e['id']: e for e in state['nodeGeometry']}
# Node sizes, manual anchors and topology stay intact.
encoded = json.dumps(bundle, ensure_ascii=False).replace('<', '\\u003c')
(OUT / 'author_current_layout.json').write_text(json.dumps({
    'version': '2.0', 'type': 'network-state', 'state': state, 'layout': positions,
}, indent=2) + '\n')
# Refresh the native viewer from the current backend, rather than retaining
# older save/editor code from the author's downloaded copy.
runpy.run_path(str(Path(__file__).with_name('240_drocat_workflow_viz.py')), run_name='__main__')
scaffold = (OUT / 'workflow_network.html').read_text()
portable_script = '<script id="vispath-portable-state" type="application/json">' + encoded + '</script>'
(OUT / 'workflow_network.html').write_text(scaffold.replace('</head>', portable_script + '</head>', 1))
with (OUT / 'manual_layout_refinements.csv').open('w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['id', 'original_x', 'original_y', 'refined_x', 'refined_y'])
    for key, pos in positions.items():
        writer.writerow([key, original[key]['x'], original[key]['y'], pos['x'], pos['y']])

# Keep the editable design inventory and CSV in sync with the author bundle.
model = json.loads((OUT / 'workflow_layout.json').read_text())
nodes = {n['data']['id']: n for n in bundle['elements'] if n.get('group') == 'nodes'}
geometry = {n['id']: n for n in state['nodeGeometry']}
for key, item in model['nodes'].items():
    item.update(positions[key])
    item['label'] = nodes[key]['data']['label']
    item['color'] = colors[key]['color']
    item['border'] = nodes[key]['data']['workflow_border']
    item['text_color'] = geometry.get(key, {}).get('fontColor', nodes[key]['data']['workflow_text'])
    item['details'] = nodes[key]['data'].get('dataset_info', {}).get('Description', item['details'])
    for dimension in ['width', 'height']:
        if dimension in geometry.get(key, {}):
            item[dimension] = geometry[key][dimension]
model['authorState'] = state
(OUT / 'workflow_layout.json').write_text(json.dumps(model, indent=2) + '\n')
with (OUT / 'workflow_nodes.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(next(iter(model['nodes'].values()))))
    writer.writeheader()
    writer.writerows(model['nodes'].values())
record = be.RECORDS / '2026-11-09_DROCAT-workflow-viz'
be.write_provenance(record)
print(json.dumps({'nodes': len(positions), 'labels': labels,
                  'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()}))
