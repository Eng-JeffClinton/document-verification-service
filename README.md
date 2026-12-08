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
- `backend/` — FastAPI REST API, business logic, PDF generation & signing
- `frontend/` — React web app (public verification + institution/admin portals)
- `contracts/` — Solidity smart contract + Hardhat project for blockchain anchoring
- `infra/` — docker-compose for local dev, Terraform reference for AWS deployment
- `docs/` — architecture notes, setup guide, API overview

## Status
See [`PROGRESS.md`](./PROGRESS.md) for what's built and what's next.

## Local development
See [`docs/SETUP.md`](./docs/SETUP.md) (added once the backend skeleton exists).