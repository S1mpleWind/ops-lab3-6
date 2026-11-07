import json
p='/home/sbse/lab3/review/o4/kubernetes-states.jsonl'
r=json.loads(open(p).read().splitlines()[-1])
for x in r.get('hpa',{}).get('items',[]):
 print('HPA',json.dumps(x.get('status',{}),ensure_ascii=False))
for x in r.get('pods',{}).get('items',[]):
 print('POD',x['metadata']['name'],x.get('status',{}).get('phase'),[(c['type'],c['status']) for c in x.get('status',{}).get('conditions',[]) if c['type']=='Ready'])
