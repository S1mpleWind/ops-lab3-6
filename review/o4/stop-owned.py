import json,os,signal,time
from pathlib import Path
proc=Path('/proc')
def get():
 out={}
 for d in proc.iterdir():
  if not d.name.isdigit():continue
  try:
   stat=(d/'stat').read_text().rsplit(') ',1)[1].split()
   out[int(d.name)]={'ppid':int(stat[1]),'start':stat[19],'exe':os.readlink(d/'exe'),'cmd':(d/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace').strip()}
  except (OSError,IndexError,ValueError):pass
 return out
p=get();roots=[n for n,v in p.items() if v['exe'].startswith('/var/lib/rancher/k3s/data/') and v['exe'].endswith('/containerd-shim-runc-v2') and '-namespace k8s.io' in v['cmd'] and '/run/k3s/containerd/containerd.sock' in v['cmd']]
children=set();todo=list(roots)
while todo:
 parent=todo.pop()
 for n,v in p.items():
  if v['ppid']==parent and n not in children:children.add(n);todo.append(n)
record={'roots':{str(n):p[n] for n in roots},'descendants':{str(n):p[n] for n in children},'actions':[]}
def send(ids,sig):
 current=get()
 for n in ids:
  if n in current and current[n]['start']==p[n]['start']:
   try:os.kill(n,sig);record['actions'].append({'pid':n,'signal':sig.name})
   except ProcessLookupError:pass
send(children,signal.SIGTERM);time.sleep(8);send(children,signal.SIGKILL);send(roots,signal.SIGTERM);time.sleep(3);send(roots,signal.SIGKILL)
Path('/home/sbse/lab3/review/o4/targeted-process-stop.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print('k3s shims:',len(roots),'descendants:',len(children),'signals:',len(record['actions']))
