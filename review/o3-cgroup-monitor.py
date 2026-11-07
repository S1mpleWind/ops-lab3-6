import json,time,glob,signal
running=True
def stop(*_):
 global running
 running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
with open('/dev/shm/lab3-o3-cgroup.jsonl','a') as out:
 while running:
  for directory in glob.glob('/sys/fs/cgroup/system.slice/lab3-inst-*.service'):
   row={'unix':time.time(),'unit':directory.rsplit('/',1)[-1]}
   for name in ('memory.current','memory.max','memory.events','cpu.stat'):
    try:
     with open(directory+'/'+name) as f:row[name]=f.read()
    except OSError:pass
   out.write(json.dumps(row)+'\n')
  out.flush();time.sleep(.5)
