# Local Development Setup

Everything here runs natively (no Docker required day-to-day) — see
[`docker-compose.yml`](../docker-compose.yml) at the repo root for the
containerized "production-like" alternative (Postgres instead of SQLite,
Nginx instead of Vite's dev server).

## Prerequisites

- Python 3.11+ (not the macOS system Python, which is usually 3.9)
- Node.js 20+ and npm
- SQLite (ships with macOS/most Linux distros)

## 1. Backend

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Check it worked: `curl http://127.0.0.1:8000/health` → `{"status":"ok"}`.
Interactive API docs: http://127.0.0.1:8000/docs.

Create the first platform administrator (there's no self-serve signup for
this role — it approves institutions, so it has to already exist):

```bash
python scripts/create_platform_admin.py --name "Your Name" --email admin@yourdomain.cm --password "ChangeMe123!"
```

(Avoid `.test`, `.example`, `.invalid`, `.localhost`, `.local`, and `.onion`
domains for any email — they're reserved per RFC 2606 and rejected by the
email validator, same as a real mail server would.)

Run the test suite: `pytest tests/ -v` (18 tests, isolated SQLite DB per test,
blockchain disabled — no running Hardhat node required).

## 2. Blockchain anchoring (optional but recommended)

In a second terminal:

```bash
cd contracts
npm install
npx hardhat node
```

Leave that running, then in a third terminal (backend venv active):

```bash
cd backend
python scripts/deploy_contract.py
```

This deploys `DocumentRegistry.sol` to the local node and writes
`BLOCKCHAIN_CONTRACT_ADDRESS` into `backend/.env` automatically. Restart the
backend (or let `--reload` pick up the `.env` change — it won't; restart it)
to pick up the new address.

**The local Hardhat chain is in-memory.** Restarting `npx hardhat node`
wipes every anchored record; redeploy the contract afterward. If you don't
need blockchain anchoring for what you're working on, skip this whole
section — issuance and verification both work without it (see
`app/services/blockchain.py`'s docstring on why that's a deliberate
resilience property, not a gap).

## 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api/*` to the backend at
`127.0.0.1:8000` (see `vite.config.js`) — the backend must already be
running for anything other than the pure-frontend pages to work.

## 4. Trying the whole thing end-to-end

1. http://localhost:5173/register-institution — register an institution.
2. Log in as the platform admin, go to **Institutions**, approve it (grants
   free issuance credits automatically).
3. Log in as the institution admin. Under **Templates**, create one and open
   the designer — add a text field bound to a data key (e.g. `holder_name`)
   and a QR code placeholder, then **Save Layout**.
4. Under **Staff**, add a preparer and an approver (or use the admin account
   for one role — just not both roles on the same document, since a second
   person must approve).
5. Under **Documents**, create a draft against your template, submit it,
   approve it (as a different staff account), then issue it. This signs a
   real PDF, hashes it, and (if the blockchain node is running) anchors it.
6. Download the PDF, or go to **Public Verify** and check it by short code,
   file hash, or by scanning the QR code on the PDF with a phone.

## Known gaps (documented, not attempted)

- Emailing issued documents to holders (the proposal mentions this; only
  download is implemented).
- Verifier-organization accounts for bulk/certified verification reports
  (proposal §4.4) — distinct from the issuance-credit payment flow that *is*
  built.
- RFC 3161 trusted timestamps on signatures (PAdES-B-B is implemented;
  timestamping needs a reachable TSA, deferred — see PROGRESS.md Phase 5).
