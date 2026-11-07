import os,signal,time,glob
from pathlib import Path
limit_kib=262144
log=Path('/dev/shm/lab3-o3-guard.log')
with log.open('a') as f:
 f.write(f'{time.time()} started threshold_kib={limit_kib}\n');f.flush()
 consecutive=0
 while True:
  info=dict(line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines() if ':' in line)
  avail=int(info['MemAvailable'].split()[0]);consecutive=consecutive+1 if avail<limit_kib else 0
  if consecutive>=2:
   for path in glob.glob('/proc/[0-9]*/cmdline'):
    try:
     cmd=Path(path).read_bytes();pid=int(path.split('/')[2])
     if b'bin/loadgen\0' in cmd and b'runs/o3-write-' in cmd:
      f.write(f'{time.time()} stopped_pid={pid} available_kib={avail}\n');f.flush();os.kill(pid,signal.SIGTERM)
    except (OSError,ValueError):pass
   consecutive=0;time.sleep(5)
  time.sleep(.5)
