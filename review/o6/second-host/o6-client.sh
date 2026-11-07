#!/usr/bin/env bash
# Non-root script on huawei2; main host must already run the private-only backend.
set -euo pipefail
cd /home/sbse2/lab3-o6
mkdir -p data runs review
export GEN_CPUS=0 DATA=data
exec > >(tee -a review/client-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
curl -fsS --connect-timeout 5 http://192.168.0.35:8080/readyz > review/backend-ready.txt
curl -fsS http://192.168.0.35:8080/config > review/backend-config.json
curl -fsS http://192.168.0.35:8080/metrics > review/backend-metrics-start.txt
{ date -Iseconds;uname -sr;lscpu;free -m; } > review/client-host.txt
LBPID=;SARP=;SSP=
cleanup(){ for p in "$LBPID" "$SARP" "$SSP";do [ -z "$p" ] || kill "$p" 2>/dev/null || true;done; }
trap cleanup EXIT
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 -backends 192.168.0.35:8080 > review/lbd.log 2>&1 & LBPID=$!
LC_ALL=C S_TIME_FORMAT=ISO sar -n DEV 1 > review/sar-dev.log 2>&1 & SARP=$!
(while true;do date -Iseconds;ss -tin dst 192.168.0.35;sleep 1;done) > review/ss-tin.log 2>&1 & SSP=$!
sleep 4
scripts/run3.sh o6-two-hosts -url http://127.0.0.1:18080/api/courses/1 -rates 20,40,60,80,100 -step 20s
curl -fsS http://192.168.0.35:8080/metrics > runs/o6-two-hosts/backend-metrics-end.txt
cp review/backend-config.json review/backend-metrics-start.txt review/client-host.txt review/sar-dev.log review/ss-tin.log runs/o6-two-hosts/
echo O6_CLIENT_COMPLETE
