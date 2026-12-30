from __future__ import annotations

import time

from .service import AutopilotService


def run_forever(interval_seconds: int = 300) -> None:
    """Daemon loop: every tick uploads approved items inside the lead window.
    Safe to run under systemd / Docker / Task Scheduler; idempotent by hash."""
    service = AutopilotService()
    print(f"[scheduler] mode={service.settings.mode} tz={service.settings.timezone} "
          f"lead={service.settings.upload_lead_minutes}m tick={interval_seconds}s", flush=True)
    while True:
        try:
            results = service.run_due(actor="scheduler")
            for r in results:
                print(f"[scheduler] {r}", flush=True)
        except Exception as exc:  # noqa: BLE001 - daemon must survive one bad tick
            print(f"[scheduler] tick failed: {exc}", flush=True)
        time.sleep(interval_seconds)
