variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "eu-west-1"
}

variable "project_name" {
  description = "Short name used to prefix/tag every resource"
  type        = string
  default     = "docverify"
}

variable "environment" {
  description = "Deployment environment name (e.g. staging, production)"
  type        = string
  default     = "production"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "availability_zones" {
  description = "Must provide exactly 2 for the subnet layout below"
  type        = list(string)
  default     = ["eu-west-1a", "eu-west-1b"]
}

variable "db_name" {
  type    = string
  default = "docverify"
}

variable "db_username" {
  type    = string
  default = "docverify_app"
}

variable "db_password" {
  description = "Set via a .tfvars file that is never committed, or TF_VAR_db_password"
  type        = string
  sensitive   = true
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro" # smallest Graviton class — fine for a course-project/demo workload
}

variable "ec2_instance_type" {
  type    = string
  default = "t4g.small"
}

variable "ec2_key_pair_name" {
  description = "Existing EC2 key pair name for SSH access"
  type        = string
}

variable "ssh_allowed_cidr" {
  description = "CIDR allowed to SSH into the backend instance — restrict this to your own IP, never 0.0.0.0/0"
  type        = string
}

variable "app_secret_key" {
  description = "Backend JWT signing secret — set via TF_VAR_app_secret_key, never hardcoded"
  type        = string
  sensitive   = true
}
