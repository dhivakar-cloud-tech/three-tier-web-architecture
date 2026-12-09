# CloudKart — 3-Tier AWS E-Commerce Architecture (ECS Fargate + RDS + Private S3 Pre-Signed URLs)

An Amazon-style 3-tier web application provisioned 100% with **Terraform** on AWS:
- **Frontend & API:** Amazon-style storefront, product detail view, and orders page served by **Python FastAPI** inside **Docker on Amazon ECS Fargate** (2 Availability Zones behind a Public ALB).
- **Live Data:** **Amazon RDS PostgreSQL** in isolated private DB subnets (port 5432 open *only* to the ECS Security Group), with credentials injected at runtime via **AWS SSM Parameter Store**.
- **Product Images:** Stored in a **Private Amazon S3 bucket** (Block Public Access ON) and rendered in the browser via **15-minute S3 Pre-Signed URLs** signed by the ECS Task IAM Role.

---

## Step 1: Test Locally on Your Laptop ($0 AWS Cost)

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```
Open **http://127.0.0.1:8000** in your browser. Locally, CloudKart automatically uses SQLite and local images so you can verify every button before touching AWS.

---

## Step 2: Deploy to AWS from VS Code (Terraform + 3 Docker Commands)

### Prerequisites
- AWS CLI configured (`aws configure`)
- Terraform >= 1.5 installed
- Docker Desktop running

### 2A. Create the ECR Repository First
```bash
cd terraform
terraform init
terraform apply -target=aws_ecr_repository.app -var="db_password=ChangeMeStrong123!"
```
Copy the `ecr_repository_url` from the output (e.g., `123456789012.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-app`).

### 2B. Build & Push Your Docker Image to ECR (3 Commands)
From the project root (`cloudkart/`):
```bash
# 1. Log Docker into ECR
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.ap-south-1.amazonaws.com

# 2. Build image (use --platform linux/amd64 if on Apple Silicon Mac)
docker build --platform linux/amd64 -t cloudkart-app .

# 3. Tag & push to ECR
docker tag cloudkart-app:latest <ECR_REPOSITORY_URL>:latest
docker push <ECR_REPOSITORY_URL>:latest
```

### 2C. Deploy the Full 3-Tier Stack
```bash
cd terraform
terraform apply -var="db_password=ChangeMeStrong123!"
```
Wait ~4–5 minutes for RDS and ECS tasks to pass `/api/health`, then open the printed **`cloudkart_url`** in your browser! Refresh the page to watch the **Live AWS Status** bar alternate between Availability Zones (`ap-south-1a` and `ap-south-1b`).

---

## Step 3: Tear Down Immediately After Testing (Cost Control)

```bash
cd terraform
terraform destroy -var="db_password=ChangeMeStrong123!"
```
All cleanup flags (`force_destroy = true` on S3, `force_delete = true` on ECR, `skip_final_snapshot = true` on RDS, 1-day CloudWatch retention) are pre-configured so nothing lingers. Do a quick 30-second check in **EC2 -> Load Balancers**, **RDS -> Databases**, and **ECS -> Clusters** to confirm everything is deleted.

---

## Architecture Decisions & Interview Talking Points
1. **Why Private S3 + Pre-Signed URLs instead of Public S3?** Keeps `Block Public Access` enabled at all times; FastAPI's least-privilege IAM Task Role (`s3:GetObject` only on `images/*`) signs temporary 15-minute URLs so browsers fetch media directly from S3 without exposing the bucket.
2. **Why not cache product prices at the edge?** Live prices and stock counts change on every purchase; serving `/api/*` directly from RDS via ALB + ECS ensures zero stale pricing data.
3. **Why Security Group chaining?** ALB SG -> ECS SG (port 8000 only) -> RDS SG (port 5432 only) enforces defense-in-depth even when running ECS in public subnets to avoid NAT Gateway hourly charges during development.
4. **Why SSM Parameter Store?** Injects `DATABASE_URL` securely at container startup with zero hardcoded secrets in Git or Docker images, while avoiding Secrets Manager per-secret monthly charges in dev.
