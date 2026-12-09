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
  description = "Optional Volcengine zone ID (defaults to first available zone in region)"
  type        = string
  default     = ""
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

data "volcengine_zones" "available" {}

# Reuse an existing VPC/Subnet in the region when available (fallback to ephemeral VPC if none exist)
data "volcengine_vpcs" "existing" {
  project_name = "default"
}

data "volcengine_subnets" "existing" {
  vpc_id  = length(data.volcengine_vpcs.existing.vpcs) > 0 ? data.volcengine_vpcs.existing.vpcs[0].vpc_id : null
  zone_id = local.zone
}

locals {
  suffix          = lower(random_string.suffix.result)
  zone            = var.zone_id != "" ? var.zone_id : data.volcengine_zones.available.zones[0].id
  has_existing_vp = length(data.volcengine_vpcs.existing.vpcs) > 0
  has_existing_sb = local.has_existing_vp && length(data.volcengine_subnets.existing.subnets) > 0
  vpc_id          = local.has_existing_vp ? data.volcengine_vpcs.existing.vpcs[0].vpc_id : volcengine_vpc.fallback[0].id
  vpc_cidr        = local.has_existing_vp ? data.volcengine_vpcs.existing.vpcs[0].cidr_block : "172.16.0.0/16"
  subnet_id       = local.has_existing_sb ? data.volcengine_subnets.existing.subnets[0].id : volcengine_subnet.fallback[0].id
}

resource "volcengine_vpc" "fallback" {
  count        = local.has_existing_vp ? 0 : 1
  vpc_name     = "resp-compat-vpc-${local.suffix}"
  cidr_block   = "172.16.0.0/16"
  project_name = "default"
}

resource "volcengine_subnet" "fallback" {
  count       = local.has_existing_sb ? 0 : 1
  subnet_name = "resp-compat-sub-${local.suffix}"
  cidr_block  = "172.16.240.0/24"
  zone_id     = local.zone
  vpc_id      = local.vpc_id
}

resource "volcengine_security_group" "bastion" {
  security_group_name = "resp-compat-sg-${local.suffix}"
  vpc_id              = local.vpc_id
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

# Dynamically query available public Ubuntu image
data "volcengine_images" "ubuntu" {
  os_type    = "Linux"
  visibility = "public"
  name_regex = "^Ubuntu 24\\.04"
}

# Ephemeral VPC Bastion ECS + EIP (same VPC as Volcengine Cache for Redis => <1ms latency)
resource "volcengine_ecs_instance" "bastion" {
  instance_name        = "resp-compat-bastion-${local.suffix}"
  host_name            = "resp-compat-${local.suffix}"
  zone_id              = local.zone
  image_id             = data.volcengine_images.ubuntu.images[0].image_id
  instance_type        = "ecs.g3i.large"
  instance_charge_type = "PostPaid"
  system_volume_type   = "ESSD_PL0"
  system_volume_size   = 40
  subnet_id            = local.subnet_id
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

# Redis allow-list granting access from the VPC CIDR
resource "volcengine_redis_allow_list" "vpc" {
  allow_list_name = "resp-compat-wl-${local.suffix}"
  allow_list_desc = "Ephemeral VPC whitelist for resp-compatibility CI"
  allow_list      = [local.vpc_cidr]
}

# 1. Volcengine Cache for Redis 7.0 Standard (non-sharded)
resource "volcengine_redis_instance" "standard" {
  instance_name       = "resp-volc-std-${local.suffix}"
  multi_az            = "disabled"
  configure_nodes {
    az = local.zone
  }
  subnet_id           = local.subnet_id
  engine_version      = "7.0"
  sharded_cluster     = 0
  shard_number        = 1
  shard_capacity      = 1024
  node_number         = 2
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

# 2. Volcengine Cache for Redis 7.0 Sharded Cluster (2 shards, proxy access)
resource "volcengine_redis_instance" "cluster" {
  instance_name       = "resp-volc-cls-${local.suffix}"
  multi_az            = "disabled"
  configure_nodes {
    az = local.zone
  }
  subnet_id           = local.subnet_id
  engine_version      = "7.0"
  sharded_cluster     = 1
  shard_number        = 2
  shard_capacity      = 1024
  node_number         = 2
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
  allow_list_id = volcengine_redis_allow_list.vpc.id
  instance_id   = volcengine_redis_instance.cluster.id
}

data "volcengine_redis_instances" "standard" {
  instance_id = volcengine_redis_instance.standard.id
}

data "volcengine_redis_instances" "cluster" {
  instance_id = volcengine_redis_instance.cluster.id
}

locals {
  std_private_addr = [for a in data.volcengine_redis_instances.standard.instances[0].visit_addrs : a.address if a.addr_type == "Private"][0]
  cls_private_addr = [for a in data.volcengine_redis_instances.cluster.instances[0].visit_addrs : a.address if a.addr_type == "Private"][0]
}

output "bastion_ip" {
  value = volcengine_eip_address.bastion.eip_address
}

output "endpoints" {
  description = "Provisioned Volcengine Cache for Redis private VPC endpoints"
  sensitive   = true
  value = [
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
      version       = "7.0"
    },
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
      version       = "7.0"
    }
  ]
}
