#!/usr/bin/env python
"""240 — editorial DROCAT capability network, rendered by the vispath backend.
Input: author's edge_list_20261109_161025.csv; no connectome measurements.
Output: data/DROCAT-workflow-viz/{workflow_edges.csv,workflow_nodes.csv,
workflow_network.html,workflow_layout.json,README.md}; dated provenance record.
DROCAT v4.5.0; conceptual graph, relation weights are all one, not quantities.
"""
from pathlib import Path
import sys, csv, json, hashlib, shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import drocat_backend as be
be.use_drocat(); sys.path.insert(0,str(be.VISPATH))
import networkx as nx
from vispath_pkg import VisualizePath

OUT=be.PROJECT/'data'/'DROCAT-workflow-viz'
SOURCE=(OUT/'source_edge_list.csv') if (OUT/'source_edge_list.csv').exists() else Path.home()/'Downloads'/'edge_list_20261109_161025.csv'
COLORS={'resources':'#e4edf4','access':'#e9edf4','core':'#d5e3f2','connection':'#e4edff','cross':'#fbe7ed','similarity':'#fff0d8','visualization':'#dff2f1','emlm':'#eee6fa','flylight':'#e3f2e1'}
BORDERS={'resources':'#64839c','access':'#667b95','core':'#234d79','connection':'#3766bb','cross':'#b34e6c','similarity':'#b27d25','visualization':'#2a8582','emlm':'#8157b6','flylight':'#528952'}
N={};E=[]
def n(key,group,x,y,details,ui='',backend='',label=None,w=230,h=62):
 N[key]={'id':key,'label':label or key,'group':group,'color':COLORS[group],'border':BORDERS[group],'x':x,'y':y,'width':w,'height':h,'details':details,'ui_entry':ui,'backend':backend}
 return key
def e(a,b,kind='contains',detail=''):
 E.append({'source':a,'target':b,'weight':1,'kind':kind,'description':detail or kind})
# Inputs and access surfaces: every interface reaches the same backend.
n('NeuPrint datasets','resources',-800,690,'MCNS, hemibrain, MANC, optic-lobe and other supported NeuPrint datasets.','Settings: NeuPrint Dataset Downloads','Dataset adapters')
n('FlyWire FAFB v783','resources',-800,795,'Codex-derived local metadata and connectivity; skeleton retrieval.','Settings: FAFB Dataset Downloads','FAFB local access')
n('BANC releases','resources',-800,900,'Standalone public releases, including v888 and v626.','Settings: BANC Dataset Downloads','banc_public_data')
n('Connectome data','resources',-475,795,'Connectome sources retain their dataset and release identities.')
for a in ['NeuPrint datasets','FlyWire FAFB v783','BANC releases']:e(a,'Connectome data','data access')
n('NeuronBridge resource','emlm',-800,1130,'Upstream EM–LM matching resources; coverage and hosted releases must be recorded.')
n('FlyLight resource','flylight',-800,1235,'Upstream driver-line imagery, collections and sample metadata.')
n('Experimental resources','resources',-475,1180,'Matching and imagery resources are separate from connectome datasets.')
for a in ['NeuronBridge resource','FlyLight resource']:e(a,'Experimental resources','resource access')
n('DROCAT','core',-140,970,'One environment for data access, identity review, analysis and experimental-resource retrieval.',label='DROCAT\nComparative connectomics',w=270,h=88)
e('Connectome data','DROCAT','data access');e('Experimental resources','DROCAT','resource access')
n('Access surfaces','access',190,970,'Graphical, programmatic and agent-assisted workflows invoke shared DROCAT code.')
e('DROCAT','Access surfaces')
for key,y,detail in [('Web UI',790,'Interactive query forms, result exploration and exports.'),('Python API / CLI',970,'Direct backend calls, command-line tools and reproducible batch execution.'),('Agent skills',1150,'Guided orchestration of direct backend calls and scripts; not a separate scientific method.')]:
 n(key,'access',500,y,detail);e('Access surfaces',key)
n('Shared analysis backends','core',850,970,'The analysis capabilities at right are accessible through the shared Python implementation. Interfaces may expose different options.',w=265,h=84)
for a in ['Web UI','Python API / CLI','Agent skills']:e(a,'Shared analysis backends','invokes')
n('Custom research workflows','access',500,1330,'Compose outputs into batch experiments, connectivity-first candidate discovery, joint grouping and resampling. Custom research logic must be documented.',label='Custom research\nworkflows')
e('Python API / CLI','Custom research workflows');e('Agent skills','Custom research workflows');e('Custom research workflows','Shared analysis backends','invokes')
# Main analytical lanes, independently accessible from the common backend.
for key,g,y,detail in [('Connection analysis','connection',190,'Extract paths and direct networks.'),('Cross-dataset','cross',660,'Resolve labels, review cell membership and compare circuits across datasets.'),('Similarity','similarity',1085,'Compare connectivity profiles and morphology within or across supported datasets.'),('Visualization','visualization',1510,'Inspect anatomy and produce editable network/matrix graphics.'),('EM–LM integration','emlm',1900,'Follow EM candidates into matching and imagery resources.')]:
 n(key,g,1200,y,detail,w=235,h=78);e('Shared analysis backends',key,'provides')
