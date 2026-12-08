terraform {
  required_version = ">= 1.5.0"
  required_providers {
    tencentcloud = {
      source  = "tencentcloudstack/tencentcloud"
      version = "~> 1.81"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "secret_id" {
  description = "Tencent Cloud SecretId (from secrets.TENCENT_SECRET_ID)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Tencent Cloud SecretKey (from secrets.TENCENT_SECRET_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  type    = string
  default = "ap-hongkong"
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

data "tencentcloud_availability_zones_by_product" "redis" {
  product = "redis"
}

locals {
  suffix = lower(random_string.suffix.result)
  zone   = data.tencentcloud_availability_zones_by_product.redis.zones[0].name
}

resource "tencentcloud_vpc" "this" {
  name       = "resp-compat-vpc-${local.suffix}"
  cidr_block = "172.18.0.0/16"
}

resource "tencentcloud_subnet" "this" {
  name              = "resp-compat-sub-${local.suffix}"
  vpc_id            = tencentcloud_vpc.this.id
  cidr_block        = "172.18.1.0/24"
  availability_zone = local.zone
}

resource "tencentcloud_redis_instance" "standard" {
  availability_zone = local.zone
  type_id           = 15 # Redis 7.0 Memory Edition (Standard)
  mem_size          = 1024
  redis_shard_num   = 1
  redis_replicas_num = 1
  name              = "resp-tc-std-${local.suffix}"
  port              = 6379
  charge_type       = "POSTPAID"
  password          = random_password.db_password.result
  vpc_id            = tencentcloud_vpc.this.id
  subnet_id         = tencentcloud_subnet.this.id
  force_delete      = true
}

output "endpoints" {
  sensitive = true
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
    }
  ]
}
