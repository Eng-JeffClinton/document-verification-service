# Architecture

## Overview

```
                    ┌─────────────┐
   Browser  ───────▶│  Frontend   │  React + Vite, served by Nginx in prod
                    │ (React SPA) │  (CloudFront + S3 in the Terraform ref)
                    └──────┬──────┘
                           │ /api/* (proxied in dev, reverse-proxied in prod)
                    ┌──────▼──────┐
                    │   Backend   │  FastAPI
                    │  (app/...)  │
                    └──┬───┬───┬──┘
          ┌────────────┘   │   └────────────┐
   ┌──────▼─────┐   ┌──────▼──────┐  ┌───────▼────────┐
   │  Database  │   │  Document   │  │ Signing identity│
   │ SQLite/PG  │   │  storage    │  │  (demo cert /   │
   │            │   │(disk / S3)  │  │     KMS)        │
   └────────────┘   └─────────────┘  └────────────────┘
                           │
                    ┌──────▼──────┐
                    │  Blockchain │  local Hardhat node / real testnet
                    │  (best-     │  DocumentRegistry.sol
                    │   effort)   │
                    └─────────────┘
```

Every backend route lives under `/api` (see `backend/app/main.py`), so the
frontend's own client-side routes, including `/verify` and `/admin`, which
would otherwise be identical strings to API path prefixes, never collide
with the API's path space. This is load-bearing, not cosmetic. See
PROGRESS.md's Phase 10 notes for the bug it fixes: client-side navigation
never noticed the collision, but a real page load, a refresh, or scanning a
QR code did.

## Request flow: issuing a document

1. A **preparer** creates a draft (`POST /documents`) from a template, with
   data keyed by the fields the template's text elements are bound to.
2. They submit it (`POST /documents/{id}/submit`), moving it to `pending_approval`.
3. A **different** staff member approves it (`POST /documents/{id}/approve`).
   The preparer cannot approve their own work: the backend checks
   `prepared_by != current_staff.id`, and most roles that can approve
   structurally cannot also be the preparer who drafted it.
4. Whoever issues it (`POST /documents/{id}/issue`, which requires `status ==
   approved` and at least one issuance credit):
   - Renders the template and data into a PDF (`app/services/pdf_builder.py`,
     ReportLab) with a generated QR code and short code baked in.
   - Signs it (`app/services/signing.py`, PAdES via pyHanko) using the
     institution's signing identity: a self-signed demo certificate
     generated on first use in development, or an AWS KMS key in
     production (same interface; see that module's docstring).
   - Hashes the **signed** PDF, not the pre-signature bytes, so the hash
     verifiers recompute matches the file they actually have.
   - Stores it (`app/services/storage.py`: local disk in development, S3
     in production, same interface).
   - Anchors the hash on-chain (`app/services/blockchain.py`) on a
     best-effort basis. A blockchain outage degrades the result but never
     blocks issuance. The database stays the source of truth either way.
   - Records a tamper-evident audit log entry (`app/services/audit.py`).
     Each entry's hash chains from the previous one, so altering or
     deleting any row breaks every entry after it. `GET
     /admin/audit-log/verify-chain` recomputes the whole chain on demand.
   - Delivers a signed webhook to any URL the institution registered
     (`app/services/webhooks.py`, HMAC-SHA256 over the raw body).

## Request flow: public verification

No account is involved anywhere in this path. There are three entry points
(`app/api/routes/verify.py`), all converging on the same response shape:

- **QR scan**: the QR encodes a full link to the frontend's `/verify/:id`
  route with a `?code=` query parameter. The frontend calls `GET
  /verify/{id}?code=...`.
- **Short code**: `GET /verify/by-code/{code}`.
- **File check**: the browser hashes the file locally with the Web Crypto
  API (`frontend/src/lib/hashFile.js`). The file itself is never uploaded,
  only its SHA-256, then sent via `POST /verify/by-hash`.

Only `issued`, `revoked`, and `superseded` documents are ever visible through
any of these. A draft, a pending-approval document, or an approved-but-not-
yet-issued one returns exactly the same `not_found` response as a document
that never existed, so nothing about an institution's in-progress work leaks
publicly. Every successful lookup also re-validates the PDF's embedded
signature live (cryptographic intactness only, since a self-signed demo
certificate has no CA to chain to, which is expected; see
`app/services/signing.py`) and reads the current on-chain status, so a
verifier sees independent evidence beyond what the database alone reports.

## Local stand-ins for AWS services

Three services are built behind a small interface specifically so the local
implementation can be swapped for the real AWS-backed one without touching
any calling code:

| Concern | Local implementation | Production swap-in |
|---|---|---|
| Document signing | Self-signed cert per institution, generated on first issuance (`app/services/signing.py`) | AWS KMS: digest sent, signature returned, private key never leaves KMS |
| Document/PDF storage | Local disk (`app/services/storage.py`) | Amazon S3, encrypted and versioned |
| Mobile Money payments | `MockMobileMoneyProvider`, synchronous, demonstration mode (`app/services/payments.py`) | Real CamPay sandbox or live API, same two-method interface |

Blockchain anchoring (`app/services/blockchain.py`) points at a local Hardhat
node by default, the proposal's own stated fallback, and moves to a public
testnet or production chain purely by changing `BLOCKCHAIN_RPC_URL` and
`BLOCKCHAIN_PRIVATE_KEY`. No code changes are required.

## Roles and permissions

- **Preparer**: drafts documents, submits them for approval.
- **Approver**: approves or rejects documents, never their own.
- **Administrator**: everything an approver can do, plus staff management,
  payments, API keys, and webhooks, scoped to their own institution.
- **Platform admin**: approves, rejects, and suspends institutions, and reads
  the platform-wide audit log. Not attached to any institution.

Every institution-scoped endpoint checks the resource's `institution_id`
against the caller's own, so there is no way for staff at one institution to
read or act on another's data via a guessed ID.

## Integration surface

- **API keys** (`app/api/routes/integration.py`, `/api/v1/*`): external
  school systems can create draft documents with an `X-API-Key` header, with
  no staff login. They cannot approve, issue, revoke, or sign anything.
  Every document, whether API-sourced or not, goes through the same
  staff-reviewed workflow described above.
- **Webhooks**: signed HTTP callbacks on `document.issued` and
  `document.revoked`.
- **CSV bulk import**: one row per draft document, with the same validation
  as a single create.

## What is deliberately not built

Documented in PROGRESS.md as explicit scope decisions, not oversights:
verifier-organization bulk accounts, emailing documents to holders, and RFC
3161 trusted timestamps. See that file's phase-by-phase notes for the
reasoning behind each.