# Paths: selection, search level and thresholds; no scope/budget or adaptive branch.
n('Network extraction','connection',1535,410,'Direct connectivity among selected neurons or groups.','Connection: Network','FindNeuronConnection.FindNetwork')
e('Connection analysis','Network extraction')
for key,y,detail in [('Path selection',0,'Shortest, strongest and complete are capabilities; they are not necessarily mutually exclusive.'),('Search level',160,'Search representation, separate from the aggregation used to display results.'),('Thresholding',330,'Connection-admission criteria shared by path and network analyses.')]:
 n(key,'connection',1870,y,detail);e('Connection analysis',key)
for key,y,detail in [('Shortest',-85,'Minimum-hop paths between specified endpoints.'),('Strongest',0,'Paths ranked by a declared connectivity-strength criterion.'),('Complete',85,'All admitted paths satisfying the configured query constraints.'),('BodyId-level',130,'Search through individual neurons; paths can subsequently be projected to type labels.'),('Type-level',215,'Search type sequences and evaluate their support using bodyId connectivity.'),('Synapse count',300,'Minimum synapse count for admitted connections.'),('Connection ratio',385,'Minimum share of the postsynaptic input, using the declared denominator.'),('Combined criteria',470,'Require both synapse-count and connection-ratio criteria (AND).')]:
 n(key,'connection',2205,y,detail,w=225);e('Path selection' if key in ['Shortest','Strongest','Complete'] else 'Search level' if key in ['BodyId-level','Type-level'] else 'Thresholding',key)
e('Thresholding','Network extraction','configures','The same admission concepts also apply to network extraction.')
# Correspondence is an evidence chain, not an automatic assertion of identity.
n('Type mapping','cross',1535,565,'Annotation bridges resolve native labels and record splits, alternatives and conflicts.','Cross-Dataset: Type Mapping preview','CrossDatasetTypeMapper')
n('Type validation','cross',1870,565,'TM VEV evaluates cell-level correspondence and expansion evidence.','Cross-Dataset: Type Validation','MappingValidator')
e('Cross-dataset','Type mapping');e('Type mapping','Type validation','evidence flow')
n('Connection comparison','cross',1535,745,'Compare connectivity and paths for explicitly mapped populations.','Cross-Dataset: Paths','ComparisonAnalyzer',label='Connection\ncomparison')
e('Cross-dataset','Connection comparison')
for key,y,detail in [('Conservation / uniqueness',695,'Report shared and dataset-specific connections under the stated selection.'),('Threshold / density alignment',795,'Align comparison thresholds or connection-density regimes; this is not morphological registration.')]:
 n(key,'cross',1870,y,detail,label=key.replace(' / ',' /\n'));e('Connection comparison',key)
# Distinct IDs prevent accidental merges of similarly named sub-tools.
for key,y in [('Morphology',1000),('Connectivity',1180)]:
 n(key,'similarity',1535,y,'Similarity analysis on selected neurons, types or custom groups.','Similarity: '+key);e('Similarity',key)
for key,y,detail,ui in [('Morphology retrieval',950,'Find morphologically similar neurons in supported datasets.','Morphology: Find Similar'),('Morphology comparison',1040,'Pairwise morphology comparison; Vector_v2 and NBLAST availability depends on the comparison lane.','Morphology: Comparison'),('Connectivity homolog search',1135,'Connectivity-first homolog-style retrieval; source=target supports within-dataset searches.','Connectivity: Find Homolog'),('Connectivity comparison',1225,'Compare upstream/downstream connectivity profiles.','Connectivity: Comparison')]:
 n(key,'similarity',1870,y,detail,'Similarity: '+ui,label=key.replace(' homolog search','\nhomolog search'))
 e('Morphology' if key.startswith('Morphology') else 'Connectivity',key)
# Actual visualization outputs.
n('Neuron skeletons','visualization',1535,1415,'Interactive anatomy scenes and rendered views.','Visualization: Skeleton','VisualizeSkeleton');e('Visualization','Neuron skeletons')
n('Interactive graphics','visualization',1535,1665,'Editable, exportable network, matrix and flow views.','Visualization: Net-Viz','VisualizePath');e('Visualization','Interactive graphics')
for key,y in [('Interactive 3D',1335),('PNG portraits',1415),('MP4 / GIF',1495),('Networks',1585),('Heatmaps',1665),('Sankey diagrams',1745)]:
 n(key,'visualization',1870,y,'Visualization/export capability; availability follows the selected renderer.')
 e('Neuron skeletons' if y<1550 else 'Interactive graphics',key)
# Distinguish external services from the tools that use them.
n('NeuronBridge tools','emlm',1535,1860,'Coverage-aware matching; query names expand into hosted datasets/releases. Non-hosted BANC queries require an explicit correspondence.','NeuronBridge','neuronbridge_query_expansion / NeuronBridgeFinder');e('EM–LM integration','NeuronBridge tools')
for key,y,detail in [('Find Lines',1810,'EM query to ranked candidate driver lines.'),('Find Neurons',1890,'Driver line to candidate EM neurons (inverse search).'),('Co-labeling analysis',1970,'Search-derived candidate overlap and specificity summaries; not independently validated expression specificity.')]:
 n(key,'emlm',1870,y,detail,'NeuronBridge: '+key);e('NeuronBridge tools',key)
