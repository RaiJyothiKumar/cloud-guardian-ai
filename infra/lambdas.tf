locals {
  shared_layer_files = merge(
    { for f in fileset("${path.module}/../services", "*.py") : "python/${f}" => "${path.module}/../services/${f}" },
    { for f in fileset("${path.module}/../services/shared", "*.py") : "python/shared/${f}" => "${path.module}/../services/shared/${f}" }
  )

  lambda_services = {
    admin_service_code             = { dir = "admin_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 30 }
    advisor_engine_lambda          = { dir = "advisor_engine_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 30 }
    alert_service_lambda           = { dir = "alert_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    approvals_service_lambda       = { dir = "approvals_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    attack_path_service_code       = { dir = "attack_path_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 30 }
    audit_service_code             = { dir = "audit_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    auth_service_code              = { dir = "auth_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    aws_connection_service_lambda  = { dir = "aws_connection_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    billing_service_lambda         = { dir = "billing_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    career_intelligence_lambda     = { dir = "career_intelligence_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 20 }
    compliance_service_code        = { dir = "compliance_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 20 }
    control_service                = { dir = "control-service", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    course_recommendation_lambda   = { dir = "course_recommendation_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    device_trust_service_lambda    = { dir = "device_trust_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    governance_service_lambda      = { dir = "governance_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    market_intelligence_lambda     = { dir = "market_intelligence_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    notification_service           = { dir = "notification-service", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    optimization_engine_lambda     = { dir = "optimization_engine_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 30 }
    prediction_engine_code         = { dir = "prediction_engine_code", handler = "lambda_function.lambda_handler", memory = 512, timeout = 30 }
    profile_intelligence_lambda    = { dir = "profile_intelligence_lambda", handler = "lambda_function.lambda_handler", memory = 512, timeout = 30 }
    rbac_service_lambda            = { dir = "rbac_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    security_service_lambda        = { dir = "security_service_lambda", handler = "lambda_function.lambda_handler", memory = 512, timeout = 30 }
    security_timeline_service_code = { dir = "security_timeline_service_code", handler = "lambda_function.lambda_handler", memory = 256, timeout = 20 }
    settings_service               = { dir = "settings-service", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
    skill_analysis_lambda          = { dir = "skill_analysis_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 20 }
    usage_service_lambda           = { dir = "usage_service_lambda", handler = "lambda_function.lambda_handler", memory = 256, timeout = 15 }
  }

  common_lambda_env = {
    JWT_SECRET          = var.jwt_secret
    SES_SENDER_EMAIL    = var.ses_sender_email
    APP_BASE_URL        = var.app_base_url
    SNS_TOPIC_ARN       = aws_sns_topic.security_alerts.arn
    DEFAULT_TENANT_ID   = var.default_tenant_id
    DEFAULT_ACCOUNT_ID  = var.default_account_id
    DEFAULT_INSTANCE_ID = var.default_instance_id
    PYTHONPATH          = "/opt/python:/var/task"
  }
}

data "archive_file" "shared_layer" {
  type        = "zip"
  output_path = "${path.module}/.terraform/archives/shared_layer.zip"

  dynamic "source" {
    for_each = local.shared_layer_files
    content {
      content  = file(source.value)
      filename = source.key
    }
  }
}

resource "aws_lambda_layer_version" "shared_utils" {
  layer_name          = "${var.project_name}-shared-utils-${var.environment}"
  filename            = data.archive_file.shared_layer.output_path
  source_code_hash    = data.archive_file.shared_layer.output_base64sha256
  compatible_runtimes = ["python3.12"]
}

data "archive_file" "python_deps" {
  type        = "zip"
  source_dir  = "${path.module}/python_deps"
  output_path = "${path.module}/.terraform/archives/python_deps_layer.zip"
  excludes    = ["**/__pycache__/**", "*.pyc"]
}

resource "aws_lambda_layer_version" "python_deps" {
  layer_name          = "${var.project_name}-python-deps-${var.environment}"
  filename            = data.archive_file.python_deps.output_path
  source_code_hash    = data.archive_file.python_deps.output_base64sha256
  compatible_runtimes = ["python3.12"]
}

data "archive_file" "service_zip" {
  for_each = local.lambda_services

  type        = "zip"
  source_dir  = "${path.module}/../services/${each.value.dir}"
  output_path = "${path.module}/.terraform/archives/${each.key}.zip"
  excludes    = ["__pycache__", "*.pyc"]
}

resource "aws_lambda_function" "services" {
  for_each = local.lambda_services

  function_name    = "${var.project_name}-${replace(each.key, "_", "-")}-${var.environment}"
  role             = aws_iam_role.lambda_exec.arn
  handler          = each.value.handler
  runtime          = "python3.12"
  memory_size      = each.value.memory
  timeout          = each.value.timeout
  filename         = data.archive_file.service_zip[each.key].output_path
  source_code_hash = data.archive_file.service_zip[each.key].output_base64sha256
  layers = [
    aws_lambda_layer_version.shared_utils.arn,
    aws_lambda_layer_version.python_deps.arn,
  ]

  environment {
    variables = local.common_lambda_env
  }
}

data "archive_file" "discovery_zip" {
  type        = "zip"
  source_file = "${path.module}/../services/discovery_service.py"
  output_path = "${path.module}/.terraform/archives/discovery_service.zip"
}

resource "aws_lambda_function" "discovery_service" {
  function_name    = "${var.project_name}-discovery-service-${var.environment}"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "discovery_service.lambda_handler"
  runtime          = "python3.12"
  memory_size      = 256
  timeout          = 20
  filename         = data.archive_file.discovery_zip.output_path
  source_code_hash = data.archive_file.discovery_zip.output_base64sha256
  layers = [
    aws_lambda_layer_version.shared_utils.arn,
    aws_lambda_layer_version.python_deps.arn,
  ]

  environment {
    variables = local.common_lambda_env
  }
}

data "archive_file" "universal_advisor_zip" {
  type        = "zip"
  source_file = "${path.module}/../services/universal_advisor_service.py"
  output_path = "${path.module}/.terraform/archives/universal_advisor_service.zip"
}

resource "aws_lambda_function" "universal_advisor_service" {
  function_name    = "${var.project_name}-universal-advisor-${var.environment}"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "universal_advisor_service.lambda_handler"
  runtime          = "python3.12"
  memory_size      = 256
  timeout          = 20
  filename         = data.archive_file.universal_advisor_zip.output_path
  source_code_hash = data.archive_file.universal_advisor_zip.output_base64sha256
  layers = [
    aws_lambda_layer_version.shared_utils.arn,
    aws_lambda_layer_version.python_deps.arn,
  ]

  environment {
    variables = local.common_lambda_env
  }
}
