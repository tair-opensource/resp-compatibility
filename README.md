# resp-compatibility

[![CI — Redis & Valkey Compatibility Suite](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml)
[![Daily Compatibility Report](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml)
[![Live Report](https://img.shields.io/badge/Live%20Report-GitHub%20Pages-38bdf8?logo=github)](https://tair-opensource.github.io/resp-compatibility/)

[中文文档](README-CN.md) | [Live Compatibility Matrix](https://tair-opensource.github.io/resp-compatibility/) | [Supported Commands (`cts_refer.md`)](cts_refer.md) | [Upgrade Compatibility Guide](compatibility_report_en_US.md)

**resp-compatibility** is an automated RESP2 & RESP3 compatibility test suite (CTS) and daily benchmark platform for Redis-compatible and Valkey-compatible databases — covering both **open-source engines** and **managed cloud services**.

## Highlights

- **Aligned to Latest Valkey & Redis**: **1,570+ high-signal test cases** (3x+ expanded) spanning every Valkey & Redis data structure across **Valkey 7.2 – 9.2** (`CLIENT CAPA`, `SCRIPT SHOW`, `ZSCAN NOSCORES`, `COMMANDLOG`, `DELIFEQ`, `GEOSEARCH BYPOLYGON`, `CLUSTERSCAN`, `MOVE REPLACE`, `SISMEMBER XX`, `ZRANGE XX`, `EXEC IFEQ/IFNE/NX/XX`, `PH*` PathHash, `ACL SETROLE`/DB rules) and **Redis 1.0 – 8.12** (`HEXPIRE`, `HSETEX`/`HGETEX`/`HGETDEL`, `BITOP DIFF/ANDOR/ONE`, `XDELEX`/`XACKDEL`, `DIGEST`, `DELEX`, `SET IFEQ/IFNE/IFDEQ/IFDNE`, `MSETEX`, `XADD IDMP/IDMPAUTO`, `HOTKEYS`, `INCREX`, `AR*` Arrays, `SUNIONCARD`/`SDIFFCARD`, `LMOVEM`/`BLMOVEM`, `SEXPIRE`/`STTL`/`SPERSIST`, `ZMOVE`/`ZMOVEMEMBER`, `BITRANGEINTARRAY`), plus **RESP3**, TTL-preservation invariants, encoding transitions, empty-collection lifecycles, and error semantics.
- **Single-Pass Fast Execution Engine**: Runs every test case once per database and calculates cumulative pass rates across all Redis versions, Valkey versions, and 19 command categories in milliseconds — with automatic server version detection (`INFO server`).
- **Automated Daily Report (02:00 CST / 18:00 UTC)**:
  - **Open-Source Engines** (Redis, Valkey, Dragonfly, Microsoft Garnet, Apache Kvrocks, KeyDB, Pika, Redict, Redis Cluster, Valkey Cluster) run **directly on GitHub Actions CI runners** via Docker.
  - **Cloud-Managed Services** (Alibaba Cloud Redis/Tair, AWS ElastiCache Valkey/Redis, Azure Cache for Redis, Google Cloud Memorystore, plus Terraform modules for Tencent Cloud & Huawei Cloud) are provisioned on-demand via Terraform using GitHub Secrets with guaranteed `if: always()` teardown.
- **Interactive Dashboard**: Published automatically to **[https://tair-opensource.github.io/resp-compatibility/](https://tair-opensource.github.io/resp-compatibility/)** with Redis/Valkey spec switcher, category heatmaps, side-by-side product diff comparator, case-level diagnostics, daily trend charts, JSON API (`data.json`), and Shields.io endpoint badges (`badges/<Product>.json`).

## Quick Start

Requires **Python 3.9+**.

```bash
pip install -r requirements.txt
```

### Run against a Standalone Server

```bash
# Test Redis 8.12 compatibility
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# Test Valkey 9.2 compatibility
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed
```

### Run against a Cluster

```bash
# Direct Redis/Valkey Cluster (uses RedisCluster client)
python3 resp_compatibility.py --host 127.0.0.1 --port 30001 --cluster \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# Cloud Proxy-Mode Cluster (single proxy endpoint with cluster hash-tag rules)
python3 resp_compatibility.py --host my-cluster.example.com --port 6379 --password secret \
  --cluster-proxy --testfile cts.json --spec all --output-json results/my-cluster.json
```

### Generate the Interactive HTML Dashboard Locally

```bash
# Option 1: Test all databases configured in config.yaml and start a local preview server
python3 resp_compatibility.py --testfile cts.json --genhtml --webserver

# Option 2: Aggregate JSON result files from multiple runs into a static site
python3 resp_compatibility.py --report-from-dir results/ --output-dir html/ --webserver
```

## Cloud Provider GitHub Secrets

Cloud jobs in [`.github/workflows/daily-report.yaml`](.github/workflows/daily-report.yaml) automatically activate when their secrets are configured and cleanly skip when unset (never blocking open-source or other cloud reports). See [`terraform/README.md`](terraform/README.md) for details.

| Cloud Provider | Required GitHub Secrets | Optional Secrets | Mode |
|---|---|---|---|
| **Alibaba Cloud** (Tair & Redis) | `ALI_ACCESS_KEY`, `ALI_SECRET_KEY` | `ALI_REGION` (`cn-hongkong`), `ALI_ZONE` (`cn-hongkong-b`) | Reusable free VPC + ephemeral bastion & 4 KVStore + zero-leak sweep |
| **Tencent Cloud** (TencentDB for Redis) | `TENCENT_SECRET_ID` (or `TENCENTCLOUD_SECRET_ID`), `TENCENT_SECRET_KEY` (or `TENCENTCLOUD_SECRET_KEY`) | `TENCENT_REGION` (`ap-hongkong`) | Reuses default VPC + ephemeral CVM bastion (Standard & Cluster) |
| **Volcengine** (Cache for Redis) | `VOLC_ACCESS_KEY` (or `VOLCENGINE_ACCESS_KEY`), `VOLC_SECRET_KEY` (or `VOLCENGINE_SECRET_KEY`) | `VOLC_REGION` (`cn-beijing`), `VOLC_ZONE` | Reuses existing VPC + ephemeral ECS bastion (Standard & Cluster) |
| **AWS** (ElastiCache Valkey & Redis) | `AWS_ACCESS_KEY` (or `AWS_ACCESS_KEY_ID`), `AWS_SECRET_KEY` (or `AWS_SECRET_ACCESS_KEY`) | `AWS_REGION` (`us-east-1`) | Reuses default VPC + ephemeral EC2 bastion |
| **Azure** (Azure Cache for Redis) | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | — | Direct TLS + Firewall (no VM) |
| **GCP** (Cloud Memorystore) | `GCP_CREDENTIALS_JSON`, `GCP_PROJECT_ID` | — | Reuses default VPC + ephemeral GCE bastion |

## CTS Case Format (`cts.json`)

Each entry in `cts.json` is a JSON object:

```json
{
  "name": "hexpire basic and missing fields",
  "category": "hash",
  "command": [
    "hset myhash f1 v1 f2 v2",
    "hexpire myhash 60 fields 3 f1 f2 missing",
    "httl myhash fields 3 f1 f2 missing"
  ],
  "result": [
    2,
    [1, 1, -2],
    [{"$range": [1, 60]}, {"$range": [1, 60]}, -2]
  ],
  "since": "7.4.0",
  "valkey_since": "9.0.0"
}
```

Supported fields & matchers:

| Field / Matcher | Meaning |
|---|---|
| `tags` | `"standalone"` or `"cluster"` (omit for both) |
| `spec` | `"both"` (default), `"redis"`, or `"valkey"` |
| `valkey_since` | Valkey version where the feature landed when different from Redis `since` |
| `resp3` | `true` to execute on a RESP3 (`protocol=3`) connection |
| `command_binary` | `true` to decode `\xHH` binary escapes |
| `sort_result` | `true` to compare nested lists order-independently |
| `float_result` | `true` to compare numeric strings/floats within tolerance |
| `$regex`, `$range`, `$type`, `$set`, `$kv`, `$dict`, `$contains`, `$error`, `$any` | Structured reply matchers for dynamic outputs and error semantics |

## Development & Testing

```bash
# Run unit tests & CTS schema validation
pytest -v

# Regenerate cts_refer.md after editing cts.json
python3 scripts/generate_cts_refer.py
```

## License

[MIT](LICENSE)
