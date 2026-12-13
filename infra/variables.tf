variable "aws_region" {
  description = "Primary AWS region for Cloud Guardian AI infrastructure"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project identifier prefix"
  type        = string
  default     = "cloud-guardian-ai"
}

variable "environment" {
  description = "Deployment environment label (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "cors_allowed_origins" {
  description = "Allowed CORS origins for HTTP API Gateway v2"
  type        = list(string)
  default     = ["*"]
}

variable "jwt_secret" {
  description = "Signing secret for Cloud Guardian JWT tokens"
  type        = string
  sensitive   = true
}

variable "ses_sender_email" {
  description = "Verified SES sender address for OTP and recovery emails"
  type        = string
}

variable "app_base_url" {
  description = "Frontend URL used inside transactional emails"
  type        = string
  default     = "https://cloud-guardian-ai-ten.vercel.app"
}

variable "default_tenant_id" {
  description = "Fallback tenant identifier when none is provided"
  type        = string
  default     = "demo-org-001"
}

variable "default_account_id" {
  description = "Default account label for discovery telemetry"
  type        = string
  default     = "demo-account-001"
}

variable "default_instance_id" {
  description = "Optional default EC2 instance ID for telemetry queries"
  type        = string
  default     = "i-localdemo00000001"
}

variable "github_repository" {
  description = "GitHub owner/repo allowed to assume the OIDC deployment role"
  type        = string
  default     = "RaiJyothiKumar/cloud-guardian-ai"
}

variable "create_oidc_provider" {
  description = "Set true to create the GitHub Actions OIDC identity provider in this AWS account"
  type        = bool
  default     = true
}
