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
- [x] `contracts/contracts/DocumentRegistry.sol` — stores hash → {issuer, anchoredAt,
      revokedAt, status}; only the hash ever goes on-chain, never the document or any
      personal data
- [x] Hardhat 2.x local node (`npx hardhat node` in `contracts/`); deploy with
      `python scripts/deploy_contract.py` from `backend/` (auto-writes the deployed
      address into `backend/.env`)
- [x] `app/services/blockchain.py` (web3.py) — `anchor_document_hash`, `revoke_document_hash`,
      `get_chain_proof`, all best-effort: never raise, always return a result dict, so a
      blockchain outage can't block issuance/revocation
- [x] Wired into `/documents/{id}/issue` and `/documents/{id}/revoke`; `blockchain_proof`
      now populated in the public `/verify/*` response (live on-chain read each time)
- [x] Verified resilience by hand: stopped the Hardhat node entirely, issued a document
      anyway (succeeded, `blockchain_tx_hash: null`), verified it publicly anyway
      (`signature_intact: true`, `blockchain_proof.available: false`) — matches the
      proposal's "verification should continue from the database if the blockchain
      network is unavailable"

Setup notes:
- Installed plain Hardhat 2.x rather than the `hardhat-toolbox` default (which pulled in
  Hardhat 3 initially) — kept the JS side minimal since contract deployment and all
  interaction happens from Python via web3.py, avoiding two separate web3 library
  versions to keep in sync.
- The local Hardhat node's chain is in-memory — restarting it wipes all anchored records,
  so documents anchored before a restart will show `anchored: false` until redeployed and
  reissued. Not an issue in production against a persistent chain; just a local-dev quirk,
  worth remembering if blockchain_proof looks unexpectedly empty after restarting the node.
- Hit the same SQLite batch-mode migration issue as Phase 6 (see its notes) when adding
  the new blockchain columns, compounded by an earlier `alembic stamp` shortcut that had
  skipped actually creating the `replaces_document_id` foreign key on this dev database.
  Fixed by keeping the new migration to plain column adds (no constraint changes needed)
  and verified the *full* migration chain end-to-end against a brand-new empty database
  — confirms anyone cloning the repo fresh gets a fully correct schema, FK included.

## Phase 8 — Payments (mock Mobile Money)
- [x] `PaymentTransaction` model + `Institution.issuance_credits` balance
- [x] `MockMobileMoneyProvider` (app/services/payments.py) — demonstration mode, no real
      funds, synchronous success/failure (phone `000000000` simulates a decline, for
      exercising the failure path without a real rejected transaction)
- [x] `POST /institutions/payments/purchase-credits` (institution administrator only) and
      `GET /institutions/payments` (history/receipts — any staff)
- [x] Issuance is gated on `issuance_credits >= 1` (402 if none left) and decrements by 1
      per successful issue; institutions get `free_credits_on_institution_approval` (20)
      automatically when the platform admin approves them, so a fresh institution can
      start issuing immediately without needing a payment first
- [x] Basic QR verification stays free — no payment/credit check anywhere in `/verify/*`
- Out of scope for now (documented gap, not attempted): verifier-organization accounts for
  bulk/certified verification reports (proposal §4.4) — a separate feature from issuance
  credits; core payment plumbing here is written so it could reuse the same
  `PaymentTransaction`/provider abstraction later.

