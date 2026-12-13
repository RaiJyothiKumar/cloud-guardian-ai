resource "aws_sqs_queue" "agent_telemetry_dlq" {
  name                      = "${var.project_name}-agent-telemetry-dlq-${var.environment}"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "agent_telemetry" {
  name                       = "${var.project_name}-agent-telemetry-${var.environment}"
  visibility_timeout_seconds = 60
  message_retention_seconds  = 345600

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.agent_telemetry_dlq.arn
    maxReceiveCount     = 3
  })
}

# Hourly Autonomous Optimization Sweep (Module N)
resource "aws_cloudwatch_event_rule" "hourly_optimization" {
  name                = "${var.project_name}-hourly-optimization-${var.environment}"
  description         = "Runs hourly autonomous FinOps & optimization sweep"
  schedule_expression = "rate(1 hour)"
}

resource "aws_cloudwatch_event_target" "hourly_optimization" {
  rule      = aws_cloudwatch_event_rule.hourly_optimization.name
  target_id = "OptimizationEngine"
  arn       = aws_lambda_function.services["optimization_engine_lambda"].arn
}

resource "aws_lambda_permission" "eventbridge_optimization" {
  statement_id  = "AllowEventBridgeOptimization"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.services["optimization_engine_lambda"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.hourly_optimization.arn
}

# 5-Minute Telemetry Pulse -> SQS for Agent Worker Anomaly Triage
resource "aws_cloudwatch_event_rule" "telemetry_pulse" {
  name                = "${var.project_name}-telemetry-pulse-${var.environment}"
  description         = "Dispatches periodic telemetry pulse into agent worker SQS queue"
  schedule_expression = "rate(5 minutes)"
}

resource "aws_cloudwatch_event_target" "telemetry_pulse_sqs" {
  rule      = aws_cloudwatch_event_rule.telemetry_pulse.name
  target_id = "TelemetrySQS"
  arn       = aws_sqs_queue.agent_telemetry.arn
}

resource "aws_sqs_queue_policy" "allow_eventbridge" {
  queue_url = aws_sqs_queue.agent_telemetry.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "events.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.agent_telemetry.arn
        Condition = {
          ArnEquals = { "aws:SourceArn" = aws_cloudwatch_event_rule.telemetry_pulse.arn }
        }
      }
    ]
  })
}

# Daily P.10 Rolling Roadmap Refresh
resource "aws_cloudwatch_event_rule" "daily_roadmap" {
  name                = "${var.project_name}-daily-roadmap-${var.environment}"
  description         = "Refreshes daily P.10 rolling career roadmap signals"
  schedule_expression = "cron(0 6 * * ? *)"
}

resource "aws_cloudwatch_event_target" "daily_roadmap" {
  rule      = aws_cloudwatch_event_rule.daily_roadmap.name
  target_id = "CourseRecommendation"
  arn       = aws_lambda_function.services["course_recommendation_lambda"].arn
}

resource "aws_lambda_permission" "eventbridge_daily_roadmap" {
  statement_id  = "AllowEventBridgeDailyRoadmap"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.services["course_recommendation_lambda"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_roadmap.arn
}

# Monthly P.6 Market Benchmark Refresh
resource "aws_cloudwatch_event_rule" "monthly_market" {
  name                = "${var.project_name}-monthly-market-${var.environment}"
  description         = "Refreshes monthly P.6 cloud career market benchmarks"
  schedule_expression = "cron(0 3 1 * ? *)"
}

resource "aws_cloudwatch_event_target" "monthly_market" {
  rule      = aws_cloudwatch_event_rule.monthly_market.name
  target_id = "MarketIntelligence"
  arn       = aws_lambda_function.services["market_intelligence_lambda"].arn
}

resource "aws_lambda_permission" "eventbridge_monthly_market" {
  statement_id  = "AllowEventBridgeMonthlyMarket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.services["market_intelligence_lambda"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.monthly_market.arn
}
