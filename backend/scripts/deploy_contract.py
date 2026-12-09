"""
Deploys DocumentRegistry.sol to whatever chain BLOCKCHAIN_RPC_URL points at
(a local Hardhat node by default) and writes the resulting address into
backend/.env as BLOCKCHAIN_CONTRACT_ADDRESS.

Usage (from backend/, with the venv active, and `npx hardhat node` running
in contracts/ in another terminal):
    python scripts/deploy_contract.py
"""

import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))  # backend/ on the path

from web3 import Web3

from app.core.config import settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
ARTIFACT_PATH = REPO_ROOT / "contracts" / "artifacts" / "contracts" / "DocumentRegistry.sol" / "DocumentRegistry.json"
ENV_PATH = BACKEND_DIR / ".env"


def update_env_file(contract_address: str) -> None:
    text = ENV_PATH.read_text() if ENV_PATH.exists() else ""
    line = f"BLOCKCHAIN_CONTRACT_ADDRESS={contract_address}"
    if "BLOCKCHAIN_CONTRACT_ADDRESS=" in text:
        text = re.sub(r"BLOCKCHAIN_CONTRACT_ADDRESS=.*", line, text)
    else:
        text = text.rstrip("\n") + f"\n{line}\n"
    ENV_PATH.write_text(text)


def main():
    if not ARTIFACT_PATH.exists():
        print(f"Contract artifact not found at {ARTIFACT_PATH}. Run `npx hardhat compile` in contracts/ first.")
        sys.exit(1)

    artifact = json.loads(ARTIFACT_PATH.read_text())

    w3 = Web3(Web3.HTTPProvider(settings.blockchain_rpc_url))
    if not w3.is_connected():
        print(f"Could not reach {settings.blockchain_rpc_url}. Is `npx hardhat node` running in contracts/?")
        sys.exit(1)

    account = w3.eth.account.from_key(settings.blockchain_private_key)
    print(f"Deploying from {account.address} to {settings.blockchain_rpc_url} ...")

    Contract = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])
    tx = Contract.constructor().build_transaction(
        {
            "from": account.address,
            "nonce": w3.eth.get_transaction_count(account.address),
            "chainId": w3.eth.chain_id,
        }
    )
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    print(f"Deployed at {receipt.contractAddress} (block {receipt.blockNumber})")
    update_env_file(receipt.contractAddress)
    print(f"Wrote BLOCKCHAIN_CONTRACT_ADDRESS to {ENV_PATH}")


if __name__ == "__main__":
    main()
