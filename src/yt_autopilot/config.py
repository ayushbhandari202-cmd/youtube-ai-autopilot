from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Settings:
    client_secrets: str = "credentials.json"
    token_file: str = "token.json"
    channel_config: str = "config/channel.yaml"
    database_path: str = "data/autopilot.db"
    mode: str = "approval"  # approval | auto | dry_run
    timezone: str = "Asia/Kolkata"
    upload_lead_minutes: int = 180
    api_host: str = "127.0.0.1"
    api_port: int = 8765
    api_bearer_token: str = ""
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8766
    notify_webhook_url: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    channel: dict = field(default_factory=dict)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    @property
    def slots(self) -> list[str]:
        return list(self.channel.get("schedule", {}).get("slots", ["08:30", "13:00", "18:30"]))

    @property
    def min_gap_hours(self) -> float:
        return float(self.channel.get("schedule", {}).get("min_gap_hours", 3))

    @property
    def max_per_day(self) -> int:
        return int(self.channel.get("schedule", {}).get("max_shorts_per_day", 3))

    @classmethod
    def load(cls) -> "Settings":
        _load_dotenv()
        s = cls(
            client_secrets=os.getenv("YOUTUBE_CLIENT_SECRETS", "credentials.json"),
            token_file=os.getenv("YOUTUBE_TOKEN_FILE", "token.json"),
            channel_config=os.getenv("CHANNEL_CONFIG", "config/channel.yaml"),
            database_path=os.getenv("DATABASE_PATH", "data/autopilot.db"),
            mode=os.getenv("AUTOPILOT_MODE", "approval").strip().lower(),
            timezone=os.getenv("TIMEZONE", "Asia/Kolkata"),
            upload_lead_minutes=int(os.getenv("UPLOAD_LEAD_MINUTES", "180")),
            api_host=os.getenv("API_HOST", "127.0.0.1"),
            api_port=int(os.getenv("API_PORT", "8765")),
            api_bearer_token=os.getenv("API_BEARER_TOKEN", ""),
            mcp_host=os.getenv("MCP_HOST", "127.0.0.1"),
            mcp_port=int(os.getenv("MCP_PORT", "8766")),
            notify_webhook_url=os.getenv("NOTIFY_WEBHOOK_URL", ""),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
        )
        if s.mode not in {"approval", "auto", "dry_run"}:
            raise ValueError("AUTOPILOT_MODE must be approval, auto or dry_run")
        cfg = Path(s.channel_config)
        if cfg.exists() and yaml is not None:
            s.channel = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
            tz = s.channel.get("channel", {}).get("timezone")
            if tz and not os.getenv("TIMEZONE"):
                s.timezone = tz
        return s
