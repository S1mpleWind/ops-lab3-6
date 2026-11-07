import json,statistics
p='/home/sbse/lab3/runs/o4-hpa/kubernetes-states.jsonl';rows=[json.loads(x) for x in open(p)]
for k in ['pods','hpa','events','metrics']:
 bad=[r for r in rows if 'items' not in r.get(k,{})]
 print(k,'samples',len(rows),'missing',len(bad))
t=[r['unix'] for r in rows];d=[b-a for a,b in zip(t,t[1:])];print('interval median/max seconds',round(statistics.median(d),2),round(max(d),2));print('firstlast',rows[0]['time'],rows[-1]['time'])
