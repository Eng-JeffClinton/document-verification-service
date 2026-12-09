"""
Blockchain anchoring via the DocumentRegistry smart contract (see
../../contracts/contracts/DocumentRegistry.sol). Only a document's SHA-256
hash ever goes on-chain — never the document or any personal data.

This is deliberately best-effort: per the proposal, "verification should
continue from the database if the blockchain network is unavailable" — so
every public function here returns a clear failure result instead of raising,
and callers (the issue/revoke endpoints) must not let a blockchain hiccup
block the core workflow.
"""

import json
import logging
from pathlib import Path
from typing import TypedDict

from web3 import Web3

from app.core.config import settings

logger = logging.getLogger(__name__)

_ARTIFACT_PATH = (
    Path(__file__).resolve().parents[3]
    / "contracts"
    / "artifacts"
    / "contracts"
    / "DocumentRegistry.sol"
    / "DocumentRegistry.json"
)

_STATUS_NAMES = {0: "unknown", 1: "anchored", 2: "revoked"}


class ChainActionResult(TypedDict):
    success: bool
    tx_hash: str | None
    block_number: int | None
    error: str | None


class ChainProof(TypedDict):
    available: bool
    anchored: bool
    issuer_address: str | None
    anchored_at: int | None
    revoked: bool
    revoked_at: int | None
    error: str | None


def _load_abi() -> list:
    with open(_ARTIFACT_PATH) as f:
        return json.load(f)["abi"]


def _hash_to_bytes32(sha256_hex: str) -> bytes:
    return bytes.fromhex(sha256_hex)


def _get_contract():
    if not settings.blockchain_contract_address:
        raise RuntimeError("BLOCKCHAIN_CONTRACT_ADDRESS is not configured — run scripts/deploy_contract.py")

    w3 = Web3(Web3.HTTPProvider(settings.blockchain_rpc_url))
    if not w3.is_connected():
        raise RuntimeError(f"Could not reach blockchain RPC at {settings.blockchain_rpc_url}")

    contract = w3.eth.contract(address=settings.blockchain_contract_address, abi=_load_abi())
    return w3, contract


def _send_hash_transaction(function_name: str, sha256_hex: str) -> ChainActionResult:
    if not settings.blockchain_enabled:
        return ChainActionResult(success=False, tx_hash=None, block_number=None, error="Blockchain anchoring disabled")

    try:
        w3, contract = _get_contract()
        account = w3.eth.account.from_key(settings.blockchain_private_key)

        fn = getattr(contract.functions, function_name)(_hash_to_bytes32(sha256_hex))
        tx = fn.build_transaction(
            {
                "from": account.address,
                "nonce": w3.eth.get_transaction_count(account.address),
                "chainId": w3.eth.chain_id,
            }
        )
        signed = account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)

        return ChainActionResult(
            success=bool(receipt.status),
            tx_hash=tx_hash.hex(),
            block_number=receipt.blockNumber,
            error=None if receipt.status else "Transaction reverted",
        )
    except Exception as exc:
        logger.warning("Blockchain %s failed for hash %s: %s", function_name, sha256_hex, exc)
        return ChainActionResult(success=False, tx_hash=None, block_number=None, error=str(exc))


def anchor_document_hash(sha256_hex: str) -> ChainActionResult:
    return _send_hash_transaction("anchorDocument", sha256_hex)


def revoke_document_hash(sha256_hex: str) -> ChainActionResult:
    return _send_hash_transaction("revokeDocument", sha256_hex)


def get_chain_proof(sha256_hex: str) -> ChainProof:
    if not settings.blockchain_enabled:
        return ChainProof(
            available=False, anchored=False, issuer_address=None, anchored_at=None,
            revoked=False, revoked_at=None, error="Blockchain anchoring disabled",
        )

    try:
        _, contract = _get_contract()
        issuer, anchored_at, revoked_at, status = contract.functions.getRecord(
            _hash_to_bytes32(sha256_hex)
        ).call()

        status_name = _STATUS_NAMES.get(status, "unknown")
        return ChainProof(
            available=True,
            anchored=status_name in ("anchored", "revoked"),
            issuer_address=issuer if status_name != "unknown" else None,
            anchored_at=anchored_at or None,
            revoked=status_name == "revoked",
            revoked_at=revoked_at or None,
            error=None,
        )
    except Exception as exc:
        logger.warning("Blockchain proof lookup failed for hash %s: %s", sha256_hex, exc)
        return ChainProof(
            available=False, anchored=False, issuer_address=None, anchored_at=None,
            revoked=False, revoked_at=None, error=str(exc),
        )
