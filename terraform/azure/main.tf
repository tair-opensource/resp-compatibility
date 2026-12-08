terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "location" {
  type    = string
  default = "eastus"
}

variable "runner_ip" {
  description = "Public IPv4 of the GitHub Actions runner allowed through Azure Redis firewall"
  type        = string
}

variable "run_id" {
  type    = string
  default = "daily"
}

provider "azurerm" {
  features {}
}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

locals {
  suffix = lower(random_string.suffix.result)
}

resource "azurerm_resource_group" "this" {
  name     = "rg-resp-compat-${local.suffix}"
  location = var.location
  tags = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

resource "azurerm_redis_cache" "this" {
  name                 = "respcompat-${local.suffix}"
  location             = azurerm_resource_group.this.location
  resource_group_name  = azurerm_resource_group.this.name
  capacity             = 0
  family               = "C"
  sku_name             = "Basic"
  redis_version        = "6"
  non_ssl_port_enabled = false
  minimum_tls_version  = "1.2"
}

resource "azurerm_redis_firewall_rule" "runner" {
  name                = "github_runner"
  redis_cache_name    = azurerm_redis_cache.this.name
  resource_group_name = azurerm_resource_group.this.name
  start_ip            = var.runner_ip
  end_ip              = var.runner_ip
}

output "endpoints" {
  sensitive = true
  value = [
    {
      product       = "AzureRedis"
      display_name  = "Azure Cache for Redis"
      provider      = "azure"
      host          = azurerm_redis_cache.this.hostname
      port          = azurerm_redis_cache.this.ssl_port
      password      = azurerm_redis_cache.this.primary_access_key
      ssl           = true
      cluster       = false
      cluster_proxy = false
      version       = "6.0"
    }
  ]
}
