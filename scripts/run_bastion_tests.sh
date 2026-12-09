#!/usr/bin/env bash
# Execute CTS against VPC-private cloud endpoints via an ephemeral bastion over SSH.
set -euo pipefail

BASTION_IP="${1:?Usage: run_bastion_tests.sh <bastion_ip> <ssh_key_path> <endpoints_json> <output_dir>}"
SSH_KEY="${2:?missing ssh_key_path}"
ENDPOINTS_JSON="${3:?missing endpoints_json}"
OUTPUT_DIR="${4:?missing output_dir}"
SSH_USER="${SSH_USER:-ubuntu}"

mkdir -p "$OUTPUT_DIR"
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10"

echo "[bastion] Waiting for SSH on ${SSH_USER}@${BASTION_IP}..."
for i in $(seq 1 30); do
  if ssh $SSH_OPTS "${SSH_USER}@${BASTION_IP}" "echo ready" >/dev/null 2>&1; then
    echo "[bastion] SSH is ready."
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "[bastion] Timed out waiting for SSH." >&2
    exit 1
  fi
  sleep 5
done

echo "[bastion] Uploading test runner and endpoints..."
ssh $SSH_OPTS "${SSH_USER}@${BASTION_IP}" "mkdir -p ~/resp/results ~/resp/scripts"
scp $SSH_OPTS -r resp_compatibility.py resp_compat cts.json requirements.txt "${SSH_USER}@${BASTION_IP}:~/resp/"
scp $SSH_OPTS scripts/run_endpoints.py "${SSH_USER}@${BASTION_IP}:~/resp/scripts/"
scp $SSH_OPTS "$ENDPOINTS_JSON" "${SSH_USER}@${BASTION_IP}:~/resp/endpoints.json"

echo "[bastion] Installing Python dependencies and running CTS..."
ssh $SSH_OPTS "${SSH_USER}@${BASTION_IP}" bash -s <<'REMOTE_EOF'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a
sudo -E apt-get update -qq
sudo -E apt-get install -y -qq python3-pip python3-venv >/dev/null
cd ~/resp
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python scripts/run_endpoints.py \
  --endpoints endpoints.json \
  --testfile cts.json \
  --output-dir results
REMOTE_EOF

echo "[bastion] Downloading JSON test results..."
scp $SSH_OPTS "${SSH_USER}@${BASTION_IP}:~/resp/results/*.json" "$OUTPUT_DIR/" || true
ls -la "$OUTPUT_DIR"
