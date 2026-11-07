#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
exec > >(tee -a review/optional-o4-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
LBPID=;MONPID=
cleanup(){
 [ -z "$MONPID" ] || kill -TERM "$MONPID" 2>/dev/null || true
 [ -z "$LBPID" ] || kill "$LBPID" 2>/dev/null || true
 if [ -f review/o4/k3s-owned ]; then
  systemctl stop k3s 2>/dev/null || true
  if [ -x /usr/local/bin/k3s-killall.sh ]; then /usr/local/bin/k3s-killall.sh > review/o4/stop-cluster.log 2>&1 || true; fi
 fi
 if [ -f review/o4/firewall-owned ]; then
  iptables -w -D INPUT -i eth0 -p tcp --dport 16443 -j LAB3O4API 2>/dev/null || true
  iptables -w -F LAB3O4API 2>/dev/null || true
  iptables -w -X LAB3O4API 2>/dev/null || true
  mv review/o4/firewall-owned review/o4/firewall-removed
 fi
 chown -R sbse:sbse review/o4 runs data/o4 2>/dev/null || true
}
trap cleanup EXIT
bash review/o4/setup.sh
source review/capacity.env
PLAN=$(scripts/plan.sh "$BASE" "$P")
mkdir -p data/o4
cat > runs/predictions/o4.md <<EOF
# O4 prediction before HPA workload
Same plan $PLAN, min2/max4 CPU70%, request/limit250m each. Real Kubernetes CPU metrics and default HPA initialization/readiness treatment can delay decisions compared with scaler; cached imported image skips the simulated20s pull, so startup paths differ. Expect deficits while 60s warmup completes, with magnitude determined by measured HPA and Metrics Server timing. Control-plane overhead on this two-vCPU SMT host limits direct absolute comparison. App pinnedCPU1, generatorCPU0. Raw Pod/HPA/events/metrics will distinguish causes.
EOF
cat runs/predictions/o4.md >> LAB3.md
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 -events data/o4/lbd-events.csv > review/o4/lbd.log 2>&1 & LBPID=$!
sleep 3
SVC=$(k3s kubectl get svc enrolld -n lab3 -o jsonpath='{.spec.clusterIP}')
curl -fsS -X POST "http://127.0.0.1:8090/backends?addr=$SVC:8081&init=down"
sleep 5
python3 review/o4/monitor.py review/o4 > review/o4/monitor.log 2>&1 & MONPID=$!
DATA=data/o4 scripts/run3.sh o4-hpa -url http://127.0.0.1:18080/api/courses/1 -plan "$PLAN"
kill -TERM "$MONPID"; wait "$MONPID"; MONPID=
k3s kubectl get pods,hpa,deploy,svc -n lab3 -o json > runs/o4-hpa/kubernetes-final.json
k3s kubectl describe hpa enrolld -n lab3 > runs/o4-hpa/hpa-describe.txt
k3s kubectl get events -n lab3 -o json > runs/o4-hpa/events-final.json
cp review/o4/kubernetes-states.jsonl runs/o4-hpa/
kill "$LBPID"; wait "$LBPID" || true; LBPID=
echo O4_COMPLETE
