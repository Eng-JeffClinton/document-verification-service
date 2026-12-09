# Build Progress

Tracks where we are against the full proposal. Updated as we go.

## Phase 1: Environment and repo setup
- [x] Homebrew, Git, Python 3.11 (via Homebrew), Node confirmed/installed
- [x] GitHub repo created and cloned
- [x] Base folder structure (`backend/`, `frontend/`, `contracts/`, `infra/`, `docs/`)
- [x] First commit pushed

## Phase 2: Backend skeleton
- [x] Python venv + FastAPI app skeleton
- [x] SQLite + SQLAlchemy + Alembic
- [x] Health endpoint running locally

## Phase 3: Auth and institutions
- [x] Staff/user model, JWT + bcrypt login, TOTP 2FA
- [x] Institution registration + admin approval
- [x] Role checks (preparer/approver/administrator/platform admin)
- [x] `scripts/create_platform_admin.py` bootstraps the first platform admin

Key endpoints: `POST /auth/register-institution`, `POST /auth/login`, `GET /auth/me`,
`POST /auth/2fa/setup`, `POST /auth/2fa/confirm`, `GET /institutions/me`,
`GET /institutions` (platform admin), `POST /institutions/{id}/approve|reject|suspend`.

## Phase 4: Templates and issuance data model
- [x] Template model (free-form JSON layout, designed by the frontend in Phase 10)
- [x] Document draft, submit, then second-person approve/reject workflow
- [x] CSV bulk import (`POST /documents/bulk-import`)
- [x] Institution must be platform-approved before any document can be prepared

Key endpoints: `POST/GET /templates`, `GET/PATCH /templates/{id}`,
`POST/GET /documents`, `GET /documents/{id}`, `POST /documents/{id}/submit`,
`POST /documents/{id}/approve`, `POST /documents/{id}/reject`, `POST /documents/bulk-import`.
Note: `status=approved` means second-person-approved and ready to sign. The actual
PDF/hash/QR/signature generation that flips it to `issued` belongs to Phase 5.

## Phase 5: Crypto core
- [x] SHA-256 hashing, QR and short-code generation (collision-checked against the database)
- [x] PDF generation (ReportLab) merged with template layout and document data
- [x] Local demo X.509 cert and PAdES signing (pyHanko), per institution, generated on first issuance
- [x] `POST /documents/{id}/issue`: approved to issued (builds the PDF, signs, hashes, stores it)
- [x] `GET /documents/{id}/download`: fetch the signed PDF
- [ ] RFC 3161 trusted timestamp (deferred, needs a reachable TSA; not required for PAdES-B-B)

Signing identity is a self-signed demo certificate per institution, standing in for AWS KMS.
See `app/services/signing.py`'s module docstring for the production swap path. Verified the
embedded PAdES signature cryptographically with pyHanko (`Intact: True`, `Valid: True`). The
certificate-chain check fails only because it is self-signed with no CA, which is expected,
since our own verification API (Phase 6) checks against the institution's known certificate
directly rather than relying on generic PKI trust chains. Document storage
(`app/services/storage.py`) and signing (`app/services/signing.py`) both sit behind small
interfaces so they can be swapped for real S3/KMS later without touching calling code.

## Phase 6: Public verification
- [x] Verify by QR (`GET /verify/{id}?code=`), short code (`GET /verify/by-code/{code}`),
      and file hash (`POST /verify/by-hash`), none of which require an account
- [x] Only issued, revoked, or superseded documents are ever visible publicly (drafts,
      pending, and approved-but-unissued documents stay invisible until approval, matching
      "issuing not enabled until approved")
- [x] Live re-validation of the embedded PAdES signature on every verification (`signature_intact`)
- [x] `POST /documents/{id}/revoke` (with reason) and `POST /documents/{id}/replace`, which
      flows through `/submit`, `/approve`, `/issue` again (the original is auto-marked
      superseded once the replacement is actually issued; it stays `revoked` instead if it
      was already revoked, but still links forward via `superseded_by_id`)
- [x] `POST /verify/report-suspicious` (public)
- [x] Hash-chained, tamper-evident audit log (`app/services/audit.py`). Every institution,
      staff, and document lifecycle action is recorded. `GET /institutions/audit-log` (own
      institution) and `GET /admin/audit-log` plus `GET /admin/audit-log/verify-chain`
      (platform admin) recompute the whole chain and report exactly where it breaks.

Bug caught and fixed during testing: the chain-verification recompute used a
timezone-aware `created_at` while SQLite silently drops tzinfo on read-back, so every
entry looked tampered even when nothing had touched it. Fixed by normalizing to a
naive UTC isoformat before hashing in both the write and verify paths. See the
`_canonical_payload` docstring in `app/services/audit.py`. Verified by hand: wrote two
fresh entries (chain reported intact), directly edited one row's `details` in the SQLite
file to simulate an attacker (chain correctly reported broken at that entry), then
restored it (intact again).

