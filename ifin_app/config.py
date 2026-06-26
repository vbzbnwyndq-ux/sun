from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    aliases = {
        "Access_Token": "IFIN_ACCESS_TOKEN",
        "ACCESS_TOKEN": "IFIN_ACCESS_TOKEN",
        "access_token": "IFIN_ACCESS_TOKEN",
        "Refresh_Token": "IFIN_REFRESH_TOKEN",
        "REFRESH_TOKEN": "IFIN_REFRESH_TOKEN",
        "refresh_token": "IFIN_REFRESH_TOKEN",
    }
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        key = aliases.get(key, key)
        if key and key not in os.environ:
            os.environ[key] = value


load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for live iFin data only."""

    username: str | None = os.getenv("IFIN_USERNAME")
    password: str | None = os.getenv("IFIN_PASSWORD")
    access_token: str | None = os.getenv("IFIN_ACCESS_TOKEN")
    refresh_token: str | None = os.getenv("IFIN_REFRESH_TOKEN")
    base_url: str = os.getenv("IFIN_BASE_URL", "https://quantapi.51ifind.com")
    db_path: str = os.getenv("IFIN_DB_PATH", "data/ifin_analysis.sqlite3")
    demo_mode: bool = False
    money_flow_query: str = os.getenv("IFIN_MONEY_FLOW_QUERY", "\u4e3b\u529b\u8d44\u91d1\u6d41\u5411")

    @property
    def has_live_token(self) -> bool:
        return bool(self.access_token or self.refresh_token)


settings = Settings()
