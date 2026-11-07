from pathlib import Path
p=Path('/home/sbse/lab3/LAB3.md');s=p.read_text()
a='API临时访问限制和本次集群进程已清理，配置与镜像保留供复现。'
b='API临时访问限制已移除，本次集群应用及shim进程已停止，配置与镜像保留供复现。为避免官方批量清理脚本影响其他网络配置，主机上的cni0、flannel.1及相关网络规则暂时保留；现场复现或检查后再核对清理范围。'
if s.count(a)!=1:raise SystemExit('O4 cleanup statement not unique')
p.write_text(s.replace(a,b))
