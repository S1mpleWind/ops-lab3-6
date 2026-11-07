from pathlib import Path
import io,tarfile,json,hashlib
root=Path('/home/sbse/lab3');out=root/'review/o4';out.mkdir(exist_ok=True)
b=io.BytesIO()
with tarfile.open(fileobj=b,mode='w') as t:
 for src,dest in [(root/'bin/enrolld','enrolld'),(out/'launcher','launcher')]:
  data=src.read_bytes();x=tarfile.TarInfo(dest);x.mode=0o755;x.size=len(data);t.addfile(x,io.BytesIO(data))
layer=b.getvalue();ld=hashlib.sha256(layer).hexdigest()
config={'architecture':'amd64','os':'linux','config':{'Entrypoint':['/launcher'],'WorkingDir':'/','Env':['PATH=/']},'rootfs':{'type':'layers','diff_ids':['sha256:'+ld]}}
c=json.dumps(config,separators=(',',':')).encode();cn=hashlib.sha256(c).hexdigest()+'.json'
manifest=json.dumps([{'Config':cn,'RepoTags':['docker.io/library/enrolld-lab3:local'],'Layers':['layer.tar']}]).encode()
with tarfile.open(out/'enrolld-image.tar','w') as t:
 for name,data in [(cn,c),('layer.tar',layer),('manifest.json',manifest)]:
  x=tarfile.TarInfo(name);x.size=len(data);t.addfile(x,io.BytesIO(data))
(out/'image-sha256.txt').write_text(hashlib.sha256((out/'enrolld-image.tar').read_bytes()).hexdigest()+'  enrolld-image.tar\n')
