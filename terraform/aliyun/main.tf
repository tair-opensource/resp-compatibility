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
  suffix     = lower(random_string.suffix.result)
  zone_id    = var.zone_id
  bastion_ip = "172.16.0.10"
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

resource "alicloud_security_group" "this" {
  security_group_name = "resp-compat-sg-${local.suffix}"
  vpc_id              = alicloud_vpc.this.id
  description         = "Ephemeral security group for resp-compatibility CI bastion"
  tags                = local.common_tags
}

resource "alicloud_security_group_rule" "allow_ssh_runner" {
  security_group_id = alicloud_security_group.this.id
  type              = "ingress"
  ip_protocol       = "tcp"
  nic_type          = "intranet"
  policy            = "accept"
  port_range        = "22/22"
  priority          = 1
  cidr_ip           = "${var.runner_ip}/32"
}

resource "alicloud_ecs_key_pair" "runner" {
  key_pair_name = "resp-compat-kp-${local.suffix}"
  public_key    = var.ssh_public_key
  tags          = local.common_tags
}

# Ephemeral VPC Bastion (same zone as KVStore => <1ms latency, ~10s total CTS run)
resource "alicloud_instance" "bastion" {
  instance_name              = "resp-compat-bastion-${local.suffix}"
  availability_zone          = local.zone_id
  vswitch_id                 = alicloud_vswitch.this.id
  private_ip                 = local.bastion_ip
  security_groups            = [alicloud_security_group.this.id]
  instance_type              = data.alicloud_instance_types.bastion.instance_types[0].id
  image_id                   = data.alicloud_images.ubuntu.images[0].id
  system_disk_category       = "cloud_essd"
  instance_charge_type       = "PostPaid"
  internet_charge_type       = "PayByTraffic"
  internet_max_bandwidth_out = 10
  key_name                   = alicloud_ecs_key_pair.runner.key_pair_name
  tags                       = local.common_tags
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
  security_ips     = [local.bastion_ip]
  tags             = local.common_tags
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
  security_ips     = [local.bastion_ip]
  tags             = local.common_tags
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
  security_ips     = [local.bastion_ip]
  tags             = local.common_tags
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
  security_ips     = [local.bastion_ip]
  tags             = local.common_tags
}

output "bastion_ip" {
  value = alicloud_instance.bastion.public_ip
}

output "endpoints" {
  description = "Provisioned Alibaba Cloud Redis/Tair private VPC endpoints"
  sensitive   = true
  value = [
    {
      product       = "AliyunTair"
      display_name  = "Alibaba Cloud Tair"
      provider      = "aliyun"
      host          = alicloud_kvstore_instance.tair_standard.connection_domain
      port          = tonumber(alicloud_kvstore_instance.tair_standard.private_connection_port)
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
      host          = alicloud_kvstore_instance.tair_cluster.connection_domain
      port          = tonumber(alicloud_kvstore_instance.tair_cluster.private_connection_port)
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
      host          = alicloud_kvstore_instance.redis_standard.connection_domain
      port          = tonumber(alicloud_kvstore_instance.redis_standard.private_connection_port)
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
      host          = alicloud_kvstore_instance.redis_cluster.connection_domain
      port          = tonumber(alicloud_kvstore_instance.redis_cluster.private_connection_port)
      password      = random_password.db_password.result
      ssl           = false
      cluster       = true
      cluster_proxy = true
      version       = "7.0"
    }
  ]
}
