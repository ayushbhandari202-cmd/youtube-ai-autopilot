from __future__ import annotations

import json
import urllib.request

from .config import Settings


def notify(settings: Settings, message: str) -> None:
    """Best-effort owner notification. Never blocks or fails an upload."""
    try:
        if settings.telegram_bot_token and settings.telegram_chat_id:
            url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
            payload = {"chat_id": settings.telegram_chat_id, "text": message}
            _post(url, payload)
        if settings.notify_webhook_url:
            _post(settings.notify_webhook_url, {"text": message})
    except Exception:  # noqa: BLE001
        pass


def _post(url: str, payload: dict) -> None:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req, timeout=10)  # noqa: S310 - owner-configured URL
