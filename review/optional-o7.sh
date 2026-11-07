#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
export GEN_CPUS=0
exec > >(tee -a review/optional-o7-driver.log) 2>&1
PS4='+ $(date -Iseconds) ${LINENO}: '; set -x
mkdir -p supplements/issuescope review/o7 data/o7
# Source tar contains only app code, project manifest, metric test and prior O4 notes.
tar -xzf review/o7/issuescope-source.tar.gz -C supplements/issuescope
mkdir -p /home/sbse/.local/lab3-python /home/sbse/.local/lab3-uv
tar -xzf review/o7/python-runtime.tar.gz -C /home/sbse/.local/lab3-python
tar -xzf review/o7/uv.tar.gz -C /home/sbse/.local/lab3-uv
tar -xf review/o7/wheels.tar -C review/o7
chown -R sbse:sbse supplements/issuescope /home/sbse/.local/lab3-python /home/sbse/.local/lab3-uv
UV=/home/sbse/.local/lab3-uv/uv-x86_64-unknown-linux-gnu/uv
PY=/home/sbse/.local/lab3-python/python/bin/python3.12
[ -x supplements/issuescope/.venv/bin/python ] || runuser -u sbse -- "$UV" venv --python "$PY" supplements/issuescope/.venv
runuser -u sbse -- "$UV" pip install --python supplements/issuescope/.venv/bin/python --no-index --find-links review/o7/wheels 'fastapi>=0.139.0' 'httpx>=0.28.1' 'openai>=2.44.0' 'bcrypt>=4,<4.1' 'psycopg[binary]>=3.3.4' 'pydantic-settings>=2.14.2' 'python-jose[cryptography]>=3.4.0' 'python-multipart>=0.0.20' 'sqlalchemy>=2.0.51' 'uvicorn[standard]>=0.50.1' pytest pytest-asyncio > review/o7/dependency-install.log 2>&1
runuser -u sbse -- "$UV" pip freeze --python supplements/issuescope/.venv/bin/python > review/o7/requirements-frozen.txt
supplements/issuescope/.venv/bin/python --version > review/o7/python-version.txt
runuser -u sbse -- bash -c 'cd supplements/issuescope/backend && ../.venv/bin/python -m pytest tests/test_metrics.py -q' > review/o7/metrics-tests.txt 2>&1
python3 - <<'PY'
import json
body={'title':'Bug: application crash when opening a repository','body':('Reproduction context: zyxwvutsrqponmlkjihgfedcba.\n'*1400),'labels':['bug']}
open('review/o7/payload.json','w').write(json.dumps(body))
PY
BODY=$(cat review/o7/payload.json)
cat > runs/predictions/o7-initial.md <<'EOF'
# O7 prediction before calibration
Real IssueScope classification endpoint, single worker, pinnedCPU1,MemoryMax512M,external integrations disabled. First calibrate CPU cost at100% with60rps; then setR to about0.4core demand. At50% average demand can remain below quota while request bursts cause cgroup throttling and larger p99. One Python worker may serialize computation; do not assume the exact Go outcome transfers. Monitor CPU-period counts and actual client results. Soft service health is /api/health, not a readiness guarantee for all dependencies.
EOF
cat runs/predictions/o7-initial.md >> LAB3.md
systemctl stop lab3-issuescope 2>/dev/null || true;systemctl reset-failed lab3-issuescope 2>/dev/null || true
systemd-run --unit=lab3-issuescope -p User=sbse -p WorkingDirectory="$PWD/supplements/issuescope/backend" -p CPUQuota=100% -p AllowedCPUs=1 -p MemoryMax=512M -p MemorySwapMax=0 --setenv=DATABASE_URL= --setenv=LLM_API_KEY= --setenv=GITHUB_TOKEN= --setenv=EMBEDDING_API_KEY= --setenv=LOCAL_EMBEDDING_ENABLED=false --setenv=PYTHONHASHSEED=0 "$PWD/supplements/issuescope/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 18090 --workers 1 --no-access-log
for i in $(seq 1 90);do if curl -fsS http://127.0.0.1:18090/api/health > review/o7/health.json;then break;fi;sleep 1;done
curl -fsS -H 'Content-Type: application/json' --data-binary @review/o7/payload.json http://127.0.0.1:18090/api/issues/analyze > review/o7/sample-response.json
LBPID=;MONPID=
cleanup(){ [ -z "$MONPID" ] || kill -TERM "$MONPID" 2>/dev/null || true;[ -z "$LBPID" ] || kill "$LBPID" 2>/dev/null || true;systemctl stop lab3-issuescope 2>/dev/null || true;chown -R sbse:sbse review/o7 supplements/issuescope runs data/o7; }
trap cleanup EXIT
taskset -c 0 bin/lbd -addr 127.0.0.1:18080 -check-path /api/health -backends 127.0.0.1:18090 -events data/o7/lbd-events.csv > review/o7/lbd.log 2>&1 & LBPID=$!;sleep 3
CG=$(systemctl show -p ControlGroup --value lab3-issuescope)
cp "/sys/fs/cgroup$CG/cpu.stat" review/o7/calibration-cpu-before.txt
python3 review/cgroup-monitor.py lab3-issuescope review/o7/calibration-cgroup.jsonl & MONPID=$!
DATA=data/o7 scripts/run3.sh o7-calibration -url http://127.0.0.1:18080/api/issues/analyze -body "$BODY" -rates 60 -step 30s
kill -TERM "$MONPID";wait "$MONPID";MONPID=
cp "/sys/fs/cgroup$CG/cpu.stat" review/o7/calibration-cpu-after.txt
python3 - <<'PY'
import csv,json
from pathlib import Path
def usage(p):return dict(x.split() for x in Path(p).read_text().splitlines())['usage_usec']
a=float(usage('review/o7/calibration-cpu-before.txt'));b=float(usage('review/o7/calibration-cpu-after.txt'))
r=next(x for x in csv.DictReader(open('runs/o7-calibration/steps.csv')) if x['step']=='all')
cost=(b-a)/1000/int(r['ok']);R=max(1,round(400/cost))
json.dump(dict(cpu_ms_per_req=cost,R=R,requests=int(r['ok']),cpu_before=a,cpu_after=b,scope='includes small process/background/health overhead'),open('review/o7/calibration.json','w'),indent=2)
open('review/o7/load.env','w').write(f'R={R}\n')
PY
source review/o7/load.env
cat > runs/predictions/o7-comparison.md <<EOF
# O7 comparison prediction before q100/q50
Calibrated R=$R rps from CPU cost in review/o7/calibration.json. Expected average about0.4core at unchanged synthetic input. Compare100% vs50% without restarting worker. Predict larger throttled-period ratio and tail latency at50%, but measured magnitude is workload-dependent. Both use two30s phases and same input, one worker,CPU1,MemoryMax512M.
EOF
cat runs/predictions/o7-comparison.md >> LAB3.md
for Q in 100 50;do
 systemctl set-property --runtime lab3-issuescope CPUQuota=$Q%
 curl -fsS http://127.0.0.1:18090/metrics > review/o7/q$Q-metrics-start.txt
 python3 review/cgroup-monitor.py lab3-issuescope review/o7/q$Q-cgroup.jsonl & MONPID=$!
 DATA=data/o7 scripts/run3.sh o7-q$Q -url http://127.0.0.1:18080/api/issues/analyze -body "$BODY" -rates "$R,$R" -step 30s
 kill -TERM "$MONPID";wait "$MONPID";MONPID=
 cp review/o7/q$Q-cgroup.jsonl runs/o7-q$Q/
 curl -fsS http://127.0.0.1:18090/metrics > runs/o7-q$Q/app-metrics-end.txt
done
journalctl -u lab3-issuescope --no-pager -n 50 > review/o7/service-journal.txt
echo O7_COMPLETE
