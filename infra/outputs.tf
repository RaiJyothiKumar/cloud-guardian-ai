output "api_gateway_url" {
  description = "Deployed HTTP API Gateway v2 invoke URL"
  value       = aws_apigatewayv2_stage.default.invoke_url
}

output "dynamodb_table_names" {
  description = "List of all provisioned Cloud Guardian DynamoDB tables"
  value = [
    aws_dynamodb_table.cg_users.name,
    aws_dynamodb_table.cg_settings.name,
    aws_dynamodb_table.cg_alerts.name,
    aws_dynamodb_table.cg_tenants.name,
    aws_dynamodb_table.cg_tenant_members.name,
    aws_dynamodb_table.cg_invites.name,
    aws_dynamodb_table.cg_api_keys.name,
    aws_dynamodb_table.cg_refresh_tokens.name,
    aws_dynamodb_table.cg_organizations.name,
    aws_dynamodb_table.cg_rate_limits.name,
    aws_dynamodb_table.cg_aws_connections.name,
    aws_dynamodb_table.cg_audit_logs.name,
    aws_dynamodb_table.cg_audit_trail.name,
    aws_dynamodb_table.cg_sessions.name,
    aws_dynamodb_table.cg_device_sessions.name,
    aws_dynamodb_table.cg_otps.name,
    aws_dynamodb_table.cg_predictions.name,
    aws_dynamodb_table.cg_billing_history.name,
    aws_dynamodb_table.cg_free_tier_tracking.name,
    aws_dynamodb_table.cg_attack_paths.name,
    aws_dynamodb_table.cg_compliance_controls.name,
    aws_dynamodb_table.cg_security_timeline.name,
    aws_dynamodb_table.cg_notification_channels.name,
    aws_dynamodb_table.cg_resource_metadata.name,
    aws_dynamodb_table.cg_encryption_metadata.name,
    aws_dynamodb_table.cg_advisor_findings.name,
    aws_dynamodb_table.cg_skill_profiles.name,
    aws_dynamodb_table.cg_career_profiles.name,
    aws_dynamodb_table.cloud_guardian.name,
    aws_dynamodb_table.cg_approvals.name,
    aws_dynamodb_table.cg_governance_policies.name,
    aws_dynamodb_table.cg_policy_history.name,
    aws_dynamodb_table.cg_scan_jobs.name,
    aws_dynamodb_table.cg_saas_admin_logs.name,
    aws_dynamodb_table.cg_market_data.name,
  ]
}

output "sqs_queue_url" {
  description = "Primary SQS queue URL for autonomous agent triage telemetry"
  value       = aws_sqs_queue.agent_telemetry.id
}

output "sns_alerts_topic_arn" {
  description = "SNS Topic ARN for critical security alert notifications"
  value       = aws_sns_topic.security_alerts.arn
}

output "github_oidc_role_arn" {
  description = "IAM Role ARN assumed by GitHub Actions workflows via OIDC"
  value       = aws_iam_role.github_oidc_deploy.arn
}
