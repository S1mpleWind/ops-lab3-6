import glob,os,time,json,signal
from pathlib import Path
out=Path('/home/sbse/lab3-runtime-evidence/o3-live-links');out.mkdir(parents=True,exist_ok=True)
seen=set();running=True
def stop(*_):
 global running
 running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
with (out/'links.jsonl').open('a') as mapping:
 while running:
  for name in glob.glob('/home/sbse/lab3/data/inst-*/enroll.log'):
   try:
    st=os.stat(name);key=(st.st_dev,st.st_ino)
    if key in seen:continue
    unit=Path(name).parent.name;dst=out/f'{int(time.time()*1000)}-{unit}-{st.st_ino}.log'
    os.link(name,dst);seen.add(key)
    mapping.write(json.dumps({'unix':time.time(),'source':name,'preserved':str(dst),'inode':st.st_ino})+'\n');mapping.flush()
   except FileNotFoundError:pass
   except OSError as e:
    mapping.write(json.dumps({'unix':time.time(),'source':name,'error':str(e)})+'\n');mapping.flush()
  time.sleep(.25)
