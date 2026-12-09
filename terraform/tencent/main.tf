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
  description = "Tencent Cloud region"
  type        = string
  default     = "ap-hongkong"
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

# Dynamically discover an availability zone that sells Redis 7.0 Standard (type_id=15)
data "tencentcloud_redis_zone_config" "std" {
  type_id = 15
}

# Reuse the region's existing default VPC and default subnet (fallback to ephemeral VPC only if deleted)
data "tencentcloud_vpc_instances" "default" {
  is_default = true
}

data "tencentcloud_vpc_subnets" "default" {
  vpc_id            = length(data.tencentcloud_vpc_instances.default.instance_list) > 0 ? data.tencentcloud_vpc_instances.default.instance_list[0].vpc_id : null
  availability_zone = local.zone
}

locals {
  suffix        = lower(random_string.suffix.result)
  zone          = data.tencentcloud_redis_zone_config.std.list[0].zone
  has_def_vpc   = length(data.tencentcloud_vpc_instances.default.instance_list) > 0
  has_def_sub   = local.has_def_vpc && length(data.tencentcloud_vpc_subnets.default.instance_list) > 0
  vpc_id        = local.has_def_vpc ? data.tencentcloud_vpc_instances.default.instance_list[0].vpc_id : tencentcloud_vpc.fallback[0].id
  subnet_id     = local.has_def_sub ? data.tencentcloud_vpc_subnets.default.instance_list[0].subnet_id : tencentcloud_subnet.fallback[0].id
  common_tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

resource "tencentcloud_vpc" "fallback" {
  count      = local.has_def_vpc ? 0 : 1
  name       = "resp-compat-vpc-${local.suffix}"
  cidr_block = "172.18.0.0/16"
  tags       = local.common_tags
}

resource "tencentcloud_subnet" "fallback" {
  count             = local.has_def_sub ? 0 : 1
  name              = "resp-compat-sub-${local.suffix}"
  vpc_id            = local.vpc_id
  cidr_block        = "172.18.1.0/24"
  availability_zone = local.zone
  tags              = local.common_tags
}

# Dynamically select an in-stock 2C4G CVM instance type and Ubuntu image
data "tencentcloud_instance_types" "bastion" {
  cpu_core_count   = 2
  memory_size      = 4
  exclude_sold_out = true
  filter {
    name   = "zone"
    values = [local.zone]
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

# Ephemeral VPC Bastion CVM (same zone as TencentDB for Redis => <1ms latency)
resource "tencentcloud_instance" "bastion" {
  instance_name              = "resp-compat-bastion-${local.suffix}"
  availability_zone          = local.zone
  image_id                   = data.tencentcloud_images.ubuntu.images[0].image_id
  instance_type              = data.tencentcloud_instance_types.bastion.instance_types[0].instance_type
  instance_charge_type       = "POSTPAID_BY_HOUR"
  system_disk_type           = "CLOUD_BSSD"
  system_disk_size           = 50
  vpc_id                     = local.vpc_id
  subnet_id                  = local.subnet_id
  orderly_security_groups    = [tencentcloud_security_group.bastion.id]
  key_ids                    = [tencentcloud_key_pair.runner.id]
  allocate_public_ip         = true
  internet_max_bandwidth_out = 10
  tags                       = local.common_tags
}

# 1. TencentDB for Redis 7.0 Memory Edition (Standard)
resource "tencentcloud_redis_instance" "standard" {
  availability_zone  = local.zone
  type_id            = 15
  mem_size           = 1024
  redis_shard_num    = 1
  redis_replicas_num = 1
  name               = "resp-tc-std-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = local.vpc_id
  subnet_id          = local.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

# 2. TencentDB for Redis 7.0 Memory Edition (Cluster — 2 shards, proxy access)
resource "tencentcloud_redis_instance" "cluster" {
  availability_zone  = local.zone
  type_id            = 16
  mem_size           = 1024
  redis_shard_num    = 2
  redis_replicas_num = 1
  name               = "resp-tc-cls-${local.suffix}"
  port               = 6379
  charge_type        = "POSTPAID"
  password           = random_password.db_password.result
  vpc_id             = local.vpc_id
  subnet_id          = local.subnet_id
  force_delete       = true
  tags               = local.common_tags
}

output "bastion_ip" {
  value = tencentcloud_instance.bastion.public_ip
}

output "endpoints" {
  description = "Provisioned TencentDB for Redis private VPC endpoints"
  sensitive   = true
  value = [
    {
      product       = "TencentRedis"
      display_name  = "TencentDB for Redis"
      provider      = "tencent"
      host          = tencentcloud_redis_instance.standard.ip
      port          = tencentcloud_redis_instance.standard.port
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.0"
    },
    {
      product       = "TencentRedisCluster"
      display_name  = "TencentDB for Redis Cluster"
      provider      = "tencent"
      host          = tencentcloud_redis_instance.cluster.ip
      port          = tencentcloud_redis_instance.cluster.port
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = "7.0"
    }
  ]
}
