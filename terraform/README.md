# Multi-Cloud Provisioning Modules (`terraform/`)

Each subdirectory provisions ephemeral, pay-as-you-go managed Redis/Valkey instances for the daily compatibility report workflow (`.github/workflows/daily-report.yaml`) and outputs a unified `endpoints` JSON array consumed by `scripts/run_endpoints.py`.

## Design Guarantees

1. **Zero Cloud Resource Leaks**: Every CI job runs `terraform destroy -auto-approve` in an `if: always()` step (with retry) regardless of whether `apply` or tests succeeded.
2. **No Hardcoded Stale AMIs or Passwords**: Passwords are generated per-run via `random_password`, and VM images/availability zones are resolved dynamically via provider `data` sources.
3. **Minimal Cost & Latency**:
   - **Azure (`terraform/azure`)** allocates a temporary TLS endpoint locked down to the CI runner's `/32` IPv4 (no VM needed).
   - **Alibaba Cloud (`terraform/aliyun`)**, **AWS (`terraform/aws`)**, and **GCP (`terraform/gcp`)** dynamically select an in-stock VM image & instance type in the same VPC with a freshly generated ephemeral SSH key (`<1ms` private VPC latency, ~10s CTS run, zero `Zone.NotOnSale`, zero blind `sleep`), and always destroy everything on exit (with an additional orphan sweep script for Alibaba Cloud).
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
