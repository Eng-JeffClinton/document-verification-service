# Build Progress

Tracks where we are against the full proposal. Updated as we go.

## Phase 1 — Environment & repo setup
- [x] Homebrew, Git, Python 3.11 (via Homebrew), Node confirmed/installed
- [x] GitHub repo created and cloned
- [x] Base folder structure (`backend/`, `frontend/`, `contracts/`, `infra/`, `docs/`)
- [ ] First commit pushed

## Phase 2 — Backend skeleton
- [ ] Python venv + FastAPI app skeleton
- [ ] SQLite + SQLAlchemy + Alembic
- [ ] Health endpoint running locally

## Phase 3 — Auth & institutions
- [ ] Staff/user model, JWT + bcrypt login, TOTP 2FA
- [ ] Institution registration + admin approval
- [ ] Role checks (preparer/approver/administrator/platform admin)

## Phase 4 — Templates & issuance data model
- [ ] Template model (field layout)
- [ ] Document draft → approve → issue workflow
- [ ] CSV/Excel bulk import

## Phase 5 — Crypto core
- [ ] SHA-256 hashing, QR + short-code generation
- [ ] PDF generation (ReportLab) merged with template
- [ ] Local demo X.509 cert + PAdES signing (pyHanko), trusted timestamp

## Phase 6 — Public verification
- [ ] Verify by QR / short code / file hash
- [ ] Revoke / replace workflow
- [ ] Hash-chained audit log

## Phase 7 — Blockchain anchoring
- [ ] Solidity `DocumentRegistry` contract + Hardhat local node
- [ ] web3.py anchoring worker

## Phase 8 — Payments (mock CamPay)
- [ ] Issuance credits, premium verification flag, receipts/history

## Phase 9 — Integration surface
- [ ] API keys, signed webhooks, OpenAPI docs

## Phase 10 — Frontend
- [ ] Public verification page
- [ ] Institution portal (login, template designer, issuance, staff, payments)
- [ ] Platform-admin portal

## Phase 11 — Infra & docs
- [ ] docker-compose for local dev
- [ ] GitHub Actions CI
- [ ] Terraform reference for AWS
- [ ] ARCHITECTURE.md / SETUP.md / API.md