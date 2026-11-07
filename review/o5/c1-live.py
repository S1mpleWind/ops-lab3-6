import csv,json
from pathlib import Path
root=Path('/home/sbse/lab3');marks=list(csv.DictReader((root/'data/marks.csv').open()));mark=next(x for x in reversed(marks) if x['action']=='kill');t0=int(mark['unix_ms'])/1000
last=None
for line in (root/'review/o5/c1-stats.jsonl').open():
 r=json.loads(line);raw=r.get('raw_csv','')
 if r['unix']<t0 or not raw.startswith('# '):continue
 for x in csv.DictReader(raw[2:].splitlines()):
  if x.get('svname')=='inst8102':
   status=x['status'];key=status.split()[0]
   if key!=last:print(round(r['unix']-t0,2),status,'check',x['check_status']);last=key
