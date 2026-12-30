# YouTube AI Autopilot

**Ek repo, koi bhi AI, poora channel control.**
Connect this once and any MCP-capable AI — Muse, ChatGPT connectors, Cursor,
VS Code, or your own agent — can run the YouTube channel: check views/analytics,
research trending topics, decide upload times, queue videos, schedule, upload,
fix metadata and reply to comments. AIs without MCP use the REST API instead.

Built for **AB Bhandari Cricket Analysis (@abbhandari07)**, configurable for any channel
in `config/channel.yaml`. Operator rules for every AI live in `AGENTS.md`.

## How it works

```
Owner (one-time OAuth) ──► token.json (git-ignored, never committed)
Any AI ──MCP stdio/HTTP──┐
Any AI ──REST + bearer───┼──► AutopilotService ──► YouTube Data API v3
Terminal ──CLI───────────┘        │                 YouTube Analytics API v2
Scheduler daemon ────────────────┘   queue + audit + duplicate guard (SQLite)
```

- **MCP server** (`yt-autopilot mcp`): tools `channel_status`, `analytics_overview`,
  `growth_report`, `best_upload_times`, `trending_check`, `list_videos`,
  `queue_add/list/approve`, `plan_schedule`, `upload_item`, `run_due`,
  `update_video_metadata`, `set_video_privacy`, comment tools, `channel_branding`,
  `update_channel_bio`, `upload_captions`, `video_processing_status`,
  `comment_scan`, `moderate_comment`, `list_comment_drafts` + `channel://rules`
  (24 tools).
- **REST API** (`yt-autopilot api`): same operations, OpenAPI docs at `/docs`.
- **Scheduler** (`yt-autopilot daemon`): uploads approved items inside the lead
  window as private + `publishAt`; YouTube flips them public at the slot.
- **Planner**: prime slots 08:30/13:00/18:30 IST, firm 3h gap, max 3/day,
  breaking jumps queue, duplicate file/topic rejected by hash + topic key.
- **Channel bio/branding**: read/update about description, keywords, country,
  language and unsubscribed trailer (`bio`, `update-bio`).
- **Captions**: upload SRT/VTT subtitle files (`captions <video_id> file.srt`).
- **HD processing check**: `processing <video_id>` reports processing/HD
  readiness; upload results include the initial processing state. Original
  files upload resumable in chunks with no re-encode/compression.
- **Comment watcher** (`comment-scan`): scans recent videos, drafts safe Hindi
  replies; approval mode stores drafts only (`comment-drafts`), auto mode sends
  safe replies and holds abuse/spam for review. Seen comments are never re-handled.
- **API limits**: cards, end screens and comment pinning have no YouTube API —
  those stay one-tap Studio actions. Everything else above is automated.
- **Modes**: `approval` (default — owner approves exact video), `auto`
  (full autopilot), `dry_run` (simulate only). Set in `.env`.

## Quick start

```bash
git clone <your-repo-url> && cd youtube-ai-autopilot
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env            # set API_BEARER_TOKEN, choose mode
# 1) Google Cloud: enable YouTube Data API v3 + Analytics API,
#    OAuth Desktop client -> save as credentials.json  (docs/GOOGLE_CLOUD_OAUTH.md)
yt-autopilot auth               # one-time sign-in as channel owner
yt-autopilot doctor
yt-autopilot status
yt-autopilot growth             # views, winners, best times, next actions
```

Queue and schedule a finished Short with its copy-paste pack:

```bash
yt-autopilot queue-add video.mp4 --pack Title-Description-Tags.md
yt-autopilot plan               # assigns next prime slot
yt-autopilot approve 1          # approval mode only
yt-autopilot daemon             # uploads ahead, YouTube publishes on slot
```

## Connect any AI

See `docs/CONNECT_ANY_AI.md` and `examples/` for ready configs
(Claude Desktop/Code, Cursor, VS Code, generic MCP HTTP, REST/curl).
Short version — MCP stdio:

```json
{
  "mcpServers": {
    "youtube-autopilot": {
      "command": "yt-autopilot",
      "args": ["mcp"],
      "cwd": "/path/to/youtube-ai-autopilot"
    }
  }
}
```

Then tell the AI: *"Read AGENTS.md, check channel_status and growth_report,
plan today's slate, and queue only trending, fact-verified Shorts."*

## Safety

- Secrets (`credentials.json`, `token.json`, `.env`) are git-ignored; never commit them.
- Keep the repo **private** — it contains channel strategy and rules.
- API/MCP HTTP bind to localhost by default; exposing them needs the bearer
  token + HTTPS reverse proxy. Anyone with the token can operate the channel.
- Upload quota: `videos.insert` has its own daily bucket; analytics/search are
  separate. The audit log (`data/autopilot.db`) records every AI action.

## Docs

- `docs/SETUP_HINDI.md` — Hindi step-by-step setup
- `docs/GOOGLE_CLOUD_OAUTH.md` — Google Cloud + OAuth, one time
- `docs/CONNECT_ANY_AI.md` — connect Claude/ChatGPT/Cursor/VS Code/custom AI
- `AGENTS.md` — rules every connected AI must follow

MIT licensed. Not affiliated with YouTube/Google.
