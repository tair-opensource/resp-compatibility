terraform {
  required_version = ">= 1.5.0"
  required_providers {
    huaweicloud = {
      source  = "huaweicloud/huaweicloud"
      version = "~> 1.70"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "access_key" {
  description = "Huawei Cloud AK (from secrets.HUAWEI_ACCESS_KEY)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "Huawei Cloud SK (from secrets.HUAWEI_SECRET_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  type    = string
  default = "ap-southeast-1"
}

variable "run_id" {
  type    = string
  default = "daily"
}

provider "huaweicloud" {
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

data "huaweicloud_availability_zones" "this" {}

data "huaweicloud_dcs_flavors" "single" {
  cache_mode = "single"
  capacity   = 1
  engine     = "Redis"
}

locals {
  suffix = lower(random_string.suffix.result)
}

resource "huaweicloud_vpc" "this" {
  name = "resp-compat-vpc-${local.suffix}"
  cidr = "172.20.0.0/16"
}

resource "huaweicloud_vpc_subnet" "this" {
  name       = "resp-compat-sub-${local.suffix}"
  cidr       = "172.20.1.0/24"
  gateway_ip = "172.20.1.1"
  vpc_id     = huaweicloud_vpc.this.id
}

resource "huaweicloud_dcs_instance" "this" {
  name               = "resp-hw-redis-${local.suffix}"
  engine             = "Redis"
  engine_version     = "7.0"
  capacity           = 1
  flavor             = data.huaweicloud_dcs_flavors.single.flavors[0].name
  availability_zones = [data.huaweicloud_availability_zones.this.names[0]]
  vpc_id             = huaweicloud_vpc.this.id
  subnet_id          = huaweicloud_vpc_subnet.this.id
  password           = random_password.db_password.result
  charging_mode      = "postPaid"
}

output "endpoints" {
  sensitive = true
  value = [
    {
      product       = "HuaweiRedis"
      display_name  = "Huawei Cloud DCS Redis"
      provider      = "huawei"
      host          = huaweicloud_dcs_instance.this.ip
      port          = huaweicloud_dcs_instance.this.port
      password      = random_password.db_password.result
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.0"
    }
  ]
}
