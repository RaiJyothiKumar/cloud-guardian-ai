resource "aws_dynamodb_table" "cg_users" {
  name         = "cg_users"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"

  attribute {
    name = "email"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_settings" {
  name         = "cg_settings"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"

  attribute {
    name = "email"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_alerts" {
  name         = "cg_alerts"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"
  range_key    = "timestamp"

  attribute {
    name = "email"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }
  attribute {
    name = "tenantId"
    type = "S"
  }

  global_secondary_index {
    name            = "tenantId-index"
    hash_key        = "tenantId"
    projection_type = "ALL"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_tenants" {
  name         = "cg_tenants"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"

  attribute {
    name = "tenantId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_tenant_members" {
  name         = "cg_tenant_members"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "userId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "userId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_invites" {
  name         = "cg_invites"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "inviteToken"

  attribute {
    name = "inviteToken"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_api_keys" {
  name         = "cg_api_keys"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "keyId"

  attribute {
    name = "keyId"
    type = "S"
  }
  attribute {
    name = "tenantId"
    type = "S"
  }

  global_secondary_index {
    name            = "tenantIndex"
    hash_key        = "tenantId"
    projection_type = "ALL"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_refresh_tokens" {
  name         = "cg_refresh_tokens"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tokenId"

  attribute {
    name = "tokenId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_organizations" {
  name         = "cg_organizations"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "orgId"

  attribute {
    name = "orgId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_rate_limits" {
  name         = "cg_rate_limits"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantMinuteId"

  attribute {
    name = "tenantMinuteId"
    type = "S"
  }

  ttl {
    attribute_name = "expireAt"
    enabled        = true
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_aws_connections" {
  name         = "cg_aws_connections"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "accountId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "accountId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_audit_logs" {
  name         = "cg_audit_logs"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "userId"
  range_key    = "timestamp"

  attribute {
    name = "userId"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_audit_trail" {
  name         = "cg_audit_trail"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "timestamp"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_sessions" {
  name         = "cg_sessions"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sessionId"

  attribute {
    name = "sessionId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_device_sessions" {
  name         = "cg_device_sessions"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sessionId"

  attribute {
    name = "sessionId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_otps" {
  name         = "cg_otps"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"

  attribute {
    name = "email"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_predictions" {
  name         = "cg_predictions"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "recordId"

  attribute {
    name = "recordId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_billing_history" {
  name         = "cg_billing_history"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "recordId"

  attribute {
    name = "recordId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_free_tier_tracking" {
  name         = "cg_free_tier_tracking"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "sk"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_attack_paths" {
  name         = "cg_attack_paths"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "pathId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "pathId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_compliance_controls" {
  name         = "cg_compliance_controls"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "controlId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "controlId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_security_timeline" {
  name         = "cg_security_timeline"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "timestamp"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_notification_channels" {
  name         = "cg_notification_channels"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "channelId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "channelId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_resource_metadata" {
  name         = "cg_resource_metadata"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "resourceId"

  attribute {
    name = "resourceId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_encryption_metadata" {
  name         = "cg_encryption_metadata"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"

  attribute {
    name = "tenantId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_advisor_findings" {
  name         = "cg_advisor_findings"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "findingId"

  attribute {
    name = "findingId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_skill_profiles" {
  name         = "cg_skill_profiles"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "userId"

  attribute {
    name = "userId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_career_profiles" {
  name         = "cg_career_profiles"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "userId"

  attribute {
    name = "userId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cloud_guardian" {
  name         = "CloudGuardian"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_approvals" {
  name         = "cg_approvals"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "approvalId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "approvalId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_governance_policies" {
  name         = "cg_governance_policies"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "service"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "service"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_policy_history" {
  name         = "cg_policy_history"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "timestamp"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_scan_jobs" {
  name         = "cg_scan_jobs"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "tenantId"
  range_key    = "jobId"

  attribute {
    name = "tenantId"
    type = "S"
  }
  attribute {
    name = "jobId"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_saas_admin_logs" {
  name         = "cg_saas_admin_logs"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "actorEmail"
  range_key    = "timestamp"

  attribute {
    name = "actorEmail"
    type = "S"
  }
  attribute {
    name = "timestamp"
    type = "S"
  }

  ttl {
    attribute_name = "expiresAt"
    enabled        = true
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}

resource "aws_dynamodb_table" "cg_market_data" {
  name         = "cg_market_data"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "roleId"
  range_key    = "location"

  attribute {
    name = "roleId"
    type = "S"
  }
  attribute {
    name = "location"
    type = "S"
  }

  server_side_encryption { enabled = true }
  point_in_time_recovery { enabled = true }
}
