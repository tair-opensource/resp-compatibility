terraform {
  required_version = ">= 1.5.0"
  required_providers {
    alicloud = {
      source  = "aliyun/alicloud"
      version = "~> 1.240"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "access_key" {
  description = "Alibaba Cloud AccessKey ID (from secrets.ALI_ACCESS_KEY)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Alibaba Cloud AccessKey Secret (from secrets.ALI_SECRET_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  description = "Alibaba Cloud region"
  type        = string
  default     = "cn-hongkong"
}

variable "zone_id" {
  description = "Alibaba Cloud zone ID"
  type        = string
  default     = "cn-hongkong-b"
}

variable "vpc_id" {
  description = "Shared reusable VPC ID (provided by scripts/aliyun_infra.py ensure-network)"
  type        = string
}

variable "vswitch_id" {
  description = "Shared reusable VSwitch ID (provided by scripts/aliyun_infra.py ensure-network)"
  type        = string
}

variable "security_group_id" {
  description = "Shared reusable SecurityGroup ID (provided by scripts/aliyun_infra.py ensure-network)"
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block of the shared VPC (used for KVStore private whitelist)"
  type        = string
  default     = "172.16.0.0/24"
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
  description = "Unique identifier for this CI run"
  type        = string
  default     = "daily"
}

# Dynamically resolved versions & cheapest PostPaid SKUs (from scripts/aliyun_infra.py)
variable "tair_version" {
  description = "Highest available Tair Enterprise DRAM version"
  type        = string
  default     = "8.1"
}

variable "tair_std_class" {
  description = "Cheapest valid PostPaid Tair DRAM standalone instance class"
  type        = string
  default     = "tair.rdb.exnew.1g"
}

variable "tair_cls_class" {
  description = "Cheapest valid PostPaid Tair DRAM proxy cluster instance class (must include proxy nodes, no direct connection)"
  type        = string
  default     = "tair.rdb.with.proxy.exnew.1g"

  validation {
    condition     = strcontains(var.tair_cls_class, ".with.proxy.")
    error_message = "Alibaba Cloud Tair Cluster must use a proxy-mode instance class (*.with.proxy.*), never direct-connect."
  }
}

variable "redis_version" {
  description = "Highest available Redis Community Edition version (< 8.0)"
  type        = string
  default     = "7.0"
}

variable "redis_std_class" {
  description = "Cheapest valid PostPaid Redis Community standalone instance class"
  type        = string
  default     = "redis.shard.micro.ce"
}

variable "redis_cls_class" {
  description = "Cheapest valid PostPaid Redis Community proxy cluster instance class (must include proxy nodes, no direct connection)"
  type        = string
  default     = "redis.shard.with.proxy.small.ce"

  validation {
    condition     = strcontains(var.redis_cls_class, ".with.proxy.")
    error_message = "Alibaba Cloud Redis Cluster must use a proxy-mode instance class (*.with.proxy.*), never direct-connect."
  }
}

provider "alicloud" {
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

# Dynamically resolve the cheapest in-stock 2C4G PostPaid ECS in the target zone (never hits Zone.NotOnSale)
data "alicloud_instance_types" "bastion" {
  availability_zone    = var.zone_id
  instance_charge_type = "PostPaid"
  system_disk_category = "cloud_essd"
  cpu_core_count       = 2
  memory_size          = 4
  sorted_by            = "Price"
}

# Dynamically resolve latest official Ubuntu 24.04 image
data "alicloud_images" "ubuntu" {
  owners      = "system"
  name_regex  = "^ubuntu_24_04_x64_20G_alibase_.*"
  most_recent = true
}

locals {
  suffix = lower(random_string.suffix.result)
  common_tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

# Ephemeral /32 SSH rule on the shared SG (automatically revoked on destroy)
resource "alicloud_security_group_rule" "allow_ssh_runner" {
  security_group_id = var.security_group_id
  type              = "ingress"
  ip_protocol       = "tcp"
  nic_type          = "intranet"
  policy            = "accept"
  port_range        = "22/22"
  priority          = 1
  cidr_ip           = "${var.runner_ip}/32"
  description       = "resp-compat run_id=${var.run_id}"
}

resource "alicloud_ecs_key_pair" "runner" {
  key_pair_name = "resp-compat-kp-${local.suffix}"
  public_key    = var.ssh_public_key
  tags          = local.common_tags
}

# Ephemeral VPC Bastion (reuses shared free VPC/VSwitch/SG => <1ms latency, zero VPC churn)
resource "alicloud_instance" "bastion" {
  instance_name              = "resp-compat-bastion-${local.suffix}"
  availability_zone          = var.zone_id
  vswitch_id                 = var.vswitch_id
  security_groups            = [var.security_group_id]
  instance_type              = data.alicloud_instance_types.bastion.instance_types[0].id
  image_id                   = data.alicloud_images.ubuntu.images[0].id
  system_disk_category       = "cloud_essd"
  instance_charge_type       = "PostPaid"
  internet_charge_type       = "PayByTraffic"
  internet_max_bandwidth_out = 10
  key_name                   = alicloud_ecs_key_pair.runner.key_pair_name
  tags                       = local.common_tags
}

# 1. Alibaba Cloud Tair (Enterprise DRAM — highest available version, cheapest PostPaid SKU)
resource "alicloud_redis_tair_instance" "tair_standard" {
  tair_instance_name = "resp-tair-std-${local.suffix}"
  instance_class     = var.tair_std_class
  instance_type      = "tair_rdb"
  engine_version     = var.tair_version
  zone_id            = var.zone_id
  vpc_id             = var.vpc_id
  vswitch_id         = var.vswitch_id
  payment_type       = "PayAsYouGo"
  password           = random_password.db_password.result
  security_ips       = var.vpc_cidr
  tags               = local.common_tags
}

# 2. Alibaba Cloud Tair (Enterprise DRAM — Proxy Cluster, highest available version, cheapest SKU)
resource "alicloud_redis_tair_instance" "tair_cluster" {
  tair_instance_name = "resp-tair-cls-${local.suffix}"
  instance_class     = var.tair_cls_class
  instance_type      = "tair_rdb"
  engine_version     = var.tair_version
  shard_count        = 2
  zone_id            = var.zone_id
  vpc_id             = var.vpc_id
  vswitch_id         = var.vswitch_id
  payment_type       = "PayAsYouGo"
  password           = random_password.db_password.result
  security_ips       = var.vpc_cidr
  tags               = local.common_tags
}

# 3. Alibaba Cloud Redis Community Edition (highest version < 8.0, cheapest PostPaid SKU)
resource "alicloud_kvstore_instance" "redis_standard" {
  db_instance_name = "resp-redis-std-${local.suffix}"
  instance_class   = var.redis_std_class
  instance_type    = "Redis"
  engine_version   = var.redis_version
  zone_id          = var.zone_id
  vswitch_id       = var.vswitch_id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.vpc_cidr]
  tags             = local.common_tags
}

# 4. Alibaba Cloud Redis Community Edition (Proxy Cluster, highest version < 8.0, cheapest SKU)
resource "alicloud_kvstore_instance" "redis_cluster" {
  db_instance_name = "resp-redis-cls-${local.suffix}"
  instance_class   = var.redis_cls_class
  instance_type    = "Redis"
  engine_version   = var.redis_version
  shard_count      = 2
  zone_id          = var.zone_id
  vswitch_id       = var.vswitch_id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.vpc_cidr]
  tags             = local.common_tags
}

output "bastion_ip" {
  value = alicloud_instance.bastion.public_ip
}

output "endpoints" {
  description = "Provisioned Alibaba Cloud Tair & Redis Community private VPC endpoints"
  sensitive   = true
  value = [
    {
      product       = "AliyunTair"
      display_name  = "Alibaba Cloud Tair"
      provider      = "aliyun"
      host          = alicloud_redis_tair_instance.tair_standard.connection_domain
      port          = tonumber(alicloud_redis_tair_instance.tair_standard.port)
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = var.tair_version
    },
    {
      product       = "AliyunTairCluster"
      display_name  = "Alibaba Cloud Tair Cluster"
      provider      = "aliyun"
      host          = alicloud_redis_tair_instance.tair_cluster.connection_domain
      port          = tonumber(alicloud_redis_tair_instance.tair_cluster.port)
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = var.tair_version
    },
    {
      product       = "AliyunRedis"
      display_name  = "Alibaba Cloud Redis"
      provider      = "aliyun"
      host          = alicloud_kvstore_instance.redis_standard.connection_domain
      port          = tonumber(alicloud_kvstore_instance.redis_standard.private_connection_port)
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = var.redis_version
    },
    {
      product       = "AliyunRedisCluster"
      display_name  = "Alibaba Cloud Redis Cluster"
      provider      = "aliyun"
      host          = alicloud_kvstore_instance.redis_cluster.connection_domain
      port          = tonumber(alicloud_kvstore_instance.redis_cluster.private_connection_port)
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = var.redis_version
    }
  ]
}
