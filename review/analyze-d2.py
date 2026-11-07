import json,csv
from pathlib import Path
p=Path('/home/sbse/lab3/runs/d2-heal')
d=json.loads((p/'prometheus/instance_start.json').read_text())
for series in d['response']['data']['result']:
 previous=None; changes=[]
 for t,v in series['values']:
  if v in ('NaN','+Inf','-Inf'):continue
  if previous is not None and v!=previous:changes.append(t)
  previous=v
 print(series['metric'].get('instance'),len(changes),changes)
