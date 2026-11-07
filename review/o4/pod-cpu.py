import json
p='/home/sbse/lab3/review/o4/kubernetes-states.jsonl'
for line in open(p).read().splitlines()[-3:]:
 r=json.loads(line); print(r['time'])
 for item in r.get('metrics',{}).get('items',[]):
  print(item.get('metadata',{}).get('name'),[(c.get('name'),c.get('usage',{}).get('cpu')) for c in item.get('containers',[])])
