resource "aws_cloudwatch_log_group" "backend" {
  name              = "/${local.name}/backend"
  retention_in_days = 30
}

# Audits AWS API calls (KMS key use, S3 access, IAM changes) — distinct from
# and complementary to the application's own hash-chained audit log
# (app/services/audit.py), which records business events like approvals and
# revocations, not infrastructure-level API calls.
resource "aws_cloudtrail" "main" {
  name                          = "${local.name}-trail"
  s3_bucket_name                = aws_s3_bucket.audit_logs.id
  include_global_service_events = true
  is_multi_region_trail         = true
  enable_log_file_validation    = true

  depends_on = [aws_s3_bucket_policy.audit_logs_cloudtrail]
}
