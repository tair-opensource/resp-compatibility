terraform {
  required_version = ">= 1.5.0"
  required_providers {
    tencentcloud = {
      source  = "tencentcloudstack/tencentcloud"
      version = ">= 1.81.90"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "secret_id" {
  description = "Tencent Cloud SecretId (from secrets.TENCENT_SECRET_ID or TENCENTCLOUD_SECRET_ID)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Tencent Cloud SecretKey (from secrets.TENCENT_SECRET_KEY or TENCENTCLOUD_SECRET_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  description = "Tencent Cloud region (dynamically selected by scripts/tencent_infra.py)"
  type        = string
  default     = "ap-guangzhou"
}

variable "zone" {
  description = "Tencent Cloud availability zone selling both highest Redis and Valkey"
  type        = string
}

variable "vpc_id" {
  description = "Reusable shared free VPC ID (from scripts/tencent_infra.py prepare)"
  type        = string
}

variable "subnet_id" {
  description = "Reusable shared free Subnet ID (from scripts/tencent_infra.py prepare)"
  type        = string
}

variable "runner_ip" {
  description = "Public IPv4 of the GitHub Actions runner allowed to SSH into the ephemeral bastion"
  type        = string
}

variable "ssh_public_key" {
  description = "Ephemeral SSH public key generated in CI"
  type        = string
}

variable "run_id" {
  type    = string
  default = "daily"
}

# Dynamically resolved Redis specs (highest available version + cheapest PostPaid)
variable "redis_version" {
  type    = string
  default = "7.0"
}

variable "redis_std_type_id" {
  type    = number
  default = 15
}

variable "redis_std_mem_size" {
  type    = number
  default = 1024
}

variable "redis_std_replicas_num" {
  type    = number
  default = 1
}

variable "redis_cls_enabled" {
  type    = bool
  default = true
}

variable "redis_cls_type_id" {
  type    = number
  default = 16
}

variable "redis_cls_mem_size" {
  type    = number
  default = 1024
}

variable "redis_cls_shard_num" {
  type    = number
  default = 3
}

variable "redis_cls_replicas_num" {
  type    = number
  default = 1
}

# Dynamically resolved Valkey specs (highest available version, e.g. 9.0 + cheapest PostPaid)
variable "valkey_enabled" {
  type    = bool
  default = true
}

variable "valkey_version" {
  type    = string
  default = "9.0"
}

variable "valkey_std_type_id" {
  type    = number
  default = 21
}

variable "valkey_std_mem_size" {
  type    = number
  default = 1024
}

variable "valkey_std_replicas_num" {
  type    = number
  default = 1
}

variable "valkey_cls_enabled" {
  type    = bool
  default = true
}

variable "valkey_cls_type_id" {
  type    = number
  default = 22
}

variable "valkey_cls_mem_size" {
  type    = number
  default = 1024
}

variable "valkey_cls_shard_num" {
  type    = number
  default = 3
}

variable "valkey_cls_replicas_num" {
  type    = number
  default = 1
}

provider "tencentcloud" {
  secret_id  = var.secret_id
  secret_key = var.secret_key
  region     = var.region
}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

resource "random_password" "db_password" {
  length           = 16
  min_upper        = 2
  min_lower        = 2
  min_numeric      = 2
  min_special      = 2
  override_special = "@#%*_+-="
}

locals {
  suffix = lower(random_string.suffix.result)
  common_tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

# Dynamically select an in-stock PostPaid 2C4G CVM instance type and Ubuntu 24.04 image
data "tencentcloud_instance_types" "bastion" {
  cpu_core_count   = 2
  memory_size      = 4
  exclude_sold_out = true
  filter {
    name   = "zone"
    values = [var.zone]
  }
  filter {
    name   = "instance-charge-type"
    values = ["POSTPAID_BY_HOUR"]
  }
}

data "tencentcloud_images" "ubuntu" {
  image_type       = ["PUBLIC_IMAGE"]
  image_name_regex = "^Ubuntu Server 24\\.04 LTS 64bit"
}

resource "tencentcloud_security_group" "bastion" {
  name        = "resp-compat-sg-${local.suffix}"
  description = "Ephemeral SG for resp-compatibility CI bastion"
  tags        = local.common_tags
}

resource "tencentcloud_security_group_rule_set" "bastion" {
  security_group_id = tencentcloud_security_group.bastion.id

  ingress {
    action      = "ACCEPT"
    cidr_block  = "${var.runner_ip}/32"
    protocol    = "TCP"
    port        = "22"
    description = "resp-compat run_id=${var.run_id}"
  }

  egress {
    action      = "ACCEPT"
    cidr_block  = "0.0.0.0/0"
    protocol    = "ALL"
    port        = "ALL"
    description = "Allow outbound"
  }
}

resource "tencentcloud_key_pair" "runner" {
  key_name   = "resp_compat_${local.suffix}"
  public_key = var.ssh_public_key
}

# Ephemeral VPC Bastion CVM (same zone & shared VPC as TencentDB => <1ms latency)
resource "tencentcloud_instance" "bastion" {
  instance_name              = "resp-compat-bastion-${local.suffix}"
  availability_zone          = var.zone
  image_id                   = data.tencentcloud_images.ubuntu.images[0].image_id
  instance_type              = data.tencentcloud_instance_types.bastion.instance_types[0].instance_type
  instance_charge_type       = "POSTPAID_BY_HOUR"
  system_disk_type           = "CLOUD_BSSD"
  system_disk_size           = 50
  vpc_id                     = var.vpc_id
  subnet_id                  = var.subnet_id
  orderly_security_groups    = [tencentcloud_security_group.bastion.id]
  key_ids                    = [tencentcloud_key_pair.runner.id]
  allocate_public_ip         = true
  internet_max_bandwidth_out = 10
  tags                       = local.common_tags
}

# 1. TencentDB for Redis (highest available version, e.g. 7.0 — Standard, cheapest PostPaid)
resource "tencentcloud_redis_instance" "redis_standard" {
  availability_zone  = var.zone
  type_id            = var.redis_std_type_id
  mem_size           = var.redis_std_mem_size
  redis_shard_num    = 1
  redis_replicas_num = var.redis_std_replicas_num
  name               = "resp-tc-redis-std-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = var.vpc_id
  subnet_id          = var.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

# 2. TencentDB for Redis Cluster (highest available version, e.g. 7.0 — cheapest PostPaid Cluster)
resource "tencentcloud_redis_instance" "redis_cluster" {
  count              = var.redis_cls_enabled ? 1 : 0
  availability_zone  = var.zone
  type_id            = var.redis_cls_type_id
  mem_size           = var.redis_cls_mem_size
  redis_shard_num    = var.redis_cls_shard_num
  redis_replicas_num = var.redis_cls_replicas_num
  name               = "resp-tc-redis-cls-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = var.vpc_id
  subnet_id          = var.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

# 3. TencentDB for Valkey (highest available version, e.g. 9.0 — Standard, cheapest PostPaid)
resource "tencentcloud_redis_instance" "valkey_standard" {
  count              = var.valkey_enabled ? 1 : 0
  availability_zone  = var.zone
  type_id            = var.valkey_std_type_id
  mem_size           = var.valkey_std_mem_size
  redis_shard_num    = 1
  redis_replicas_num = var.valkey_std_replicas_num
  name               = "resp-tc-valkey-std-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = var.vpc_id
  subnet_id          = var.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

# 4. TencentDB for Valkey Cluster (highest available version, e.g. 9.0 — cheapest PostPaid Cluster)
resource "tencentcloud_redis_instance" "valkey_cluster" {
  count              = var.valkey_enabled && var.valkey_cls_enabled ? 1 : 0
  availability_zone  = var.zone
  type_id            = var.valkey_cls_type_id
  mem_size           = var.valkey_cls_mem_size
  redis_shard_num    = var.valkey_cls_shard_num
  redis_replicas_num = var.valkey_cls_replicas_num
  name               = "resp-tc-valkey-cls-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = var.vpc_id
  subnet_id          = var.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

output "bastion_ip" {
  value = tencentcloud_instance.bastion.public_ip
}

output "endpoints" {
  description = "Provisioned TencentDB for Redis & Valkey private VPC endpoints"
  sensitive   = true
  value = concat(
    [
      {
        product       = "TencentRedis"
        display_name  = "TencentDB for Redis"
        provider      = "tencent"
        host          = tencentcloud_redis_instance.redis_standard.ip
        port          = tencentcloud_redis_instance.redis_standard.port
        password      = random_password.db_password.result
        ssl           = false
        cluster       = false
        cluster_proxy = false
        version       = var.redis_version
      }
    ],
    var.redis_cls_enabled ? [
      {
        product       = "TencentRedisCluster"
        display_name  = "TencentDB for Redis Cluster"
        provider      = "tencent"
        host          = tencentcloud_redis_instance.redis_cluster[0].ip
        port          = tencentcloud_redis_instance.redis_cluster[0].port
        password      = random_password.db_password.result
        ssl           = false
        cluster       = true
        cluster_proxy = true
        version       = var.redis_version
      }
    ] : [],
    var.valkey_enabled ? [
      {
        product       = "TencentValkey"
        display_name  = "TencentDB for Valkey"
        provider      = "tencent"
        host          = tencentcloud_redis_instance.valkey_standard[0].ip
        port          = tencentcloud_redis_instance.valkey_standard[0].port
        password      = random_password.db_password.result
        ssl           = false
        cluster       = false
        cluster_proxy = false
        version       = var.valkey_version
      }
    ] : [],
    var.valkey_enabled && var.valkey_cls_enabled ? [
      {
        product       = "TencentValkeyCluster"
        display_name  = "TencentDB for Valkey Cluster"
        provider      = "tencent"
        host          = tencentcloud_redis_instance.valkey_cluster[0].ip
        port          = tencentcloud_redis_instance.valkey_cluster[0].port
        password      = random_password.db_password.result
        ssl           = false
        cluster       = true
        cluster_proxy = true
        version       = var.valkey_version
      }
    ] : []
  )
}
