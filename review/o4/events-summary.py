import json,collections
p='/home/sbse/lab3/review/o4/kubernetes-states.jsonl';seen={}
for line in open(p):
 r=json.loads(line)
 for e in r.get('events',{}).get('items',[]):
  if e.get('reason') in ('Unhealthy','FailedGetResourceMetric','SuccessfulRescale','FailedComputeMetricsReplicas'):
   seen[(e.get('reason'),e.get('message'))]=e.get('lastTimestamp')
for (reason,msg),t in seen.items(): print(t,reason,msg[:300])
