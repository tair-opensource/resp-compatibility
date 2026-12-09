#!/usr/bin/env bash
# Execute CTS against VPC-private cloud endpoints via an ephemeral bastion over SSH.
# Optimized for speed: pre-bundles pure-Python `redis` on the CI runner and streams
# everything over a single multiplexed SSH connection (zero apt-get / venv / pip on bastion).
set -euo pipefail

BASTION_IP="${1:?Usage: run_bastion_tests.sh <bastion_ip> <ssh_key_path> <endpoints_json> <output_dir>}"
SSH_KEY="${2:?missing ssh_key_path}"
ENDPOINTS_JSON="${3:?missing endpoints_json}"
OUTPUT_DIR="${4:?missing output_dir}"
SSH_USER="${SSH_USER:-ubuntu}"
WORKERS="${CTS_WORKERS:-8}"
CMD_TIMEOUT="${CTS_TIMEOUT:-5}"

mkdir -p "$OUTPUT_DIR"
MUX_SOCK="/tmp/resp_ssh_mux_$$"
SSH_OPTS=(
  -i "$SSH_KEY"
  -o StrictHostKeyChecking=no
  -o UserKnownHostsFile=/dev/null
  -o ConnectTimeout=5
  -o ServerAliveInterval=15
  -o ControlMaster=auto
  -o "ControlPath=${MUX_SOCK}"
  -o ControlPersist=180
)

cleanup_mux() {
  ssh -O exit -o "ControlPath=${MUX_SOCK}" "${SSH_USER}@${BASTION_IP}" >/dev/null 2>&1 || true
  rm -f "$MUX_SOCK"
}
trap cleanup_mux EXIT

# Pre-bundle the pure-Python `redis` dependency locally on the fast CI runner
# (reused if already cached; eliminates 90-140s of apt-get + venv + pip on every bastion).
PYDEPS_DIR="/tmp/resp_pydeps"
if [ ! -d "${PYDEPS_DIR}/redis" ]; then
  echo "[bastion] Pre-bundling Python dependencies on CI runner..."
  mkdir -p "$PYDEPS_DIR"
  python3 -m pip install -q --disable-pip-version-check --no-compile --target "$PYDEPS_DIR" -r requirements.txt
fi

echo "[bastion] Waiting for SSH on ${SSH_USER}@${BASTION_IP}..."
for i in $(seq 1 60); do
  if ssh "${SSH_OPTS[@]}" "${SSH_USER}@${BASTION_IP}" "echo ready" >/dev/null 2>&1; then
    echo "[bastion] SSH is ready (attempt ${i})."
    break
  fi
  if [ "$i" -eq 60 ]; then
    echo "[bastion] Timed out waiting for SSH." >&2
    exit 1
  fi
  sleep 2
done

echo "[bastion] Streaming test runner, cts.json & pre-bundled deps in one compressed archive..."
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"; cleanup_mux' EXIT
cp resp_compatibility.py cts.json "$STAGE_DIR/"
cp -r resp_compat "$STAGE_DIR/"
mkdir -p "$STAGE_DIR/scripts"
cp scripts/run_endpoints.py "$STAGE_DIR/scripts/"
cp "$ENDPOINTS_JSON" "$STAGE_DIR/endpoints.json"
cp -r "$PYDEPS_DIR" "$STAGE_DIR/pydeps"

tar -czf - -C "$STAGE_DIR" . | ssh "${SSH_OPTS[@]}" "${SSH_USER}@${BASTION_IP}" \
  "rm -rf ~/resp && mkdir -p ~/resp/results && tar -xzf - -C ~/resp"

echo "[bastion] Running CTS across endpoints (workers=${WORKERS}, timeout=${CMD_TIMEOUT}s)..."
ssh "${SSH_OPTS[@]}" "${SSH_USER}@${BASTION_IP}" \
  "cd ~/resp && PYTHONPATH=\$PWD/pydeps python3 scripts/run_endpoints.py --endpoints endpoints.json --testfile cts.json --output-dir results --workers ${WORKERS} --timeout ${CMD_TIMEOUT}"

echo "[bastion] Streaming JSON test results back..."
ssh "${SSH_OPTS[@]}" "${SSH_USER}@${BASTION_IP}" \
  "tar -czf - -C ~/resp/results ." | tar -xzf - -C "$OUTPUT_DIR" || true
ls -la "$OUTPUT_DIR"
