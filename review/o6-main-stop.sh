#!/usr/bin/env bash
set -euo pipefail
cd /home/sbse/lab3
systemctl stop lab3-o6-backend || true
if [ -f review/o6/firewall-owned ]; then
 iptables -w -D INPUT -i eth0 -p tcp -d 192.168.0.35 --dport 8080 -j LAB3O6ONLY
 iptables -w -F LAB3O6ONLY
 iptables -w -X LAB3O6ONLY
 mv review/o6/firewall-owned review/o6/firewall-removed
fi
systemctl show lab3-o6-backend -p ActiveState -p Result > review/o6/backend-stop.txt 2>&1 || true
chown -R sbse:sbse review/o6 runs data/o6-local data/o6-backend
