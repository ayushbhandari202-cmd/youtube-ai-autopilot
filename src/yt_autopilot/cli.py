from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .service import AutopilotService


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yt-autopilot",
                                     description="Operate the YouTube channel from any AI / terminal.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="Check config, credentials and connection")
    sub.add_parser("auth", help="One-time YouTube OAuth sign-in (channel owner)")
    sub.add_parser("status")
    p = sub.add_parser("analytics"); p.add_argument("--days", type=int, default=28)
    p = sub.add_parser("growth"); p.add_argument("--days", type=int, default=28)
    sub.add_parser("best-times")
    p = sub.add_parser("trending"); p.add_argument("query"); p.add_argument("--hours", type=int, default=72)
    p = sub.add_parser("videos"); p.add_argument("--max", type=int, default=50)

    p = sub.add_parser("queue-add")
    p.add_argument("file"); p.add_argument("--title", default=""); p.add_argument("--description", default="")
    p.add_argument("--tags", default=""); p.add_argument("--pack", default="")
    p.add_argument("--publish-at", default=""); p.add_argument("--thumbnail", default="")
    p = sub.add_parser("queue"); p.add_argument("--status", default="")
    p = sub.add_parser("approve"); p.add_argument("item_id", type=int)
    p = sub.add_parser("upload"); p.add_argument("item_id", type=int)
    p = sub.add_parser("plan"); p.add_argument("--days", type=int, default=3)
    sub.add_parser("run-due")
    p = sub.add_parser("daemon"); p.add_argument("--interval", type=int, default=300)
    p = sub.add_parser("mcp"); p.add_argument("--transport", default="stdio",
                                              choices=["stdio", "streamable-http"])
    sub.add_parser("bio", help="Show channel bio/branding")
    p = sub.add_parser("update-bio"); p.add_argument("--description", default="")
    p.add_argument("--keywords", default=""); p.add_argument("--trailer", default="")
    p = sub.add_parser("captions"); p.add_argument("video_id"); p.add_argument("file")
    p.add_argument("--language", default="hi"); p.add_argument("--name", default="Hindi")
    p = sub.add_parser("processing"); p.add_argument("video_id")
    p = sub.add_parser("comment-scan"); p.add_argument("--videos", type=int, default=5)
    p.add_argument("--send", action="store_true", help="send replies (default: drafts in approval mode)")
    p = sub.add_parser("comment-drafts"); p.add_argument("--status", default="draft")
    sub.add_parser("api")

    args = parser.parse_args(argv)
    service = AutopilotService()
    s = service.settings

    if args.cmd == "doctor":
        _print({
            "mode": s.mode, "timezone": s.timezone, "slots": s.slots,
            "client_secrets_present": Path(s.client_secrets).exists(),
            "token_present": Path(s.token_file).exists(),
            "database": s.database_path,
            "youtube": service.yt.connected(),
            "next_step": "Run `yt-autopilot auth`" if not Path(s.token_file).exists()
                         else "Connected. Start MCP: `yt-autopilot mcp`",
        })
    elif args.cmd == "auth":
        service.yt.credentials(interactive=True)
        _print({"connected": True, "channel": service.yt.channel_status()})
    elif args.cmd == "status":
        _print(service.status(actor="cli"))
    elif args.cmd == "analytics":
        _print(service.analytics(args.days))
    elif args.cmd == "growth":
        _print(service.growth_report(args.days))
    elif args.cmd == "best-times":
        _print(service.best_times())
    elif args.cmd == "trending":
        _print(service.trending(args.query, args.hours))
    elif args.cmd == "videos":
        _print(service.yt.list_videos(args.max))
    elif args.cmd == "queue-add":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        _print(service.queue_add(args.file, args.title, args.description, tags,
                                 args.pack, args.publish_at, args.thumbnail, actor="cli"))
    elif args.cmd == "queue":
        _print(service.queue_list(args.status))
    elif args.cmd == "approve":
        _print(service.queue_approve(args.item_id, actor="cli-owner"))
    elif args.cmd == "upload":
        _print(service.upload_item(args.item_id, actor="cli"))
    elif args.cmd == "plan":
        _print(service.plan(args.days))
    elif args.cmd == "run-due":
        _print(service.run_due(actor="cli"))
    elif args.cmd == "daemon":
        from .scheduler import run_forever
        run_forever(args.interval)
    elif args.cmd == "mcp":
        from . import mcp_server
        sys.argv = [sys.argv[0], "--transport", args.transport]
        mcp_server.main()
    elif args.cmd == "bio":
        _print(service.channel_branding())
    elif args.cmd == "update-bio":
        _print(service.update_channel_bio(args.description, args.keywords,
                                          trailer_video_id=args.trailer, actor="cli"))
    elif args.cmd == "captions":
        _print(service.upload_captions(args.video_id, args.file, args.language,
                                       args.name, actor="cli"))
    elif args.cmd == "processing":
        _print(service.processing_status(args.video_id))
    elif args.cmd == "comment-scan":
        _print(service.comment_scan(args.videos, True if args.send else None, actor="cli"))
    elif args.cmd == "comment-drafts":
        _print(service.list_comment_drafts(args.status))
    elif args.cmd == "api":
        from . import api
        api.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
