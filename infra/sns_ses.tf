resource "aws_sns_topic" "security_alerts" {
  name = "${var.project_name}-security-alerts-${var.environment}"
}

resource "aws_ses_email_identity" "sender" {
  email = var.ses_sender_email
}