## Phase 7: Blockchain anchoring
- [x] `contracts/contracts/DocumentRegistry.sol` stores hash to {issuer, anchoredAt,
      revokedAt, status}. Only the hash ever goes on-chain, never the document or any
      personal data.
- [x] Hardhat 2.x local node (`npx hardhat node` in `contracts/`); deploy with
      `python scripts/deploy_contract.py` from `backend/` (auto-writes the deployed
      address into `backend/.env`)
- [x] `app/services/blockchain.py` (web3.py): `anchor_document_hash`, `revoke_document_hash`,
      `get_chain_proof`, all best-effort. None of them raise; each always returns a result
      dict, so a blockchain outage cannot block issuance or revocation.
- [x] Wired into `/documents/{id}/issue` and `/documents/{id}/revoke`. `blockchain_proof`
      is now populated in the public `/verify/*` response with a live on-chain read each time.
- [x] Verified resilience by hand: stopped the Hardhat node entirely, issued a document
      anyway (succeeded, `blockchain_tx_hash: null`), and verified it publicly anyway
      (`signature_intact: true`, `blockchain_proof.available: false`). This matches the
      proposal's requirement that verification continue from the database if the blockchain
      network is unavailable.

Setup notes:
- Installed plain Hardhat 2.x rather than the `hardhat-toolbox` default, which pulled in
  Hardhat 3 initially. Kept the JS side minimal since contract deployment and all
  interaction happens from Python via web3.py, avoiding two separate web3 library
  versions to keep in sync.
- The local Hardhat node's chain is in-memory, so restarting it wipes all anchored records.
  Documents anchored before a restart will show `anchored: false` until redeployed and
  reissued. This is not an issue in production against a persistent chain. It is just a
  local-dev quirk worth remembering if `blockchain_proof` looks unexpectedly empty after
  restarting the node.
- Hit the same SQLite batch-mode migration issue as Phase 6 (see its notes) when adding
  the new blockchain columns, compounded by an earlier `alembic stamp` shortcut that had
  skipped actually creating the `replaces_document_id` foreign key on this dev database.
  Fixed by keeping the new migration to plain column adds (no constraint changes needed)
  and verified the full migration chain end-to-end against a brand-new empty database.
  This confirms anyone cloning the repo fresh gets a fully correct schema, foreign key included.

## Phase 8: Payments (mock Mobile Money)
- [x] `PaymentTransaction` model plus an `Institution.issuance_credits` balance
- [x] `MockMobileMoneyProvider` (app/services/payments.py): demonstration mode, no real
      funds, synchronous success or failure (phone number `000000000` simulates a decline,
      for exercising the failure path without a real rejected transaction)
- [x] `POST /institutions/payments/purchase-credits` (institution administrator only) and
      `GET /institutions/payments` (history and receipts, any staff)
- [x] Issuance is gated on `issuance_credits >= 1` (402 if none left) and decrements by 1
      per successful issue. Institutions get `free_credits_on_institution_approval` (20)
      automatically when the platform admin approves them, so a fresh institution can
      start issuing immediately without needing a payment first.
- [x] Basic QR verification stays free. There is no payment or credit check anywhere in `/verify/*`.
- Out of scope for now (documented gap, not attempted): verifier-organization accounts for
  bulk and certified verification reports (proposal section 4.4), a separate feature from
  issuance credits. The core payment plumbing here is written so it could reuse the same
  `PaymentTransaction`/provider abstraction later.

Caught during testing: the migration to add `issuance_credits` used plain `nullable=False`
with no default, which SQLite rejects when backfilling a NOT NULL column onto a table that
already has rows. Fixed by adding `server_default='0'`. This migration was also used to
permanently fix the recurring `replaces_document_id` foreign-key gap from Phases 6 and 7
(an idempotent check-before-create, so it is a no-op on databases that already have it).

## Phase 9: Integration surface
- [x] API keys (`POST/GET /institutions/api-keys`, `POST /{id}/revoke`). The raw key
      (`dvs_...`) is shown exactly once and stored as a bcrypt hash plus a short prefix for lookup.
- [x] `POST /api/v1/documents` and `GET /api/v1/documents/{id}` (API-key auth, `X-API-Key`
      header) for school-system integration. Deliberately narrow: external systems can
      only create drafts, never sign or issue. Every document, whether API-sourced or not,
      still goes through the normal staff submit, second-person-approve, then issue workflow.
