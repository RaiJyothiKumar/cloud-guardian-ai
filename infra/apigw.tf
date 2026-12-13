resource "aws_apigatewayv2_api" "http_api" {
  name          = "${var.project_name}-http-api-${var.environment}"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = var.cors_allowed_origins
    allow_methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
    allow_headers = ["Content-Type", "Authorization", "X-Api-Key", "X-Requested-With"]
    max_age       = 300
  }
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}

locals {
  api_routes = {
    # Auth & Identity
    "POST /signup"              = "auth_service_code"
    "POST /send-otp"            = "auth_service_code"
    "POST /verify-otp"          = "auth_service_code"
    "POST /forgot-password"     = "auth_service_code"
    "POST /reset-password"      = "auth_service_code"
    "POST /login"               = "auth_service_code"
    "POST /login-mfa"           = "auth_service_code"
    "POST /refresh"             = "auth_service_code"
    "GET /admin/sessions"       = "auth_service_code"
    "GET /sessions"             = "auth_service_code"
    "GET /sessions/{proxy+}"    = "auth_service_code"
    "POST /revoke-session"      = "auth_service_code"
    "POST /revoke-all-sessions" = "auth_service_code"
    "ANY /invite"               = "auth_service_code"
    "ANY /invite/{proxy+}"      = "auth_service_code"
    "POST /accept-invite"       = "auth_service_code"
    "POST /transfer-ownership"  = "auth_service_code"
    "POST /accept-recovery"     = "auth_service_code"
    "ANY /team"                 = "auth_service_code"
    "ANY /team/{proxy+}"        = "auth_service_code"
    "ANY /api-keys"             = "auth_service_code"
    "ANY /api-keys/{proxy+}"    = "auth_service_code"
    "POST /mfa-setup"           = "auth_service_code"
    "POST /mfa-verify"          = "auth_service_code"
    "POST /mfa-disable"         = "auth_service_code"

    # Admin Control Plane
    "ANY /admin"            = "admin_service_code"
    "ANY /admin/{proxy+}"   = "admin_service_code"
    "POST /recover-account" = "admin_service_code"

    # Core Cloud Guardian Services
    "ANY /alerts"                 = "alert_service_lambda"
    "ANY /alerts/{proxy+}"        = "alert_service_lambda"
    "ANY /approvals"              = "approvals_service_lambda"
    "ANY /approvals/{proxy+}"     = "approvals_service_lambda"
    "ANY /audit"                  = "audit_service_code"
    "ANY /audit/{proxy+}"         = "audit_service_code"
    "ANY /connections"            = "aws_connection_service_lambda"
    "ANY /connections/{proxy+}"   = "aws_connection_service_lambda"
    "ANY /billing"                = "billing_service_lambda"
    "ANY /billing/{proxy+}"       = "billing_service_lambda"
    "GET /free-tier"              = "billing_service_lambda"
    "POST /stop"                  = "control_service"
    "ANY /stop/{proxy+}"          = "control_service"
    "ANY /device-trust"           = "device_trust_service_lambda"
    "ANY /device-trust/{proxy+}"  = "device_trust_service_lambda"
    "ANY /governance"             = "governance_service_lambda"
    "ANY /governance/{proxy+}"    = "governance_service_lambda"
    "ANY /notifications"          = "notification_service"
    "ANY /notifications/{proxy+}" = "notification_service"
    "POST /internal/notify"       = "notification_service"
    "ANY /optimize"               = "optimization_engine_lambda"
    "ANY /optimize/{proxy+}"      = "optimization_engine_lambda"
    "ANY /predict"                = "prediction_engine_code"
    "ANY /predict/{proxy+}"       = "prediction_engine_code"
    "ANY /advisor"                = "advisor_engine_lambda"
    "ANY /advisor/{proxy+}"       = "advisor_engine_lambda"
    "ANY /compliance"             = "compliance_service_code"
    "ANY /compliance/{proxy+}"    = "compliance_service_code"
    "ANY /security/attack-paths"  = "attack_path_service_code"
    "ANY /security/timeline"      = "security_timeline_service_code"
    "ANY /security"               = "security_service_lambda"
    "ANY /security/{proxy+}"      = "security_service_lambda"
    "ANY /emergency"              = "security_service_lambda"
    "ANY /emergency/{proxy+}"     = "security_service_lambda"
    "ANY /settings"               = "settings_service"
    "ANY /settings/{proxy+}"      = "settings_service"
    "GET /status"                 = "usage_service_lambda"
    "GET /dashboard-summary"      = "usage_service_lambda"

    # Module P Skills, Career, Market & Profile Intelligence
    "ANY /skills"           = "skill_analysis_lambda"
    "ANY /skills/{proxy+}"  = "skill_analysis_lambda"
    "ANY /career"           = "career_intelligence_lambda"
    "ANY /career/{proxy+}"  = "career_intelligence_lambda"
    "ANY /roadmap"          = "course_recommendation_lambda"
    "GET /profile/roadmap"  = "course_recommendation_lambda"
    "ANY /profile"          = "profile_intelligence_lambda"
    "ANY /profile/{proxy+}" = "profile_intelligence_lambda"
    "ANY /market"           = "market_intelligence_lambda"
    "ANY /market/{proxy+}"  = "market_intelligence_lambda"
  }
}

resource "aws_apigatewayv2_integration" "services" {
  for_each = local.lambda_services

  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.services[each.key].invoke_arn
  payload_format_version = "1.0"
}

resource "aws_apigatewayv2_route" "service_routes" {
  for_each = local.api_routes

  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = each.key
  target    = "integrations/${aws_apigatewayv2_integration.services[each.value].id}"
}

resource "aws_lambda_permission" "apigw_services" {
  for_each = local.lambda_services

  statement_id  = "AllowAPIGateway-${each.key}"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.services[each.key].function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

# Standalone Discovery & Advisor Endpoints
resource "aws_apigatewayv2_integration" "discovery" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.discovery_service.invoke_arn
  payload_format_version = "1.0"
}

resource "aws_apigatewayv2_route" "discovery" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "GET /discovery"
  target    = "integrations/${aws_apigatewayv2_integration.discovery.id}"
}

resource "aws_lambda_permission" "apigw_discovery" {
  statement_id  = "AllowAPIGateway-discovery"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.discovery_service.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

resource "aws_apigatewayv2_integration" "universal_advisor" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.universal_advisor_service.invoke_arn
  payload_format_version = "1.0"
}

resource "aws_apigatewayv2_route" "universal_advisor" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "GET /advise"
  target    = "integrations/${aws_apigatewayv2_integration.universal_advisor.id}"
}

resource "aws_lambda_permission" "apigw_universal_advisor" {
  statement_id  = "AllowAPIGateway-universal-advisor"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.universal_advisor_service.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}
