import json
from pathlib import Path
p=Path('/home/sbse/lab3/runs/o3-write-one/prometheus')
for name in ['instance_memory','disk_writes','disk_write_bytes','disk_busy','disk_weighted']:
 data=json.loads((p/(name+'.json')).read_text())['response']['data']['result']
 for s in data:
  vals=[float(v) for _,v in s['values'] if v not in ('NaN','+Inf','-Inf')]
  if vals:print(name,s['metric'].get('instance',''),round(max(vals),3))