- [x] Signed webhooks (`POST/GET /institutions/webhooks`, `POST /{id}/deactivate`), using
      HMAC-SHA256 over the raw JSON body (the GitHub/Stripe convention), delivered on
      `document.issued` and `document.revoked`. Best-effort and synchronous; never blocks
      the triggering request.
- [x] OpenAPI docs are free via FastAPI (`/docs`, `/openapi.json`); nothing to build.
- [x] CSV bulk import was already covered in Phase 4.

Verified by hand with a throwaway local HTTP receiver: created an API key, created a
document through it with no staff JWT at all, confirmed a wrong or revoked key gets a 401,
pushed the document through staff submit/approve/issue, and recomputed the webhook's HMAC
signature independently to confirm it cryptographically matches, not just that a signature arrived.

Bug caught and fixed: `Document.prepared_by` became nullable (API-sourced drafts have no
staff preparer), but `DocumentOut`'s Pydantic schema still required it as a non-optional
string, which crashed every document response with a 500, including existing
staff-created documents, not just API ones. Fixed by widening the schema field to
`str | None` and adding the new `created_via_api_key_id` field alongside it.

Also refactored `_get_owned_document`, `_require_approved_institution`, and
`_get_owned_template` in `app/api/routes/documents.py` to take a plain `institution_id: str`
instead of a full `StaffUser`, so the new API-key-authenticated integration routes could
reuse them directly instead of duck-typing a fake staff object.

## Phase 10: Frontend
- [x] React + Vite app (`frontend/`), plain JS, React Router, hand-rolled CSS design system
      (no UI kit, kept light for the dev machine)
- [x] Public verification page (`/verify`): scan a QR code (`html5-qrcode`), enter a short
      code, or check a file (SHA-256 hashed in-browser via Web Crypto, never uploaded). The
      QR deep-link route `/verify/:documentId` matches exactly what is encoded in each
      issued PDF's QR code.
- [x] Staff login (with a TOTP step) and institution self-registration
- [x] Institution portal (`/app/*`): dashboard, a template designer (Fabric.js canvas to
      add, drag, and resize text fields bound to data keys, plus QR/short-code/logo/
      signature placeholders; save and load round-trip through the same coordinate space
      the backend's PDF renderer uses), documents (create draft, submit, approve, reject,
      issue, revoke, replace, download the PDF), staff management, Mobile Money payments
      and history, API keys and webhooks
- [x] Platform-admin portal (`/admin/*`): institution approve/reject/suspend, an audit log
      viewer with one-click chain-integrity verification
- [x] Verified by hand through the actual running app (backend, local Hardhat node, and
      Vite dev server together), not just by reading the code. Logged in, built a template,
      walked a document through its full lifecycle including blockchain anchoring,
      downloaded the signed PDF, bought mock Mobile Money credits, created an API key and a
      webhook, approved an institution as platform admin, and verified the audit chain.

Two real bugs caught and fixed during this testing pass, both of which would have shipped
silently otherwise:

1. **Template designer duplicated every element on load.** The canvas-setup `useEffect`
   fetched the template and populated Fabric objects into a ref array with no cleanup
   between runs. This is normally invisible, but React's Strict Mode double-invokes
   effects in development specifically to catch this kind of bug, and more importantly,
   the same effect re-runs for real in production whenever a user navigates from one
   template straight to another (same route pattern, same component instance, just a
   changed `:templateId`) while the previous fetch might still be in flight. Fixed by
   resetting the tracking ref in the effect's cleanup and adding a `cancelled` guard
   around the async fetch callback.
2. **`/verify` and `/admin` frontend routes collided with the backend's own `/verify` and
   `/admin` API path prefixes.** Client-side navigation through React Router never
   noticed, because it never issues a real HTTP request for the route itself, so every
   bit of testing done by clicking through the app worked fine. It broke only on an
   actual full page load: a direct URL, a refresh, or, critically, scanning a QR code
   with a phone camera, which opens the embedded verification link in a brand-new
   browser tab. That request hit the Vite dev proxy, matched the `/verify` or `/admin`
   prefix, and got forwarded straight to the FastAPI backend instead of serving the
   frontend at all, returning a bare `{"detail":"Not authenticated"}` instead of the
   verification page. Fixed at the root rather than patched around: every backend route
   now lives under `/api` (`app.include_router(..., prefix="/api")` in
   `backend/app/main.py`, a one-line change per router, with no individual router files
   touched except `integration.py`, whose own `/api/v1` prefix became `/v1` so the final
   path stays unchanged). This frees the entire un-prefixed path space for frontend
   routes with no namespace collision possible. The frontend's `api/client.js` now
   prepends `/api` to every call in one place, and `vite.config.js`'s proxy config
   collapsed from six listed prefixes to just `/api`. Re-verified the exact failing
   scenario, a real full-page navigation to `/verify/:id?code=...` and to
   `/admin/audit-log`, after the fix.

