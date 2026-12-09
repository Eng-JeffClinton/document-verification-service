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
- [x] SHA-256 hashing, QR + short-code generation (collision-checked against DB)
- [x] PDF generation (ReportLab) merged with template layout + document data
- [x] Local demo X.509 cert + PAdES signing (pyHanko) — per-institution, generated on first issuance
- [x] `POST /documents/{id}/issue` — approved → issued (builds PDF, signs, hashes, stores)
- [x] `GET /documents/{id}/download` — fetch the signed PDF
- [ ] RFC 3161 trusted timestamp (deferred — needs a reachable TSA; not required for PAdES-B-B)

Signing identity is a self-signed demo certificate per institution (stands in for AWS KMS —
see `app/services/signing.py`'s module docstring for the production swap path). Verified the
embedded PAdES signature cryptographically with pyHanko (`Intact: True`, `Valid: True`); the
certificate-chain check fails only because it's self-signed with no CA, which is expected —
our own verification API (Phase 6) checks against the institution's known certificate directly
rather than relying on generic PKI trust chains. Document storage (`app/services/storage.py`)
and signing (`app/services/signing.py`) are both behind small interfaces so they can be swapped
for real S3/KMS later without touching calling code.

## Phase 6 — Public verification
- [x] Verify by QR (`GET /verify/{id}?code=`), short code (`GET /verify/by-code/{code}`),
      and file hash (`POST /verify/by-hash`) — no account required
- [x] Only issued/revoked/superseded documents are ever visible publicly (drafts/pending/
      approved are invisible — matches "issuing not enabled until approved")
- [x] Live re-validation of the embedded PAdES signature on every verification (`signature_intact`)
- [x] `POST /documents/{id}/revoke` (with reason) and `POST /documents/{id}/replace` →
      `/submit` → `/approve` → `/issue` (original auto-marked superseded once the
      replacement is actually issued; stays `revoked` instead if it was revoked, but still
      links forward via `superseded_by_id`)
- [x] `POST /verify/report-suspicious` (public)
- [x] Hash-chained, tamper-evident audit log (`app/services/audit.py`) — every institution/
      staff/document lifecycle action is recorded; `GET /institutions/audit-log` (own
      institution) and `GET /admin/audit-log` + `GET /admin/audit-log/verify-chain`
      (platform admin) recompute the whole chain and report exactly where it breaks

Bug caught and fixed during testing: the chain-verification recompute used a
timezone-aware `created_at` while SQLite silently drops tzinfo on read-back, so every
entry looked "tampered" even when nothing had touched it. Fixed by normalizing to a
naive UTC isoformat before hashing in both the write and verify paths — see the
`_canonical_payload` docstring in `app/services/audit.py`. Verified by hand: wrote two
fresh entries (chain reported intact), directly edited one row's `details` in the SQLite
file to simulate an attacker (chain correctly reported broken at that entry), restored it
(intact again).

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