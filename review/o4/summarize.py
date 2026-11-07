"""Summarize O4 Kubernetes snapshots; keep raw JSONL untouched."""
from pathlib import Path
import csv,json
root=Path('/home/sbse/lab3');run=root/'runs/o4-hpa'
phase=[x for x in csv.DictReader((run/'steps.csv').open()) if x['step']!='all']
start=float(phase[0]['start_unix']);end=float(phase[-1]['end_unix'])
samples=[]
for line in (run/'kubernetes-states.jsonl').open():
 r=json.loads(line);t=r['unix']
 if t>end:break
 pods=r.get('pods',{}).get('items',[]);hpas=r.get('hpa',{}).get('items',[])
 pods=[p for p in pods if p.get('metadata',{}).get('labels',{}).get('app')=='enrolld']
 ready=sum(any(c.get('type')=='Ready' and c.get('status')=='True' for c in p.get('status',{}).get('conditions',[])) for p in pods)
 h=hpas[0].get('status',{}) if hpas else {}
 samples.append({'t':t,'pods':len(pods),'ready':ready,'desired':h.get('desiredReplicas'),'current':h.get('currentReplicas'),'names':[p['metadata']['name'] for p in pods]})
if not samples:raise SystemExit('No Pod snapshots')
before=[x for x in samples if x['t']<=start]
if not before and samples[0]['t']-start>15:raise SystemExit('First snapshot too late to estimate startup')
prev=max(before,key=lambda x:x['t']) if before else samples[0]
initial_extrapolated=max(0.0,prev['t']-start)
cursor=start;minutes=0;changes=[];key=None
for x in [x for x in samples if x['t']>start]+[{'t':end,'pods':0,'ready':0,'desired':None,'current':None,'names':[]}]:
 t=min(end,x['t']);minutes+=prev['pods']*(t-cursor)/60;cursor=t
 k=(x['pods'],x['ready'],x['desired'],x['current'])
 if t<end and k!=key:
  changes.append({'seconds':round(t-start,1),**{n:x[n] for n in ['pods','ready','current','desired','names']}});key=k
 prev=x
 if t>=end:break
out={'approx_pod_minutes':round(minutes,2),'initial_extrapolated_seconds':round(initial_extrapolated,3),'method':'Left-step integration of present Pods, 5s polling plus API time; not exact creation timestamps. Includes unready Pods. If the first snapshot is shortly after the start, its count is extrapolated backward as stated.','start':start,'end':end,'changes':changes}
(run/'pod-state-summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'pod_minutes':out['approx_pod_minutes'],'changes':changes},ensure_ascii=False,indent=2))
