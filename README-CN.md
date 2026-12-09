# resp-compatibility

[![CI — Redis & Valkey Compatibility Suite](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/ci.yaml)
[![Daily Compatibility Report](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml/badge.svg)](https://github.com/tair-opensource/resp-compatibility/actions/workflows/daily-report.yaml)
[![在线报告](https://img.shields.io/badge/在线兼容性报告-GitHub%20Pages-38bdf8?logo=github)](https://tair-opensource.github.io/resp-compatibility/)

[English](README.md) | [在线兼容性矩阵报告](https://tair-opensource.github.io/resp-compatibility/) | [支持命令列表 (`cts_refer.md`)](cts_refer.md) | [版本升级兼容性报告](compatibility_report_zh_CN.md)

**resp-compatibility** 是一款面向 Redis / Valkey 生态的自动化 RESP2 & RESP3 兼容性测试套件（CTS）与每日自动化评测平台，同时覆盖**开源数据库**与**主流云厂商托管服务**。

## 核心特性

- **全面对齐最新 Valkey & Redis 全数据结构**：内置 **1,570+ 高质量精选测试用例**（扩容 3 倍以上），覆盖全部 19 类结构与协议——**Valkey 7.2 – 9.2**（`CLIENT CAPA`、`SCRIPT SHOW`、`ZSCAN NOSCORES`、`COMMANDLOG`、`DELIFEQ`、`GEOSEARCH BYPOLYGON`、`CLUSTERSCAN`、`MOVE REPLACE`、`SISMEMBER XX`、`ZRANGE XX`、条件事务 `EXEC IFEQ/IFNE/NX/XX`、`PH*` PathHash、`ACL SETROLE`/DB 权限规则）与 **Redis 1.0 – 8.12**（Hash 字段过期 `HEXPIRE`/`HSETEX`/`HGETEX`/`HGETDEL`、扩展位图 `BITOP DIFF/ANDOR/ONE`、Stream `XDELEX`/`XACKDEL`/`IDMP`/`CLAIM`、`DIGEST`/`DELEX`/`SET IFEQ/IFNE`/`MSETEX`、`HOTKEYS`、`INCREX`、`AR*` 数组、`SUNIONCARD`/`SDIFFCARD`、`LMOVEM`/`BLMOVEM`、Set 成员过期 `SEXPIRE`/`STTL`/`SPERSIST`、`ZMOVE`/`ZMOVEMEMBER`、`BITRANGEINTARRAY`），并深度检验 **RESP3**、TTL 保持不变量、编码升级、空集合生命周期、二进制/UTF-8 安全及错误语义。
- **单趟极速执行引擎**：对每个目标实例仅执行一轮测试即可同时计算出所有 Redis 版本、Valkey 版本及 19 个命令分类的通过率，并通过 `INFO server` 自动探测真实服务端版本。
- **每日凌晨自动化评测（北京时间 02:00 / UTC 18:00）**：
  - **开源服务直接在 CI 机器运行**：使用 Docker 直接在 GitHub Actions Runner 启动并测试 Redis、Valkey、Dragonfly、Microsoft Garnet、Apache Kvrocks、KeyDB、Pika、Redict 以及 Redis Cluster / Valkey Cluster（3 节点集群）。
  - **云厂商通过 AK/SK 按需购买与自动销毁**：从 GitHub Secrets 读取各云厂商凭证（如 `ALI_ACCESS_KEY`、`AWS_ACCESS_KEY` 等），通过模块化 Terraform 按需创建实例、执行测试，并在 `if: always()` 中确保 100% 清理释放，各云厂商互相隔离互不阻塞。
- **新一代交互式在线看板**：自动发布至 **[https://tair-opensource.github.io/resp-compatibility/](https://tair-opensource.github.io/resp-compatibility/)**，支持 Redis / Valkey 规范切换、按命令分类热力图、双产品 Diff 对比、单用例详情弹窗排查、历史趋势曲线、JSON API（`data.json`）及 Shields.io 徽章（`badges/<Product>.json`）。

## 快速开始

需要 **Python 3.9+**。

```bash
pip install -r requirements.txt
```

### 测试单机实例

```bash
# 检测 Redis 8.12 兼容性
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# 检测 Valkey 9.2 兼容性
python3 resp_compatibility.py --host 127.0.0.1 --port 6379 \
  --testfile cts.json --spec valkey --specific-version 9.2.0 --show-failed
```

### 测试集群实例

```bash
# 直连集群（Redis Cluster / Valkey Cluster）
python3 resp_compatibility.py --host 127.0.0.1 --port 30001 --cluster \
  --testfile cts.json --spec redis --specific-version 8.12.0 --show-failed

# 代理模式云集群（单接入点 + 集群 hash-tag 用例规则，如阿里云 Redis/Tair 代理集群）
python3 resp_compatibility.py --host my-cluster.redis.rds.aliyuncs.com --port 6379 \
  --password secret --cluster-proxy --testfile cts.json --spec all \
  --output-json results/aliyun-cluster.json
```

### 本地生成交互式 HTML 报告

```bash
# 根据 config.yaml 测试多实例并启动本地预览服务
python3 resp_compatibility.py --testfile cts.json --genhtml --webserver

# 从多个 JSON 测试结果汇总生成静态站点
python3 resp_compatibility.py --report-from-dir results/ --output-dir html/ --webserver
```

## 云厂商 GitHub Secrets 配置说明

[`.github/workflows/daily-report.yaml`](.github/workflows/daily-report.yaml) 会自动检测各云厂商 Secret 是否已配置：配置了则自动购买并测试、测试完毕立即销毁；未配置则自动跳过，绝不阻塞开源报告和其他云厂商报告。详见 [`terraform/README.md`](terraform/README.md)。

| 云厂商 | 必填 GitHub Secrets | 可选 Secrets | 接入方式 |
|---|---|---|---|
| **阿里云** (Tair & Redis) | `ALI_ACCESS_KEY`, `ALI_SECRET_KEY` | `ALI_REGION` (`cn-hongkong`), `ALI_ZONE` (`cn-hongkong-b`) | 复用免费共享 VPC + 临时跳板机（<1ms 内网直测 + 零泄露兜底） |
| **腾讯云** (TencentDB for Redis) | `TENCENT_SECRET_ID`（或 `TENCENTCLOUD_SECRET_ID`）, `TENCENT_SECRET_KEY`（或 `TENCENTCLOUD_SECRET_KEY`） | `TENCENT_REGION` (`ap-hongkong`) | 复用默认 VPC + 临时 CVM 跳板机（标准版 + 集群版） |
| **火山引擎** (缓存数据库 Redis) | `VOLC_ACCESS_KEY`（或 `VOLCENGINE_ACCESS_KEY`）, `VOLC_SECRET_KEY`（或 `VOLCENGINE_SECRET_KEY`） | `VOLC_REGION` (`cn-beijing`), `VOLC_ZONE` | 复用现有 VPC + 临时 ECS 跳板机（标准版 + 集群版） |
| **AWS** (ElastiCache Valkey & Redis) | `AWS_ACCESS_KEY`（或 `AWS_ACCESS_KEY_ID`）, `AWS_SECRET_KEY`（或 `AWS_SECRET_ACCESS_KEY`） | `AWS_REGION` (`us-east-1`) | 复用默认 VPC + 临时 EC2 跳板机 |
| **Azure** (Azure Cache for Redis) | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | — | 公网 TLS + 防火墙白名单（无需 VM） |
| **GCP** (Cloud Memorystore) | `GCP_CREDENTIALS_JSON`, `GCP_PROJECT_ID` | — | 复用默认 VPC + 临时 GCE 跳板机 |

## 开源许可

[MIT](LICENSE)
