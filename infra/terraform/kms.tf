# Document-storage encryption key.
resource "aws_kms_key" "documents" {
  description             = "${local.name} document storage encryption"
  deletion_window_in_days = 30
  enable_key_rotation     = true
  tags                    = { Name = "${local.name}-documents" }
}

resource "aws_kms_alias" "documents" {
  name          = "alias/${local.name}-documents"
  target_key_id = aws_kms_key.documents.key_id
}

# Signing key for institution document signatures — this is the production
# swap-in for app/services/signing.py's local self-signed-certificate demo
# implementation (see that file's docstring). The backend sends a digest and
# gets a signature back; the private key material never leaves KMS.
#
# This Terraform config provisions ONE shared signing key as a starting
# point. Giving each institution its own key (closer to the proposal's
# per-institution signing identity) means creating one aws_kms_key per
# institution at runtime via the AWS SDK from the backend — not something
# Terraform should manage, since institutions are created dynamically
# through the app, not known ahead of time at infrastructure-provisioning time.
resource "aws_kms_key" "document_signing" {
  description              = "${local.name} document signing key"
  key_usage                = "SIGN_VERIFY"
  customer_master_key_spec = "RSA_2048"
  deletion_window_in_days  = 30
  tags                     = { Name = "${local.name}-document-signing" }
}

resource "aws_kms_alias" "document_signing" {
  name          = "alias/${local.name}-document-signing"
  target_key_id = aws_kms_key.document_signing.key_id
}
