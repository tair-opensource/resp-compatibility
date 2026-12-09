terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "project_id" {
  description = "GCP Project ID (from secrets.GCP_PROJECT_ID)"
  type        = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "runner_ip" {
  type = string
}

variable "ssh_public_key" {
  type = string
}

variable "run_id" {
  type    = string
  default = "daily"
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

# Reuse GCP's built-in default VPC network (avoids creating/destroying ~40 auto subnets every run)
data "google_compute_network" "default" {
  name = "default"
}

locals {
  suffix      = lower(random_string.suffix.result)
  zone        = "${var.region}-a"
  bastion_tag = "resp-compat-${local.suffix}"
}

resource "google_compute_firewall" "ssh" {
  name        = "resp-compat-ssh-${local.suffix}"
  network     = data.google_compute_network.default.name
  target_tags = [local.bastion_tag]
  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
  source_ranges = ["${var.runner_ip}/32"]
}

resource "google_redis_instance" "this" {
  name               = "resp-compat-${local.suffix}"
  tier               = "BASIC"
  memory_size_gb     = 1
  region             = var.region
  redis_version      = "REDIS_7_2"
  authorized_network = data.google_compute_network.default.id
  labels = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

resource "google_compute_instance" "bastion" {
  name         = "resp-compat-runner-${local.suffix}"
  machine_type = "e2-micro"
  zone         = local.zone
  tags         = [local.bastion_tag]

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2404-lts-amd64"
    }
  }

  network_interface {
    network = data.google_compute_network.default.name
    access_config {}
  }

  metadata = {
    ssh-keys = "ubuntu:${var.ssh_public_key}"
  }

  labels = {
    managed_by = "resp-compatibility"
    run_id     = var.run_id
  }
}

output "bastion_ip" {
  value = google_compute_instance.bastion.network_interface[0].access_config[0].nat_ip
}

output "endpoints" {
  sensitive = true
  value = [
    {
      product       = "GoogleMemorystore"
      display_name  = "Google Cloud Memorystore"
      provider      = "gcp"
      host          = google_redis_instance.this.host
      port          = google_redis_instance.this.port
      password      = ""
      ssl           = false
      cluster       = false
      cluster_proxy = false
      version       = "7.2"
    }
  ]
}
