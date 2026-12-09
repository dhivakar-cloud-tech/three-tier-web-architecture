output "cloudkart_url" {
  description = "Open this URL in your browser to use CloudKart"
  value       = "http://${aws_lb.main.dns_name}"
}

output "ecr_repository_url" {
  description = "Push your Docker image here"
  value       = aws_ecr_repository.app.repository_url
}

output "private_s3_bucket" {
  description = "Private S3 bucket storing product images"
  value       = aws_s3_bucket.product_images.bucket
}

output "rds_endpoint" {
  description = "Private RDS PostgreSQL endpoint"
  value       = aws_db_instance.postgres.endpoint
}
