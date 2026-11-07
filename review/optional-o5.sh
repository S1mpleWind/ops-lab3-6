#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
export PROM=http://127.0.0.1:19090 GEN_CPUS=0
exec > >(tee -a review/optional-o5-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
mkdir -p review/o5
if ! command -v haproxy >/dev/null; then apt-get update > review/o5/apt-update.log 2>&1; DEBIAN_FRONTEND=noninteractive apt-get install -y haproxy > review/o5/apt-install.log 2>&1; fi
systemctl stop haproxy 2>/dev/null || true
haproxy -vv > review/o5/version.txt
haproxy -c -f review/o5/haproxy.cfg > review/o5/config-check.txt 2>&1
source review/capacity.env; source review/slow.env
cat > runs/predictions/o5.md <<EOF
# O5 prediction before fault runs
HAProxy active HTTP readiness checks use interval1s,timeout500ms,fall3,rise2 and round-robin, matching lbd's broad default policy. Stop/pause should be marked down within several checks, with connection-refused and timeout timing differing. Slow CPU quota $SLOW% keeps lightweight readiness healthy, so default HAProxy checks may miss high business p99 just as lbd does. No latency outlier policy is configured; compare with lbd default and optional outlier separately. Workload $LOAD rps,3instances. HAProxy raw stats determine its transitions; lbd's admin-only events are not presented as HAProxy detections.
EOF
cat runs/predictions/o5.md >> LAB3.md
LBPID=;SCPID=;HAPID=;MONPID=
stopscale(){ if [ -n "$SCPID" ]; then kill -TERM "$SCPID" 2>/dev/null || true; wait "$SCPID" || true; SCPID=; fi; }
stophaproxy(){ if [ -n "$MONPID" ]; then kill -TERM "$MONPID" 2>/dev/null || true; wait "$MONPID" || true; MONPID=; fi; if [ -n "$HAPID" ]; then kill "$HAPID" 2>/dev/null || true; wait "$HAPID" || true; HAPID=; fi; }
cleanup(){ stophaproxy; stopscale; [ -z "$LBPID" ] || kill "$LBPID" 2>/dev/null || true; chown -R sbse:sbse runs review/o5 data; }
trap cleanup EXIT
startscale(){ stopscale; taskset -c 0 bin/scaler -prom "$PROM" -mode fixed -replicas 3 > review/o5/scaler-$1.log 2>&1 & SCPID=$!; for i in $(seq 1 150); do sleep 1; if curl -sf http://127.0.0.1:8090/backends | python3 -c 'import json,sys;a=json.load(sys.stdin);sys.exit(0 if len(a)==3 and all(x["up"] for x in a) else 1)'; then return; fi; done; return 1; }
starthaproxy(){ haproxy -db -f review/o5/haproxy.cfg > review/o5/haproxy-$1.log 2>&1 & HAPID=$!; sleep 4; python3 review/o5/monitor.py review/o5/$1-stats.jsonl > review/o5/$1-monitor.log 2>&1 & MONPID=$!; }
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 > review/o5/lbd.log 2>&1 & LBPID=$!;sleep 3
startscale c1;starthaproxy c1
(sleep 60;scripts/inject.sh kill 8102;sleep 100;scripts/inject.sh pause 8103 20) > review/o5/c1-injection.log 2>&1 & INJ=$!
scripts/run3.sh o5-c1 -url http://127.0.0.1:18081/api/courses/1 -plan "$LOAD@240s";wait "$INJ"
stophaproxy;cp review/o5/c1-stats.jsonl runs/o5-c1/
startscale c3;starthaproxy c3
(sleep 60;scripts/inject.sh slow 8102 "$SLOW";sleep 120;scripts/inject.sh restore 8102 25) > review/o5/c3-injection.log 2>&1 & INJ=$!
scripts/run3.sh o5-c3 -url http://127.0.0.1:18081/api/courses/1 -plan "$LOAD@240s";wait "$INJ"
stophaproxy;cp review/o5/c3-stats.jsonl runs/o5-c3/
echo O5_COMPLETE
