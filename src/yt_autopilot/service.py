from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from . import planner
from .config import Settings
from .metadata import parse_pack_file
from .models import QueueItem, VideoMetadata
from .notify import notify
from .store import Store, sha256_file, topic_key
from .youtube_client import YouTubeClient


class ApprovalRequired(RuntimeError):
    pass


class AutopilotService:
    """One service layer behind MCP, REST and CLI, so every AI gets identical
    behaviour and identical safety gates."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings.load()
        self.store = Store(self.settings.database_path)
        self.yt = YouTubeClient(self.settings)

    # ---------- status / analytics ----------
    def status(self, actor: str = "ai") -> dict[str, Any]:
        queue = [i.to_dict() for i in self.store.list_items()]
        return {
            "mode": self.settings.mode,
            "timezone": self.settings.timezone,
            "youtube": self.yt.connected(),
            "queue_counts": {s: sum(1 for q in queue if q["status"] == s)
                             for s in sorted({q["status"] for q in queue})},
            "next_scheduled": [q for q in queue if q["status"] in ("queued", "approved", "scheduled")][:5],
        }

    def analytics(self, days: int = 28) -> dict[str, Any]:
        overview = self.yt.analytics_overview(days)
        overview["top_videos"] = self.yt.top_videos(days)
        overview["traffic_sources"] = self.yt.traffic_sources(days)
        return overview

    def best_times(self) -> dict[str, Any]:
        videos = self.yt.list_videos(100)
        return planner.best_upload_times(videos, self.settings.tz, self.settings.slots)

    def growth_report(self, days: int = 28) -> dict[str, Any]:
        """Rule-based read of own numbers. The AI turns this into decisions;
        nothing here invents a cause the data does not support."""
        data = self.analytics(days)
        totals = data["totals"]
        top = data["top_videos"]
        videos = self.yt.list_videos(50)
        publish_times = [
            datetime.fromisoformat(v["published_at"].replace("Z", "+00:00")) for v in videos
        ]
        recs: list[str] = []
        if top:
            recs.append(f"Winner pattern to repeat (new story, same shape): {top[0].get('title')}")
        avg_pct = float(totals.get("averageViewPercentage") or 0)
        if avg_pct and avg_pct < 55:
            recs.append(f"Average view percentage is {avg_pct:.0f}%: tighten first 2s hook and cut dead scenes before adding volume.")
        recs += planner.cadence_warnings(publish_times, self.settings.min_gap_hours, self.settings.max_per_day)
        recs.append("Keep 3-4h gaps, one topic once, breaking news replaces the weakest slot.")
        return {"days": days, "totals": totals, "top_videos": top[:10],
                "traffic_sources": data["traffic_sources"],
                "best_times": planner.best_upload_times(videos, self.settings.tz, self.settings.slots),
                "recommendations": recs}

    def trending(self, query: str, hours: int = 72) -> dict[str, Any]:
        results = self.yt.trending_search(query, published_after_hours=hours)
        verdict = "flat"
        if results and results[0]["views_per_hour"] >= 500:
            verdict = "reach-catching"
        elif results and results[0]["views_per_hour"] >= 100:
            verdict = "moving"
        return {"query": query, "verdict": verdict, "results": results,
                "gate": "Make the Short only if verdict is reach-catching/moving and facts verify."}

    # ---------- queue ----------
    def queue_add(self, file_path: str, title: str = "", description: str = "",
                  tags: Optional[list[str]] = None, pack_path: str = "",
                  publish_at: str = "", thumbnail_path: str = "",
                  actor: str = "ai") -> dict[str, Any]:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Video file not found: {file_path}")
        meta = VideoMetadata(title=title, description=description, tags=tags or [],
                             thumbnail_path=thumbnail_path or None)
        if pack_path:
            pack = parse_pack_file(pack_path)
            meta.title = title or pack.title
            meta.description = description or pack.description
            meta.tags = tags or pack.tags
            meta.pinned_comment = pack.pinned_comment
        problems = meta.validate()
        if problems:
            raise ValueError("; ".join(problems))
        key = topic_key(meta.title)
        if self.store.topic_used(key):
            raise ValueError(f"Topic already used/scheduled (one topic once): {meta.title}")
        item = self.store.add_item(QueueItem(
            id=None, file_path=str(path), file_hash=sha256_file(path),
            title=meta.title, description=meta.description, tags=meta.tags,
            topic_key=key, publish_at=publish_at or None,
            thumbnail_path=meta.thumbnail_path, pinned_comment=meta.pinned_comment,
            approved=(self.settings.mode == "auto"),
            status="approved" if self.settings.mode == "auto" else "queued",
        ))
        self.store.audit(actor, "queue_add", f"#{item.id} {item.title}")
        return item.to_dict()

    def queue_list(self, status: str = "") -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.store.list_items(status or None)]

    def queue_approve(self, item_id: int, actor: str = "owner") -> dict[str, Any]:
        item = self.store.update_item(item_id, approved=True, status="approved")
        self.store.audit(actor, "approve", f"#{item_id}")
        return item.to_dict() if item else {}

    def plan(self, days: int = 3) -> dict[str, Any]:
        now = datetime.now(self.settings.tz)
        taken = [
            datetime.fromisoformat(i.publish_at) for i in self.store.list_items()
            if i.publish_at and i.status in ("approved", "scheduled")
        ]
        waiting = [i.to_dict() for i in self.store.list_items()
                   if i.status in ("queued", "approved") and not i.publish_at]
        assigned = planner.assign_schedule(
            waiting, now, self.settings.slots, taken=taken,
            min_gap_hours=self.settings.min_gap_hours, max_per_day=self.settings.max_per_day,
        )
        for entry in assigned:
            self.store.update_item(entry["id"], publish_at=entry["publish_at"])
        free = planner.next_slots(now, self.settings.slots, days=days, taken=taken,
                                  min_gap_hours=self.settings.min_gap_hours,
                                  max_per_day=self.settings.max_per_day)
        return {"assigned": assigned,
                "free_slots": [s.isoformat() for s in free],
                "warnings": planner.cadence_warnings(taken, self.settings.min_gap_hours, self.settings.max_per_day)}

    # ---------- upload ----------
    def _gate(self, item: QueueItem) -> None:
        if self.settings.mode == "approval" and not item.approved:
            raise ApprovalRequired(
                f"Item #{item.id} is not approved. Owner must approve this exact video "
                "(queue_approve) or set AUTOPILOT_MODE=auto for full autopilot."
            )

    def upload_item(self, item_id: int, actor: str = "ai") -> dict[str, Any]:
        item = self.store.get_item(item_id)
        if not item:
            raise ValueError(f"No queue item #{item_id}")
        if item.youtube_video_id:
            return {**item.to_dict(), "note": "Already uploaded; duplicate prevented by file hash."}
        self._gate(item)
        publish_at = datetime.fromisoformat(item.publish_at) if item.publish_at else None
        if publish_at and publish_at.tzinfo is None:
            publish_at = publish_at.replace(tzinfo=self.settings.tz)
        meta = VideoMetadata(title=item.title, description=item.description, tags=item.tags,
                             privacy=item.privacy, thumbnail_path=item.thumbnail_path,
                             pinned_comment=item.pinned_comment)
        if self.settings.mode == "dry_run":
            self.store.audit(actor, "dry_run_upload", f"#{item.id} {item.title} at {item.publish_at}")
            return {**item.to_dict(), "dry_run": True,
                    "would_publish_at": publish_at.isoformat() if publish_at else "immediately"}
        self.store.update_item(item_id, status="uploading")
        try:
            result = self.yt.upload(item.file_path, meta, publish_at=publish_at)
        except Exception as exc:
            self.store.update_item(item_id, status="failed", error=str(exc))
            self.store.audit(actor, "upload_failed", f"#{item.id}: {exc}")
            raise
        status = "scheduled" if publish_at else "published"
        updated = self.store.update_item(item_id, status=status,
                                         youtube_video_id=result["video_id"], error=None)
        self.store.mark_topic_used(item.topic_key, item.title)
        self.store.audit(actor, "upload", f"#{item.id} -> {result['url']} ({status})")
        notify(self.settings, f"YouTube {status}: {item.title}\n{result['url']}")
        out = updated.to_dict() if updated else {}
        out.update(result)
        if item.pinned_comment:
            out["pinned_comment_ready"] = item.pinned_comment
        return out

    def run_due(self, actor: str = "scheduler") -> list[dict[str, Any]]:
        """Upload approved items whose publish time is within the lead window.
        YouTube itself flips them public at publish_at."""
        now = datetime.now(timezone.utc)
        horizon = now + timedelta(minutes=self.settings.upload_lead_minutes)
        results = []
        for item in self.store.list_items():
            if item.status not in ("approved", "queued") or item.youtube_video_id:
                continue
            if item.publish_at:
                when = datetime.fromisoformat(item.publish_at)
                if when.tzinfo is None:
                    when = when.replace(tzinfo=self.settings.tz)
                if when > horizon:
                    continue
                if when <= now:  # missed slot: publish now instead of scheduling in the past
                    self.store.update_item(item.id, publish_at=None, privacy="public")
            try:
                results.append(self.upload_item(item.id, actor=actor))
            except ApprovalRequired as exc:
                results.append({"id": item.id, "waiting_approval": str(exc)})
        return results
