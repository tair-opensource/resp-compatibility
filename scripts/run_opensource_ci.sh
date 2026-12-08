#!/usr/bin/env bash
# Run open-source RESP-compatible databases directly on the CI runner via Docker.
# Supports: standalone | cluster | all
set -euo pipefail

MODE="${1:-all}"
OUT_DIR="${2:-results/opensource}"
mkdir -p "$OUT_DIR"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

wait_port() {
  local host="$1" port="$2" name="$3" tries="${4:-45}"
  for _ in $(seq 1 "$tries"); do
    if "$PYTHON_BIN" -c "import socket; s=socket.create_connection(('$host', $port), 2); s.close()" 2>/dev/null; then
      sleep 1
      return 0
    fi
    sleep 1
  done
  echo "[$name] Timed out waiting for $host:$port" >&2
  return 1
}

run_standalone_container() {
  local product="$1" display="$2" image="$3" container_port="$4" host_port="$5" extra_args="${6:-}"
  echo "============================================================"
  echo "[$product] Pulling & starting $image (port $host_port -> $container_port)"
  echo "============================================================"
  docker rm -f "resp-${product}" >/dev/null 2>&1 || true
  if ! docker pull "$image"; then
    echo "[$product] WARNING: failed to pull $image, skipping." >&2
    return 0
  fi
  # shellcheck disable=SC2086
  docker run -d --name "resp-${product}" -p "${host_port}:${container_port}" "$image" $extra_args >/dev/null
  if wait_port 127.0.0.1 "$host_port" "$product" 60; then
    "$PYTHON_BIN" "$REPO_ROOT/resp_compatibility.py" \
      --host 127.0.0.1 \
      --port "$host_port" \
      --testfile "$REPO_ROOT/cts.json" \
      --spec all \
      --product "$product" \
      --display-name "$display" \
      --provider opensource \
      --configured-version latest \
      --output-json "$OUT_DIR/${product}.json" \
      --timeout 15 \
      > "$OUT_DIR/${product}.log" 2>&1 || true
    tail -n 6 "$OUT_DIR/${product}.log" || true
  else
    docker logs --tail 30 "resp-${product}" || true
  fi
  docker rm -f "resp-${product}" >/dev/null 2>&1 || true
}

run_cluster_3node() {
  local product="$1" display="$2" image="$3" server_bin="$4" cli_bin="$5" base_port="$6"
  echo "============================================================"
  echo "[$product] Starting 3-node cluster using $image (ports ${base_port}-$((base_port+2)))"
  echo "============================================================"
  if ! docker pull "$image"; then
    echo "[$product] WARNING: failed to pull $image, skipping." >&2
    return 0
  fi

  local extra_cluster_args=""
  if [ "$server_bin" = "redis-server" ]; then
    local ver major minor
    ver=$(docker run --rm --entrypoint redis-server "$image" --version | grep -oE 'v=[0-9]+\.[0-9]+' | head -n1 | cut -d= -f2 || true)
    major=${ver%%.*}
    minor=${ver#*.}
    if [ "${major:-0}" -gt 8 ] || { [ "${major:-0}" -eq 8 ] && [ "${minor:-0}" -ge 12 ]; }; then
      extra_cluster_args="--cluster-bus-port-protected-mode no"
    fi
  fi

  local p1=$base_port p2=$((base_port+1)) p3=$((base_port+2))
  for p in $p1 $p2 $p3; do
    docker rm -f "resp-${product}-${p}" >/dev/null 2>&1 || true
    # shellcheck disable=SC2086
    docker run -d --name "resp-${product}-${p}" --network host --entrypoint "$server_bin" "$image" \
      --port "$p" --dir /tmp --cluster-enabled yes --cluster-config-file "nodes-${p}.conf" \
      --cluster-node-timeout 2000 --save "" --appendonly no --protected-mode no $extra_cluster_args >/dev/null
  done

  local ready=1
  for p in $p1 $p2 $p3; do
    if ! wait_port 127.0.0.1 "$p" "${product}-${p}" 30; then
      docker logs --tail 40 "resp-${product}-${p}" || true
      ready=0
    fi
  done
  if [ "$ready" -eq 0 ]; then
    echo "[$product] Cluster nodes failed to start, skipping." >&2
    for p in $p1 $p2 $p3; do docker rm -f "resp-${product}-${p}" >/dev/null 2>&1 || true; done
    return 0
  fi

  docker exec "resp-${product}-${p1}" "$cli_bin" --cluster create \
    "127.0.0.1:${p1}" "127.0.0.1:${p2}" "127.0.0.1:${p3}" \
    --cluster-replicas 0 --cluster-yes

  # Wait until cluster_state:ok
  for _ in $(seq 1 30); do
    if docker exec "resp-${product}-${p1}" "$cli_bin" -p "$p1" cluster info | grep -q "cluster_state:ok"; then
      break
    fi
    sleep 1
  done

  "$PYTHON_BIN" "$REPO_ROOT/resp_compatibility.py" \
    --host 127.0.0.1 \
    --port "$p1" \
    --cluster \
    --testfile "$REPO_ROOT/cts.json" \
    --spec all \
    --product "$product" \
    --display-name "$display" \
    --provider opensource \
    --configured-version latest \
    --output-json "$OUT_DIR/${product}.json" \
    --timeout 15 \
    > "$OUT_DIR/${product}.log" 2>&1 || true
  tail -n 6 "$OUT_DIR/${product}.log" || true

  for p in $p1 $p2 $p3; do
    docker rm -f "resp-${product}-${p}" >/dev/null 2>&1 || true
  done
}

if [ "$MODE" = "standalone" ] || [ "$MODE" = "all" ]; then
  run_standalone_container "Redis"        "Redis"              "redis:latest"                                        6379 16379 ""
  run_standalone_container "Valkey"       "Valkey"             "valkey/valkey:latest"                                6379 16380 ""
  run_standalone_container "Dragonfly"    "Dragonfly"          "docker.dragonflydb.io/dragonflydb/dragonfly:latest"  6379 16381 "--proactor_threads=2"
  run_standalone_container "Garnet"       "Microsoft Garnet"   "ghcr.io/microsoft/garnet:latest"                     6379 16382 ""
  run_standalone_container "Kvrocks"      "Apache Kvrocks"     "apache/kvrocks:latest"                               6666 16383 ""
  run_standalone_container "KeyDB"        "KeyDB"              "eqalpha/keydb:latest"                                6379 16384 ""
  run_standalone_container "Pika"         "Pika"               "pikadb/pika:latest"                                  9221 16385 ""
  run_standalone_container "Redict"       "Redict"             "registry.redict.io/redict:latest"                    6379 16386 ""
fi

if [ "$MODE" = "cluster" ] || [ "$MODE" = "all" ]; then
  run_cluster_3node "RedisCluster"  "Redis Cluster"  "redis:latest"         "redis-server"  "redis-cli"  30001
  run_cluster_3node "ValkeyCluster" "Valkey Cluster" "valkey/valkey:latest" "valkey-server" "valkey-cli" 30101
fi

echo "Open-source CI tests complete. Generated JSON results:"
ls -la "$OUT_DIR"/*.json || true