n('FlyLight imagery retrieval','flylight',1535,2110,'Search, preview and download driver-line imagery with line/sample identifiers and attribution.','FlyLight: Downloader','FlyLightDownloader',label='FlyLight imagery\nretrieval');e('EM–LM integration','FlyLight imagery retrieval')
for key,y in [('Download / summaries',2150)]:
 n(key,'flylight',1870,y,'FlyLight image retrieval and contact-sheet outputs.');e('FlyLight imagery retrieval',key)

# Compact vertical capability structure, flat inputs and straight connectors.
removed={'Access surfaces','Shared analysis backends','Custom research workflows','Connectome data','Experimental resources'}
for key in removed:N.pop(key)
E[:]=[r for r in E if r['source'] not in removed and r['target'] not in removed]
for key in ['NeuPrint datasets','FlyWire FAFB v783','BANC releases','NeuronBridge resource','FlyLight resource']:e(key,'DROCAT','input')
n('Interfaces','access',0,-600,'Graphical, command-line/Python and agent-assisted entrances to DROCAT.')
e('DROCAT','Interfaces','access')
for key in ['Web UI','Python API / CLI','Agent skills']:e('Interfaces',key,'access')
for key in ['Connection analysis','Cross-dataset','Similarity','Visualization','EM–LM integration']:e('Web UI',key,'provides')
# Threshold admission also applies to networks; explain this in node information
# instead of repeating a diagonal configuration connector across the path leaves.
E[:]=[r for r in E if (r['source'],r['target'])!=('Thresholding','Network extraction')]
N['Network extraction']['details']+=' Synapse-count, connection-ratio and combined admission criteria also apply.'
# Hub-and-spoke modules with orthogonal local grids for aligned branch details.
# Each section reads outward from Web UI; siblings share a row or a column.
positions={
 'Web UI':(0,0),'DROCAT':(0,-850),'Interfaces':(0,-600),
 'Python API / CLI':(-350,-350),'Agent skills':(350,-350),
 'Connection analysis':(-600,-180),'Network extraction':(-950,-650),
 'Path selection':(-1250,-600),'Search level':(-1250,-300),'Thresholding':(-1250,0),
 'Shortest':(-1550,-720),'Strongest':(-1550,-620),'Complete':(-1550,-520),
 'BodyId-level':(-1550,-350),'Type-level':(-1550,-250),
 'Synapse count':(-1550,-100),'Connection ratio':(-1550,0),'Combined criteria':(-1550,100),
 'Cross-dataset':(600,-180),'Type mapping':(950,-550),'Type validation':(1250,-550),
 'Connection comparison':(950,-150),'Conservation / uniqueness':(1250,-250),'Threshold / density alignment':(1250,-50),
 'Similarity':(-600,350),'Morphology':(-950,350),'Connectivity':(-950,650),
 'Morphology retrieval':(-1250,260),'Morphology comparison':(-1250,360),
 'Connectivity homolog search':(-1250,550),'Connectivity comparison':(-1250,670),
 'Visualization':(600,350),'Neuron skeletons':(950,350),'Interactive graphics':(950,700),
 'Interactive 3D':(1250,250),'PNG portraits':(1250,350),'MP4 / GIF':(1250,450),
 'Networks':(1250,600),'Heatmaps':(1250,700),'Sankey diagrams':(1250,800),
 'EM–LM integration':(0,650),'NeuronBridge tools':(-350,950),'FlyLight imagery retrieval':(450,950),
 'Find Lines':(-650,1150),'Find Neurons':(-350,1150),'Co-labeling analysis':(-50,1150),
 'Download / summaries':(600,1150),
}
for key,x in zip(['NeuPrint datasets','FlyWire FAFB v783','BANC releases','NeuronBridge resource','FlyLight resource'],[-600,-300,0,300,600]):positions[key]=(x,-1120)
major={'Connection analysis','Cross-dataset','Similarity','Visualization','EM–LM integration'}
MODULE_COLORS={'connection':'#466fa7','cross':'#a65a73','similarity':'#966c2c','visualization':'#347c79','emlm':'#7e63a5'}
# Use one rounded shape and progressive tint/size/font steps across each branch.
def tint(hexcolor,white):
 rgb=[int(hexcolor[i:i+2],16) for i in (1,3,5)]
 return '#'+''.join(f'{round(v+(255-v)*white):02x}' for v in rgb)
