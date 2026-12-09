# Build Progress

Tracks where we are against the full proposal. Updated as we go.

## Phase 1 — Environment & repo setup
- [x] Homebrew, Git, Python 3.11 (via Homebrew), Node confirmed/installed
- [x] GitHub repo created and cloned
- [x] Base folder structure (`backend/`, `frontend/`, `contracts/`, `infra/`, `docs/`)
- [x] First commit pushed

## Phase 2 — Backend skeleton
- [x] Python venv + FastAPI app skeleton
- [x] SQLite + SQLAlchemy + Alembic
- [x] Health endpoint running locally

## Phase 3 — Auth & institutions
- [x] Staff/user model, JWT + bcrypt login, TOTP 2FA
- [x] Institution registration + admin approval
- [x] Role checks (preparer/approver/administrator/platform admin)
- [x] `scripts/create_platform_admin.py` bootstraps the first platform admin

Key endpoints: `POST /auth/register-institution`, `POST /auth/login`, `GET /auth/me`,
`POST /auth/2fa/setup`, `POST /auth/2fa/confirm`, `GET /institutions/me`,
`GET /institutions` (platform admin), `POST /institutions/{id}/approve|reject|suspend`.

## Phase 4 — Templates & issuance data model
- [x] Template model (free-form JSON layout, designed by the frontend in Phase 10)
- [x] Document draft → submit → second-person approve/reject workflow
- [x] CSV bulk import (`POST /documents/bulk-import`)
- [x] Institution must be platform-approved before any document can be prepared

Key endpoints: `POST/GET /templates`, `GET/PATCH /templates/{id}`,
`POST/GET /documents`, `GET /documents/{id}`, `POST /documents/{id}/submit`,
`POST /documents/{id}/approve`, `POST /documents/{id}/reject`, `POST /documents/bulk-import`.
Note: `status=approved` means second-person-approved and ready to sign — the actual
PDF/hash/QR/signature generation that flips it to `issued` is Phase 5.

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