import csv,json,urllib.parse,urllib.request
from pathlib import Path
root=Path('/home/sbse/lab3'); name='o3-write-one'; d=root/'runs'/name
rows=[r for r in csv.DictReader((d/'steps.csv').open()) if r['step']!='all']
args={'start':rows[0]['start_unix'],'end':rows[-1]['end_unix'],'step':1}
queries={'disk_write_bytes':'rate(node_disk_written_bytes_total{device="vda"}[30s])','disk_writes':'rate(node_disk_writes_completed_total{device="vda"}[30s])','disk_busy':'rate(node_disk_io_time_seconds_total{device="vda"}[30s])','disk_weighted':'rate(node_disk_io_time_weighted_seconds_total{device="vda"}[30s])'}
out=d/'prometheus';out.mkdir(exist_ok=True)
for name,q in queries.items():
 request={'query':q,**args}; u='http://127.0.0.1:19090/api/v1/query_range?'+urllib.parse.urlencode(request)
 response=json.load(urllib.request.urlopen(u,timeout=30))
 (out/(name+'.json')).write_text(json.dumps({'request':request,'response':response},indent=2)+'\n')
 print(name,len(response['data']['result']))
