resource "random_id" "bucket_suffix" {
  byte_length = 4
}

resource "aws_s3_bucket" "product_images" {
  bucket        = "${var.project_name}-images-${random_id.bucket_suffix.hex}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "product_images" {
  bucket                  = aws_s3_bucket.product_images.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "product_images" {
  bucket = aws_s3_bucket.product_images.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Auto-upload all product images from ../images/ into the private S3 bucket
resource "aws_s3_object" "product_photos" {
  for_each     = fileset("${path.module}/../images", "*.png")
  bucket       = aws_s3_bucket.product_images.id
  key          = "images/${each.value}"
  source       = "${path.module}/../images/${each.value}"
  etag         = filemd5("${path.module}/../images/${each.value}")
  content_type = "image/png"
}
