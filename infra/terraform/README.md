# AWS Deployment (Reference — Not Applied)

This is the production deployment path described in the proposal's
architecture section: EC2 + RDS + S3 + KMS as the core, with CloudFront, SQS,
IAM, CloudWatch and CloudTrail supporting it. **Nobody has run `terraform
apply` against this** — it was written and `terraform validate`-checked for
syntax/internal-consistency only, since this project has no AWS account or
credentials available. Review it carefully, understand what each resource
costs, and only apply it against an AWS account you control.

## What this provisions

- VPC with public subnets (EC2, CloudFront-facing) and private subnets (RDS only)
- RDS PostgreSQL, encrypted, not publicly accessible
- Two S3 buckets: frontend static build, and encrypted/versioned issued-document storage
- KMS: one key encrypting document storage, one `SIGN_VERIFY` key as the starting point
  for production document signing (see `kms.tf`'s comment on per-institution keys)
- An EC2 instance (Graviton/ARM, Docker pre-installed via user-data) for the backend
- SQS queue + dead-letter queue for background jobs (blockchain anchoring, webhooks —
  currently run synchronously/inline in the app; see those services' docstrings)
- CloudFront distribution: serves the frontend from S3, forwards `/api/*` to the backend
- CloudWatch log group + a CloudTrail trail (AWS API-level audit, distinct from and
  complementary to the app's own hash-chained audit log)
- IAM role scoped to exactly what the backend needs — no wildcard resources, no
  `AdministratorAccess`

## What this does NOT do

- **Deploy the application.** The EC2 instance has Docker installed and nothing else.
  Getting the backend image onto it (build in CI, push to ECR, pull and run on the
  instance via SSM Run Command or similar) is a separate step, deliberately not
  Terraform's job — baking a specific release into infrastructure code means
  re-applying Terraform for every deploy, which is the wrong tool for that.
- **Uploading the frontend build.** `npm run build` in `frontend/`, then sync
  `frontend/dist/` to the `frontend_bucket_name` output, then invalidate the
  CloudFront distribution.
- **A custom domain / real TLS certificate.** Ships with CloudFront's default
  certificate. Attach a domain via Route 53 + a Certificate Manager cert (both
  listed as optional in the proposal) when ready.
- **Per-institution signing keys.** One shared KMS signing key is provisioned as a
  starting point; see `kms.tf` for why per-institution keys belong in the
  application layer (created dynamically via the AWS SDK when an institution is
  approved), not in this static Terraform config.
- **Legal/compliance sign-off.** The proposal explicitly notes Cameroon's
  electronic-signature and data-protection requirements need confirming with ANTIC
  or a legal adviser before any of this touches real documents.

## Before you apply anything

1. Install Terraform and configure AWS credentials (`aws configure`) for an account
   you understand the billing for.
2. `cp terraform.tfvars.example terraform.tfvars` and fill in your own values — or
   better, export `TF_VAR_db_password` and `TF_VAR_app_secret_key` as environment
   variables instead of writing secrets to a file at all.
3. `terraform init`
4. `terraform plan` — **read the full plan.** Confirm the resource list and
   estimated changes match your expectations before going further.
5. Only then `terraform apply`.

## Estimated running cost

Rough, us-east-1-ish pricing, before any traffic: `db.t4g.micro` RDS (~$12-15/mo),
`t4g.small` EC2 (~$12/mo), S3/CloudFront/SQS/KMS (usage-based, a few dollars/month at
low volume). This is a guide, not a quote — check the AWS Pricing Calculator for your
actual region and usage before applying.

## Tearing down

`terraform destroy` removes everything Terraform created. The RDS instance takes a
final snapshot first (`skip_final_snapshot = false` in `rds.tf`) — delete that
snapshot separately in the RDS console once you're sure you don't need it, or it
keeps billing for storage indefinitely.
