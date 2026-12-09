#!/usr/bin/env bash
# Run open-source RESP-compatible databases directly on the CI runner via Docker.
# Optimized: pulls images and executes all engines in parallel with tight timeouts.
# Supports: standalone | cluster | all
set -euo pipefail

MODE="${1:-all}"
OUT_DIR="${2:-results/opensource}"
mkdir -p "$OUT_DIR"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
CTS_TIMEOUT="${OSS_CTS_TIMEOUT:-3}"
ENGINE_HARD_TIMEOUT="${OSS_ENGINE_TIMEOUT:-120}"

wait_port() {
  local host="$1" port="$2" name="$3" tries="${4:-45}"
  for _ in $(seq 1 "$tries"); do
    if "$PYTHON_BIN" -c "import socket; s=socket.create_connection(('$host', $port), 1); s.close()" 2>/dev/null; then
      sleep 0.5
      return 0
    fi
    sleep 0.5
  done
  echo "[$name] Timed out waiting for $host:$port" >&2
  return 1
}

run_standalone_container() {
  local product="$1" display="$2" image="$3" container_port="$4" host_port="$5" extra_args="${6:-}"
  echo "[$product] Starting $image (port $host_port -> $container_port)"
  docker rm -f "resp-${product}" >/dev/null 2>&1 || true
  if ! docker image inspect "$image" >/dev/null 2>&1; then
    if ! docker pull -q "$image" >/dev/null 2>&1; then
      echo "[$product] WARNING: failed to pull $image, skipping." >&2
      return 0
    fi
  fi
  # shellcheck disable=SC2086
  docker run -d --name "resp-${product}" -p "${host_port}:${container_port}" "$image" $extra_args >/dev/null
  if wait_port 127.0.0.1 "$host_port" "$product" 60; then
    timeout "$ENGINE_HARD_TIMEOUT" "$PYTHON_BIN" "$REPO_ROOT/resp_compatibility.py" \
      --host 127.0.0.1 \
      --port "$host_port" \
      --testfile "$REPO_ROOT/cts.json" \
      --spec all \
      --product "$product" \
      --display-name "$display" \
      --provider opensource \
      --configured-version latest \
      --output-json "$OUT_DIR/${product}.json" \
      --timeout "$CTS_TIMEOUT" \
      > "$OUT_DIR/${product}.log" 2>&1 || true
    echo "[$product] Done: $(tail -n 1 "$OUT_DIR/${product}.log" 2>/dev/null || echo 'no output')"
  else
    docker logs --tail 20 "resp-${product}" 2>&1 || true
  fi
  docker rm -f "resp-${product}" >/dev/null 2>&1 || true
}

run_cluster_3node() {
  local product="$1" display="$2" image="$3" server_bin="$4" cli_bin="$5" base_port="$6"
  echo "[$product] Starting 3-node cluster using $image (ports ${base_port}-$((base_port+2)))"
  if ! docker image inspect "$image" >/dev/null 2>&1; then
    if ! docker pull -q "$image" >/dev/null 2>&1; then
      echo "[$product] WARNING: failed to pull $image, skipping." >&2
      return 0
    fi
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
    if ! wait_port 127.0.0.1 "$p" "${product}-${p}" 40; then
      docker logs --tail 20 "resp-${product}-${p}" 2>&1 || true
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
    --cluster-replicas 0 --cluster-yes >/dev/null

  for _ in $(seq 1 40); do
    if docker exec "resp-${product}-${p1}" "$cli_bin" -p "$p1" cluster info 2>/dev/null | grep -q "cluster_state:ok"; then
      break
    fi
    sleep 0.5
  done

  timeout "$ENGINE_HARD_TIMEOUT" "$PYTHON_BIN" "$REPO_ROOT/resp_compatibility.py" \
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
    --timeout "$CTS_TIMEOUT" \
    > "$OUT_DIR/${product}.log" 2>&1 || true
  echo "[$product] Done: $(tail -n 1 "$OUT_DIR/${product}.log" 2>/dev/null || echo 'no output')"

  for p in $p1 $p2 $p3; do
    docker rm -f "resp-${product}-${p}" >/dev/null 2>&1 || true
  done
}

if [ "$MODE" = "standalone" ] || [ "$MODE" = "all" ]; then
  echo "=== Pulling all 8 standalone Docker images in parallel ==="
  for img in \
    "redis:latest" \
    "valkey/valkey:latest" \
    "docker.dragonflydb.io/dragonflydb/dragonfly:latest" \
    "ghcr.io/microsoft/garnet:latest" \
    "apache/kvrocks:latest" \
    "eqalpha/keydb:latest" \
    "pikadb/pika:latest" \
    "registry.redict.io/redict:latest"; do
    docker pull -q "$img" >/dev/null 2>&1 &
  done
  wait || true

  echo "=== Running all 8 standalone engines in parallel ==="
  PIDS=()
  run_standalone_container "Redis"     "Redis"            "redis:latest"                                        6379 16379 "" & PIDS+=($!)
  run_standalone_container "Valkey"    "Valkey"           "valkey/valkey:latest"                                6379 16380 "" & PIDS+=($!)
  run_standalone_container "Dragonfly" "Dragonfly"        "docker.dragonflydb.io/dragonflydb/dragonfly:latest"  6379 16381 "--proactor_threads=2" & PIDS+=($!)
  run_standalone_container "Garnet"    "Microsoft Garnet" "ghcr.io/microsoft/garnet:latest"                     6379 16382 "" & PIDS+=($!)
  run_standalone_container "Kvrocks"   "Apache Kvrocks"   "apache/kvrocks:latest"                               6666 16383 "" & PIDS+=($!)
  run_standalone_container "KeyDB"     "KeyDB"            "eqalpha/keydb:latest"                                6379 16384 "" & PIDS+=($!)
  run_standalone_container "Pika"      "Pika"             "pikadb/pika:latest"                                  9221 16385 "" & PIDS+=($!)
  run_standalone_container "Redict"    "Redict"           "registry.redict.io/redict:latest"                    6379 16386 "" & PIDS+=($!)
  for pid in "${PIDS[@]}"; do
    wait "$pid" || true
  done
fi

if [ "$MODE" = "cluster" ] || [ "$MODE" = "all" ]; then
  echo "=== Pulling & running both 3-node clusters in parallel ==="
  docker pull -q "redis:latest" >/dev/null 2>&1 &
  docker pull -q "valkey/valkey:latest" >/dev/null 2>&1 &
  wait || true

  PIDS=()
  run_cluster_3node "RedisCluster"  "Redis Cluster"  "redis:latest"         "redis-server"  "redis-cli"  30001 & PIDS+=($!)
  run_cluster_3node "ValkeyCluster" "Valkey Cluster" "valkey/valkey:latest" "valkey-server" "valkey-cli" 30101 & PIDS+=($!)
  for pid in "${PIDS[@]}"; do
    wait "$pid" || true
  done
fi

echo "Open-source CI tests complete. Generated JSON results:"
ls -la "$OUT_DIR"/*.json || true
