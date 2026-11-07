#!/usr/bin/env bash
# Main host, root. Preserve this backend until the remote comparison finishes.
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
mkdir -p data/o6-local review/o6
if systemctl is-active --quiet lab3-o6-backend; then echo 'Existing O6 backend is active; inspect before proceeding' >&2; exit 1; fi
if [ -e review/o6/firewall-owned ]; then echo 'Existing O6 firewall marker; inspect before proceeding' >&2; exit 1; fi
KEEP_REMOTE=0
LBPID=
cleanup(){
 [ -z "$LBPID" ] || kill "$LBPID" 2>/dev/null || true
 if [ "$KEEP_REMOTE" = 0 ]; then
  systemctl stop lab3-o6-backend 2>/dev/null || true
  if [ -f review/o6/firewall-owned ]; then
   iptables -w -D INPUT -i eth0 -p tcp -d 192.168.0.35 --dport 8080 -j LAB3O6ONLY 2>/dev/null || true
   iptables -w -F LAB3O6ONLY 2>/dev/null || true
   iptables -w -X LAB3O6ONLY 2>/dev/null || true
   mv review/o6/firewall-owned review/o6/firewall-removed
  fi
 fi
 chown -R sbse:sbse review/o6 runs data/o6-local 2>/dev/null || true
}
trap cleanup EXIT
iptables -w -N LAB3O6ONLY
touch review/o6/firewall-owned
iptables -w -A LAB3O6ONLY -s 192.168.0.7 -j RETURN
iptables -w -A LAB3O6ONLY -j DROP
iptables -w -I INPUT 1 -i eth0 -p tcp -d 192.168.0.35 --dport 8080 -j LAB3O6ONLY
cat > runs/predictions/o6.md <<'EOF'
# O6 prediction before local/remote comparison
One main-host instance pinnedCPU1 withCPUQuota25%,Memory128M,work1000000,warmup60s. Both cases use20/40/60/80/100rps20s perphase andlbd round-robin. Localcase loadgen/lbd CPU0 onmain; remotecase both CPU0 onsecondhost in sameVPC. Network adds RTT; moving generator/lbd offmain also removes their SMT contention, so observed differences cannot be attributed to network alone. Keep small read payload and compare clientlatency,errors,serverCPU/throttle andTCPstats. Only private192.168.0.7 may reach mainprivate8080; never openpublicaccess. No scaler-based instance-minute calculation for manual singleinstance.
EOF
cat runs/predictions/o6.md >> LAB3.md
systemd-run --unit=lab3-o6-backend -p CPUQuota=25% -p AllowedCPUs=1 -p MemoryMax=128M -p MemorySwapMax=0 "$PWD/bin/enrolld" -addr 192.168.0.35:8080 -data "$PWD/data/o6-backend" -warmup 60s -work 1000000
for i in $(seq 1 90);do if curl -fsS http://192.168.0.35:8080/readyz > review/o6/ready.txt;then break;fi;sleep 1;done
curl -fsS http://192.168.0.35:8080/config > review/o6/backend-config.json
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 -backends 192.168.0.35:8080 -events data/o6-local/lbd-events.csv > review/o6/local-lbd.log 2>&1 & LBPID=$!
sleep 4
GEN_CPUS=0 DATA=data/o6-local scripts/run3.sh o6-one-host -url http://127.0.0.1:18080/api/courses/1 -rates 20,40,60,80,100 -step 20s
curl -fsS http://192.168.0.35:8080/metrics > runs/o6-one-host/backend-metrics-end.txt
cp review/o6/backend-config.json runs/o6-one-host/
KEEP_REMOTE=1
echo O6_MAIN_BASELINE_COMPLETE_BACKEND_STILL_RUNNING
