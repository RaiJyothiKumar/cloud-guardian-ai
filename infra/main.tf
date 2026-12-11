provider "aws" {
  region = "us-east-1"
}

# --- DynamoDB Tables ---
resource "aws_dynamodb_table" "tenants" {
  name           = "cg_tenants"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenantId"

  attribute {
    name = "tenantId"
    type = "S"
  }
}

resource "aws_dynamodb_table" "invites" {
  name           = "cg_invites"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "inviteToken"

  attribute {
    name = "inviteToken"
    type = "S"
  }
}

resource "aws_dynamodb_table" "tenant_members" {
  name           = "cg_tenant_members"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenantId"
  range_key      = "userId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "userId"
    type = "S"
  }
}

resource "aws_dynamodb_table" "api_keys" {
  name           = "cg_api_keys"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "keyId"

  attribute {
    name = "keyId"
    type = "S"
  }

  attribute {
    name = "tenantId"
    type = "S"
  }

  global_secondary_index {
    name               = "tenantIndex"
    hash_key           = "tenantId"
    projection_type    = "ALL"
  }
}

resource "aws_dynamodb_table" "refresh_tokens" {
  name           = "cg_refresh_tokens"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tokenId"

  attribute {
    name = "tokenId"
    type = "S"
  }
}

resource "aws_dynamodb_table" "organizations" {
  name           = "cg_organizations"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "orgId"

  attribute {
    name = "orgId"
    type = "S"
  }
}

resource "aws_dynamodb_table" "audit_logs" {
  name           = "cg_audit_logs"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "userId"
  range_key      = "timestamp"

  attribute {
    name = "userId"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }
}

resource "aws_dynamodb_table" "device_sessions" {
  name           = "cg_device_sessions"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "sessionId"

  attribute {
    name = "sessionId"
    type = "S"
  }
}

resource "aws_dynamodb_table" "users" {
  name           = "cg_users"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "email"
  attribute { name = "email" type = "S" }
}

resource "aws_dynamodb_table" "settings" {
  name           = "cg_settings"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "email"
  attribute { name = "email" type = "S" }
}

resource "aws_dynamodb_table" "alerts" {
  name           = "cg_alerts"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "alertId"
  attribute { name = "alertId" type = "S" }
}

resource "aws_dynamodb_table" "cloud_guardian" {
  name           = "CloudGuardian"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "id"
  attribute { name = "id" type = "S" }
}

resource "aws_dynamodb_table" "predictions" {
  name           = "cg_predictions"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "email"
  attribute { name = "email" type = "S" }
}

resource "aws_dynamodb_table" "billing_history" {
  name           = "cg_billing_history"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "email"
  attribute { name = "email" type = "S" }
}

resource "aws_dynamodb_table" "skill_profiles" {
  name           = "cg_skill_profiles"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "userId"
  attribute { name = "userId" type = "S" }
}

resource "aws_dynamodb_table" "career_profiles" {
  name           = "cg_career_profiles"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "userId"
  attribute { name = "userId" type = "S" }
}

resource "aws_dynamodb_table" "rate_limits" {
  name           = "cg_rate_limits"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenantMinuteId"

  attribute {
    name = "tenantMinuteId"
    type = "S"
  }

  ttl {
    attribute_name = "expireAt"
    enabled        = true
  }
}

resource "aws_dynamodb_table" "aws_connections" {
  name           = "cg_aws_connections"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "tenantId"
  range_key      = "accountId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "accountId"
    type = "S"
  }
}

# --- SNS Topic (Phase 6 Alerts) ---
resource "aws_sns_topic" "security_alerts" {
  name = "cg_security_alerts"
}

# --- EventBridge Rule (Phase 4 Temporal Engine) ---
resource "aws_cloudwatch_event_rule" "hourly_cron" {
  name                = "cg_hourly_automation"
  schedule_expression = "rate(1 hour)"
}

resource "aws_cloudwatch_event_target" "trigger_automation" {
  rule      = aws_cloudwatch_event_rule.hourly_cron.name
  target_id = "TriggerAutomationService"
  arn       = aws_lambda_function.security_service.arn # Replace with automation service ARN once created
}

# --- IAM Role for Lambdas ---
resource "aws_iam_role" "lambda_exec" {
  name = "cg_lambda_terraform_role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# --- API Gateway ---
resource "aws_apigatewayv2_api" "cloud_guardian_api" {
  name          = "cloud-guardian-api"
  protocol_type = "HTTP"
}

# --- Lambda Example (Security Service) ---
resource "aws_lambda_function" "security_service" {
  function_name = "cg-security-service"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "lambda_function.lambda_handler"
  runtime       = "python3.12"

  # Requires a dummy zip or actual path to work
  filename      = "../security_service.zip" 
}

resource "aws_lambda_function" "rbac_service" {
  function_name = "rbac-service"
  role          = aws_iam_role.lambda_exec.arn
  handler       = "lambda_function.lambda_handler"
  runtime       = "python3.12"
  filename      = "../auth_service.zip" # placeholder
}

# Integrate Lambda with API Gateway
resource "aws_apigatewayv2_integration" "security_integration" {
  api_id           = aws_apigatewayv2_api.cloud_guardian_api.id
  integration_type = "AWS_PROXY"
  integration_uri  = aws_lambda_function.security_service.invoke_arn
}

resource "aws_apigatewayv2_route" "security_route" {
  api_id    = aws_apigatewayv2_api.cloud_guardian_api.id
  route_key = "GET /security"
  target    = "integrations/${aws_apigatewayv2_integration.security_integration.id}"
}
