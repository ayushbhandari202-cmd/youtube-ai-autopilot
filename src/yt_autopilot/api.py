"""REST API for AIs/tools that do not speak MCP (OpenAPI at /docs).
Bearer token required; keep it behind HTTPS when exposed beyond localhost."""
from __future__ import annotations

from typing import Any, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from .service import ApprovalRequired, AutopilotService

app = FastAPI(title="YouTube AI Autopilot", version="1.0.0")
_service: Optional[AutopilotService] = None


def svc() -> AutopilotService:
    global _service
    if _service is None:
        _service = AutopilotService()
    return _service


def require_token(authorization: str = Header(default="")) -> None:
    settings = svc().settings
    token = settings.api_bearer_token
    if settings.api_host not in ("127.0.0.1", "localhost") and not token:
        raise HTTPException(500, "API_BEARER_TOKEN must be set when API is not on localhost")
    if token and authorization != f"Bearer {token}":
        raise HTTPException(401, "Missing or wrong bearer token")


class QueueAdd(BaseModel):
    file_path: str
    title: str = ""
    description: str = ""
    tags: list[str] = []
    pack_path: str = ""
    publish_at: str = ""
    thumbnail_path: str = ""


class MetadataUpdate(BaseModel):
    title: str = ""
    description: str = ""
    tags: Optional[list[str]] = None


def _guard(fn):
    try:
        return fn()
    except ApprovalRequired as exc:
        raise HTTPException(403, str(exc)) from exc
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True, "mode": svc().settings.mode}


@app.get("/status", dependencies=[Depends(require_token)])
def status() -> dict[str, Any]:
    return svc().status(actor="api")


@app.get("/analytics", dependencies=[Depends(require_token)])
def analytics(days: int = 28) -> dict[str, Any]:
    return _guard(lambda: svc().analytics(days))


@app.get("/growth-report", dependencies=[Depends(require_token)])
def growth_report(days: int = 28) -> dict[str, Any]:
    return _guard(lambda: svc().growth_report(days))


@app.get("/best-times", dependencies=[Depends(require_token)])
def best_times() -> dict[str, Any]:
    return _guard(lambda: svc().best_times())


@app.get("/trending", dependencies=[Depends(require_token)])
def trending(query: str, hours: int = 72) -> dict[str, Any]:
    return _guard(lambda: svc().trending(query, hours))


@app.get("/videos", dependencies=[Depends(require_token)])
def videos(max_results: int = 50) -> list[dict[str, Any]]:
    return _guard(lambda: svc().yt.list_videos(max_results))


@app.get("/queue", dependencies=[Depends(require_token)])
def queue(status: str = "") -> list[dict[str, Any]]:
    return svc().queue_list(status)


@app.post("/queue", dependencies=[Depends(require_token)])
def queue_add(body: QueueAdd) -> dict[str, Any]:
    return _guard(lambda: svc().queue_add(
        body.file_path, body.title, body.description, body.tags,
        body.pack_path, body.publish_at, body.thumbnail_path, actor="api"))


@app.post("/queue/{item_id}/approve", dependencies=[Depends(require_token)])
def queue_approve(item_id: int) -> dict[str, Any]:
    return svc().queue_approve(item_id, actor="api-owner")


@app.post("/queue/{item_id}/upload", dependencies=[Depends(require_token)])
def queue_upload(item_id: int) -> dict[str, Any]:
    return _guard(lambda: svc().upload_item(item_id, actor="api"))


@app.post("/plan", dependencies=[Depends(require_token)])
def plan(days: int = 3) -> dict[str, Any]:
    return svc().plan(days)


@app.post("/run-due", dependencies=[Depends(require_token)])
def run_due() -> list[dict[str, Any]]:
    return svc().run_due(actor="api")


@app.patch("/videos/{video_id}", dependencies=[Depends(require_token)])
def update_video(video_id: str, body: MetadataUpdate) -> dict[str, Any]:
    return _guard(lambda: svc().yt.update_metadata(
        video_id, body.title or None, body.description or None, body.tags))


def main() -> None:
    import uvicorn

    settings = svc().settings
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)


if __name__ == "__main__":
    main()
