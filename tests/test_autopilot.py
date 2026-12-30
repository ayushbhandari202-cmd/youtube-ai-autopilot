from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from yt_autopilot import planner
from yt_autopilot.config import Settings
from yt_autopilot.metadata import parse_copy_paste_pack
from yt_autopilot.models import VideoMetadata
from yt_autopilot.service import ApprovalRequired, AutopilotService
from yt_autopilot.store import Store, topic_key

IST = ZoneInfo("Asia/Kolkata")


def test_next_slots_gap_and_cap():
    now = datetime(2026, 12, 30, 7, 0, tzinfo=IST)
    taken = [datetime(2026, 12, 30, 8, 30, tzinfo=IST)]
    slots = planner.next_slots(now, ["08:30", "13:00", "18:30"], days=2,
                               taken=taken, min_gap_hours=3, max_per_day=3)
    assert datetime(2026, 12, 30, 13, 0, tzinfo=IST) in slots
    assert datetime(2026, 12, 30, 8, 30, tzinfo=IST) not in slots


def test_breaking_jumps_queue():
    now = datetime(2026, 12, 30, 7, 0, tzinfo=IST)
    items = [{"id": 1, "score": 10}, {"id": 2, "breaking": True, "score": 1}]
    plan = planner.assign_schedule(items, now, ["08:30", "13:00", "18:30"])
    assert plan[0]["id"] == 2
    assert plan[0]["publish_at"].endswith("08:30:00+05:30")


def test_best_times_median():
    now = datetime.now(IST)
    videos = [
        {"published_at": (now - timedelta(days=10)).replace(hour=18).isoformat(), "views": 1000},
        {"published_at": (now - timedelta(days=10)).replace(hour=18).isoformat(), "views": 2000},
        {"published_at": (now - timedelta(days=10)).replace(hour=8).isoformat(), "views": 100},
    ]
    result = planner.best_upload_times(videos, IST, ["08:30", "18:30"])
    assert result["ranked_hours"][0]["hour_ist"] == 18


def test_pack_parser_code_blocks():
    pack = """Title:
```
Rohit Sharma 179! Decider Mein Record?
```
Description:
```
Rohit ne decider mein dhamaka kiya.
#rohitsharma #cricket
```
Tags:
```
rohit sharma, decider, cricket shorts
```
"""
    meta = parse_copy_paste_pack(pack)
    assert meta.title.startswith("Rohit Sharma")
    assert "rohit sharma" in meta.tags
    assert "cricket" in meta.tags


def test_metadata_validation():
    assert VideoMetadata(title="x" * 101).validate()
    assert not VideoMetadata(title="Good title").validate()


def test_topic_key_normalises():
    assert topic_key("Rohit Sharma ka Record! #shorts") == "rohit-sharma-record"


def _service(tmp_path, mode="approval"):
    settings = Settings(mode=mode, database_path=str(tmp_path / "db.sqlite"),
                        channel_config=str(tmp_path / "missing.yaml"))
    return AutopilotService(settings)


def test_queue_duplicate_topic_rejected(tmp_path):
    svc = _service(tmp_path)
    video = tmp_path / "a.mp4"; video.write_bytes(b"fake-video-a")
    svc.queue_add(str(video), title="Rohit Record Short")
    video2 = tmp_path / "b.mp4"; video2.write_bytes(b"fake-video-b")
    with pytest.raises(ValueError, match="already used"):
        # simulate the first one as scheduled
        svc.store.mark_topic_used(topic_key("Rohit Record Short"), "Rohit Record Short")
        svc.queue_add(str(video2), title="Rohit Record Short")


def test_approval_gate_and_dry_run(tmp_path):
    svc = _service(tmp_path, mode="approval")
    video = tmp_path / "a.mp4"; video.write_bytes(b"fake")
    item = svc.queue_add(str(video), title="Test Short")
    with pytest.raises(ApprovalRequired):
        svc.upload_item(item["id"])
    svc.queue_approve(item["id"])
    svc.settings.mode = "dry_run"
    result = svc.upload_item(item["id"])
    assert result["dry_run"] is True


def test_store_roundtrip(tmp_path):
    store = Store(str(tmp_path / "x.db"))
    from yt_autopilot.models import QueueItem
    item = store.add_item(QueueItem(id=None, file_path="a.mp4", file_hash="abc",
                                    title="T", tags=["x"]))
    assert store.get_item(item.id).tags == ["x"]


def test_comment_classify_and_draft():
    from yt_autopilot.comments import classify, draft_reply
    assert classify("final team kab aayegi?") == "team_or_prediction"
    assert classify("badhiya video bhai") == "praise"
    assert classify("sub4sub free followers") == "abuse_or_spam"
    d = draft_reply("playing 11 batao", "Rahul Kumar")
    assert d["action"] == "reply" and "Rahul" in d["reply"]
    assert draft_reply("chutiya")["action"] == "hold_for_review"


def test_store_comment_actions(tmp_path):
    store = Store(str(tmp_path / "c.db"))
    assert not store.comment_seen("c1")
    store.record_comment_action("c1", "v1", "praise", "reply", "Dhanyavaad!", "draft")
    assert store.comment_seen("c1")
    drafts = store.list_comment_drafts()
    assert len(drafts) == 1 and drafts[0]["reply"] == "Dhanyavaad!"
    store.record_comment_action("c1", "v1", "praise", "reply", "Dhanyavaad!", "sent")
    assert store.list_comment_drafts() == []
