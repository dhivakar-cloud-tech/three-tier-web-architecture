# Bucket name and region are passed via -backend-config in GitHub Actions
# Uses native S3 state locking (use_lockfile = true) supported in Terraform >= 1.10 (no DynamoDB needed!)
terraform {
  backend "s3" {
    key          = "cloudkart/terraform.tfstate"
    region       = "ap-southeast-2"
    encrypt      = true
    use_lockfile = true
  }
}
