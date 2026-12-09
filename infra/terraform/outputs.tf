output "cloudfront_domain_name" {
  value       = aws_cloudfront_distribution.main.domain_name
  description = "Public URL for the app once the frontend build is uploaded to the S3 bucket below"
}

output "frontend_bucket_name" {
  value = aws_s3_bucket.frontend.id
}

output "documents_bucket_name" {
  value = aws_s3_bucket.documents.id
}

output "backend_public_dns" {
  value = aws_instance.backend.public_dns
}

output "rds_endpoint" {
  value     = aws_db_instance.main.endpoint
  sensitive = true
}

output "document_signing_kms_key_arn" {
  value = aws_kms_key.document_signing.arn
}

output "background_jobs_queue_url" {
  value = aws_sqs_queue.background_jobs.url
}
