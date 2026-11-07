#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
export PROM=http://127.0.0.1:19090 GEN_CPUS=0
exec > >(tee -a review/optional-o3-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
LBPID=;SCPID=;IOPID=
stopscale(){ if [ -n "$SCPID" ]; then kill -TERM "$SCPID" 2>/dev/null || true; wait "$SCPID" || true; SCPID=; fi; }
cleanup(){ stopscale; [ -z "$LBPID" ] || kill "$LBPID" 2>/dev/null || true; [ -z "$IOPID" ] || kill "$IOPID" 2>/dev/null || true; chown -R sbse:sbse runs review data; }
trap cleanup EXIT
startscale(){ stopscale; taskset -c 0 bin/scaler -prom "$PROM" -memory 512M -args '-warmup 60s -work 1000000 -sync each' "$@" >> review/o3-scaler.log 2>&1 & SCPID=$!; for i in $(seq 1 150); do sleep 1; if curl -sf http://127.0.0.1:8090/backends | python3 -c 'import json,sys;a=json.load(sys.stdin);sys.exit(0 if a and all(x["up"] for x in a) else 1)'; then return; fi; done; return 1; }
run(){
 local name=$1
 scripts/run3.sh "$name" -url http://127.0.0.1:18080/api/enroll -body '{"student":"o3-s{{seq}}","course":"c1"}' "${@:2}"
 # Save synthetic append logs before the next scaler reset removes instance data.
 stopscale
 mkdir -p /home/sbse/lab3-runtime-evidence
 tar -czf "/home/sbse/lab3-runtime-evidence/$name-data.tar.gz" data/inst-*
 sha256sum "/home/sbse/lab3-runtime-evidence/$name-data.tar.gz" >> review/o3-runtime-sha256.txt
}
cat > runs/predictions/o3-initial-512.md <<'EOF'
# O3 initial prediction before write calibration
All instances sync each request to separate log files on one shared virtual disk. CPU may remain low while fsync queues. More instances cannot multiply the disk's physical capacity, but independent writers can overlap I/O and improve throughput until a shared device or CPU ceiling. CPU-triggered reactive scaling may fail to respond to disk-limited delays. Arrival-based scaling may add instances but cannot guarantee proportional TPS. Calibrate the write path separately; do not reuse read CPU capacity.
The earlier exploratory run hit an OOM at the default 128MiB per instance. This repeat uses 512MiB for every instance; this should reduce memory interference but does not guarantee against OOM. Preserve and compare any memory events.
EOF
cat runs/predictions/o3-initial-512.md >> LAB3.md
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 >> review/o3-lbd.log 2>&1 & LBPID=$!
sleep 3
LC_ALL=C S_TIME_FORMAT=ISO iostat -d -x -t vda 1 > review/o3-iostat.log 2>&1 & IOPID=$!
startscale -mode fixed -replicas 1
run o3-write-one-512 -rates 200,400,600,800,1000,1200,1600,2000 -step 20s
python3 - <<'PY'
import csv,json
rows=[r for r in csv.DictReader(open('runs/o3-write-one-512/steps.csv')) if r['step']!='all']
good=[r for r in rows if float(r['error_rate'])==0 and int(r['dropped'])==0]
if not good:raise SystemExit('No error-free write calibration; review required')
if float(rows[-1]['error_rate'])==0:raise SystemExit('Write boundary not reached; extend calibration before comparison')
u=max(float(r['ok_rps']) for r in good);C=.7*u;P=round(4*C/10)*10;B=max(1,round(P/10))
json.dump(dict(upper=u,C=C,P=P,base=B,highest_phase_error_rate=rows[-1]['error_rate']),open('review/o3-capacity.json','w'),indent=2)
open('review/o3-capacity.env','w').write(f'WC={C}\nWP={P}\nWB={B}\n')
PY
source review/o3-capacity.env
PLAN=$(scripts/plan.sh "$WB" "$WP")
cat > runs/predictions/o3-comparison-512.md <<EOF
# O3 comparison prediction before fixed/reactive runs
Write calibration review/o3-capacity.json, plan $PLAN. CPU-based reactive2..4 may stay at2 because latency is disk wait, not high CPU; QPS-based target $WC can request4 but cannot create independent disks. Four fixed writers may improve overlapping fsync yet total TPS should eventually plateau; evaluate queue depth and await, not CPU alone. Identical write payload, sync each, CPU25% and memory512MiB per instance, and shared disk throughout.
EOF
cat runs/predictions/o3-comparison-512.md >> LAB3.md
CPU='avg(rate(cgroup_cpu_usage_seconds_total{job="instances"}[15s])) / ${quota}'
QPS='sum(rate(lb_requests_total{backend!="none"}[15s])) / count(up{job="instances"} == 1)'
startscale -mode fixed -replicas 2; run o3-write-fixed2-512 -plan "$PLAN"
startscale -mode reactive -min 2 -max 4 -signal "$CPU"; run o3-write-cpu-512 -plan "$PLAN"
startscale -mode reactive -min 2 -max 4 -target "$WC" -signal "$QPS"; run o3-write-qps-512 -plan "$PLAN"
startscale -mode fixed -replicas 4; run o3-write-four-512 -rates "$WP,$WP" -step 30s
echo O3_COMPLETE
