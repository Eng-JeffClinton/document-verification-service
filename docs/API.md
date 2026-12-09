# API Reference

Full interactive docs (every endpoint, request/response schemas, try-it-out):
**http://127.0.0.1:8000/docs** when the backend is running locally, or
`/openapi.json` for the raw spec. This file is a map of what's there, not a
duplicate of it.

Every endpoint lives under `/api`, except the plain `/health` and `/` checks.
Staff endpoints take a `Bearer` JWT (`Authorization: Bearer <token>`,
obtained from `/api/auth/login`); the integration endpoints take an
`X-API-Key` header instead; the `/api/verify/*` endpoints take neither.

| Group | Base path | Auth | Covers |
|---|---|---|---|
| Auth | `/api/auth` | mixed | register institution + admin, login, `/me`, TOTP setup/confirm |
| Institutions | `/api/institutions` | staff JWT | own institution (`/me`), platform admin: list/approve/reject/suspend |
| Staff | `/api/institutions/staff` | staff JWT | list, create (preparer/approver/administrator), deactivate |
| Templates | `/api/templates` | staff JWT | CRUD on the designer layout |
| Documents | `/api/documents` | staff JWT | create, list, get, submit, approve, reject, issue, revoke, replace, download, bulk-import |
| Public verification | `/api/verify` | none | by QR (`/verify/{id}?code=`), by short code, by file hash, report-suspicious |
| Payments | `/api/institutions/payments` | staff JWT | purchase issuance credits (Mobile Money, demo mode), history |
| API keys | `/api/institutions/api-keys` | staff JWT | create (raw key shown once), list, revoke |
| Webhooks | `/api/institutions/webhooks` | staff JWT | create (secret shown once), list, deactivate |
| Integration | `/api/v1` | `X-API-Key` | create/get draft documents from an external school system |
| Audit log | `/api/institutions/audit-log`, `/api/admin/audit-log` | staff JWT / platform admin | own-institution log; platform-wide log + chain-integrity check |

## Public verification response shape

Every `/api/verify/*` endpoint returns the same shape regardless of which
method was used to look the document up:

```json
{
  "result": "valid",
  "document_id": "...",
  "institution_name": "...",
  "document_type": "...",
  "holder_data": { "holder_name": "...", "...": "..." },
  "short_code": "...",
  "sha256_hash": "...",
  "issued_at": "...",
  "revoked_at": null,
  "revoke_reason": null,
  "superseded_by_id": null,
  "signature_intact": true,
  "blockchain_proof": {
    "available": true,
    "anchored": true,
    "issuer_address": "0x...",
    "anchored_at": 1234567890,
    "revoked": false,
    "revoked_at": null,
    "error": null
  }
}
```

`result` is one of `valid`, `revoked`, `superseded`, or `not_found`. A
draft, pending, or approved-but-unissued document always returns
`not_found`, identical to a document that never existed.

## Webhook payloads

A `POST` to the registered URL, with `Content-Type: application/json`, signed
with `X-Signature-256: sha256=<hex>`. This is an HMAC-SHA256 over the exact
raw request body, using the secret shown once at webhook creation:

```json
{ "event": "document.issued", "data": { "document_id": "...", "short_code": "...", "sha256_hash": "...", "status": "issued", "issued_at": "..." } }
```

```json
{ "event": "document.revoked", "data": { "document_id": "...", "reason": "...", "revoked_at": "..." } }
```

Verify it the same way GitHub and Stripe webhooks are verified: recompute the
HMAC over the raw bytes you received and compare it to the header. Do not
trust the payload until the signature matches.
