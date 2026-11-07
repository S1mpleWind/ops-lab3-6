import csv,json
p='/home/sbse/lab3/runs/o5-c1/c1-stats.jsonl';t0=1794057709.582
for line in open(p):
 r=json.loads(line);dt=r['unix']-t0
 if not 0<=dt<=7:continue
 for x in csv.DictReader(r['raw_csv'][2:].splitlines()):
  if x.get('svname')=='inst8103':print(round(dt,2),x['status'],x['check_status'],'duration_ms',x['check_duration'],'health',x['check_health'])
