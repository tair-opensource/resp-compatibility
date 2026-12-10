# resp-compatibility

[![CI — Redis & Valkey Compatibility Suite](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml)
[![Daily Compatibility Report](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml)
[![在线报告](https://img.shields.io/badge/在线兼容性报告-GitHub%20Pages-3b52d9?logo=github)](https://tair-opensource.github.io/resp-compatibility/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)

[English](README.md) | [在线兼容性矩阵报告](https://tair-opensource.github.io/resp-compatibility/) | [支持命令列表 (`cts_refer.md`)](cts_refer.md) | [JSON 数据接口 (`data.json`)](https://tair-opensource.github.io/resp-compatibility/data.json) | [版本升级兼容性报告](compatibility_report_zh_CN.md)

**resp-compatibility** 是一套面向 **Valkey** 与 **Redis** 生态的自动化 **RESP2 & RESP3 兼容性测试套件（CTS）** 与多云持续评测平台。项目从协议层、命令语义、数据结构不变量、集群路由及错误处理等维度全面检验开源数据库与云厂商托管服务，并每日自动发布交互式兼容性矩阵看板至 **[tair-opensource.github.io/resp-compatibility](https://tair-opensource.github.io/resp-compatibility/)**。

---

## 核心特性

- **双规范全覆盖（`1,775` 条精选测试用例，`20` 个命令分类）**
  - **Valkey 7.2 – 9.2**：完整覆盖 `CLIENT CAPA`、`SCRIPT SHOW`、`ZSCAN NOSCORES`、`COMMANDLOG`、`CLUSTER SLOT-STATS`、`DELIFEQ`、`GEOSEARCH BYPOLYGON`、`CLUSTERSCAN`、`MOVE REPLACE`、`SISMEMBER XX`、`ZRANGE XX`、条件事务 `EXEC IFEQ/IFNE/NX/XX`、`PH*` PathHash、`ACL SETROLE` / DB 权限规则以及 Valkey 9.0–9.2 Hash 字段过期（`HEXPIRE` / `HTTL` / `HPERSIST`）。
  - **Redis 1.0 – 8.12**：完整覆盖 `HEXPIRE` / `HSETEX` / `HGETEX` / `HGETDEL`、扩展位图 `BITOP DIFF/DIFF1/ANDOR/ONE`、`XDELEX` / `XACKDEL` / `XADD IDMP/IDMPAUTO`、`DIGEST`、`DELEX`、`SET IFEQ/IFNE/IFDEQ/IFDNE`、`MSETEX`、`HOTKEYS`、`INCREX`、`AR*` 数组、`SUNIONCARD` / `SDIFFCARD`、`LMOVEM` / `BLMOVEM`、`SEXPIRE` / `STTL` / `SPERSIST`、`ZMOVE` / `ZMOVEMEMBER`、`BITRANGEINTARRAY` 及向量集合 Vector Set（`VADD` / `VSIM` / `VCARD` / `VINFO`）。
  - **深度语义检验**：内置 `64` 条原生 **RESP3** 类型断言（Map、Set、Double、Null、Verbatim 等），并覆盖 TTL 保持不变量、底层编码转换、空集合生命周期、二进制/UTF-8 安全及错误契约。
  - **用例分布**：`1,399` 条双规范共用（`both`）、`272` 条 Redis 专属、`104` 条 Valkey 专属；按部署模式分为 `1,181` 条单机/集群共用、`401` 条单机专属、`193` 条集群专属。
- **单趟极速执行引擎**
  - 对每个目标数据库仅执行**一轮**测试，即可在 O(N) 时间内同时聚合所有 Valkey 版本（`7.2 – 9.2`）、Redis 版本（`4.0 – 8.12`）及 20 个命令分类的累计通过率。
  - 通过 `INFO server` 自动探测真实引擎版本（`valkey_version` / `redis_version`）；支持 RESP3 不支持快速缓存降级（避免代理模式下重复超时）、死节点连续连接失败快速熔断，以及轻量 `FLUSHDB` 隔离（仅在执行多库命令后升级为 `FLUSHALL`，禁 `FLUSH*` 时自动回退 `SCAN + UNLINK`）。
  - **云厂商受限命令策略**：对托管云厂商自动跳过默认无权限或依赖环境策略的 `acl`、`client`、`commandlog`、`config`、`lastsave`、`slowlog`、`waitaof`（共 `42` 条用例），开源引擎继续全量执行全部 `1,775` 条用例。
- **高性能每日自动化评测（北京时间 02:00 / UTC 18:00，端到端约 `3–4 分钟`）**
  - **开源引擎（CI Runner 直跑）**：6 个开源单机引擎 + 2 套 3 节点集群在 GitHub Actions Runner 上全并行拉取镜像并执行（约 `1–2 分钟`）。
  - **多云按需动态购买与零残留销毁**：自动通过各云厂商 OpenAPI 发现**最高可用大版本**与**最便宜按量付费规格**，复用持久化免费 VPC，跳板机 SSH/环境预装与数据库拉起并行重叠（通过国内 PyPI 镜像 `<1s` 完成纯 Python `redis` 依赖引导），VPC 内多线程并发执行 CTS，并在 `if: always()` 中执行 `3–7s` 快速并行释放与孤儿资源清扫。
- **代码化、确定性的交互式看板（`schema_version: 2.0`）**
  - 默认明亮主题，以 **Valkey Spec** 为首页，切换 **Valkey Spec / Redis Spec** 时自动切换对应的 **`BASELINE`**（Valkey / Redis）及排序基准。
  - 在 **Valkey Spec** 下，同一云厂商若已提供 Valkey 产品，自动隐藏其 Redis 7.0 兄弟项（保留开源 `Redis` 及暂无 Valkey 的云厂商对照）；切到 **Redis Spec** 时全量展示全部数据库。
  - 提供按命令分类热力图、双产品 Diff 对比、单用例详情弹窗排查、90 天历史趋势（`history.json`）、多快照防抖兜底（`--fallback-data-json`）、机器可读 JSON API（`data.json`）及 Shields.io 徽章（`badges/<Product>.json`）。

---

## 系统架构

```mermaid
flowchart TB
    Trigger["定时触发 (北京时间 02:00 / UTC 18:00) 或 workflow_dispatch"]

    subgraph OSS["开源引擎 Job（GitHub Actions Runner）"]
        OSS_S["单机 Standalone（6 引擎并行）<br/>Valkey · Redis · Dragonfly · Garnet<br/>Kvrocks · PikiwiDB"]
        OSS_C["3 节点集群 Cluster（2 套并行）<br/>Valkey Cluster · Redis Cluster"]
    end

    subgraph Cloud["多云厂商 Job（并行执行 · 故障隔离）"]
        ALI["阿里云（OpenAPI 直连）<br/>Tair 8.1 · Valkey 8.1 · Redis 7.0<br/>单机 + 代理集群（6 实例）"]
        TC["腾讯云（API + Terraform）<br/>Valkey 9.0 · Redis 7.0<br/>单机 + 集群（4 实例）"]
        VOLC["火山引擎（API + Terraform）<br/>Redis 7.0<br/>单机 + 集群（2 实例）"]
        OTHER["AWS · Azure · GCP · 华为云<br/>配置 Secret 后自动激活"]
    end

    subgraph Lifecycle["单云厂商临时资源生命周期"]
        L1["1. 复用 VPC + 动态发现最高版本 & 最便宜按量规格"]
        L2["2. 并行创建实例 + 跳板机异步重叠预装"]
        L3["3. VPC 内多线程并发执行 CTS (--workers 8)"]
        L4["4. if: always() 并行快速释放 + 零残留扫描"]
        L1 --> L2 --> L3 --> L4
    end

    subgraph Publish["聚合与发布 (gh-pages)"]
        AGG["resp_compatibility.py --report-from-dir<br/>+ --fallback-data-json + history.json"]
        SITE["GitHub Pages 静态站点<br/>index.html · details/*.html · data.json · badges/*.json"]
        AGG --> SITE
    end

    Trigger --> OSS_S & OSS_C & ALI & TC & VOLC & OTHER
    ALI & TC & VOLC -.-> Lifecycle
    OSS_S & OSS_C & ALI & TC & VOLC & OTHER --> AGG
```

---

## 支持的测试目标

### 开源引擎（每日 CI 自动测试）

| 部署模式 | 测试引擎 |
|---|---|
| **单机 Standalone（6 个）** | Valkey (`valkey/valkey:latest`)、Redis (`redis:latest`)、Dragonfly、Microsoft Garnet、Apache Kvrocks、PikiwiDB (`pikadb/pika:latest`) |
| **3 节点集群 Cluster（2 套）** | Valkey Cluster、Redis Cluster |
| **PR / Push CI 验证矩阵（17 个版本）** | Redis `6.2`、`7.0`、`7.2`、`7.4`、`8.0`、`8.2`、`8.4`、`8.6`、`8.8`、`8.10`、`8.12` + Valkey `7.2`、`8.0`、`8.1`、`9.0`、`9.1`、`9.2`（单机 + 集群） |

### 云厂商托管服务

[`.github/workflows/daily-report.yaml`](.github/workflows/daily-report.yaml) 中的各云厂商 Job 在配置对应 GitHub Secrets 后自动启用，未配置时静默跳过，互不阻塞。详细说明见 [`terraform/README.md`](terraform/README.md)。

| 云厂商 | 评测产品（自动发现最高版本） | 必填 GitHub Secrets | 可选 Secrets | 编排与清理方式 |
|---|---|---|---|---|
| **阿里云** | Tair (8.1)、Valkey (8.1)、Redis (7.0) — 单机 + 代理集群（`*.with.proxy.*`） | `ALI_ACCESS_KEY`、`ALI_SECRET_KEY` | `ALI_REGION` (`cn-hongkong`)、`ALI_ZONE` (`cn-hongkong-b`) | 并行 OpenAPI 直连 + 按周规格缓存 + 跳板机重叠预装 + `3s` 并行销毁 |
| **腾讯云** | TencentDB for Valkey (9.0)、TencentDB for Redis (7.0) — 单机 + 集群 | `TENCENT_SECRET_ID` *(或 `TENCENTCLOUD_SECRET_ID`)*、`TENCENT_SECRET_KEY` *(或 `TENCENTCLOUD_SECRET_KEY`)* | `TENCENT_REGION` (`ap-hongkong`) | 动态规格发现 + Terraform + `7s` 并行 API 销毁 |
| **火山引擎** | 缓存数据库 Redis 版 (7.0) — 单机 + 集群 | `VOLC_ACCESS_KEY` *(或 `VOLCENGINE_ACCESS_KEY`)*、`VOLC_SECRET_KEY` *(或 `VOLCENGINE_SECRET_KEY`)* | `VOLC_REGION` (`cn-beijing`)、`VOLC_ZONE` | 动态规格发现 + Terraform + `7s` 并行 API 销毁 |
| **AWS** | ElastiCache Valkey & Redis | `AWS_ACCESS_KEY` *(或 `AWS_ACCESS_KEY_ID`)*、`AWS_SECRET_KEY` *(或 `AWS_SECRET_ACCESS_KEY`)* | `AWS_REGION` (`us-east-1`) | 复用默认 VPC + 临时 EC2 跳板机 + Terraform 销毁 |
| **Azure** | Azure Cache for Redis | `AZURE_CLIENT_ID`、`AZURE_CLIENT_SECRET`、`AZURE_TENANT_ID`、`AZURE_SUBSCRIPTION_ID` | — | TLS 直连 + 防火墙规则 + Terraform 销毁 |
| **GCP** | Cloud Memorystore for Redis | `GCP_CREDENTIALS_JSON`、`GCP_PROJECT_ID` | — | 复用默认 VPC + 临时 GCE 跳板机 + Terraform 销毁 |

---

## 快速开始

需要 **Python 3.9+**。

```bash
pip install -r requirements.txt
```

### 1. 测试单机实例

```bash
# 校验 Valkey 9.2 兼容性
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed

# 校验 Redis 8.12 兼容性
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# 单趟输出双规范完整 JSON 报告
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec all --product MyEngine --provider opensource \
  --output-json results/MyEngine.json
```

### 2. 测试集群实例

```bash
# 直连原生 Redis / Valkey Cluster（使用 RedisCluster 客户端）
python3 resp_compatibility.py --host 127.0.0.1 --port 30001 --cluster \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed

# 云上代理模式集群（单连接端点 + Cluster Hash-Tag 路由规则）
python3 resp_compatibility.py --host my-cluster.example.com --port 6379 --password "$PASS" \
  --cluster-proxy --provider aliyun --product AliyunValkeyCluster \
  --testfile cts.json --spec all --output-json results/AliyunValkeyCluster.json
```

### 3. 将自己的数据库临时叠加到线上报告页对比（隐私安全、不污染官方数据）

打开[在线兼容性矩阵](https://tair-opensource.github.io/resp-compatibility/)，点击右上角 **`+ Compare Your DB`**：

1. 在弹窗中配置目标 `Host / Port / Password`（仅在浏览器本地拼接命令，**绝不上传任何凭据**），一键复制 Docker 或 Python 命令在本地或 VPC 内网执行：

```bash
docker run --rm --network host -v "$PWD:/out" \
  ghcr.io/tair-opensource/resp-compatibility \
  --host '127.0.0.1' --port 6379 --product 'MyDB' --provider custom \
  --spec all --output-json /out/mydb.json
```

2. 将生成的 `mydb.json` 拖入弹窗的 **Import JSON Report** 区域，即可在当前浏览器标签页内临时叠加展示：支持与 Valkey / Redis 及各云厂商同屏对比、Diff 逐条核对、生成 `#temp=...` 临时分享链接，或导出自包含的离线临时 HTML 报告（关闭标签页自动清理，**绝不污染官方 `gh-pages` 报告**）。

### 4. 本地生成并预览交互式看板

```bash
# 将多份 JSON 结果文件聚合为静态 HTML 报告并启动本地预览（:8000）
python3 resp_compatibility.py --report-from-dir results/ --output-dir html/ --webserver

# 或直接按 config.yaml 批量跑测并启动预览
python3 resp_compatibility.py --testfile cts.json --genhtml --webserver
```

### 5. 常用 CLI 参数（`resp_compatibility.py`）

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--host` / `--port` / `--username` / `--password` / `--ssl` | `127.0.0.1:6379` | 目标连接地址、鉴权与 TLS 配置 |
| `--spec` | `redis` | 规范轨道：`redis`、`valkey` 或 `all`（指定 `--output-json` 且未指定 `--specific-version` 时自动切为 `all`） |
| `--specific-version` | `None` | 按指定 Redis/Valkey 版本累计过滤（如 `7.0.0`、`8.1.0`、`9.2.0`） |
| `--cluster` / `--cluster-proxy` | `False` | 原生集群直连模式 vs. 代理集群模式 |
| `--provider` | `opensource` | 厂商标识（`opensource`、`aliyun`、`tencent`、`volcengine`、`aws`、`azure`、`gcp`、`huawei`）；非开源标识自动跳过云受限管理命令 |
| `--timeout` | `10.0` | 单命令 Socket 超时（秒） |
| `--output-json` | `""` | 导出结构化 `SuiteRunReport` JSON 报告 |
| `--report-from-dir` / `--output-dir` | `""` / `html` | 聚合目录内 JSON 生成看板、详情页、`data.json`、`history.json` 及徽章 |
| `--fallback-data-json` | `[]` | 可重复传入的历史 `data.json` 快照（按新到旧），在单次云厂商临时故障时兜底保留历史有效结果 |
| `--show-failed` / `--fail-on-error` | `False` | 打印失败用例详情 / 存在失败时返回非零退出码（用于 CI 门禁） |

---

## CTS 测试用例规范（`cts.json`）

`cts.json` 中每条用例均为经 [`resp_compat/schema.py`](resp_compat/schema.py) 严格校验的 JSON 对象：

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

### 字段与结构化匹配器

| 字段 / 匹配器 | 说明 |
|---|---|
| `category` | 20 个规范分类之一（`string`、`hash`、`list`、`set`、`sorted_set`、`stream`、`bitmap`、`geo`、`hyperloglog`、`generic`、`pubsub`、`scripting`、`transaction`、`connection`、`server`、`cluster`、`resp3`、`array`、`pathhash`、`vector_set`） |
| `tags` | `"standalone"` 或 `"cluster"`（省略表示单机和集群均执行） |
| `spec` | `"both"`（默认）、`"redis"` 或 `"valkey"` |
| `since` / `valkey_since` | 该特性在 Redis 中的引入版本，以及在 Valkey 中不同时的引入版本 |
| `resp3` | `true` 表示通过 RESP3（`protocol=3`）连接执行 |
| `command_binary` | `true` 表示将命令参数中的 `\xHH` 解码为原始二进制字节 |
| `sort_result` / `float_result` | 列表无序比较 / 浮点数容差比较（`float_tolerance`，默认 `0.01`） |
| `$any`、`$type`、`$range`、`$regex`、`$len`、`$min_len`、`$contains`、`$set`、`$kv`、`$dict`、`$error`、`$one_of` | 用于动态返回值、RESP3 类型与错误语义的声明式匹配器 |

---

## 目录结构

```text
resp-compatibility/
├── cts.json                        # 1,775 条 RESP2/RESP3 兼容性测试用例
├── cts_refer.md                    # 自动生成的命令与版本矩阵参考文档
├── resp_compatibility.py           # 主 CLI 入口（测试执行与报告聚合）
├── resp_compat/
│   ├── client.py                   # RESP2/RESP3 连接管理、集群/代理适配与安全清库
│   ├── runner.py                   # 单趟执行引擎与多规范聚合统计
│   ├── version.py                  # 语义版本矩阵、规范过滤与云受限命令策略
│   ├── matchers.py                 # 结构化返回值与错误匹配引擎
│   ├── report.py                   # 确定性交互式 HTML 看板 (v2.0)、Diff、徽章与趋势
│   ├── logos.py                    # 开源引擎与云厂商内联 SVG / 品牌 Logo 注册表
│   └── schema.py                   # CTS Schema 校验器与 cts_refer.md 生成器
├── scripts/
│   ├── run_opensource_ci.sh        # 6 开源单机 + 2 开源集群并行 Docker 执行脚本
│   ├── run_bastion_tests.sh        # 跳板机高速预装、国内镜像 Wheel 引导与测试脚本
│   ├── run_endpoints.py            # VPC 内多线程并发 CTS 执行器
│   ├── aliyun_infra.py             # 阿里云 OpenAPI 并行编排、规格缓存与快速销毁
│   ├── tencent_infra.py            # 腾讯云动态规格发现与并行 API 销毁
│   ├── volcengine_infra.py         # 火山引擎动态规格发现与并行 API 销毁
│   └── generate_cts_refer.py       # 由 cts.json 重新生成 cts_refer.md
├── terraform/                      # 多云 IaC 模块（aliyun、tencent、volcengine、aws、azure、gcp、huawei）
├── tests/                          # 单元测试套件（pytest）
└── .github/workflows/
    ├── ci.yaml                     # 单测、Schema 与 Terraform 校验、17 版本开源矩阵 CI
    └── daily-report.yaml           # 每日多云 + 开源定时评测与 GitHub Pages 发布流水线
```

---

## 本地开发与校验

```bash
# 运行全部单元测试及 cts.json Schema 校验
pytest -v

# 修改 cts.json 后重新生成 cts_refer.md
python3 scripts/generate_cts_refer.py

# 校验所有 Terraform 模块
for dir in terraform/*/; do (cd "$dir" && terraform init -backend=false && terraform validate); done
```

## 开源协议

[MIT](LICENSE)
