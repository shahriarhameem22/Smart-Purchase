"""All settings. Values come from environment variables or the .env file."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    redis_url: str = ""
    secret_key: str = "dev-only-secret-key-change-me-please-32"
    cors_origins: str = "http://localhost:3000"
    frontend_url: str = "http://localhost:3000"
    cron_secret: str = ""

    startech_enabled: bool = True
    disabled_stores: str = ""         # store ids to switch off, for example "skyland, techland"
    ebay_client_id: str = ""
    ebay_client_secret: str = ""
    ebay_marketplace: str = "EBAY_US"
    aliexpress_app_key: str = ""
    aliexpress_app_secret: str = ""
    aliexpress_tracking_id: str = ""
    amazon_credential_id: str = ""
    amazon_credential_secret: str = ""
    amazon_partner_tag: str = ""
    amazon_marketplace: str = "www.amazon.com"
    amazon_token_url: str = "https://api.amazon.com/auth/o2/token"
    daraz_feed_url: str = ""
    woocommerce_stores: str = ""

    brevo_api_key: str = ""
    email_from: str = ""
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""

    default_duty_rate: float = 20.0   # percent, an estimate for items sent from abroad
    search_cache_minutes: int = 15    # how long a store's answer is reused
    worker_interval_minutes: int = 30
    max_listing_age_days: int = 7     # older prices are hidden from results

    @field_validator("database_url")
    @classmethod
    def fix_database_url(cls, url: str) -> str:
        url = url.strip() or "sqlite:///./smartpurchase.db"
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
