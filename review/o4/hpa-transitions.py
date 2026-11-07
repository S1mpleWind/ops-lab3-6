import json,datetime
p='/home/sbse/lab3/review/o4/kubernetes-states.jsonl';last=None
for line in open(p):
 r=json.loads(line);items=r.get('hpa',{}).get('items',[])
 if not items:continue
 s=items[0].get('status',{});conditions=s.get('conditions',[]);a=next((x for x in conditions if x.get('type')=='ScalingActive'),{})
 m=s.get('currentMetrics',[]);cpu=next((x.get('resource',{}).get('current',{}).get('averageUtilization') for x in m if x.get('type')=='Resource'),None)
 pods=r.get('pods',{}).get('items',[]);ready=sum(any(c.get('type')=='Ready' and c.get('status')=='True' for c in p.get('status',{}).get('conditions',[])) for p in pods)
 k=(s.get('currentReplicas'),s.get('desiredReplicas'),len(pods),ready,a.get('status'),a.get('reason'))
 if k!=last:print(r['time'],k,'cpu',cpu);last=k
