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
  description = "Alibaba Cloud zone ID (leave empty for automatic selection)"
  type        = string
  default     = "cn-hongkong-b"
}

variable "runner_ip" {
  description = "Public IPv4 of the GitHub Actions runner allowed in KVStore security_ips"
  type        = string
}

variable "run_id" {
  description = "Unique identifier for this CI run to avoid name/domain collisions"
  type        = string
  default     = "daily"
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

locals {
  suffix     = lower(random_string.suffix.result)
  zone_id    = var.zone_id
  common_tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

resource "alicloud_vpc" "this" {
  vpc_name   = "resp-compat-vpc-${local.suffix}"
  cidr_block = "172.16.0.0/24"
  tags       = local.common_tags
}

resource "alicloud_vswitch" "this" {
  vswitch_name = "resp-compat-vsw-${local.suffix}"
  vpc_id       = alicloud_vpc.this.id
  cidr_block   = "172.16.0.0/24"
  zone_id      = local.zone_id
  tags         = local.common_tags
}

# 1. Alibaba Cloud Tair (Enterprise DRAM) 7.0 Standalone
resource "alicloud_kvstore_instance" "tair_standard" {
  db_instance_name = "resp-tair-std-${local.suffix}"
  instance_class   = "tair.rdb.1g"
  instance_type    = "Redis"
  engine_version   = "7.0"
  zone_id          = local.zone_id
  vswitch_id       = alicloud_vswitch.this.id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.runner_ip]
  tags             = local.common_tags
}

resource "alicloud_kvstore_connection" "tair_standard" {
  instance_id              = alicloud_kvstore_instance.tair_standard.id
  connection_string_prefix = "resptairstd${local.suffix}"
  port                     = "6379"
}

# 2. Alibaba Cloud Tair (Enterprise DRAM) 7.0 Proxy Cluster
resource "alicloud_kvstore_instance" "tair_cluster" {
  db_instance_name = "resp-tair-cls-${local.suffix}"
  instance_class   = "tair.rdb.with.proxy.1g"
  instance_type    = "Redis"
  engine_version   = "7.0"
  shard_count      = 2
  zone_id          = local.zone_id
  vswitch_id       = alicloud_vswitch.this.id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.runner_ip]
  tags             = local.common_tags
}

resource "alicloud_kvstore_connection" "tair_cluster" {
  instance_id              = alicloud_kvstore_instance.tair_cluster.id
  connection_string_prefix = "resptaircls${local.suffix}"
  port                     = "6379"
}

# 3. Alibaba Cloud Redis Community Edition 7.0 Standalone
resource "alicloud_kvstore_instance" "redis_standard" {
  db_instance_name = "resp-redis-std-${local.suffix}"
  instance_class   = "redis.shard.small.2.ce"
  instance_type    = "Redis"
  engine_version   = "7.0"
  zone_id          = local.zone_id
  vswitch_id       = alicloud_vswitch.this.id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.runner_ip]
  tags             = local.common_tags
}

resource "alicloud_kvstore_connection" "redis_standard" {
  instance_id              = alicloud_kvstore_instance.redis_standard.id
  connection_string_prefix = "respredisstd${local.suffix}"
  port                     = "6379"
}

# 4. Alibaba Cloud Redis Community Edition 7.0 Proxy Cluster
resource "alicloud_kvstore_instance" "redis_cluster" {
  db_instance_name = "resp-redis-cls-${local.suffix}"
  instance_class   = "redis.shard.with.proxy.small.ce"
  instance_type    = "Redis"
  engine_version   = "7.0"
  shard_count      = 2
  zone_id          = local.zone_id
  vswitch_id       = alicloud_vswitch.this.id
  payment_type     = "PostPaid"
  password         = random_password.db_password.result
  security_ips     = [var.runner_ip]
  tags             = local.common_tags
}

resource "alicloud_kvstore_connection" "redis_cluster" {
  instance_id              = alicloud_kvstore_instance.redis_cluster.id
  connection_string_prefix = "resprediscls${local.suffix}"
  port                     = "6379"
}

output "endpoints" {
  description = "Provisioned Alibaba Cloud Redis/Tair public test endpoints"
  sensitive   = true
  value = [
    {
      product       = "AliyunTair"
      display_name  = "Alibaba Cloud Tair"
      provider      = "aliyun"
      host          = alicloud_kvstore_connection.tair_standard.connection_string
      port          = 6379
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.0"
    },
    {
      product       = "AliyunTairCluster"
      display_name  = "Alibaba Cloud Tair Cluster"
      provider      = "aliyun"
      host          = alicloud_kvstore_connection.tair_cluster.connection_string
      port          = 6379
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = "7.0"
    },
    {
      product       = "AliyunRedis"
      display_name  = "Alibaba Cloud Redis"
      provider      = "aliyun"
      host          = alicloud_kvstore_connection.redis_standard.connection_string
      port          = 6379
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.0"
    },
    {
      product       = "AliyunRedisCluster"
      display_name  = "Alibaba Cloud Redis Cluster"
      provider      = "aliyun"
      host          = alicloud_kvstore_connection.redis_cluster.connection_string
      port          = 6379
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = "7.0"
    }
  ]
}
