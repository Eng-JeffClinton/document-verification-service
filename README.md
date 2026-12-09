# Document Verification Service

A cloud-based platform for issuing, QR-signing, and publicly verifying official
documents (certificates, transcripts, attestations) — CEC315 Cloud Computing
group project.

## Team
- ALONGAMOH FORSONG JEFF (Group Leader) — CT25A420 — SWE
- BAKE BRIAN CHRIS — CT25A429 — SWE
- BUA HOSANNA AFUKEZEH — CT25A417 — SWE
- CHI FAITH EWI — CT25A435 — NET
- SANTUS MEDIA AFASE — CT23A144 — NET

Submitted to: Mr. Kometa Denis — Cloud Computing (CEC315)

## What this is
Institutions issue documents that carry a QR code and short code. Each
document is hashed (SHA-256), digitally signed, and anchored on a blockchain
so anyone can verify authenticity, tampering, or revocation without contacting
the issuer directly.

## Repo layout
- `backend/` — FastAPI REST API, business logic, PDF generation, signing, tests
- `frontend/` — React web app (public verification + institution/admin portals)
- `contracts/` — Solidity smart contract + Hardhat project for blockchain anchoring
- `infra/terraform/` — reference Terraform for the AWS deployment (not applied — see its README)
- `docker-compose.yml` — containerized local stack (Postgres + Hardhat + Nginx-served frontend)
- `docs/` — architecture notes, setup guide, API overview
- `.github/workflows/ci.yml` — backend tests, frontend build, contract compile, Docker builds

## Status
**Fully built and tested**, backend through frontend. See
[`PROGRESS.md`](./PROGRESS.md) for the phase-by-phase build log, including
every bug caught along the way and how it was fixed, plus the handful of
features explicitly deferred (documented, not forgotten).

## Local development
Start here: [`docs/SETUP.md`](./docs/SETUP.md). System design and request
flows: [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md). Endpoint map:
[`docs/API.md`](./docs/API.md) (or just run the backend and open `/docs` for
the full interactive Swagger UI).