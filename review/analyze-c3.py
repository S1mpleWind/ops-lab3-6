import json,statistics
from pathlib import Path
for n in ['c3-slow','c3-outlier']:
 p=Path('/home/sbse/lab3/runs')/n/'prometheus/backend_p99.json'
 d=json.loads(p.read_text());start=d['request']['start'];print(n)
 for series in d['response']['data']['result']:
  data=[float(v) for t,v in series['values'] if start+70<=t<=start+170 and v not in ('NaN','+Inf','-Inf')]
  if data:print(series['metric'].get('backend'),len(data),'median',round(statistics.median(data)*1000,2),'max',round(max(data)*1000,2))
