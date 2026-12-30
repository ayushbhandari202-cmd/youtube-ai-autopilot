from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class VideoMetadata:
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    category_id: str = "17"
    privacy: str = "private"  # private | unlisted | public
    made_for_kids: bool = False
    language: str = "hi"
    thumbnail_path: Optional[str] = None
    pinned_comment: str = ""

    def validate(self) -> list[str]:
        problems: list[str] = []
        if not self.title.strip():
            problems.append("title is empty")
        if len(self.title) > 100:
            problems.append(f"title is {len(self.title)} chars; YouTube limit is 100")
        if "<" in self.title or ">" in self.title:
            problems.append("title must not contain < or >")
        if len(self.description) > 5000:
            problems.append("description exceeds 5000 chars")
        if sum(len(t) + 1 for t in self.tags) > 500:
            problems.append("tags exceed ~500 chars total")
        if self.privacy not in {"private", "unlisted", "public"}:
            problems.append("privacy must be private, unlisted or public")
        return problems

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QueueItem:
    id: Optional[int]
    file_path: str
    file_hash: str
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    topic_key: str = ""
    publish_at: Optional[str] = None  # ISO 8601 with timezone
    privacy: str = "private"
    thumbnail_path: Optional[str] = None
    pinned_comment: str = ""
    status: str = "queued"  # queued|approved|uploading|scheduled|published|failed|held
    approved: bool = False
    youtube_video_id: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
