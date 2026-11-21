from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

SERVER_DIR = Path(__file__).resolve().parents[2]
load_dotenv(SERVER_DIR / ".env", override=False)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    cors_origins: tuple[str, ...]
    cors_allow_credentials: bool


config = Config(
    cors_origins=tuple(
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ),
    cors_allow_credentials=_parse_bool(
        os.getenv("CORS_ALLOW_CREDENTIALS"), default=True
    ),
)
