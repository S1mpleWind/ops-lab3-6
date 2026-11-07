#!/usr/bin/env bash
# Run ONLY after mandatory work has been reviewed and committed.
set -euo pipefail
cd /home/sbse/lab3
runuser -u sbse -- git rev-parse --verify mandatory-complete
mkdir -p review/o4 /var/lib/rancher/k3s/agent/images
if [ "$(systemctl show k3s -p LoadState --value)" != not-found ] || command -v k3s >/dev/null; then
 echo 'An existing k3s installation was found; inspect it before proceeding.' >&2
 exit 1
fi
# The single-node API must also be reachable from local Pods. Block external eth0
# access to this dedicated port while retaining loopback and local Pod access.
iptables -w -N LAB3O4API
touch review/o4/firewall-owned
iptables -w -A LAB3O4API -j DROP
iptables -w -I INPUT 1 -i eth0 -p tcp --dport 16443 -j LAB3O4API
install -m 755 /home/sbse/k3s /usr/local/bin/k3s
cp /home/sbse/k3s-airgap-images-amd64.tar.zst /var/lib/rancher/k3s/agent/images/
INSTALL_K3S_SKIP_DOWNLOAD=true INSTALL_K3S_SKIP_ENABLE=true INSTALL_K3S_SKIP_START=true INSTALL_K3S_VERSION='v1.37.2+k3s1' sh review/o4/k3s-install.sh server --disable traefik --disable servicelb --disable local-storage --bind-address 0.0.0.0 --https-listen-port 16443 --node-ip 192.168.0.35 --advertise-address 192.168.0.35 > review/o4/install.log 2>&1
touch review/o4/k3s-owned
systemctl start k3s
for i in $(seq 1 180); do
 if k3s kubectl get nodes --no-headers 2>/dev/null | grep -q ' Ready '; then break; fi
 sleep 2
done
k3s --version > review/o4/versions.txt
k3s kubectl version -o json >> review/o4/versions.txt
k3s kubectl get deployment metrics-server -n kube-system -o json > review/o4/metrics-server-deployment.json
GO=/home/sbse/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.26.0.linux-amd64/bin/go
CGO_ENABLED=0 "$GO" build -trimpath -o review/o4/launcher review/o4/launcher.go
python3 review/o4/image.py
k3s ctr images import review/o4/enrolld-image.tar > review/o4/image-import.log 2>&1
k3s kubectl apply -f review/o4/kubernetes.yaml
k3s kubectl rollout status deployment/enrolld -n lab3 --timeout=240s
# Wait for real CPU metrics, not just Ready pods.
for i in $(seq 1 120); do
 if k3s kubectl top pods -n lab3 --no-headers > review/o4/metrics-initial.txt 2>/dev/null && [ -s review/o4/metrics-initial.txt ]; then break; fi
 sleep 2
done
[ -s review/o4/metrics-initial.txt ] || { echo 'Metrics Server did not provide pod CPU data'; exit 1; }
echo O4_CLUSTER_READY
