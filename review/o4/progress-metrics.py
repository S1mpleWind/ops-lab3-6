import json
p='/home/sbse/lab3/review/o4/kubernetes-states.jsonl'
for line in open(p).read().splitlines()[-4:]:
 r=json.loads(line);m=r.get('metrics',{});h=r.get('hpa',{}).get('items',[{}])[0].get('status',{});print('TIME',r['time'],'METRICS',len(m.get('items',[])),m.get('stderr','')[:200], 'CUR',h.get('currentReplicas'),'DES',h.get('desiredReplicas'),'METRIC',h.get('currentMetrics'))
