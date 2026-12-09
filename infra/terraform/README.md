# AWS Deployment (Reference, Not Applied)

This is the production deployment path described in the proposal's
architecture section: EC2, RDS, S3, and KMS as the core, with CloudFront,
SQS, IAM, CloudWatch, and CloudTrail supporting it. **Nobody has run
`terraform apply` against this.** It was written and checked with `terraform
validate` for syntax and internal consistency only, since this project has
no AWS account or credentials available. Review it carefully, understand
what each resource costs, and only apply it against an AWS account you control.

## What this provisions

- A VPC with public subnets (EC2 and CloudFront-facing) and private subnets (RDS only)
- RDS PostgreSQL, encrypted and not publicly accessible
- Two S3 buckets: the frontend static build, and encrypted/versioned issued-document storage
- KMS: one key encrypting document storage, and one `SIGN_VERIFY` key as the starting point
  for production document signing (see the comment on per-institution keys in `kms.tf`)
- An EC2 instance (Graviton/ARM, with Docker pre-installed via user data) for the backend
- An SQS queue and dead-letter queue for background jobs (blockchain anchoring and
  webhooks currently run synchronously, inline in the app; see those services' docstrings)
- A CloudFront distribution that serves the frontend from S3 and forwards `/api/*` to the backend
- A CloudWatch log group and a CloudTrail trail (AWS API-level audit, distinct from and
  complementary to the app's own hash-chained audit log)
- An IAM role scoped to exactly what the backend needs, with no wildcard resources and no
  `AdministratorAccess`

## What this does not do

- **Deploy the application.** The EC2 instance has Docker installed and nothing else.
  Getting the backend image onto it (build in CI, push to ECR, pull and run on the
  instance via SSM Run Command or similar) is a separate step, deliberately left out of
  Terraform. Baking a specific release into infrastructure code would mean re-applying
  Terraform for every deploy, which is the wrong tool for that job.
- **Upload the frontend build.** Run `npm run build` in `frontend/`, sync
  `frontend/dist/` to the `frontend_bucket_name` output, then invalidate the
  CloudFront distribution.
- **Attach a custom domain or a real TLS certificate.** This ships with CloudFront's
  default certificate. Attach a domain through Route 53 and a Certificate Manager
  certificate, both listed as optional in the proposal, when ready.
- **Provision per-institution signing keys.** One shared KMS signing key is provisioned
  as a starting point. See `kms.tf` for why per-institution keys belong in the
  application layer, created dynamically through the AWS SDK when an institution is
  approved, rather than in this static Terraform config.
- **Provide legal or compliance sign-off.** The proposal explicitly notes that Cameroon's
  electronic-signature and data-protection requirements need confirming with ANTIC or a
  legal adviser before any of this touches real documents.

## Before you apply anything

1. Install Terraform and configure AWS credentials (`aws configure`) for an account
   whose billing you understand.
2. Copy `terraform.tfvars.example` to `terraform.tfvars` and fill in your own values, or
   better, export `TF_VAR_db_password` and `TF_VAR_app_secret_key` as environment
   variables instead of writing secrets to a file at all.
3. Run `terraform init`.
4. Run `terraform plan` and read the full plan. Confirm the resource list and estimated
   changes match your expectations before going further.
5. Only then run `terraform apply`.

## Estimated running cost

Rough, US-East-1-style pricing, before any traffic: a `db.t4g.micro` RDS instance costs
roughly 12 to 15 dollars a month, a `t4g.small` EC2 instance roughly 12 dollars a month,
and S3, CloudFront, SQS, and KMS are usage-based, typically a few dollars a month at low
volume. This is a guide, not a quote. Check the AWS Pricing Calculator for your actual
region and usage before applying.

## Tearing down

`terraform destroy` removes everything Terraform created. The RDS instance takes a
final snapshot first (`skip_final_snapshot = false` in `rds.tf`). Delete that snapshot
separately in the RDS console once you are sure you do not need it, since it keeps
billing for storage indefinitely otherwise.
