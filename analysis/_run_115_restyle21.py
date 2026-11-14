import importlib.util, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import drocat_backend as be; be.use_drocat(); sys.path.insert(0, str(be.VISPATH))
spec=importlib.util.spec_from_file_location('m115','analysis/115_photo_3pct_production.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.m113.MAPPING=Path('/tmp/mcns_grouped_mapping_21photo.json')
m.m86.set_alpha_rules(0.03)
m.main()
