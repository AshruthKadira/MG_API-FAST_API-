from dataclasses import dataclass
import os
import re

from dotenv import load_dotenv


load_dotenv(".env")
load_dotenv(".ENV")


@dataclass(frozen=True)
class Settings:
    api_key: str | None = os.getenv("api_key")
    azure_endpoint: str | None = os.getenv("azure_endpoint")
    azure_key: str | None = os.getenv("azure_key")
    database_url: str | None = os.getenv("DATABASE_URL")
    database_sslmode: str = os.getenv("DATABASE_SSLMODE", "require")
    transactions_table: str = os.getenv("TRANSACTIONS_TABLE", "transactions_live")
    receipt_blob_account: str | None = os.getenv("RECEIPT_BLOB_ACCOUNT")
    receipt_blob_container: str = os.getenv("RECEIPT_BLOB_CONTAINER", "transactions")
    supabase_url: str | None = os.getenv("SUPABASE_URL")
    receipt_business_id: str | None = os.getenv("RECEIPT_BUSINESS_ID")
    ledger_questions_enabled: bool = os.getenv("LEDGER_QUESTIONS_ENABLED", "").lower() == "true"
    business_files_enabled: bool = os.getenv("BUSINESS_FILES_ENABLED", "").lower() == "true"
    ocr_poll_timeout_seconds: int = int(os.getenv("OCR_POLL_TIMEOUT_SECONDS", "30"))
    ocr_request_timeout_seconds: int = int(os.getenv("OCR_REQUEST_TIMEOUT_SECONDS", "10"))
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
    cors_allowed_origins: tuple[str, ...] = tuple(
        origin.strip() for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",")
        if origin.strip()
    )

    def require_api_key(self) -> str:
        if not self.api_key:
            raise RuntimeError("API key is not configured")
        return self.api_key

    def require_azure(self) -> tuple[str, str]:
        if not self.azure_endpoint or not self.azure_key:
            raise RuntimeError("Azure OCR configuration is incomplete")
        return self.azure_endpoint.rstrip("/"), self.azure_key

    def require_database_url(self) -> str:
        if not self.database_url:
            raise RuntimeError("DATABASE_URL is not configured")
        return self.database_url

    def require_transactions_table(self) -> tuple[str, ...]:
        parts = tuple(self.transactions_table.split("."))
        if len(parts) not in (1, 2) or any(
            not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", part) for part in parts
        ):
            raise RuntimeError(
                "TRANSACTIONS_TABLE must be a table name, optionally schema-qualified"
            )
        return parts


settings = Settings()
