from pathlib import Path
import socket,time,json,signal,sys,datetime
out=Path(sys.argv[1]);out.parent.mkdir(parents=True,exist_ok=True)
running=True
def stop(*args):
 global running
 running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
with out.open('a') as f:
 while running:
  row={'unix':time.time(),'time':datetime.datetime.now().astimezone().isoformat()}
  try:
   with socket.socket(socket.AF_UNIX) as s:
    s.settimeout(2);s.connect('/home/sbse/lab3/data/haproxy.sock');s.sendall(b'show stat\n');s.shutdown(socket.SHUT_WR)
    chunks=[]
    while True:
     b=s.recv(65536)
     if not b:break
     chunks.append(b)
    row['raw_csv']=b''.join(chunks).decode()
  except Exception as e:row['error']=str(e)
  f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();time.sleep(1)
