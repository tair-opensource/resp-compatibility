# Multi-Cloud Provisioning Modules (`terraform/`)

Each subdirectory provisions ephemeral, pay-as-you-go managed Redis/Valkey instances for the daily compatibility report workflow (`.github/workflows/daily-report.yaml`) and outputs a unified `endpoints` JSON array consumed by `scripts/run_endpoints.py`.

## Design Guarantees

1. **Two-Layer Separation (Reuse Free Network, Destroy Paid Compute/DB)**:
   - **Alibaba Cloud (`terraform/aliyun` + `scripts/aliyun_infra.py`)**: `scripts/aliyun_infra.py ensure-network` idempotently finds-or-creates a single shared free network (`resp-compat-shared-vpc`, `resp-compat-shared-vsw`, `resp-compat-shared-sg`). If it exists, it is reused in `<1s` with zero VPC quota churn; if deleted manually, it is auto-recreated seamlessly. Terraform only manages the ephemeral paid resources (temporary `/32` SSH rule, ephemeral key pair, cheapest in-stock 2C4G bastion, and 4 KVStore instances provisioned in parallel).
   - **Tencent Cloud (`terraform/tencent`)**: Reuses the region's built-in default VPC & default subnet (with automatic fallback only if deleted), and provisions TencentDB for Redis 7.0 **Standard** (`type_id=15`) + **Cluster** (`type_id=16`) with `force_delete = true` + an ephemeral 2C4G `POSTPAID_BY_HOUR` bastion.
   - **Volcengine / 火山引擎 (`terraform/volcengine`)**: Reuses an existing VPC/Subnet in the target region when present (auto-fallback if none exist), and provisions Volcengine Cache for Redis 7.0 **Standard** (`sharded_cluster=0`) + **Cluster** (`sharded_cluster=1`) + VPC allow-list + an ephemeral PostPaid bastion with EIP.
   - **AWS (`terraform/aws`)**: Reuses the region's built-in default VPC and default subnets (`data.aws_vpc.default`).
   - **GCP (`terraform/gcp`)**: Reuses the project's built-in `default` VPC network (`data.google_compute_network.default`) with a run-scoped firewall `target_tag`.
   - **Azure (`terraform/azure`)**: Allocates a single temporary TLS endpoint locked down to the CI runner's `/32` IPv4 (no VM or VPC needed).
2. **Zero Cloud Resource Leaks**:
   - Every CI job runs `terraform destroy -auto-approve` in an `if: always()` step (with retry) regardless of whether `apply` or tests succeeded.
   - For Alibaba Cloud, `scripts/aliyun_infra.py cleanup-orphans --run-id $GITHUB_RUN_ID` runs immediately afterward as a second safety net, sweeping any leaked PostPaid KVStore, Bastion ECS, SSH KeyPair, or stale `/32` SSH rule.
3. **No Hardcoded Stale AMIs, IPs, or Passwords**: Passwords are generated per-run via `random_password`, and VM images/instance types/availability zones are resolved dynamically via provider `data` sources.
4. **CI-Validated Modules**: Every push to `main` validates all 6 active modules (`aliyun`, `aws`, `azure`, `gcp`, `tencent`, `volcengine`) with `terraform init -backend=false && terraform validate`.

## Secret Mapping

| Module | GitHub Secrets |
|---|---|
| `terraform/aliyun` | `ALI_ACCESS_KEY`, `ALI_SECRET_KEY` (optional: `ALI_REGION`, `ALI_ZONE`) |
| `terraform/tencent` | `TENCENT_SECRET_ID` (or `TENCENTCLOUD_SECRET_ID`), `TENCENT_SECRET_KEY` (or `TENCENTCLOUD_SECRET_KEY`), optional: `TENCENT_REGION` (default `ap-hongkong`) |
| `terraform/volcengine` | `VOLC_ACCESS_KEY` (or `VOLCENGINE_ACCESS_KEY` / `VOLC_ACCESS_KEY_ID`), `VOLC_SECRET_KEY` (or `VOLCENGINE_SECRET_KEY` / `VOLC_SECRET_ACCESS_KEY`), optional: `VOLC_REGION` (default `cn-beijing`), `VOLC_ZONE` |
| `terraform/aws` | `AWS_ACCESS_KEY` (or `AWS_ACCESS_KEY_ID`), `AWS_SECRET_KEY` (or `AWS_SECRET_ACCESS_KEY`), optional: `AWS_REGION` |
| `terraform/azure` | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` |
| `terraform/gcp` | `GCP_CREDENTIALS_JSON`, `GCP_PROJECT_ID` |
| `terraform/huawei` | `HUAWEI_ACCESS_KEY`, `HUAWEI_SECRET_KEY` (template ready to wire) |
