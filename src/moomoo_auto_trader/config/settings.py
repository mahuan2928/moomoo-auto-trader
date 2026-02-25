"""Global configuration using Pydantic settings."""

from functools import lru_cache
from typing import List, Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class FutuSettings(BaseModel):
    host: str = Field(default="127.0.0.1", description="OpenD host")
    port: int = Field(default=11111, description="OpenD TCP port")
    enable_trading: bool = Field(
        default=False, description="Allow live trading; False keeps paper/dry mode"
    )
    default_market: str = Field(default="US", description="Market code for quotes")
    trading_password_env: str = Field(
        default="FUTU_TRADING_PASSWORD",
        description="Environment variable holding the encrypted trading password",
    )


class NewsSource(BaseModel):
    name: str
    enabled: bool = True
    api_key_env: Optional[str] = None
    endpoint: Optional[str] = None


class NewsSettings(BaseModel):
    sources: List[NewsSource] = Field(default_factory=list)
    polling_interval_seconds: int = 120


class StrategySettings(BaseModel):
    name: str = "sentiment_weighted_ma"
    max_positions: int = 5
    base_position_size: float = 1000.0
    sentiment_weight: float = 0.6
    technical_weight: float = 0.4


class RiskSettings(BaseModel):
    max_gross_exposure: float = 10000.0
    max_single_position: float = 2000.0
    stop_loss_pct: float = 0.03
    take_profit_pct: float = 0.05


class OpenAISettings(BaseModel):
    enabled: bool = False
    model: str = "gpt-4o-mini"
    temperature: float = 0.2
    max_output_tokens: int = 600
    api_key_env: str = "OPENAI_API_KEY"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")

    futu: FutuSettings = Field(default_factory=FutuSettings)
    news: NewsSettings = Field(default_factory=NewsSettings)
    strategy: StrategySettings = Field(default_factory=StrategySettings)
    risk: RiskSettings = Field(default_factory=RiskSettings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
