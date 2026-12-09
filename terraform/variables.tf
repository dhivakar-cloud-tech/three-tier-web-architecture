variable "aws_region" {
  description = "AWS region for CloudKart deployment"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Prefix for all AWS resources"
  type        = string
  default     = "cloudkart"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "cloudkartadmin"
}

variable "db_password" {
  description = "PostgreSQL master password (pass via TF_VAR_db_password or terraform.tfvars)"
  type        = string
  sensitive   = true
}

variable "rds_multi_az" {
  description = "Keep false for low-cost dev; set true briefly to test Multi-AZ RDS failover"
  type        = bool
  default     = false
}

variable "app_version" {
  description = "Version tag shown in the CloudKart Live AWS Status bar"
  type        = string
  default     = "v1.0.0"
}

variable "container_image_tag" {
  description = "Docker image tag pushed to ECR"
  type        = string
  default     = "latest"
}
