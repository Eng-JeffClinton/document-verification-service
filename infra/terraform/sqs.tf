# Background jobs the backend currently runs synchronously, best-effort,
# inline on the request (see app/services/blockchain.py and
# app/services/webhooks.py docstrings). Move them here once issuance volume
# makes that latency noticeable. A dead-letter queue catches jobs that
# repeatedly fail (for example a blockchain outage) so they can be retried or
# inspected rather than silently dropped.
resource "aws_sqs_queue" "background_jobs_dlq" {
  name                      = "${local.name}-background-jobs-dlq"
  message_retention_seconds = 1209600 # 14 days
}

resource "aws_sqs_queue" "background_jobs" {
  name                       = "${local.name}-background-jobs"
  visibility_timeout_seconds = 60
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.background_jobs_dlq.arn
    maxReceiveCount     = 5
  })
}
