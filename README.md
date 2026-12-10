# resp-compatibility

[![CI — Redis & Valkey Compatibility Suite](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml)
[![Daily Compatibility Report](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml)
[![Live Report](https://img.shields.io/badge/Live%20Report-GitHub%20Pages-3b52d9?logo=github)](https://tair-opensource.github.io/resp-compatibility/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)

[简体中文](README-CN.md) | [Live Compatibility Matrix](https://tair-opensource.github.io/resp-compatibility/) | [Supported Commands (`cts_refer.md`)](cts_refer.md) | [JSON API (`data.json`)](https://tair-opensource.github.io/resp-compatibility/data.json) | [Version Upgrade Guide](compatibility_report_en_US.md)

**resp-compatibility** is an automated **RESP2 & RESP3 Compatibility Test Suite (CTS)** and continuous multi-cloud benchmarking platform for the **Valkey** and **Redis** ecosystem. It validates wire-level command semantics, protocol encodings, cluster routing behavior, and error invariants across open-source engines and managed cloud services, publishing an interactive compatibility dashboard daily to **[tair-opensource.github.io/resp-compatibility](https://tair-opensource.github.io/resp-compatibility/)**.

---

## Key Capabilities

- **Dual-Track Specification Coverage (`1,775` Test Cases, `20` Categories)**
  - **Valkey 7.2 – 9.2**: Full coverage including `CLIENT CAPA`, `SCRIPT SHOW`, `ZSCAN NOSCORES`, `COMMANDLOG`, `CLUSTER SLOT-STATS`, `DELIFEQ`, `GEOSEARCH BYPOLYGON`, `CLUSTERSCAN`, `MOVE REPLACE`, `SISMEMBER XX`, `ZRANGE XX`, conditional `EXEC IFEQ/IFNE/NX/XX`, `PH*` PathHash, `ACL SETROLE` / DB permission rules, and Valkey 9.0–9.2 hash field expiration (`HEXPIRE` / `HTTL` / `HPERSIST`).
  - **Redis 1.0 – 8.12**: Full coverage including `HEXPIRE` / `HSETEX` / `HGETEX` / `HGETDEL`, extended `BITOP DIFF/DIFF1/ANDOR/ONE`, `XDELEX` / `XACKDEL` / `XADD IDMP/IDMPAUTO`, `DIGEST`, `DELEX`, `SET IFEQ/IFNE/IFDEQ/IFDNE`, `MSETEX`, `HOTKEYS`, `INCREX`, `AR*` Arrays, `SUNIONCARD` / `SDIFFCARD`, `LMOVEM` / `BLMOVEM`, `SEXPIRE` / `STTL` / `SPERSIST`, `ZMOVE` / `ZMOVEMEMBER`, `BITRANGEINTARRAY`, and Vector Sets (`VADD` / `VSIM` / `VCARD` / `VINFO`).
  - **Deep Semantic Invariants**: `64` native **RESP3** type-checking cases (maps, sets, doubles, nulls, verbatim strings), TTL-preservation invariants, encoding transitions, empty-collection lifecycles, binary/UTF-8 safety, and error-message semantics.
  - **Breakdown**: `1,399` shared (`both`), `272` Redis-specific, `104` Valkey-specific; `1,181` standalone+cluster shared, `401` standalone-only, `193` cluster-only.
- **Single-Pass Fast Execution Engine**
  - Executes every applicable test case **once** per target and computes cumulative compatibility matrices across all Valkey versions (`7.2 – 9.2`), Redis versions (`4.0 – 8.12`), and 20 categories in O(N) time.
  - Automatic server version detection via `INFO server` (`valkey_version` / `redis_version`), fast-fail RESP3 capability caching (avoiding repeated timeouts against RESP2-only proxies), dead-server fast abort, and lightweight `FLUSHDB` isolation (upgrading to `FLUSHALL` only after multi-DB commands, with `SCAN + UNLINK` fallback when `FLUSH*` is disabled).
  - **Managed-Cloud Command Policy**: Automatically skips `acl`, `client`, `commandlog`, `config`, `lastsave`, `slowlog`, and `waitaof` (`42` cases) on managed cloud providers where admin/AOF commands are restricted by default, while running the full `1,775`-case suite on open-source engines.
- **High-Speed Automated Daily Pipeline (`02:00 CST / 18:00 UTC`, `~3–4 min` End-to-End)**
  - **Open-Source Engines (CI Runner)**: All 6 standalone engines and 2 three-node clusters pull and execute concurrently on GitHub Actions Docker runners (`~1–2 min`).
  - **Multi-Cloud On-Demand Provisioning**: Dynamically discovers the **highest available engine version** and **cheapest PostPaid SKU** via cloud OpenAPI, reuses persistent free VPCs, overlaps bastion SSH/wheel pre-staging (bootstrapped from domestic PyPI mirrors in `<1s`) with DB provisioning, runs VPC-local parallel CTS, and guarantees `if: always()` fast parallel teardown (`3–7s`) plus zero-leak orphan sweeping.
- **Deterministic Interactive Dashboard (`schema_version: 2.0`)**
  - Light theme default, **Valkey Spec** homepage with spec-aware dynamic **`BASELINE`** switching (`Valkey` in Valkey Spec, `Redis` in Redis Spec).
  - In **Valkey Spec**, hides redundant cloud Redis 7.0 siblings when that cloud provider already offers a Valkey product (keeping open-source Redis and clouds without Valkey for comparison); **Redis Spec** displays all products.
  - Includes category heatmaps, side-by-side product diff comparator, case-level failure modal, 90-day trend history (`history.json`), multi-snapshot fallback preservation (`--fallback-data-json`), machine-readable JSON API (`data.json`), and Shields.io endpoint badges (`badges/<Product>.json`).

---

## Architecture

```mermaid
flowchart TB
    Trigger["Schedule (02:00 CST / 18:00 UTC) or workflow_dispatch"]

    subgraph OSS["Open-Source Jobs (GitHub Actions Runner)"]
        OSS_S["Standalone (6 engines in parallel)<br/>Valkey · Redis · Dragonfly · Garnet<br/>Kvrocks · PikiwiDB"]
        OSS_C["3-Node Clusters (2 in parallel)<br/>Valkey Cluster · Redis Cluster"]
    end

    subgraph Cloud["Cloud Jobs (Parallel & Fault-Isolated)"]
        ALI["Alibaba Cloud (OpenAPI)<br/>Tair 8.1 · Valkey 8.1 · Redis 7.0<br/>Standalone + Proxy Cluster (6 DBs)"]
        TC["Tencent Cloud (API + Terraform)<br/>Valkey 9.0 · Redis 7.0<br/>Standalone + Cluster (4 DBs)"]
        VOLC["Volcengine (API + Terraform)<br/>Redis 7.0<br/>Standalone + Cluster (2 DBs)"]
        OTHER["AWS · Azure · GCP · Huawei<br/>Auto-enabled when Secrets are set"]
    end

    subgraph Lifecycle["Per-Cloud Ephemeral Execution"]
        L1["1. Reuse VPC + Resolve Highest Version & Cheapest PostPaid SKU"]
        L2["2. Parallel Provision DBs + Overlapped Bastion Pre-Stage"]
        L3["3. VPC-Local Parallel CTS (--workers 8, cloud policy)"]
        L4["4. Always Fast Parallel Teardown + Zero-Leak Sweep"]
        L1 --> L2 --> L3 --> L4
    end

    subgraph Publish["Aggregate & Publish (gh-pages)"]
        AGG["resp_compatibility.py --report-from-dir<br/>+ --fallback-data-json + history.json"]
        SITE["GitHub Pages<br/>index.html · details/*.html · data.json · badges/*.json"]
        AGG --> SITE
    end

    Trigger --> OSS_S & OSS_C & ALI & TC & VOLC & OTHER
    ALI & TC & VOLC -.-> Lifecycle
    OSS_S & OSS_C & ALI & TC & VOLC & OTHER --> AGG
```

---

## Supported Targets

### Open-Source Engines (Tested Daily on CI)

| Mode | Engines |
|---|---|
| **Standalone (6)** | Valkey (`valkey/valkey:latest`), Redis (`redis:latest`), Dragonfly, Microsoft Garnet, Apache Kvrocks, PikiwiDB (`pikadb/pika:latest`) |
| **3-Node Cluster (2)** | Valkey Cluster, Redis Cluster |
| **PR / Push CI Matrix (17 versions)** | Redis `6.2`, `7.0`, `7.2`, `7.4`, `8.0`, `8.2`, `8.4`, `8.6`, `8.8`, `8.10`, `8.12` + Valkey `7.2`, `8.0`, `8.1`, `9.0`, `9.1`, `9.2` (Standalone & Cluster) |

### Managed Cloud Services

Cloud jobs in [`.github/workflows/daily-report.yaml`](.github/workflows/daily-report.yaml) activate automatically when their secrets are configured and skip cleanly when unset. See [`terraform/README.md`](terraform/README.md) for provisioning details.

| Cloud Provider | Products Tested (Dynamic Highest Version) | Required GitHub Secrets | Optional Secrets | Provisioning & Teardown |
|---|---|---|---|---|
| **Alibaba Cloud** | Tair (8.1), Valkey (8.1), Redis (7.0) — Standalone + Proxy Cluster (`*.with.proxy.*`) | `ALI_ACCESS_KEY`, `ALI_SECRET_KEY` | `ALI_REGION` (`cn-hongkong`), `ALI_ZONE` (`cn-hongkong-b`) | Parallel OpenAPI + weekly SKU cache + overlapped bastion + `3s` parallel teardown |
| **Tencent Cloud** | TencentDB for Valkey (9.0), TencentDB for Redis (7.0) — Standalone + Cluster | `TENCENT_SECRET_ID` *(or `TENCENTCLOUD_SECRET_ID`)*, `TENCENT_SECRET_KEY` *(or `TENCENTCLOUD_SECRET_KEY`)* | `TENCENT_REGION` (`ap-hongkong`) | Dynamic SKU discovery + Terraform + `7s` parallel API teardown |
| **Volcengine** | Cache for Redis (7.0) — Standalone + Cluster | `VOLC_ACCESS_KEY` *(or `VOLCENGINE_ACCESS_KEY`)*, `VOLC_SECRET_KEY` *(or `VOLCENGINE_SECRET_KEY`)* | `VOLC_REGION` (`cn-beijing`), `VOLC_ZONE` | Dynamic SKU discovery + Terraform + `7s` parallel API teardown |
| **AWS** | ElastiCache Valkey & Redis | `AWS_ACCESS_KEY` *(or `AWS_ACCESS_KEY_ID`)*, `AWS_SECRET_KEY` *(or `AWS_SECRET_ACCESS_KEY`)* | `AWS_REGION` (`us-east-1`) | Default VPC + ephemeral EC2 bastion + Terraform destroy |
| **Azure** | Azure Cache for Redis | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | — | Direct TLS + firewall rule + Terraform destroy |
| **GCP** | Cloud Memorystore for Redis | `GCP_CREDENTIALS_JSON`, `GCP_PROJECT_ID` | — | Default VPC + ephemeral GCE bastion + Terraform destroy |

---

## Quick Start

Requires **Python 3.9+**.

```bash
pip install -r requirements.txt
```

### 1. Test a Standalone Server

```bash
# Valkey 9.2 specification
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed

# Redis 8.12 specification
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# Full dual-spec pass with structured JSON report export
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec all --product MyEngine --provider opensource \
  --output-json results/MyEngine.json
```

### 2. Test a Cluster

```bash
# Direct Redis / Valkey Cluster (RedisCluster client)
python3 resp_compatibility.py --host 127.0.0.1 --port 30001 --cluster \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed

# Managed Cloud Proxy-Mode Cluster (single proxy endpoint + cluster hash-tag rules)
python3 resp_compatibility.py --host my-cluster.example.com --port 6379 --password "$PASS" \
  --cluster-proxy --provider aliyun --product AliyunValkeyCluster \
  --testfile cts.json --spec all --output-json results/AliyunValkeyCluster.json
```

### 3. Compare Your Own Database on the Live Matrix (Private & Temporary)

Click **`+ Compare Your DB`** on the [live dashboard](https://tair-opensource.github.io/resp-compatibility/) to generate a local command and temporarily overlay your own database onto the matrix — **your credentials never leave your machine and the official report is never modified**:

```bash
# Run locally (works inside private VPCs too) via Docker:
docker run --rm --network host -v "$PWD:/out" \
  ghcr.io/tair-opensource/resp-compatibility \
  --host '127.0.0.1' --port 6379 --product 'MyDB' --provider custom \
  --spec all --output-json /out/mydb.json
```

Then drag & drop `mydb.json` into the dashboard's **Import JSON Report** pane to inspect side-by-side scores, diff against Valkey/Redis baselines, copy a `#temp=...` share link, or export a self-contained offline temporary HTML snapshot.

### 4. Generate & Preview the Dashboard Locally

```bash
# Aggregate JSON result files into a static HTML dashboard and serve on :8000
python3 resp_compatibility.py --report-from-dir results/ --output-dir html/ --webserver

# Or run all targets defined in config.yaml directly
python3 resp_compatibility.py --testfile cts.json --genhtml --webserver
```

### 5. Key CLI Options (`resp_compatibility.py`)

| Flag | Default | Description |
|---|---|---|
| `--host`, `--port`, `--username`, `--password`, `--ssl` | `127.0.0.1:6379` | Target endpoint and authentication/TLS settings |
| `--spec` | `redis` | Spec track: `redis`, `valkey`, or `all` (auto-promoted to `all` when `--output-json` is set without `--specific-version`) |
| `--specific-version` | `None` | Filter cumulative cases up to a target Redis/Valkey version (e.g. `7.0.0`, `8.1.0`, `9.2.0`) |
| `--cluster` / `--cluster-proxy` | `False` | Direct `RedisCluster` client vs. single-endpoint proxy cluster mode |
| `--provider` | `opensource` | Provider label (`opensource`, `aliyun`, `tencent`, `volcengine`, `aws`, `azure`, `gcp`, `huawei`); non-OSS providers automatically skip cloud-restricted admin commands |
| `--timeout` | `10.0` | Per-command socket timeout in seconds |
| `--output-json` | `""` | Write full `SuiteRunReport` JSON artifact |
| `--report-from-dir` / `--output-dir` | `""` / `html` | Build static HTML dashboard, detail pages, `data.json`, `history.json`, and Shields.io badges |
| `--fallback-data-json` | `[]` | Repeatable prior `data.json` snapshot(s) (newest first) to preserve missing cloud providers on transient failures |
| `--show-failed` / `--fail-on-error` | `False` | Print detailed failure diagnostics / exit non-zero on failures (for CI gating) |

---

## CTS Specification (`cts.json`)

Each entry in `cts.json` is a validated JSON object (enforced by [`resp_compat/schema.py`](resp_compat/schema.py)):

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

### Case Fields & Structured Matchers

| Field / Matcher | Description |
|---|---|
| `category` | One of 20 canonical categories (`string`, `hash`, `list`, `set`, `sorted_set`, `stream`, `bitmap`, `geo`, `hyperloglog`, `generic`, `pubsub`, `scripting`, `transaction`, `connection`, `server`, `cluster`, `resp3`, `array`, `pathhash`, `vector_set`) |
| `tags` | `"standalone"` or `"cluster"` (omit to run in both modes) |
| `spec` | `"both"` (default), `"redis"`, or `"valkey"` |
| `since` / `valkey_since` | Semantic version where the feature landed in Redis and (when different) Valkey |
| `resp3` | `true` to execute over a RESP3 (`protocol=3`) connection |
| `command_binary` | `true` to decode `\xHH` hex escapes in command arguments |
| `sort_result` / `float_result` | Order-independent list comparison / floating-point tolerance matching (`float_tolerance`, default `0.01`) |
| `$any`, `$type`, `$range`, `$regex`, `$len`, `$min_len`, `$contains`, `$set`, `$kv`, `$dict`, `$error`, `$one_of` | Declarative reply matchers for non-deterministic values, RESP3 types, and error contracts |

---

## Repository Layout

```text
resp-compatibility/
├── cts.json                        # 1,775 RESP2/RESP3 compatibility test cases
├── cts_refer.md                    # Auto-generated command & version matrix reference
├── resp_compatibility.py           # Main CLI entry point (test execution & dashboard builder)
├── resp_compat/
│   ├── client.py                   # RESP2/RESP3 connection manager, cluster/proxy support, safe flush
│   ├── runner.py                   # Single-pass execution engine & multi-spec aggregation
│   ├── version.py                  # SemVer matrix, spec filtering & cloud command exclusion policy
│   ├── matchers.py                 # Structured reply & error matcher engine
│   ├── report.py                   # Deterministic HTML dashboard (v2.0), diff tool, badges & history
│   ├── logos.py                    # Inline SVG & brand logo registry for OSS & cloud providers
│   └── schema.py                   # CTS JSON schema validator & cts_refer.md generator
├── scripts/
│   ├── run_opensource_ci.sh        # Parallel Docker runner for 6 OSS standalone + 2 OSS clusters
│   ├── run_bastion_tests.sh        # Fast SSH pre-staging + domestic PyPI wheel bootstrap + runner
│   ├── run_endpoints.py            # Multi-threaded VPC-local CTS executor
│   ├── aliyun_infra.py             # Parallel Alibaba Cloud OpenAPI provisioner, SKU cache & teardown
│   ├── tencent_infra.py            # Dynamic Tencent Cloud SKU resolver & fast API teardown
│   ├── volcengine_infra.py         # Dynamic Volcengine SKU resolver & fast API teardown
│   └── generate_cts_refer.py       # Regenerates cts_refer.md from cts.json
├── terraform/                      # Modular cloud IaC (aliyun, tencent, volcengine, aws, azure, gcp, huawei)
├── tests/                          # Unit test suite (pytest)
└── .github/workflows/
    ├── ci.yaml                     # Unit tests, schema & Terraform checks, 17-version OSS matrix
    └── daily-report.yaml           # Scheduled multi-cloud + OSS daily report & GitHub Pages publish
```

---

## Development & Verification

```bash
# Run full unit test suite & CTS schema validation
pytest -v

# Regenerate cts_refer.md after adding or editing cases in cts.json
python3 scripts/generate_cts_refer.py

# Validate Terraform modules
for dir in terraform/*/; do (cd "$dir" && terraform init -backend=false && terraform validate); done
```

## License

[MIT](LICENSE)
