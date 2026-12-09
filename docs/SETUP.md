# Local Development Setup

Everything here runs natively, with no Docker required day to day. See
[`docker-compose.yml`](../docker-compose.yml) at the repo root for the
containerized, production-like alternative (Postgres instead of SQLite,
Nginx instead of Vite's dev server).

## Prerequisites

- Python 3.11+ (not the macOS system Python, which is usually 3.9)
- Node.js 20+ and npm
- SQLite (ships with macOS and most Linux distributions)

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

Check it worked: `curl http://127.0.0.1:8000/health` should return
`{"status":"ok"}`. Interactive API docs live at http://127.0.0.1:8000/docs.

Create the first platform administrator. There is no self-serve signup for
this role, since it approves institutions, so it has to already exist:

```bash
python scripts/create_platform_admin.py --name "Your Name" --email admin@yourdomain.cm --password "ChangeMe123!"
```

Avoid `.test`, `.example`, `.invalid`, `.localhost`, `.local`, and `.onion`
domains for any email. They are reserved per RFC 2606 and rejected by the
email validator, the same way a real mail server would reject them.

Run the test suite with `pytest tests/ -v` (18 tests, an isolated SQLite
database per test, blockchain disabled, so no running Hardhat node is required).

## 2. Blockchain anchoring (optional but recommended)

In a second terminal:

```bash
cd contracts
npm install
npx hardhat node
```

Leave that running, then in a third terminal, with the backend venv active:

```bash
cd backend
python scripts/deploy_contract.py
```

This deploys `DocumentRegistry.sol` to the local node and writes
`BLOCKCHAIN_CONTRACT_ADDRESS` into `backend/.env` automatically. Restart the
backend to pick up the new address (`--reload` watches source files, not the
`.env` file, so a manual restart is needed here).

**The local Hardhat chain is in-memory.** Restarting `npx hardhat node`
wipes every anchored record, so redeploy the contract afterward. If you do
not need blockchain anchoring for what you are working on, skip this whole
section. Issuance and verification both work without it. See
`app/services/blockchain.py`'s docstring for why that is a deliberate
resilience property rather than a gap.

## 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api/*` to the backend at
`127.0.0.1:8000` (see `vite.config.js`). The backend must already be
running for anything other than the pure frontend pages to work.

## 4. Trying the whole thing end to end

1. Open http://localhost:5173/register-institution and register an institution.
2. Log in as the platform admin, go to **Institutions**, and approve it.
   This grants free issuance credits automatically.
3. Log in as the institution admin. Under **Templates**, create one and open
   the designer. Add a text field bound to a data key (for example,
   `holder_name`) and a QR code placeholder, then select **Save Layout**.
4. Under **Staff**, add a preparer and an approver, or use the admin account
   for one of those roles. Just do not use the same account for both roles on
   the same document, since a second person must approve it.
5. Under **Documents**, create a draft against your template, submit it,
   approve it from a different staff account, then issue it. This signs a
   real PDF, hashes it, and anchors it if the blockchain node is running.
6. Download the PDF, or go to **Public Verify** and check it by short code,
   file hash, or by scanning the QR code on the PDF with a phone.

## Known gaps

Documented, not forgotten:

- Emailing issued documents to holders. The proposal mentions this; only
  download is implemented.
- Verifier-organization accounts for bulk and certified verification reports
  (proposal section 4.4). This is distinct from the issuance-credit payment
  flow, which is built.
- RFC 3161 trusted timestamps on signatures. PAdES-B-B is implemented;
  timestamping needs a reachable TSA and was deferred. See PROGRESS.md's
  Phase 5 notes.
