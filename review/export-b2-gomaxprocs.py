import json,urllib.parse,urllib.request
from pathlib import Path
root=Path('/home/sbse/lab3');q='go_gomaxprocs{job="instances"}'
a={'query':q,'start':1793959208,'end':1793959838,'step':5}
u='http://127.0.0.1:19090/api/v1/query_range?'+urllib.parse.urlencode(a)
r=json.load(urllib.request.urlopen(u,timeout=30));(root/'runs/b2-cpu/prometheus/gomaxprocs.json').write_text(json.dumps({'request':a,'response':r},indent=2)+'\n')
for x in r['data']['result']:print(x['metric'].get('instance'),sorted(set(v for _,v in x['values'])))
