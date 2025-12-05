import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(__file__))


@dataclass
class Settings:
    env: str
    telegram_bot_token: str
    telegram_chat_id: str

    market_vs_currency: str
    top_gainers: int
    top_losers: int
    top_chains: int
    include_narratives: bool


def str_to_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def get_settings() -> Settings:
    env_path = os.path.join(BASE_DIR, ".env")
    load_dotenv(env_path)

    return Settings(
        env=os.getenv("ENV", "local"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
        market_vs_currency=os.getenv("MARKET_VS_CURRENCY", "USD"),
        top_gainers=int(os.getenv("TOP_GAINERS", "5")),
        top_losers=int(os.getenv("TOP_LOSERS", "5")),
        top_chains=int(os.getenv("TOP_CHAINS", "5")),
        include_narratives=str_to_bool(os.getenv("INCLUDE_NARRATIVES", "true")),
    )