parent_graph=nx.DiGraph()
parent_graph.add_nodes_from(N)
parent_graph.add_edges_from((r['source'],r['target']) for r in E if r['kind'] not in {'informs','resource handoff'})
levels=nx.single_source_shortest_path_length(parent_graph,'Web UI')
for key,v in N.items():
 level=max(0,levels.get(key,2)-1)
 leaf=not any(e['source']==key and e['kind'] not in {'informs','resource handoff'} for e in E)
 step=min(3,max(level,2 if leaf else 0))
 whiten=[0.58,0.76,0.87,0.93][step]
 v.update(x=positions[key][0],y=positions[key][1],width=[242,224,208,198][step],height=[74,66,60,56][step],style_role='module' if key in major else 'detail' if leaf else 'submodule',shape='round-rectangle',color=tint(BORDERS[v['group']],whiten),border=tint(BORDERS[v['group']],0.23+step*0.13),text_color='#19344b',font_size=[21,19,18,17][step],font_weight=[650,600,500,450][step],border_width=[1.8,1.6,1.35,1.1][step])
 if key in major:
  v.update(color=MODULE_COLORS[v['group']],border=MODULE_COLORS[v['group']],text_color='#ffffff')
 if key in ['DROCAT','Web UI']:
  v.update(style_role='core',width=310,height=88,color='#153e60' if key=='DROCAT' else '#195fc2',border='#153e60' if key=='DROCAT' else '#124c9f',text_color='#ffffff',font_size=25,font_weight=700,border_width=3)
 if key not in levels and key not in ['DROCAT','Web UI']:
  v.update(color=COLORS[v['group']],width=224,height=62,font_size=18,font_weight=550)
N['DROCAT']['label']='DROCAT'
N['Web UI']['label']='web UI'
N['Connection analysis']['label']='Connection'
N['Agent skills']['label']='Agent-side skills'
N['NeuronBridge resource']['label']='NeuronBridge'
N['FlyLight resource']['label']='FlyLight'
N['Python API / CLI']['details']='Programmatic access to DROCAT analyses; shown as a compact peer interface.'
# Slight horizontal compression gives the radial arrangement portrait proportions
# while retaining the node geometry and the central hub.
for v in N.values():
 v['x']=round(v['x']*0.82,2)
 v['y']=round(v['y']*1.2,2)

# Keep the author's topology and radial organisation, using a coherent local grid.
# Source positions are retained in the refinement table, never overwritten.
user_layout=OUT/'user_adjusted_layout.json'
user_positions={key:{'x':v['x'],'y':v['y']} for key,v in N.items()}
if user_layout.exists():
 raw_user=json.loads(user_layout.read_text())
 user_positions={item['id']:item['position'] for item in raw_user['state']['positions']}
 user_positions['Connection analysis']=user_positions.pop('Connection',user_positions.get('Connection analysis'))
 if not set(N).issubset(user_positions):raise ValueError('Author layout is missing workflow node IDs')

aligned_positions={
 'DROCAT':(0,-900),'Interfaces':(0,-680),'Web UI':(0,0),
 'Python API / CLI':(-300,-680),'Agent skills':(300,-680),
 'Connection analysis':(-300,-245),'Cross-dataset':(300,-245),
 'Similarity':(-300,375),'Visualization':(300,375),
 'EM–LM integration':(0,650),
 'Network extraction':(-300,-440),
 'Path selection':(-600,-480),'Search level':(-600,-245),'Thresholding':(-600,-10),
 'Type mapping':(600,-440),'Type validation':(900,-440),
 'Connection comparison':(600,-50),
 'Conservation / uniqueness':(900,-110),'Threshold / density alignment':(900,10),
 'Morphology':(-600,240),'Connectivity':(-600,510),
 'Morphology retrieval':(-900,195),'Morphology comparison':(-900,285),
 'Connectivity homolog search':(-900,465),'Connectivity comparison':(-900,555),
 'Neuron skeletons':(600,240),'Interactive graphics':(600,510),
 'NeuronBridge tools':(-300,850),'FlyLight imagery retrieval':(300,850),
}
for key,x in zip(['NeuPrint datasets','FlyWire FAFB v783','BANC releases','NeuronBridge resource','FlyLight resource'],[-540,-270,0,270,540]):aligned_positions[key]=(x,-1120)
for keys,ys in [(['Shortest','Strongest','Complete'],[-570,-480,-390]),(['BodyId-level','Type-level'],[-290,-200]),(['Synapse count','Connection ratio','Combined criteria'],[-100,-10,80])]:
 for key,y in zip(keys,ys):aligned_positions[key]=(-900,y)
for keys,ys in [(['Interactive 3D','PNG portraits','MP4 / GIF'],[150,240,330]),(['Networks','Heatmaps','Sankey diagrams'],[420,510,600])]:
 for key,y in zip(keys,ys):aligned_positions[key]=(900,y)
for key,x in zip(['Find Lines','Find Neurons','Co-labeling analysis','Download / summaries'],[-540,-300,-60,300]):aligned_positions[key]=(x,1050)
# Keep the mirrored analytical columns compact; the denser bottom families
# retain their own 240-unit spacing, and the five inputs use a 260-unit pitch.
for key,(x,y) in list(aligned_positions.items()):
 if key not in {'NeuronBridge tools','FlyLight imagery retrieval','Find Lines','Find Neurons','Co-labeling analysis','Download / summaries'}:
  x={-900:-840,-600:-560,-300:-280,300:280,600:560,900:840,-540:-520,-270:-260,270:260,540:520}.get(x,x)
  aligned_positions[key]=(x,y)
assert set(aligned_positions)==set(N)
REFINEMENTS=[]
for key,v in N.items():
 x,y=aligned_positions[key];old=user_positions[key]
 v.update(x=x,y=y)
 REFINEMENTS.append({'node':key,'user_x':old['x'],'user_y':old['y'],'refined_x':x,'refined_y':y})

