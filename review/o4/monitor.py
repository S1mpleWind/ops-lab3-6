"""Record raw Kubernetes states without saving kubeconfig or cluster secrets."""
from pathlib import Path
import subprocess,json,time,datetime,signal,sys
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
running=True
def stop(*args):
 global running
 running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
with (out/'kubernetes-states.jsonl').open('a') as f:
 while running:
  record={'unix':time.time(),'time':datetime.datetime.now().astimezone().isoformat()}
  for label,args in {'pods':['get','pods','-n','lab3','-o','json'],'hpa':['get','hpa','-n','lab3','-o','json'],'events':['get','events','-n','lab3','-o','json'],'metrics':['get','--raw','/apis/metrics.k8s.io/v1beta1/namespaces/lab3/pods']}.items():
   p=subprocess.run(['k3s','kubectl',*args],capture_output=True,text=True,timeout=15)
   try:record[label]=json.loads(p.stdout)
   except ValueError:record[label]={'returncode':p.returncode,'stderr':p.stderr}
  f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush();time.sleep(5)
