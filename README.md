# CloudKart — 3-Tier AWS E-Commerce Architecture & Keyless OIDC CI/CD

An Amazon-style 3-tier e-commerce web application provisioned **100% with Terraform** on AWS (`ap-southeast-2`) and deployed automatically via **keyless GitHub Actions OIDC** with remote S3 state locking.

![CloudKart 3-Tier AWS Architecture](docs/architecture.png)

---

## Architecture Overview

| Tier | AWS / Stack Component | Purpose |
| :--- | :--- | :--- |
| **Edge & Routing** | **Application Load Balancer (ALB)** | Multi-AZ HTTP entry point (`ap-southeast-2a`, `ap-southeast-2b`) with `/api/health` checks |
| **Application & UI** | **Amazon ECS Fargate + FastAPI + Docker** | Multi-stage, non-root Python FastAPI container serving the storefront UI and REST API |
| **Database & Secrets** | **Amazon RDS PostgreSQL 16 + SSM Parameter Store** | Isolated private DB subnets (`5432` open only to ECS SG); `DATABASE_URL` injected via `SecureString` |
| **Private Media** | **Amazon S3 (Block Public Access ON)** | Studio product PNGs served via **15-minute S3 Pre-Signed URLs** signed by the ECS Task IAM Role |
| **CI/CD & State** | **GitHub Actions OIDC + Amazon ECR + S3 Backend** | Keyless `sts:AssumeRoleWithWebIdentity` deployments with native S3 state locking (`use_lockfile = true`) |

---

## Key Engineering & Security Highlights

1. **Zero Long-Lived AWS Keys in GitHub:** GitHub Actions authenticates using **OpenID Connect (OIDC)** (`aws-actions/configure-aws-credentials@v6`) with a regional STS endpoint (`https://sts.ap-southeast-2.amazonaws.com`) and an IAM trust policy scoped to this repository's immutable subject claim.
2. **Private S3 + Pre-Signed URLs:** Product media stays in a strictly private S3 bucket (`Block Public Access` enabled, AES-256 encryption). FastAPI uses a least-privilege ECS Task Role (`s3:GetObject` on `images/*`) to generate short-lived 15-minute Pre-Signed URLs on demand.
3. **Security Group Chaining (Defense-in-Depth):**
   - `ALB SG` (`80/tcp` from `0.0.0.0/0`) -> `ECS SG` (`8000/tcp` from `ALB SG` only) -> `RDS SG` (`5432/tcp` from `ECS SG` only).
4. **Live Transactional Pricing & Stock:** Product prices, stock counts, and orders live in RDS PostgreSQL—avoiding stale edge caches on transactional endpoints.
5. **Cost-Controlled Infrastructure:** Single-NAT-free public ECS + private RDS subnet layout, `db.t4g.micro`, 1-day CloudWatch log retention, and a dedicated 1-click **Destroy** workflow to return to `$0/hr` immediately after testing.

---

## CI/CD Workflows (`.github/workflows/`)

- **`ci.yml` (`CI - Validate Code, Docker & Terraform`):** Runs on every push/PR to `main`; checks Python syntax, Terraform formatting/validation, and Docker image build.
- **`deploy.yml` (`Deploy CloudKart to AWS (OIDC)`):** Triggers on pushes to app/infra paths (`backend/`, `frontend/`, `images/`, `terraform/`, `Dockerfile`, `requirements.txt`) or manual `workflow_dispatch`. Builds and pushes the Docker image to ECR, applies Terraform, syncs S3 assets, and outputs the live `cloudkart_url`.
- **`destroy.yml` (`Destroy CloudKart Stack (Cost Control)`):** Manual-only (`workflow_dispatch`) teardown that removes compute, database, load balancer, ECR, S3 media, and VPC resources while keeping the OIDC role and Terraform state bucket intact.

---

## Local Development ($0 AWS Cost)

Run CloudKart locally using SQLite and local `images/*.png` files (auto-detected when `DATABASE_URL` and `S3_BUCKET_NAME` are unset):

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

---

## Repository Structure

```text
├── .github/workflows/   # Keyless OIDC CI, Deploy, and Cost-Control Destroy pipelines
├── backend/             # FastAPI app, SQLAlchemy/PostgreSQL layer, S3 Pre-Signed URL helper
├── frontend/            # Amazon-style storefront, product detail, orders view, live AZ status bar
├── images/              # Studio product PNGs synced to private S3
├── docs/                # Architecture diagram
├── terraform/           # VPC, ALB, ECS Fargate, RDS PostgreSQL, S3, ECR, IAM, OIDC, S3 backend
├── Dockerfile           # Multi-stage, non-root container build
└── requirements.txt
```

---

## Author

**Dhivakar M** — AWS Certified Solutions Architect – Associate (`SAA-C03`)
