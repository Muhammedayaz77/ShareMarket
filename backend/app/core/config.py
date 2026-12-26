from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    app_name: str = "ShareMarket"
    company_name: str = "Hind Tech Group"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"
    api_log_dir: str = ""
    database_url: str = "sqlite:///./data/sharemarket.db"
    sharemarket_access_key: str = ""
    cors_allowed_origins: str = "https://muhammedayaz77.github.io"
    seed_historical_csv_on_startup: bool = False
    market_data_mode: Literal["demo", "historical", "live"] = "demo"
    trading_mode: str = "paper"
    auto_trading_enabled: bool = False
    manual_live_orders_enabled: bool = False
    angel_static_ip_verified: bool = False
    live_execution_controls_verified: bool = False
    personal_auth_verified: bool = False
    initial_capital_inr: float = Field(default=5000, gt=0)
    max_capital_inr: float = Field(default=10000, gt=0)
    min_risk_per_trade_inr: float = Field(default=25, gt=0)
    max_risk_per_trade_inr: float = Field(default=50, gt=0)
    daily_loss_limit_inr: float = Field(default=100, gt=0)
    max_simultaneous_positions: int = Field(default=1, ge=1)
    angel_api_key: str = ""
    angel_client_code: str = ""
    angel_totp_secret: str = ""
    angel_credentials_encryption_key: str = ""

    @model_validator(mode="after")
    def validate_configuration(self):
        self.validate_trading_limits()
        if self.app_env.lower() == "production":
            if len(self.sharemarket_access_key) < 32:
                raise ValueError("Production requires SHAREMARKET_ACCESS_KEY with at least 32 characters.")
            if not self.database_url.startswith("mysql+pymysql://"):
                raise ValueError("Production requires a persistent MySQL DATABASE_URL; SQLite is not supported.")
            if self.seed_historical_csv_on_startup:
                raise ValueError("Historical CSV startup seeding must be disabled in production; import data as a controlled maintenance task.")
            if self.auto_trading_enabled or self.manual_live_orders_enabled:
                raise ValueError("Live and automatic trading controls must remain disabled during production rollout.")
        return self

    def validate_trading_limits(self) -> None:
        if self.initial_capital_inr > self.max_capital_inr:
            raise ValueError("Initial capital cannot exceed maximum capital.")
        if self.min_risk_per_trade_inr > self.max_risk_per_trade_inr:
            raise ValueError("Minimum risk cannot exceed maximum risk.")
        if self.max_risk_per_trade_inr > self.daily_loss_limit_inr:
            raise ValueError("Per-trade risk cannot exceed the daily loss limit.")

    @property
    def live_orders_enabled(self) -> bool:
        return (
            self.manual_live_orders_enabled
            and self.angel_static_ip_verified
            and self.live_execution_controls_verified
            and self.personal_auth_verified
            and self.angel_credentials_configured
            and not self.auto_trading_enabled
        )

    @property
    def angel_credentials_configured(self) -> bool:
        return all((self.angel_api_key, self.angel_client_code, self.angel_totp_secret))


@lru_cache
def get_settings() -> Settings:
    return Settings()
