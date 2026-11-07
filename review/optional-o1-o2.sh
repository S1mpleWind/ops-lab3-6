#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
export PROM=http://127.0.0.1:19090 GEN_CPUS=0
export PATH=/home/sbse/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.26.0.linux-amd64/bin:$PATH
exec > >(tee -a review/optional-o1-o2-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
cat > runs/predictions/o1.md <<'EOF'
# O1 prediction before measurement
GOMEMLIMIT=170MiB is a soft Go runtime memory target, not a cgroup hard bound and not exactly RSS. At MemoryMax=200MiB it should trigger GC earlier, possibly avoid/delay OOM for10/20rps, increase GC frequency and CPU cost. Live memory at30rps and transient allocations may still exceed the target and kill the process. Compare original A3, preserve any failures rather than claim GOMEMLIMIT guarantees survival.
EOF
cat runs/predictions/o1.md >> LAB3.md
systemctl stop lab3-a 2>/dev/null || true
systemctl reset-failed lab3-a 2>/dev/null || true
systemd-run --unit=lab3-a -p MemoryMax=200M -p MemorySwapMax=0 --setenv=GOMEMLIMIT=170MiB "$PWD/bin/enrolld" -addr 127.0.0.1:8081 -data "$PWD/data/o1"
sleep 8
scripts/run.sh o1-gomemlimit -url 'http://127.0.0.1:8081/api/report?mb=8&ms=500' -rates 10,20,30 -step 20s
{ systemctl show -p ActiveState,Result,ExecMainStatus lab3-a; journalctl -u lab3-a --no-pager -n 40; } > runs/o1-gomemlimit/service-evidence.txt
systemctl stop lab3-a 2>/dev/null || true
systemctl reset-failed lab3-a 2>/dev/null || true
runuser -u sbse -- python3 review/prepare-o2.py
runuser -u sbse -- env PATH="$PATH" bash -c 'gofmt -w cmd/scaler/main.go cmd/scaler/node_wait_test.go; make build test' > review/o2-build-test.log 2>&1
source review/capacity.env
PLAN=$(scripts/plan.sh "$BASE" "$P")
cat > runs/predictions/o2.md <<EOF
# O2 prediction before measurement
Two existing-node slots, two extra instances each wait240s before normal20s pull and60s warmup. Same CPU reactive signal and same plan $PLAN as B2. First additional ready instance expected roughly 240s later than B2, around5.5-6min after ramp instead of~2min; longer deficit. Extra wait is simulation, not actual cloud node provisioning. Instance-minutes include reserved/pulling lifetime as in B.
EOF
cat runs/predictions/o2.md >> LAB3.md
LBPID=;SCPID=
cleanup(){ if [ -n "$SCPID" ]; then kill -TERM "$SCPID" 2>/dev/null || true; wait "$SCPID" || true; fi; if [ -n "$LBPID" ]; then kill "$LBPID" 2>/dev/null || true; wait "$LBPID" || true; fi; chown -R sbse:sbse runs review data cmd/scaler; }
trap cleanup EXIT
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 >> review/o2-lbd.log 2>&1 & LBPID=$!
sleep 3
CPU='avg(rate(cgroup_cpu_usage_seconds_total{job="instances"}[15s])) / ${quota}'
taskset -c 0 bin/scaler -prom "$PROM" -mode reactive -min 2 -max 4 -signal "$CPU" -node-slots 2 -node-delay 240s >> review/o2-scaler.log 2>&1 & SCPID=$!
for i in $(seq 1 150); do sleep 1; if curl -sf http://127.0.0.1:8090/backends | python3 -c 'import json,sys;a=json.load(sys.stdin);sys.exit(0 if len(a)>=2 and all(x["up"] for x in a) else 1)'; then break; fi; done
scripts/run3.sh o2-node-delay -url http://127.0.0.1:18080/api/courses/1 -plan "$PLAN"
echo O1_O2_COMPLETE
