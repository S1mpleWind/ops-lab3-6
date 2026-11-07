from pathlib import Path
import time,json,sys,signal,subprocess,datetime
unit,out=sys.argv[1:3];out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
running=True
def stop(*args):
 global running
 running=False
signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
with out.open('a') as f:
 while running:
  p=subprocess.run(['systemctl','show','-p','ControlGroup','--value',unit],capture_output=True,text=True)
  base=Path('/sys/fs/cgroup')/p.stdout.strip().lstrip('/')
  row={'unix':time.time(),'time':datetime.datetime.now().astimezone().isoformat(),'cgroup':str(base)}
  for name in ['cpu.stat','cpu.max','memory.current','memory.max','memory.events','cpuset.cpus.effective']:
   try:row[name]=(base/name).read_text()
   except OSError as e:row[name]=str(e)
  f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();time.sleep(1)
