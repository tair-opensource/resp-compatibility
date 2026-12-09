# Multi-Cloud Provisioning Modules (`terraform/`)

Each subdirectory provisions ephemeral, pay-as-you-go managed Redis/Valkey instances for the daily compatibility report workflow (`.github/workflows/daily-report.yaml`) and outputs a unified `endpoints` JSON array consumed by `scripts/run_endpoints.py`.

## Design Guarantees

1. **Two-Layer Separation (Reuse Free Network, Destroy Paid Compute/DB)**:
   - **Alibaba Cloud (`terraform/aliyun` + `scripts/aliyun_infra.py`)**: `scripts/aliyun_infra.py ensure-network` idempotently finds-or-creates a single shared free network (`resp-compat-shared-vpc`, `resp-compat-shared-vsw`, `resp-compat-shared-sg`). If it exists, it is reused in `<1s` with zero VPC quota churn; if deleted manually, it is auto-recreated seamlessly. Terraform only manages the 7 paid/ephemeral resources (temporary `/32` SSH rule, ephemeral key pair, cheapest in-stock 2C4G bastion, and 4 KVStore instances provisioned in parallel).
   - **AWS (`terraform/aws`)**: Reuses the region's built-in default VPC and default subnets (`data.aws_vpc.default`), avoiding unnecessary VPC/IGW/route-table creation and teardown.
   - **GCP (`terraform/gcp`)**: Reuses the project's built-in `default` VPC network (`data.google_compute_network.default`) with a run-scoped firewall `target_tag`, avoiding global auto-subnet churn.
   - **Azure (`terraform/azure`)**: Allocates a single temporary TLS endpoint locked down to the CI runner's `/32` IPv4 (no VM or VPC needed).
2. **Zero Cloud Resource Leaks**:
   - Every CI job runs `terraform destroy -auto-approve` in an `if: always()` step (with retry) regardless of whether `apply` or tests succeeded.
   - For Alibaba Cloud, `scripts/aliyun_infra.py cleanup-orphans --run-id $GITHUB_RUN_ID` runs immediately afterward as a second safety net, sweeping any leaked PostPaid KVStore (`resp-tair-*`/`resp-redis-*`), Bastion ECS (`resp-compat-bastion-*`), SSH KeyPair (`resp-compat-kp-*`), or stale `/32` SSH rule left by the current failed `run_id` or any prior crashed run older than 30 minutes — while strictly leaving the shared free VPC and unrelated resources untouched.
3. **No Hardcoded Stale AMIs, IPs, or Passwords**: Passwords are generated per-run via `random_password`, and VM images/instance types/availability zones are resolved dynamically via provider `data` sources.
4. **Extensible Modules**: `terraform/tencent` (TencentDB for Redis) and `terraform/huawei` (Huawei Cloud DCS) are also provided as ready-to-wire Terraform templates.

## Secret Mapping

| Module | GitHub Secrets |
|---|---|
| `terraform/aliyun` | `ALI_ACCESS_KEY`, `ALI_SECRET_KEY` (optional: `ALI_REGION`, `ALI_ZONE`) |
| `terraform/aws` | `AWS_ACCESS_KEY` or `AWS_ACCESS_KEY_ID`, `AWS_SECRET_KEY` or `AWS_SECRET_ACCESS_KEY` (optional: `AWS_REGION`) |
| `terraform/azure` | `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` |
| `terraform/gcp` | `GCP_CREDENTIALS_JSON`, `GCP_PROJECT_ID` |
| `terraform/tencent` | `TENCENT_SECRET_ID`, `TENCENT_SECRET_KEY` |
| `terraform/huawei` | `HUAWEI_ACCESS_KEY`, `HUAWEI_SECRET_KEY` |