## Phase 11: Infrastructure and docs
- [x] Automated test suite (`backend/tests/`, pytest plus FastAPI's `TestClient`): 18 tests
      covering registration, login, 2FA, the full document lifecycle including credit
      enforcement and self-approval blocking, public-verification visibility rules, and
      audit-chain tamper detection. Previously all testing had been manual (curl and the
      real browser); this closed a genuine gap the proposal's own tech list calls out
      (pytest). Each test gets an isolated SQLite database and storage directory via a
      `tmp_path` fixture. Blockchain is disabled in tests, since the app is designed to
      degrade gracefully without it (see `app/services/blockchain.py`), so the suite never
      depends on a running Hardhat node. 18 of 18 passing.
- [x] `backend/Dockerfile`, `frontend/Dockerfile` (multi-stage, Nginx serving the built
      SPA and reverse-proxying `/api/*`), and `docker-compose.yml` at the repo root wiring
      in Postgres, a Hardhat-node container, the backend, and the frontend: a
      production-like local alternative to the native SQLite/Vite setup used day to day.
- [x] `.github/workflows/ci.yml`: backend tests, a from-scratch migration-chain smoke
      test, frontend build, contract compile, and both Docker images, on every push and pull request.
- [x] `infra/terraform/`: reference AWS deployment (VPC, RDS, three S3 buckets, two KMS
      keys, EC2, SQS, CloudFront, IAM, CloudWatch/CloudTrail) matching the proposal's
      architecture. Not applied, since no AWS account or credentials exist in this
      environment. See its own README for what it does and does not do, cost estimates,
      and the apply checklist.
- [x] `docs/ARCHITECTURE.md`, `docs/SETUP.md`, `docs/API.md`

Caught while writing the tests: two test fixtures used `@riverside.example` and
`@platform.test` as throwaway email domains, the exact same RFC 2606 reserved-TLD
rejection as the `.local` issue back in Phase 3 (`.test`, `.example`, `.invalid`,
`.localhost`, `.local`, and `.onion` are all flagged by `email-validator`). Switched every
test fixture to `.cm` domains and documented the trap in `docs/SETUP.md` so it does not
resurface for whoever creates the next platform admin by hand.

Terraform note: Homebrew core dropped the `terraform` formula after HashiCorp's license
change; it now lives in `hashicorp/tap`. Installed it from there to run `terraform
validate` and `terraform fmt` locally: syntax and internal references only, with no AWS
calls and no credentials involved.

## Phase 12: Design and copy polish

A pass over every page and every piece of writing in the project: a more deliberate
visual design closer to established products, and a consistent, plain writing style
throughout the code comments and documentation.

- [x] Rebuilt the frontend design system (`frontend/src/index.css`): a neutral palette
      with a single indigo accent, a tighter type scale, consistent spacing, and
      restrained shadows and borders.
- [x] Replaced the single top-navigation layout with two purpose-built shells: a simple
      top bar for public pages (`PublicLayout.jsx`) and a left sidebar for the
      authenticated institution and platform-admin portals (`AppLayout.jsx`), grouped by
      section. This also fixed a real layout bug: the old top navigation wrapped onto a
      second line once a platform-admin or institution-admin account had enough links to
      show, pushing the brand mark out of place.
- [x] Added a small inline SVG brand mark (`Brand.jsx`) used consistently across both
      layouts instead of repeating the full product name in the chrome.
- [x] Swept every file in the repository (frontend copy, backend comments, migration
      files, Terraform comments, and every Markdown document) for em dashes and rewrote
      each instance as a complete sentence, a comma, or a colon instead.

Verified by hand in the running app after the layout change: logged in as both an
institution administrator and the platform admin, confirmed the sidebar renders correctly
with the right section for each role, and confirmed the Template Designer, Documents, and
Payments pages all pick up the new design system correctly.

## Phase 13: Responsiveness and final review

- [x] The left sidebar now collapses into a slide-out drawer below 768px wide, opened by
      a hamburger button in a small top bar and closed by its own button, the backdrop,
      or navigating to a new page. Checked at common phone and tablet widths and at a
      real desktop width (1280px) to confirm both modes render correctly.
- [x] Tables now scroll inside their own card on a narrow screen instead of ever pushing
      the whole page into horizontal scroll (`overflow-x: auto` on `.card`).
- [x] Reduced page and header padding below 640px/480px so content has more usable width
      on a phone screen.
- [x] Reviewed every document for stale references to renamed or removed files and for
      wording that read as a conversation about the project rather than notes about it.
