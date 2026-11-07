"""Summarize O3 runs and their time-aligned disk/cgroup evidence; raw files stay intact."""
from pathlib import Path
import csv,json,datetime,statistics,re
root=Path('/home/sbse/lab3'); names=['o3-write-fixed2-512','o3-write-cpu-512','o3-write-qps-512','o3-write-four-512']
samples=[];stamp=None;headers=None
for line in (root/'review/o3-iostat.log').read_text(errors='replace').splitlines():
 if re.match(r'^\d{4}-\d\d-\d\dT',line):
  try:stamp=datetime.datetime.strptime(line.strip(),'%Y-%m-%dT%H:%M:%S%z').timestamp()
  except ValueError:stamp=None
 elif line.startswith('Device '):headers=line.split()
 elif line.startswith('vda ') and stamp is not None and headers:
  vals=line.split()
  if len(vals)==len(headers):
   try:samples.append((stamp,{k:float(v) for k,v in zip(headers[1:],vals[1:])}))
   except ValueError:pass
out={}
for name in names:
 d=root/'runs'/name
 rows=[x for x in csv.DictReader((d/'steps.csv').open()) if x['step']!='all']
 peak=max(rows,key=lambda x:float(x['target_rps']))
 start=float(peak['start_unix']);end=float(peak['end_unix'])
 disk=[v for t,v in samples if start+5<=t<end]
 instances=list(csv.DictReader((d/'instances.csv').open())) if (d/'instances.csv').exists() else []
 deaths=[{'seconds':round(int(x['unix_ms'])/1000-float(rows[0]['start_unix']),1),'instance':x['instance'],'detail':x['detail']} for x in instances if x['event']=='died' and float(rows[0]['start_unix'])<=int(x['unix_ms'])/1000<float(rows[-1]['end_unix'])]
 summary=(d/'summary.md').read_text();m=re.search(r'缺口共 (\d+) 秒',summary)
 disk_stats={}
 for key in ('w/s','f/s','f_await','w_await','aqu-sz','%util'):
  values=[x[key] for x in disk if key in x]
  if values:disk_stats[key]={'mean':round(statistics.mean(values),3),'max':round(max(values),3)}
 out[name]={'peak':peak,'gap_seconds':int(m.group(1)) if m else 0,'deaths':deaths,'iostat_window':{'start':start+5,'end':end,'samples':len(disk),'metrics':disk_stats},'source_files':[str(d.relative_to(root)/x) for x in ('steps.csv','timeline.csv','summary.md','instances.csv')],'disk_source':'review/o3-iostat.log'}
(root/'review/o3-derived.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
