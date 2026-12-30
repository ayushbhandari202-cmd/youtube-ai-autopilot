"""MCP server: the universal plug. Any MCP-capable AI (Claude, Cursor,
VS Code, ChatGPT connectors, custom agents) connects here and gets the
same channel tools. Read AGENTS.md first — it is the operator contract."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional

try:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP
except ImportError:  # mcp 2.x renamed FastMCP -> MCPServer
    from mcp.server import MCPServer as FastMCP  # type: ignore

from .service import AutopilotService

mcp = FastMCP("youtube-ai-autopilot")
_service: Optional[AutopilotService] = None


def svc() -> AutopilotService:
    global _service
    if _service is None:
        _service = AutopilotService()
    return _service


@mcp.tool()
def channel_status() -> dict[str, Any]:
    """Connection state, mode (approval/auto/dry_run), queue and next uploads."""
    return svc().status(actor="mcp")


@mcp.tool()
def analytics_overview(days: int = 28) -> dict[str, Any]:
    """Views, watch time, retention %, subscribers gained/lost, top videos, traffic sources."""
    return svc().analytics(days)


@mcp.tool()
def growth_report(days: int = 28) -> dict[str, Any]:
    """Own-channel winners, best upload hours, cadence warnings and next actions."""
    return svc().growth_report(days)


@mcp.tool()
def best_upload_times() -> dict[str, Any]:
    """Publish hours ranked by median views/day from this channel's own history."""
    return svc().best_times()


@mcp.tool()
def trending_check(query: str, hours: int = 72) -> dict[str, Any]:
    """Trending gate: recent videos on a topic ranked by views/hour, with verdict."""
    return svc().trending(query, hours)


@mcp.tool()
def list_videos(max_results: int = 50) -> list[dict[str, Any]]:
    """Recent uploads with views, likes, comments, privacy and publish time."""
    return svc().yt.list_videos(max_results)


@mcp.tool()
def queue_add(file_path: str, title: str = "", description: str = "",
              tags: Optional[list[str]] = None, pack_path: str = "",
              publish_at: str = "", thumbnail_path: str = "") -> dict[str, Any]:
    """Add a finished video file to the queue. pack_path = MD copy-paste pack
    (title/description/tags/pinned comment are parsed automatically).
    Duplicate files and duplicate topics are rejected."""
    return svc().queue_add(file_path, title, description, tags, pack_path,
                           publish_at, thumbnail_path, actor="mcp")


@mcp.tool()
def queue_list(status: str = "") -> list[dict[str, Any]]:
    """List queue items, optionally filtered by status."""
    return svc().queue_list(status)


@mcp.tool()
def queue_approve(item_id: int) -> dict[str, Any]:
    """Owner approval for one exact video (required in approval mode)."""
    return svc().queue_approve(item_id, actor="mcp-owner")


@mcp.tool()
def plan_schedule(days: int = 3) -> dict[str, Any]:
    """Assign queued videos to prime slots (firm 3h gap, daily cap) and show free slots."""
    return svc().plan(days)


@mcp.tool()
def upload_item(item_id: int) -> dict[str, Any]:
    """Upload/schedule one queued item now. In approval mode it must be approved first;
    with publish_at set it uploads private and YouTube publishes at that time."""
    return svc().upload_item(item_id, actor="mcp")


@mcp.tool()
def run_due() -> list[dict[str, Any]]:
    """Scheduler tick: upload every approved item due within the lead window."""
    return svc().run_due(actor="mcp")


@mcp.tool()
def update_video_metadata(video_id: str, title: str = "", description: str = "",
                          tags: Optional[list[str]] = None) -> dict[str, Any]:
    """Fix title/description/tags on a live or scheduled video."""
    return svc().yt.update_metadata(video_id, title or None, description or None, tags)


@mcp.tool()
def set_video_privacy(video_id: str, privacy: str, publish_at: str = "") -> dict[str, Any]:
    """Make a video public/unlisted/private, or reschedule a never-published private video."""
    from datetime import datetime

    when = datetime.fromisoformat(publish_at) if publish_at else None
    return svc().yt.set_privacy_or_schedule(video_id, privacy, when)


@mcp.tool()
def list_comments(video_id: str, max_results: int = 20) -> list[dict[str, Any]]:
    """Latest comments on a video, for reply planning."""
    return svc().yt.list_comments(video_id, max_results)


@mcp.tool()
def reply_comment(parent_id: str, text: str) -> dict[str, Any]:
    """Reply to a comment as the channel."""
    return svc().yt.reply_comment(parent_id, text)


@mcp.tool()
def post_pinned_comment_text(video_id: str, text: str) -> dict[str, Any]:
    """Post the pinned-comment text (pinning itself is one tap in Studio; API has no pin)."""
    return svc().yt.post_comment(video_id, text)


@mcp.tool()
def channel_branding() -> dict[str, Any]:
    """Channel bio/about, keywords, country, branding settings and statistics."""
    return svc().channel_branding()


@mcp.tool()
def update_channel_bio(description: str = "", keywords: str = "", country: str = "IN",
                       default_language: str = "hi", trailer_video_id: str = "") -> dict[str, Any]:
    """Update channel bio/about description, keywords, country/language, unsubscribed trailer."""
    return svc().update_channel_bio(description, keywords, country, default_language,
                                    trailer_video_id, actor="mcp")


@mcp.tool()
def upload_captions(video_id: str, caption_file: str, language: str = "hi",
                    name: str = "Hindi") -> dict[str, Any]:
    """Upload a caption/subtitle file (SRT/VTT) to a video."""
    return svc().upload_captions(video_id, caption_file, language, name, actor="mcp")


@mcp.tool()
def video_processing_status(video_id: str) -> dict[str, Any]:
    """Processing/HD readiness of an uploaded video (check before publish time)."""
    return svc().processing_status(video_id)


@mcp.tool()
def comment_scan(video_limit: int = 5, auto_send: Optional[bool] = None) -> dict[str, Any]:
    """Comment watcher: scan recent videos, draft Hindi replies (approval mode)
    or send safe replies + hold abuse/spam (auto mode). Seen comments skipped."""
    return svc().comment_scan(video_limit, auto_send, actor="mcp")


@mcp.tool()
def moderate_comment(comment_id: str, status: str = "heldForReview",
                     ban_author: bool = False) -> dict[str, Any]:
    """Moderate a comment: published / heldForReview / rejected."""
    return svc().yt.moderate_comment(comment_id, status, ban_author)


@mcp.tool()
def list_comment_drafts(status: str = "draft") -> list[dict[str, Any]]:
    """Stored comment reply drafts awaiting owner approval (or sent/held history)."""
    return svc().list_comment_drafts(status)


@mcp.resource("channel://rules")
def channel_rules() -> str:
    """The locked channel rules every connected AI must follow."""
    for name in ("AGENTS.md", "CHANNEL_RULES.md"):
        path = Path(name)
        if path.exists():
            return path.read_text(encoding="utf-8")
    return json.dumps(svc().settings.channel, ensure_ascii=False, indent=2)


@mcp.resource("channel://queue")
def channel_queue() -> str:
    return json.dumps(svc().queue_list(), ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="YouTube AI Autopilot MCP server")
    parser.add_argument("--transport", choices=["stdio", "streamable-http"], default="stdio")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run()
    else:
        settings = svc().settings
        host = args.host or settings.mcp_host
        port = args.port or settings.mcp_port
        try:
            mcp.run(transport="streamable-http", host=host, port=port)
        except TypeError:
            mcp.settings.host = host  # mcp 1.x style
            mcp.settings.port = port
            mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
