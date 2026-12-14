variable "aws_region" {
  description = "AWS region for the demo."
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  type    = string
  default = "waypoint-travel"
}

variable "environment" {
  type    = string
  default = "demo"
}

variable "vpc_cidr" {
  type    = string
  default = "10.30.0.0/16"
}

variable "db_instance_class" {
  description = "Small RDS PostgreSQL instance for the demo."
  type        = string
  default     = "db.t4g.micro"
}

variable "db_name" {
  type    = string
  default = "travel_planning"
}

variable "db_username" {
  type      = string
  default   = "travelapp"
  sensitive = true
}

variable "ai_credits_api_key" {
  type      = string
  sensitive = true
}

variable "ai_credits_base_url" {
  type    = string
  default = "https://api.aicredits.in/v1"
}

variable "ai_credits_model" {
  type    = string
  default = "gpt-4o-mini"
}

variable "tavily_api_key" {
  type      = string
  sensitive = true
}

variable "aviation_stack_api_key" {
  type      = string
  sensitive = true
}

variable "openweather_api_key" {
  type      = string
  sensitive = true
}

variable "logfire_token" {
  type      = string
  default   = ""
  sensitive = true
}

variable "langfuse_public_key" {
  type      = string
  default   = ""
  sensitive = true
}

variable "langfuse_secret_key" {
  type      = string
  default   = ""
  sensitive = true
}

variable "langfuse_host" {
  type    = string
  default = ""
}

variable "github_oidc_provider_arn" {
  description = "Existing GitHub Actions OIDC provider ARN in IAM."
  type        = string
}

variable "github_owner" {
  description = "GitHub user or organization."
  type        = string
}

variable "github_repository" {
  description = "GitHub repository name."
  type        = string
}

variable "github_branch" {
  type    = string
  default = "main"
}
