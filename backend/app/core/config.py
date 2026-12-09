from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Document Verification Service"
    env: str = "development"
    database_url: str = "sqlite:///./app.db"
    secret_key: str = "change-me"

    # Local stand-ins for AWS services (S3 for storage, KMS for signing keys).
    # Swap these for real AWS-backed implementations when credentials are available —
    # see app/services/storage.py and app/services/signing.py.
    documents_dir: str = "./var/documents"
    keys_dir: str = "./var/keys"

    # Base URL baked into QR codes / verification links. Point this at the real
    # frontend origin once it's deployed.
    public_verify_base_url: str = "http://localhost:5173/verify"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()