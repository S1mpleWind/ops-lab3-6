import json
from pathlib import Path
p=Path('/dev/shm/lab3-o3-cgroup.jsonl')
units={}
for line in p.open():
 try:r=json.loads(line)
 except ValueError:continue
 u=r['unit']; mem=int(r.get('memory.current','0').strip());ev=dict(x.split() for x in r.get('memory.events','').splitlines())
 z=units.setdefault(u,{'samples':0,'max_mib':0,'max_oom_kill':0})
 z['samples']+=1;z['max_mib']=max(z['max_mib'],round(mem/1048576,2));z['max_oom_kill']=max(z['max_oom_kill'],int(ev.get('oom_kill','0')))
print(json.dumps(units,indent=2))
