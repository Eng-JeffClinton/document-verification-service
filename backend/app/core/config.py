from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Document Verification Service"
    env: str = "development"
    database_url: str = "sqlite:///./app.db"
    secret_key: str = "change-me"

    # Local stand-ins for AWS services (S3 for storage, KMS for signing keys).
    # Swap these for real AWS-backed implementations when credentials are available.
    # See app/services/storage.py and app/services/signing.py.
    documents_dir: str = "./var/documents"
    keys_dir: str = "./var/keys"

    # Base URL baked into QR codes / verification links. Point this at the real
    # frontend origin once it's deployed.
    public_verify_base_url: str = "http://localhost:5173/verify"

    # Blockchain anchoring: a local Hardhat node by default, matching the
    # proposal's stated fallback (a private test node). Point blockchain_rpc_url
    # at a public testnet RPC (for example from Infura or Alchemy) and set a
    # funded account's key to move off local-only later; nothing else needs to
    # change. The default private key below is Hardhat's account #0, which is
    # publicly known, pre-funded with test ETH, and used by every Hardhat
    # project's docs. It must never be used anywhere real funds could reach it.
    blockchain_rpc_url: str = "http://127.0.0.1:8545"
    blockchain_private_key: str = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
    blockchain_contract_address: str | None = None
    blockchain_enabled: bool = True

    # Mobile Money (demonstration mode; see app/services/payments.py).
    price_per_credit_xaf: int = 500
    free_credits_on_institution_approval: int = 20

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()