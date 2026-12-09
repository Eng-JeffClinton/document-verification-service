# Document Verification Service

A cloud-based platform for issuing, QR-signing, and publicly verifying official
documents (certificates, transcripts, attestations). CEC315 Cloud Computing
group project.

## Team

| Name | Matricule | Option |
|---|---|---|
| Alongamoh Forsong Jeff (Group Leader) | CT25A420 | SWE |
| Bake Brian Chris | CT25A429 | SWE |
| Bua Hosanna Afukezeh | CT25A417 | SWE |
| Chi Faith Ewi | CT25A435 | NET |
| Santus Media Afase | CT23A144 | NET |

Submitted to Mr. Kometa Denis, Cloud Computing (CEC315).

## What this is

Institutions issue documents that carry a QR code and a short code. Each
document is hashed (SHA-256), digitally signed, and anchored on a blockchain,
so anyone can verify authenticity, tampering, or revocation without contacting
the issuer directly.

## Repo layout

- `backend/`: FastAPI REST API, business logic, PDF generation, signing, tests
- `frontend/`: React web app (public verification plus institution and admin portals)
- `contracts/`: Solidity smart contract and Hardhat project for blockchain anchoring
- `infra/terraform/`: reference Terraform for the AWS deployment, not applied (see its README)
- `docker-compose.yml`: containerized local stack (Postgres, Hardhat, Nginx-served frontend)
- `docs/`: architecture notes, setup guide, API overview
- `.github/workflows/ci.yml`: backend tests, frontend build, contract compile, Docker builds

## Status

Fully built and tested, backend through frontend. See
[`PROGRESS.md`](./PROGRESS.md) for the phase-by-phase build log, including
every bug caught along the way and how it was fixed, plus the handful of
features explicitly deferred and documented rather than forgotten.

## Local development

Start with [`docs/SETUP.md`](./docs/SETUP.md). For system design and request
flows, see [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md). For the endpoint
map, see [`docs/API.md`](./docs/API.md), or run the backend and open `/docs`
for the full interactive Swagger UI.
