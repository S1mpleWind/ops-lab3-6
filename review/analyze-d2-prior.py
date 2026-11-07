import json,datetime
p='/home/sbse/lab3/runs/d2-heal/prometheus/prior-window-start-times.json'
r=json.load(open(p))['response']['data']['result']
for s in r:
 last=None
 for t,v in s['values']:
  if v!=last:
   print(s['metric'].get('instance'),datetime.datetime.fromtimestamp(t).astimezone().isoformat(),v)
   last=v
