"""Compute HAProxy observations from its own stats and the recorded injections."""
import csv,json,statistics
from pathlib import Path
root=Path('/home/sbse/lab3');out={}
for name,tag in [('o5-c1','c1'),('o5-c3','c3')]:
 d=root/'runs'/name
 if not (d/'steps.csv').exists() or not (d/(tag+'-stats.jsonl')).exists():continue
 steps=list(csv.DictReader((d/'steps.csv').open()));phases=[x for x in steps if x['step']!='all'];start=float(phases[0]['start_unix']);end=float(phases[-1]['end_unix'])
 marks=[r for r in csv.DictReader((d/'marks.csv').open()) if start<=int(r['unix_ms'])/1000<end]
 samples=[]
 for line in (d/(tag+'-stats.jsonl')).open():
  r=json.loads(line);raw=r.get('raw_csv','')
  if not raw.startswith('# '):continue
  rows=list(csv.DictReader(raw[2:].splitlines()))
  for x in rows:
   if x.get('pxname')=='lab3_instances' and x.get('svname','').startswith('inst'):
    samples.append({'t':r['unix'],'server':x['svname'],'status':x.get('status',''),'ttime':x.get('ttime',''),'check_status':x.get('check_status',''),'stot':x.get('stot','')})
 result={'source':str(d.relative_to(root)/(tag+'-stats.jsonl')),'marks':marks,'observations':[]}
 for m in marks:
  if m['action'] not in ('kill','pause','slow'):continue
  when=int(m['unix_ms'])/1000;server='inst'+m['target'].rsplit(':',1)[-1]
  next_marks=[int(x['unix_ms'])/1000 for x in marks if int(x['unix_ms'])/1000>when]
  until=min(next_marks) if next_marks else end
  relevant=[x for x in samples if x['server']==server and when<=x['t']<until]
  first=next((i for i,x in enumerate(relevant) if x['status'].startswith('DOWN')),None)
  entry={'action':m['action'],'target':server,'injection_unix':when,'search_until_unix':until}
  if first is None:entry['down_observed']=False
  else:
   x=relevant[first];prev=next((y for y in reversed(samples) if y['server']==server and y['t']<x['t']),None)
   entry.update(down_observed=True,first_down_unix=x['t'],observed_delay_seconds=round(x['t']-when,2),previous_sample_unix=prev['t'] if prev else None)
  result['observations'].append(entry)
 if tag=='c3':
  for server in ('inst8101','inst8102','inst8103'):
   values=[float(x['ttime']) for x in samples if x['server']==server and start+70<=x['t']<=start+170 and x['ttime'] not in ('','-')]
   if values:result.setdefault('ttime_ms_70_170',{})[server]={'median':statistics.median(values),'maximum':max(values),'samples':len(values)}
 out[name]=result
(root/'review/o5/derived.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
