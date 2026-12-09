terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "access_key" {
  description = "AWS Access Key ID (from secrets.AWS_ACCESS_KEY or AWS_ACCESS_KEY_ID)"
  type        = string
  sensitive   = true
}

variable "secret_key" {
  description = "AWS Secret Access Key (from secrets.AWS_SECRET_KEY or AWS_SECRET_ACCESS_KEY)"
  type        = string
  sensitive   = true
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "runner_ip" {
  description = "Public IPv4 of the GitHub Actions runner allowed to SSH into the ephemeral bastion"
  type        = string
}

variable "ssh_public_key" {
  description = "Ephemeral SSH public key generated in CI for running tests inside the VPC"
  type        = string
}

variable "run_id" {
  type    = string
  default = "daily"
}

provider "aws" {
  access_key = var.access_key
  secret_key = var.secret_key
  region     = var.region
}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

# Reuse the region's existing default VPC and default subnets (zero VPC/IGW/route-table churn)
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

data "aws_subnet" "chosen" {
  id = data.aws_subnets.default.ids[0]
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

locals {
  suffix    = lower(random_string.suffix.result)
  subnet_id = data.aws_subnet.chosen.id
  az        = data.aws_subnet.chosen.availability_zone
  tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

resource "aws_security_group" "bastion" {
  name   = "resp-compat-bastion-${local.suffix}"
  vpc_id = data.aws_vpc.default.id
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["${var.runner_ip}/32"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_security_group" "cache" {
  name   = "resp-compat-cache-${local.suffix}"
  vpc_id = data.aws_vpc.default.id
  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.bastion.id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = local.tags
}

resource "aws_elasticache_subnet_group" "this" {
  name       = "resp-compat-${local.suffix}"
  subnet_ids = [local.subnet_id]
  tags       = local.tags
}

# 1. AWS ElastiCache for Valkey 8.0
resource "aws_elasticache_cluster" "valkey" {
  cluster_id         = "resp-vk-${local.suffix}"
  engine             = "valkey"
  engine_version     = "8.0"
  node_type          = "cache.t4g.micro"
  num_cache_nodes    = 1
  port               = 6379
  subnet_group_name  = aws_elasticache_subnet_group.this.name
  security_group_ids = [aws_security_group.cache.id]
  availability_zone  = local.az
  tags               = local.tags
}

# 2. AWS ElastiCache for Redis OSS 7.1
resource "aws_elasticache_cluster" "redis" {
  cluster_id         = "resp-rd-${local.suffix}"
  engine             = "redis"
  engine_version     = "7.1"
  node_type          = "cache.t4g.micro"
  num_cache_nodes    = 1
  port               = 6379
  subnet_group_name  = aws_elasticache_subnet_group.this.name
  security_group_ids = [aws_security_group.cache.id]
  availability_zone  = local.az
  tags               = local.tags
}

resource "aws_key_pair" "runner" {
  key_name   = "resp-compat-${local.suffix}"
  public_key = var.ssh_public_key
  tags       = local.tags
}

# Ephemeral lightweight bastion inside the default VPC (ElastiCache has no public IP)
resource "aws_instance" "bastion" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = "t3.micro"
  subnet_id                   = local.subnet_id
  vpc_security_group_ids      = [aws_security_group.bastion.id]
  key_name                    = aws_key_pair.runner.key_name
  associate_public_ip_address = true
  tags                        = merge(local.tags, { Name = "resp-compat-runner-${local.suffix}" })
}

output "bastion_ip" {
  value = aws_instance.bastion.public_ip
}

output "endpoints" {
  sensitive = true
  value = [
    {
      product       = "AWSElastiCacheValkey"
      display_name  = "AWS ElastiCache (Valkey)"
      provider      = "aws"
      host          = aws_elasticache_cluster.valkey.cache_nodes[0].address
      port          = aws_elasticache_cluster.valkey.cache_nodes[0].port
      password      = ""
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "8.0"
    },
    {
      product       = "AWSElastiCacheRedis"
      display_name  = "AWS ElastiCache (Redis OSS)"
      provider      = "aws"
      host          = aws_elasticache_cluster.redis.cache_nodes[0].address
      port          = aws_elasticache_cluster.redis.cache_nodes[0].port
      password      = ""
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.1"
    }
  ]
}