Caught during testing: the migration to add `issuance_credits` used plain `nullable=False`
with no default, which SQLite rejects when backfilling a NOT NULL column onto a table that
already has rows — fixed by adding `server_default='0'`. Also used this migration to
permanently fix the recurring `replaces_document_id` foreign-key gap from Phases 6-7 (an
idempotent check-before-create, so it's a no-op on databases that already have it).

## Phase 9 — Integration surface
- [x] API keys (`POST/GET /institutions/api-keys`, `POST /{id}/revoke`) — raw key (`dvs_...`)
      shown exactly once, stored as a bcrypt hash + short prefix for lookup
- [x] `POST /api/v1/documents` + `GET /api/v1/documents/{id}` (API-key auth, `X-API-Key`
      header) for school-system integration — deliberately narrow: external systems can
      only create drafts, never sign/issue; every document (API-sourced or not) still goes
      through the normal staff submit → second-person-approve → issue workflow
- [x] Signed webhooks (`POST/GET /institutions/webhooks`, `POST /{id}/deactivate`) —
      HMAC-SHA256 over the raw JSON body (GitHub/Stripe convention), delivered on
      `document.issued` and `document.revoked`; best-effort, synchronous, never blocks
      the triggering request
- [x] OpenAPI docs are free via FastAPI (`/docs`, `/openapi.json`) — nothing to build
- [x] CSV bulk import already covered in Phase 4

Verified by hand with a throwaway local HTTP receiver: created an API key, created a
document through it with no staff JWT at all, confirmed a wrong/revoked key gets 401,
pushed the document through staff submit/approve/issue, and recomputed the webhook's HMAC
signature independently to confirm it cryptographically matches (not just "a signature
arrived").

Bug caught and fixed: `Document.prepared_by` became nullable (API-sourced drafts have no
staff preparer) but `DocumentOut`'s Pydantic schema still required it as a non-optional
string, which crashed every document response with a 500 — including existing
staff-created documents, not just API ones. Fixed by widening the schema field to
`str | None` and adding the new `created_via_api_key_id` field alongside it.

Also refactored `_get_owned_document` / `_require_approved_institution` / `_get_owned_template`
in `app/api/routes/documents.py` to take a plain `institution_id: str` instead of a full
`StaffUser`, so the new API-key-authenticated integration routes could reuse them directly
instead of duck-typing a fake staff object.

## Phase 10 — Frontend
- [x] React + Vite app (`frontend/`), plain JS, React Router, hand-rolled CSS design system
      (no UI kit, kept light for the dev machine)
- [x] Public verification page (`/verify`) — scan QR (`html5-qrcode`), enter short code, or
      check a file (SHA-256 hashed in-browser via Web Crypto, never uploaded); QR deep-link
      route `/verify/:documentId` matches exactly what's encoded in each issued PDF's QR
- [x] Staff login (with TOTP step) and institution self-registration
- [x] Institution portal (`/app/*`): dashboard, template designer (Fabric.js canvas — add/drag/
      resize text fields bound to data keys, QR/short-code/logo/signature placeholders, save/
      load round-trips through the same coordinate space the backend's PDF renderer uses),
      documents (create draft, submit/approve/reject/issue/revoke/replace, PDF download),
      staff management, Mobile Money payments + history, API keys + webhooks
- [x] Platform-admin portal (`/admin/*`): institution approve/reject/suspend, audit log viewer
      with one-click chain-integrity verification
- [x] Verified by hand through the actual running app (backend + local Hardhat node + Vite
      dev server together), not just by reading the code — logged in, built a template,
      walked a document through its full lifecycle including blockchain anchoring, downloaded
      the signed PDF, bought mock Mobile Money credits, created an API key and a webhook,
      approved an institution as platform admin, and verified the audit chain

Two real bugs caught and fixed during this testing pass (both would have shipped silently
otherwise):
1. **Template designer duplicated every element on load.** The canvas-setup `useEffect`
   fetched the template and populated Fabric objects into a ref array with no cleanup
   between runs. This is normally invisible, but React's Strict Mode double-invokes effects
   in development specifically to catch this, and — more importantly — the same effect
   re-runs for real in production whenever a user navigates from one template straight to
   another (same route pattern, same component instance, just a changed `:templateId`) while
   the previous fetch might still be in flight. Fixed by resetting the tracking ref in the
   effect's cleanup and adding a `cancelled` guard around the async fetch callback.
2. **`/verify` and `/admin` frontend routes collided with the backend's own `/verify` and
   `/admin` API path prefixes.** Client-side navigation (React Router) never noticed, because
   it never issues a real HTTP request for the route itself — so every bit of testing done by
   clicking through the app worked fine. It broke only on an actual full page load: a direct
   URL, a refresh, or — critically — scanning a QR code with a phone camera, which opens the
   embedded verification link in a brand-new browser tab. That request hit the Vite dev proxy,
   matched the `/verify` or `/admin` prefix, and got forwarded straight to the FastAPI backend
   instead of serving the frontend at all, returning a bare `{"detail":"Not authenticated"}`
   instead of the verification page. Fixed at the root rather than patched around: every
   backend route now lives under `/api` (`app.include_router(..., prefix="/api")` in
   `backend/app/main.py` — a one-line change per router, no individual router files touched
   except `integration.py`, whose own `/api/v1` prefix became `/v1` so the final path stays
   unchanged), which frees the entire un-prefixed path space for frontend routes with no
   namespace collision possible. The frontend's `api/client.js` now prepends `/api` to every
   call in one place, and `vite.config.js`'s proxy config collapsed from six listed prefixes
   to just `/api`. Re-verified the exact failing scenario (a real full-page navigation to
   `/verify/:id?code=...` and to `/admin/audit-log`) after the fix.

## Phase 11 — Infra & docs
- [x] Automated test suite (`backend/tests/`, pytest + FastAPI's `TestClient`) — 18 tests
      covering registration/login/2FA, the full document lifecycle including credit
      enforcement and self-approval blocking, public-verification visibility rules, and
      audit-chain tamper detection. Previously **all** testing had been manual (curl +
      the real browser) — this was a genuine gap the proposal's own tech list calls out
      (pytest), now closed. Each test gets an isolated SQLite DB and storage dir via a
      `tmp_path` fixture; blockchain is disabled in tests (the app is designed to degrade
      gracefully without it — see `app/services/blockchain.py`) so the suite never depends
      on a running Hardhat node. 18/18 passing.
- [x] `backend/Dockerfile`, `frontend/Dockerfile` (multi-stage, Nginx serving the built
      SPA and reverse-proxying `/api/*`), `docker-compose.yml` at the repo root wiring in
      Postgres, a Hardhat-node container, the backend, and the frontend — a
      "production-like" local alternative to the native SQLite/Vite setup used day to day
- [x] `.github/workflows/ci.yml` — backend tests, a from-scratch migration-chain smoke
      test, frontend build, contract compile, and both Docker images, on every push/PR
- [x] `infra/terraform/` — reference AWS deployment (VPC, RDS, S3 ×3, KMS ×2, EC2, SQS,
      CloudFront, IAM, CloudWatch/CloudTrail) matching the proposal's architecture.
      **Not applied** — no AWS account/credentials exist in this environment; see its own
      README for what it does and doesn't do, cost estimates, and the apply checklist
- [x] `docs/ARCHITECTURE.md`, `docs/SETUP.md`, `docs/API.md`

Caught while writing the tests: two test fixtures used `@riverside.example` /
`@platform.test` as throwaway email domains — the exact same RFC 2606 reserved-TLD
rejection as the `.local` issue back in Phase 3 (`.test`, `.example`, `.invalid`,
`.localhost`, `.local`, `.onion` are all flagged by `email-validator`). Switched every
test fixture to `.cm` domains; documented the trap in `docs/SETUP.md` so it doesn't
resurface for whoever creates the next platform admin by hand.

Terraform note: Homebrew core dropped the `terraform` formula (HashiCorp's license
change); it now lives in `hashicorp/tap`. Installed from there to run `terraform
validate`/`fmt` locally — syntax and internal references only, no AWS calls, no
credentials involved.