# Attach branch fans to border ports, rather than diagonally to every centre.
# Percent endpoints remain relative to nodes when dragged/resized in the viewer.
def assign_edge_anchors():
 from collections import defaultdict
 sides=defaultdict(list)
 for row in E:
  a,b=row['source'],row['target'];dx=N[b]['x']-N[a]['x'];dy=N[b]['y']-N[a]['y']
  vertical=(a in {'DROCAT','EM–LM integration','NeuronBridge tools','FlyLight imagery retrieval'} or (a=='Interfaces' and b=='Web UI') or b=='Network extraction' or row['kind']=='input' or (a=='Web UI' and b=='EM–LM integration'))
  if vertical:src,dst=('bottom','top') if dy>0 else ('top','bottom')
  else:src,dst=('right','left') if dx>0 else ('left','right')
  row['source_side'],row['target_side']=src,dst
  sides[(a,'source',src)].append(row);sides[(b,'target',dst)].append(row)
 for (node,end,side),rows in sides.items():
  rows.sort(key=lambda r:N[r['target'] if end=='source' else r['source']]['y' if side in {'left','right'} else 'x'])
  for i,row in enumerate(rows):
   offset=0 if len(rows)==1 else -20+40*i/(len(rows)-1)
   point={'left':(-50,offset),'right':(50,offset),'top':(offset,-50),'bottom':(offset,50)}[side]
   row[end+'_anchor']=f'{point[0]:g}% {point[1]:g}%'
 # The central hub gets separate diagonal ports for its four radial branches.
 for row in E:
  if row['source']=='Web UI' and row['target'] in {'Connection analysis','Cross-dataset','Similarity','Visualization'}:
   row['source_anchor'],row['target_anchor']={
    'Connection analysis':('-25% -50%','0% 50%'),
    'Cross-dataset':('25% -50%','0% 50%'),
    'Similarity':('-25% 50%','0% -50%'),
    'Visualization':('25% 50%','0% -50%'),
   }[row['target']]
  if row['source'] in {'Cross-dataset','Visualization','Similarity'}:
   upper=row['target'] in {'Type mapping','Neuron skeletons','Morphology'}
   horizontal=-50 if row['source']=='Similarity' else 50
   row['source_anchor']=f'{horizontal}% {-20 if upper else 20}%'
   row['target_anchor']='0% 50%' if upper else '0% -50%'
  if row['source']=='Connection analysis' and row['target'] in {'Path selection','Thresholding'}:
   upper=row['target']=='Path selection'
   row['source_anchor']='-50% -20%' if upper else '-50% 20%'
   row['target_anchor']='0% 50%' if upper else '0% -50%'
assign_edge_anchors()
assert nx.is_tree(nx.Graph([(r['source'],r['target']) for r in E]))

