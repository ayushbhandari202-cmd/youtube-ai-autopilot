# Connect any AI

Every AI gets the same tools and the same rules (`AGENTS.md`). Pick one door:

## 1. MCP stdio (Claude Desktop/Code, Cursor, VS Code — same machine)
Copy the matching file from `examples/` into your AI app's MCP config and fix
the path. Then prompt:

> Read AGENTS.md. Check channel_status and growth_report, run trending_check
> for today's topics, plan the slate, and queue only fact-verified Shorts.

## 2. MCP streamable HTTP (AI on another machine / cloud agent)
```bash
yt-autopilot mcp --transport streamable-http   # http://127.0.0.1:8766/mcp
```
Expose only behind HTTPS + auth (reverse proxy). Anyone who can call this
endpoint can operate the channel — treat the URL like a password.

## 3. REST API (any AI/tool with HTTP)
```bash
yt-autopilot api                                # http://127.0.0.1:8765/docs
curl -H "Authorization: Bearer $API_BEARER_TOKEN" localhost:8765/status
curl -H "Authorization: Bearer $API_BEARER_TOKEN" "localhost:8765/growth-report?days=28"
curl -X POST -H "Authorization: Bearer $API_BEARER_TOKEN" localhost:8765/plan
```
OpenAPI schema at `/openapi.json` plugs into ChatGPT Actions / custom GPTs
and most agent frameworks.

## 4. CLI (scripts, cron, GitHub Actions self-hosted runner)
```bash
yt-autopilot growth
yt-autopilot queue-add short.mp4 --pack pack.md
yt-autopilot plan && yt-autopilot run-due
```

## Always-on scheduling
Run `yt-autopilot daemon` (systemd/Docker/Task Scheduler). It uploads approved
videos ahead of their slot as private + publishAt; YouTube publishes on time
even if your computer is off after the upload.
