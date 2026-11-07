import json,time,urllib.request
from pathlib import Path
root=Path('/home/sbse/lab3/review/o4')
r=json.loads((root/'kubernetes-states.jsonl').read_text().splitlines()[-1])
out={'unix':time.time(),'pods':[]}
for p in r.get('pods',{}).get('items',[]):
 name=p['metadata']['name'];ip=p.get('status',{}).get('podIP');row={'name':name,'podIP':ip}
 if ip:
  try:
   row['metrics']=urllib.request.urlopen('http://'+ip+':8081/metrics',timeout=3).read().decode()
  except Exception as e:row['error']=str(e)
 out['pods'].append(row)
(root/'pod-metrics-snapshot.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for p in out['pods']:
 print(p['name'],p.get('error',''),*[l for l in p.get('metrics','').splitlines() if l.startswith('http_requests_total{') and '/api/courses/' in l],sep='\n')