# Latest author export is the delivered baseline; retain its full native state.
current_layout=OUT/'author_current_layout.json'
author_state=json.loads(current_layout.read_text())['state'] if current_layout.exists() else None
if author_state:
 latest_positions={v['id']:v['position'] for v in author_state['positions']}
 if set(latest_positions)!=set(N):raise ValueError('Current author layout node IDs differ')
 for key,v in N.items():v.update(latest_positions[key])
 for row in REFINEMENTS:row.update(refined_x=N[row['node']]['x'],refined_y=N[row['node']]['y'])

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 if REFINEMENTS:
  with (OUT/'user_layout_refinements.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(REFINEMENTS[0]));w.writeheader();w.writerows(REFINEMENTS)
 if SOURCE.resolve() != (OUT/'source_edge_list.csv').resolve(): shutil.copy2(SOURCE,OUT/'source_edge_list.csv')
 with (OUT/'workflow_edges.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=['source','target','weight','kind','description','source_info','target_info','source_anchor','target_anchor'],extrasaction='ignore');wr.writeheader()
  for row in E:
   wr.writerow({**row,'source_info':json.dumps({'Description':N[row['source']]['details'],'UI entry':N[row['source']]['ui_entry']}),'target_info':json.dumps({'Description':N[row['target']]['details'],'UI entry':N[row['target']]['ui_entry']})})
 with (OUT/'workflow_nodes.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(next(iter(N.values()))));wr.writeheader();wr.writerows(N.values())
 G=nx.DiGraph()
 for key,v in N.items():G.add_node(key,label=v['label'],group=v['group'],color=v['color'],shape='round-square',position={'x':v['x'],'y':v['y']})
 for row in E:G.add_edge(row['source'],row['target'],weight=1)
 groups=[{'name':k,'label':k.title(),'color':v} for k,v in COLORS.items()]
 vp=VisualizePath(path_file=None,output_folder=str(OUT),generate_empty_network=True,showfig=False,verbose=False,node_label_fit='none',node_shape='round-square',node_groups=groups,node_dataset_info={k:{'Description':v['details'],'UI entry':v['ui_entry'],'Backend':v['backend']} for k,v in N.items()},edge_labels={(r['source'],r['target']):{'Relationship':r['kind'],'Explanation':r['description']} for r in E},edge_width_scale='none',edge_weight_label='relation',metric_option_label='Workflow relation',network_role_legend=False,save_data_matrices=False,output_format='csv')
 htmlpath=OUT/'workflow_network.html'
 vp._plot_cytoscape_network(G,str(htmlpath),layout='mapping',open_browser=False)
 seed={'nodes':N,'edges':E,'authorState':author_state}
 (OUT/'workflow_layout.json').write_text(json.dumps(seed,indent=2)+'\n')
 # Artifact-level design seed; calls the real Cytoscape/vispath renderer. No toolkit code is modified.
 js='''<script>
window.WORKFLOW_SPEC=__PAYLOAD__;
(function(){let count=0; const timer=setInterval(()=>{if(typeof cy==='undefined'){if(++count>200)clearInterval(timer);return;}clearInterval(timer);
const spec=window.WORKFLOW_SPEC;
// The native viewer may have restored storage before this design seed runs.
// Capture the intended full state before applying initial stylesheet defaults.
let workflowStartupState=spec.authorState;
try{
 const embedded=document.getElementById('workflow-saved-state');
 const cached=localStorage.getItem(LAYOUT_STORAGE_KEY);
 if(embedded)workflowStartupState=JSON.parse(embedded.textContent);
 if(cached){
  const saved=JSON.parse(cached);
  if(!embedded || Date.parse(saved.timestamp)>Date.parse(workflowStartupState.timestamp))workflowStartupState=saved;
 }
}catch(err){console.warn('Workflow saved state could not be read',err);}
// Seed defaults as stylesheet/data mappings, not element-level style bypasses.
// Subsequent native ribbon controls can therefore replace the same properties.
cy.batch(()=>{
for(const [id,n] of Object.entries(spec.nodes)){
 const el=cy.getElementById(id);el.position({x:n.x,y:n.y});
 el.data({workflow_width:n.width,workflow_height:n.height,workflow_shape:n.shape,workflow_fill:n.color,workflow_border:n.border,workflow_border_width:n.border_width,workflow_text:n.text_color,workflow_font_size:n.font_size,workflow_font_weight:n.font_weight,workflow_text_width:n.width-22});
}
for(const e of spec.edges){
 const el=cy.edges().filter(x=>x.source().id()===e.source&&x.target().id()===e.target);
 const advisory=['informs','configures','optional evidence'].includes(e.kind);
 el.data({workflow_relation:e.kind,workflow_line_color:advisory?'#ba6c89':e.kind==='access'?'#365e86':'#7f91a5',workflow_line_style:advisory?'dashed':'solid',workflow_source_anchor:e.source_anchor,workflow_target_anchor:e.target_anchor});
}
});
cy.style().selector('node').style({'width':'data(workflow_width)','height':'data(workflow_height)','shape':'data(workflow_shape)','background-color':'data(workflow_fill)','background-opacity':1,'border-color':'data(workflow_border)','border-width':'data(workflow_border_width)','color':'data(workflow_text)','label':'data(label)','font-size':'data(workflow_font_size)','font-weight':'data(workflow_font_weight)','text-wrap':'wrap','text-max-width':'data(workflow_text_width)','text-valign':'center','text-halign':'center','text-outline-width':0,'padding':6}).selector('edge').style({'line-color':'data(workflow_line_color)','target-arrow-color':'data(workflow_line_color)','line-style':'data(workflow_line_style)','target-arrow-shape':'triangle','curve-style':'straight','source-endpoint':'data(workflow_source_anchor)','target-endpoint':'data(workflow_target_anchor)','opacity':1,'label':''}).update();
// Categorical relations start at constant width; the ribbon owns the live width.
const wasRestoring=restoringHistoryState;restoringHistoryState=true;
try{
 document.getElementById('edgeWidthScale').value='none';
 document.getElementById('edgeWidthSlider').value='1.6';
 updateEdgeWidths();updateEdgeWidth('1.6');
 setEdgeAnchorMode('center');
 applyEdgeRouteMode('straight');
}finally{restoringHistoryState=wasRestoring;}
cy.layout({name:'preset',fit:false}).run();cy.fit(null,65);
// Preserve stylesheet-based defaults and later global edits in native saved
// states/history, alongside the viewer's own per-element overrides.
const workflowCapture=captureNetworkState;
captureNetworkState=function(){const state=workflowCapture();state.workflowStylesheet=cy.style().json();return state;};
const workflowApply=applyNetworkState;
applyNetworkState=function(state){workflowApply(state);if(state&&state.workflowStylesheet){cy.style().fromJson(state.workflowStylesheet).update();refreshEdgeStyles(false);}};
// Undo/redo uses captureState/restoreState, separately from Save/Load.
const workflowHistoryCapture=captureState;
captureState=function(){const state=workflowHistoryCapture();state.workflowStylesheet=cy.style().json();return state;};
const workflowHistoryRestore=restoreState;
restoreState=function(state){workflowHistoryRestore(state);if(state&&state.workflowStylesheet){cy.style().fromJson(state.workflowStylesheet).update();refreshEdgeStyles(false);}};
// Initial defaults are not user actions; discard native startup-only history.
undoStack=[];redoStack=[];updateUndoRedoButtons();
window.WORKFLOW_ORIGINAL_STYLE=JSON.parse(JSON.stringify(cy.style().json()));
window.restoreWorkflowStyling=function(recordHistory=true){
 if(recordHistory)pushHistory('Restore workflow styling');
 cy.nodes().removeStyle('width height shape background-color background-opacity border-color border-width color font-size font-weight text-max-width');
 cy.style().fromJson(window.WORKFLOW_ORIGINAL_STYLE).update();
 document.getElementById('nodeShapeSelect').value='round-square';globalNodeShape='round-square';
 document.getElementById('edgeWidthSlider').value='1.6';document.getElementById('edgeWidthScale').value='none';
 const previous=restoringHistoryState;restoringHistoryState=true;
 try{updateEdgeWidths();updateEdgeWidth('1.6');}finally{restoringHistoryState=previous;}
 refreshEdgeStyles(false);
};
document.getElementById('workflow-restore-style')?.remove();
const restoreButton=document.createElement('button');restoreButton.id='workflow-restore-style';restoreButton.textContent='Restore workflow styling';restoreButton.title='Restore original node shapes, sizes and colours while keeping current positions';restoreButton.style.cssText='position:fixed;right:16px;bottom:44px;z-index:2100;background:#edf3fa;border:1px solid #8ca6bf;border-radius:6px;padding:7px 12px;color:#24476b;cursor:pointer';restoreButton.onclick=()=>window.restoreWorkflowStyling();document.body.appendChild(restoreButton);
// Apply full author/saved state LAST, after default geometry and styles.
if(workflowStartupState)applyNetworkState(workflowStartupState);
undoStack=[];redoStack=[];updateUndoRedoButtons();
// Portable capture/download now lives in the shared DROCAT backend.
window.buildWorkflowHTML=function(){return buildPortableNetworkHTML();};
window.saveWorkflowHTML=function(){saveLayout();};
document.getElementById('workflow-save-html')?.remove();
const saveHtmlButton=document.createElement('button');saveHtmlButton.id='workflow-save-html';saveHtmlButton.textContent='Save HTML';saveHtmlButton.title='Download a portable HTML containing the current layout, styling and anchors';saveHtmlButton.style.cssText='position:fixed;right:16px;bottom:84px;z-index:2100;background:#195fc2;border:1px solid #124c9f;border-radius:6px;padding:8px 16px;color:white;cursor:pointer';saveHtmlButton.onclick=()=>window.saveWorkflowHTML();document.body.appendChild(saveHtmlButton);
window.WORKFLOW_READY=true;
},50);})();
</script>'''.replace('__PAYLOAD__',json.dumps(seed).replace('<','\\u003c'))
 html=htmlpath.read_text().replace('<title>Neural Pathway Network</title>','<title>DROCAT workflow</title>')
 # Artifact-only correction: native draggable corner/centre anchors must use
 # the visible padded outer border, not just the node's content dimensions.
 # Guard exact substitutions so a future toolkit change fails visibly.
 old_half="return [(node.numericStyle('width') || fallback) / 2,\n                    (node.numericStyle('height') || fallback) / 2];"
 new_half="return [(node.outerWidth() || fallback) / 2,\n                    (node.outerHeight() || fallback) / 2];"
 rim_begin=html.index('const nodeHalfSizes =')
 rim_end=html.index('};',rim_begin)+2
 rim_helper=html[rim_begin:rim_end]
 if rim_helper.count(old_half)!=1:raise RuntimeError('Native rim helper changed; re-review visible-border correction')
 html=html[:rim_begin]+rim_helper.replace(old_half,new_half)+html[rim_end:]
 old_radius='const r = Math.min(hw / 2, hh / 2, 8);'
 new_radius="const borderHalf = (node.numericStyle('border-width') || 0) / 2; const r = Math.min((hw - borderHalf) / 2, (hh - borderHalf) / 2, 8) + borderHalf;"
 if html.count(old_radius)!=2:raise RuntimeError('Native round-corner helpers changed; re-review visible-border correction')
 html=html.replace(old_radius,new_radius)

 banner='<div style="position:fixed;bottom:0;left:0;right:0;z-index:2000;background:#f5f8fc;border-top:1px solid #d9e2ed;padding:7px 16px;font:13px Arial;color:#39526b">DROCAT workflow · categorical relations (all weights = 1) · dark nodes: core · progressively lighter rounded nodes: module to detail · hover nodes for details · editable vispath network</div>'
 html=html.replace('</body>',banner+js+'</body>')
 # Keep the viewer storage key across artifact regeneration so user-saved
 # browser layouts remain available when this exact HTML is reopened.
 continuity=OUT/'viewer_continuity.json'
 if continuity.exists():
  storage_key=json.loads(continuity.read_text())['storage_key']
  import re
  html=re.sub(r"const LAYOUT_STORAGE_KEY = '[^']+'", 'const LAYOUT_STORAGE_KEY = '+json.dumps(storage_key),html)
 htmlpath.write_text(html)
 record=be.RECORDS/'2026-11-09_DROCAT-workflow-viz';be.write_provenance(record)
 manifest={'date':'2026-11-09','kind':'radial editorial capability diagram','nodes':len(N),'edges':len(E),'layout':'Author radial structure refined on harmonic local rows and columns','source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'renderer':'vispath_pkg.VisualizePath._plot_cytoscape_network','script':str(Path(__file__).relative_to(be.PROJECT)),'user_changes':['Interfaces node between DROCAT and Web UI, with CLI/skills siblings','Radial module hubs; sibling leaves aligned in local rows or columns','Smooth module-to-detail tint, size and border progression','Five flat inputs directly to DROCAT','No waypoints; straight connectors','Core/module/detail styles; highlight DROCAT and Web UI','Flatten connection analysis; omit reviewed groups and morphology qualification','Remove Find Lines to FlyLight cross-link; use border ports for straight branch fans','Web UI centred; remove shared-backend and customization nodes','Remove search scope and budgets','Remove fixed/adaptive threshold policy','Keep shortest, strongest and complete together','Separate bodyId-level and type-level search','Centre incoming arrows on flat faces; keep ports clear of rounded corners','FlyLight has Download / summaries as its sole detail node','Native snapped anchors use visible padded outer rim, including border radius','Five module roots use darker group colours and white text'],'outputs':str(OUT.relative_to(be.PROJECT))}
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 (record/'record.md').write_text('# DROCAT workflow visualization\n\nDate: 2026-11-09.\n\nUpdated the author edge list and rendered a conceptual network using the DROCAT vispath backend. No connectome data or measurements.\n\nScript: `analysis/240_drocat_workflow_viz.py`. Outputs: `data/DROCAT-workflow-viz/`.\n\n'+json.dumps(manifest,indent=2)+'\n')
 (OUT/'README.md').write_text('''# DROCAT workflow network

Open **workflow_network.html** for the editable vispath network. The latest author export author_current_layout.json supplies the baseline full view state. Both Save HTML buttons use the shared DROCAT backend to download a portable HTML containing the current graph, positions, styles, geometry, anchors and viewport. Browser storage is optional. Startup restores the latest saved state: an embedded HTML state, a newer browser save, or the author baseline. This revision preserves the author layout from user_adjusted_layout.json, with paired module rows, aligned input/interface rows, regular sibling spacing and parents centred on their child groups. Path analysis, Reviewed neuron groups and Optional morphology qualification are omitted. Connection analysis directly contains Path selection, Search level, Thresholding and Network extraction. No Find Lines-to-FlyLight handoff edge remains. FlyLight retains Download / summaries as its sole detail node, centred below its parent. Branch fans use flat-face border anchors with straight lines and no waypoints. Native snapped and centre-directed anchors use the padded node outer size and the outer rounded-border radius. Incoming module arrows land at the middle of the horizontal face, and fan ports stay within the middle 40% of each side to avoid rounded corners. The source layout is preserved unchanged; user_layout_refinements.csv records every coordinate change. Corrupted square-node stylesheet defaults from the source export are replaced by the original workflow styling. Undo/redo now captures and restores the stylesheet, and Restore workflow styling recovers the original appearance without resetting positions. Interfaces links DROCAT to Web UI, Python API / CLI and Agent-side skills. The SVG follows the content bounding box. The five inputs connect directly to DROCAT. All connectors initially use straight routing with no waypoints. Styles are seeded through stylesheet/data defaults, so the native width, size, shape and other appearance controls remain adjustable. Dark-filled DROCAT and Web UI nodes mark the core. The five module roots use moderately dark group colours with white text; submodules and details retain lighter tints. All nodes share a rounded shape; fill tint, size, border and font weight soften progressively from modules through submodules to details. Node colours identify capability groups; hover nodes for descriptions, UI entry points and backend names. Edge hover describes the relationship. All edge weights are categorical placeholders, not counts or evidence strengths.

Files: `source_edge_list.csv` (unchanged author input), `workflow_edges.csv` (updated, includes relation kinds and additive node info), `workflow_nodes.csv` (unique IDs, display labels, colours, positions and details), `workflow_layout.json` (reproducible design seed), `workflow_network.svg` and `.png` (exports of the actual vispath network), `workflow_network-layout.json` (viewer state), `manifest.json` (source hash and generation details).

The graph is a comprehensive capability structure rather than a strict UI tree. Shortest, Strongest and Complete are path-selection capabilities and can overlap. BodyId-level and Type-level are search levels, distinct from display aggregation. Thresholding has Synapse count, Connection ratio and Combined criteria only. Search scope/budgets and fixed/adaptive policies are omitted as requested.

The Web UI is the central capability entrance; connectome/experimental-resource grouping nodes are removed. Python API / CLI and Agent-side skills are compact sibling entrances under Interfaces. Shared-backend and customization nodes are omitted for clarity. Agent skills orchestrate calls and scripts. Repeated Comparison/Find Similar names use distinct node IDs. Type mapping connects to validation. Reviewed membership remains a backend concept described in node information, without an additional diagram node. The density-alignment node describes cross-dataset comparison, not a path threshold policy. EM–LM forward/inverse searches are separate and FlyLight includes imagery retrieval. Node details disclose that NeuronBridge coverage is release-specific.

Reproduce: run `analysis/240_drocat_workflow_viz.py` with the drocat-4.5.0 Python environment, then run `node data/DROCAT-workflow-viz/export_vispath.mjs` for the actual canvas exports. Rendering uses the local DROCAT resolved by `drocat_backend.py`; no backend modules were copied or edited. This is an editorial schematic, not a scientific result or accuracy benchmark.
''')
 print(json.dumps(manifest))
if __name__=='__main__': main()
