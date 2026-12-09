terraform {
  required_version = ">= 1.5.0"
  required_providers {
    volcengine = {
      source  = "volcengine/volcengine"
      version = ">= 0.0.160"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "access_key" {
  description = "Volcengine Access Key ID (from secrets.VOLC_ACCESS_KEY or VOLCENGINE_ACCESS_KEY)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Volcengine Secret Access Key (from secrets.VOLC_SECRET_KEY or VOLCENGINE_SECRET_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  description = "Volcengine region (e.g. cn-beijing, cn-shanghai, ap-southeast-1)"
  type        = string
  default     = "cn-beijing"
}

variable "zone_id" {
  description = "Volcengine Redis-capable zone ID (from scripts/volcengine_infra.py prepare)"
  type        = string
}

variable "vpc_id" {
  description = "Shared reusable VPC ID (from scripts/volcengine_infra.py prepare)"
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block of the shared VPC (for Redis private allow-list)"
  type        = string
  default     = "172.16.0.0/16"
}

variable "subnet_id" {
  description = "Shared reusable Subnet ID (from scripts/volcengine_infra.py prepare)"
  type        = string
}

variable "bastion_instance_type" {
  description = "Cheapest in-stock 2C4G PostPaid ECS instance type (from scripts/volcengine_infra.py)"
  type        = string
  default     = "ecs.g3i.large"
}

variable "engine_version" {
  description = "Highest available Redis Community Edition version (from scripts/volcengine_infra.py)"
  type        = string
  default     = "7.0"
}

variable "std_node_number" {
  description = "Cheapest valid node_number for Standard instance"
  type        = number
  default     = 1
}

variable "std_shard_capacity" {
  description = "Cheapest valid shard_capacity (MiB) for Standard instance"
  type        = number
  default     = 1024
}

variable "cls_enabled" {
  description = "Whether to also provision a Sharded Cluster instance"
  type        = bool
  default     = true
}

variable "cls_shard_number" {
  description = "Cheapest valid shard_number for Cluster instance"
  type        = number
  default     = 2
}

variable "cls_node_number" {
  description = "Cheapest valid node_number for Cluster instance"
  type        = number
  default     = 1
}

variable "cls_shard_capacity" {
  description = "Cheapest valid shard_capacity (MiB) for Cluster instance"
  type        = number
  default     = 1024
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

provider "volcengine" {
  access_key = var.access_key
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
}

resource "volcengine_security_group" "bastion" {
  security_group_name = "resp-compat-sg-${local.suffix}"
  vpc_id              = var.vpc_id
  project_name        = "default"
}

resource "volcengine_security_group_rule" "allow_ssh_runner" {
  security_group_id = volcengine_security_group.bastion.id
  direction         = "ingress"
  protocol          = "tcp"
  policy            = "accept"
  port_start        = 22
  port_end          = 22
  cidr_ip           = "${var.runner_ip}/32"
  description       = "resp-compat run_id=${var.run_id}"
}

resource "volcengine_ecs_key_pair" "runner" {
  key_pair_name = "resp-compat-kp-${local.suffix}"
  public_key    = var.ssh_public_key
}

# Dynamically query available public Ubuntu 24.04 image
data "volcengine_images" "ubuntu" {
  os_type    = "Linux"
  visibility = "public"
  name_regex = "^Ubuntu 24\\.04"
}

# Ephemeral VPC Bastion ECS + EIP (reuses shared free VPC/Subnet => <1ms latency)
resource "volcengine_ecs_instance" "bastion" {
  instance_name        = "resp-compat-bastion-${local.suffix}"
  host_name            = "resp-compat-${local.suffix}"
  zone_id              = var.zone_id
  image_id             = data.volcengine_images.ubuntu.images[0].image_id
  instance_type        = var.bastion_instance_type
  instance_charge_type = "PostPaid"
  system_volume_type   = "ESSD_PL0"
  system_volume_size   = 40
  subnet_id            = var.subnet_id
  security_group_ids   = [volcengine_security_group.bastion.id]
  key_pair_name        = volcengine_ecs_key_pair.runner.key_pair_name
  project_name         = "default"

  tags {
    key   = "managed_by"
    value = "resp-compatibility"
  }
  tags {
    key   = "run_id"
    value = var.run_id
  }
}

resource "volcengine_eip_address" "bastion" {
  billing_type = "PostPaidByTraffic"
  bandwidth    = 10
  name         = "resp-compat-eip-${local.suffix}"
  project_name = "default"
}

resource "volcengine_eip_associate" "bastion" {
  allocation_id = volcengine_eip_address.bastion.id
  instance_id   = volcengine_ecs_instance.bastion.id
  instance_type = "EcsInstance"
}

# Redis allow-list granting access from the shared VPC CIDR
resource "volcengine_redis_allow_list" "vpc" {
  allow_list_name = "resp-compat-wl-${local.suffix}"
  allow_list_desc = "Ephemeral VPC whitelist for resp-compatibility CI"
  allow_list      = [var.vpc_cidr]
}

# 1. Volcengine Cache for Redis Community Edition (highest version, cheapest PostPaid Standard)
resource "volcengine_redis_instance" "standard" {
  instance_name = "resp-volc-std-${local.suffix}"
  multi_az      = "disabled"
  configure_nodes {
    az = var.zone_id
  }
  subnet_id           = var.subnet_id
  engine_version      = var.engine_version
  sharded_cluster     = 0
  shard_number        = 1
  shard_capacity      = var.std_shard_capacity
  node_number         = var.std_node_number
  port                = 6379
  password            = random_password.db_password.result
  charge_type         = "PostPaid"
  deletion_protection = "disabled"
  project_name        = "default"

  tags {
    key   = "managed_by"
    value = "resp-compatibility"
  }
  tags {
    key   = "run_id"
    value = var.run_id
  }
}

resource "volcengine_redis_allow_list_associate" "standard" {
  allow_list_id = volcengine_redis_allow_list.vpc.id
  instance_id   = volcengine_redis_instance.standard.id
}

# 2. Volcengine Cache for Redis Community Edition (highest version, cheapest PostPaid Cluster)
resource "volcengine_redis_instance" "cluster" {
  count         = var.cls_enabled ? 1 : 0
  instance_name = "resp-volc-cls-${local.suffix}"
  multi_az      = "disabled"
  configure_nodes {
    az = var.zone_id
  }
  subnet_id           = var.subnet_id
  engine_version      = var.engine_version
  sharded_cluster     = 1
  shard_number        = var.cls_shard_number
  shard_capacity      = var.cls_shard_capacity
  node_number         = var.cls_node_number
  port                = 6379
  password            = random_password.db_password.result
  charge_type         = "PostPaid"
  deletion_protection = "disabled"
  project_name        = "default"

  tags {
    key   = "managed_by"
    value = "resp-compatibility"
  }
  tags {
    key   = "run_id"
    value = var.run_id
  }
}

resource "volcengine_redis_allow_list_associate" "cluster" {
  count         = var.cls_enabled ? 1 : 0
  allow_list_id = volcengine_redis_allow_list.vpc.id
  instance_id   = volcengine_redis_instance.cluster[0].id
}

data "volcengine_redis_instances" "standard" {
  instance_id = volcengine_redis_instance.standard.id
}

data "volcengine_redis_instances" "cluster" {
  count       = var.cls_enabled ? 1 : 0
  instance_id = volcengine_redis_instance.cluster[0].id
}

locals {
  std_private_addr = [for a in data.volcengine_redis_instances.standard.instances[0].visit_addrs : a.address if a.addr_type == "Private"][0]
  cls_private_addr = var.cls_enabled ? [for a in data.volcengine_redis_instances.cluster[0].instances[0].visit_addrs : a.address if a.addr_type == "Private"][0] : ""
}

output "bastion_ip" {
  value = volcengine_eip_address.bastion.eip_address
}

output "endpoints" {
  description = "Provisioned Volcengine Cache for Redis private VPC endpoints"
  sensitive   = true
  value = concat(
    [
      {
        product       = "VolcengineRedis"
        display_name  = "Volcengine Cache for Redis"
        provider      = "volcengine"
        host          = local.std_private_addr
        port          = 6379
        password      = random_password.db_password.result
        ssl           = false
        cluster       = false
        cluster_proxy = false
        version       = var.engine_version
      }
    ],
    var.cls_enabled ? [
      {
        product       = "VolcengineRedisCluster"
        display_name  = "Volcengine Cache for Redis Cluster"
        provider      = "volcengine"
        host          = local.cls_private_addr
        port          = 6379
        password      = random_password.db_password.result
        ssl           = false
        cluster       = true
        cluster_proxy = true
        version       = var.engine_version
      }
    ] : []
  )
}
