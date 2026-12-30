from __future__ import annotations

import os
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from .config import Settings
from .models import VideoMetadata

# youtube = full channel management (upload, update, playlists, comments)
# yt-analytics.readonly = views / watch time / subscribers reports
SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",  # comments/moderation
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


class NotConnectedError(RuntimeError):
    pass


class YouTubeClient:
    """Thin, honest wrapper over YouTube Data API v3 + Analytics API v2.

    One-time owner OAuth creates token.json; after that any AI driving this
    code (MCP, REST or CLI) operates the same channel with no re-login.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self._data = None
        self._analytics = None
        self._creds = None

    # ---------- auth ----------
    def credentials(self, interactive: bool = False):
        if self._creds is not None:
            return self._creds
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials

        token_path = Path(self.settings.token_file)
        creds = None
        if token_path.exists():
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
        if not creds or not creds.valid:
            if not interactive:
                raise NotConnectedError(
                    "YouTube is not connected yet. Run `yt-autopilot auth` once and "
                    "sign in with the channel owner account."
                )
            from google_auth_oauthlib.flow import InstalledAppFlow

            secrets = Path(self.settings.client_secrets)
            if not secrets.exists():
                raise NotConnectedError(
                    f"{secrets} not found. Create a Google Cloud project, enable "
                    "YouTube Data API v3 + YouTube Analytics API, create an OAuth "
                    "Desktop client and save it as credentials.json (docs/GOOGLE_CLOUD_OAUTH.md)."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
            token_path.write_text(creds.to_json(), encoding="utf-8")
            try:
                os.chmod(token_path, 0o600)
            except OSError:
                pass
        self._creds = creds
        return creds

    def _http(self):
        """Authorized HTTP honoring proxy + CA bundle env (some sandboxes
        route egress through a TLS proxy; httplib2 ignores env by default)."""
        import os
        from urllib.parse import urlparse, unquote
        import httplib2
        import google_auth_httplib2
        proxy = urlparse(os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or "")
        proxy_info = None
        if proxy.hostname:
            proxy_info = httplib2.ProxyInfo(
                httplib2.socks.PROXY_TYPE_HTTP, proxy.hostname, proxy.port,
                proxy_user=unquote(proxy.username or ""),
                proxy_pass=unquote(proxy.password or ""))
        return google_auth_httplib2.AuthorizedHttp(
            self.credentials(),
            http=httplib2.Http(proxy_info=proxy_info,
                               ca_certs=os.environ.get("SSL_CERT_FILE") or None))

    def data(self):
        if self._data is None:
            from googleapiclient.discovery import build
            self._data = build("youtube", "v3", http=self._http(), cache_discovery=False)
        return self._data

    def analytics_api(self):
        if self._analytics is None:
            from googleapiclient.discovery import build
            self._analytics = build("youtubeAnalytics", "v2", http=self._http(), cache_discovery=False)
        return self._analytics

    def connected(self) -> dict[str, Any]:
        try:
            return {"connected": True, "channel": self.channel_status()}
        except Exception as exc:  # noqa: BLE001 - report, don't crash status checks
            return {"connected": False, "error": str(exc)}

    # ---------- channel / videos ----------
    def channel_status(self) -> dict[str, Any]:
        resp = self.data().channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
        items = resp.get("items", [])
        if not items:
            raise NotConnectedError("OAuth account has no YouTube channel.")
        ch = items[0]
        stats = ch.get("statistics", {})
        return {
            "channel_id": ch["id"],
            "title": ch["snippet"]["title"],
            "handle": ch["snippet"].get("customUrl"),
            "subscribers": int(stats.get("subscriberCount", 0)),
            "total_views": int(stats.get("viewCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
            "uploads_playlist": ch["contentDetails"]["relatedPlaylists"]["uploads"],
        }

    def list_videos(self, max_results: int = 50) -> list[dict[str, Any]]:
        status = self.channel_status()
        playlist = status["uploads_playlist"]
        ids: list[str] = []
        page = None
        while len(ids) < max_results:
            resp = self.data().playlistItems().list(
                part="contentDetails", playlistId=playlist,
                maxResults=min(50, max_results - len(ids)), pageToken=page,
            ).execute()
            ids += [i["contentDetails"]["videoId"] for i in resp.get("items", [])]
            page = resp.get("nextPageToken")
            if not page:
                break
        return self.video_details(ids)

    def video_details(self, video_ids: list[str]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for i in range(0, len(video_ids), 50):
            resp = self.data().videos().list(
                part="snippet,statistics,status,contentDetails",
                id=",".join(video_ids[i:i + 50]),
            ).execute()
            for v in resp.get("items", []):
                stats = v.get("statistics", {})
                out.append({
                    "video_id": v["id"],
                    "title": v["snippet"]["title"],
                    "published_at": v["snippet"]["publishedAt"],
                    "privacy": v["status"]["privacyStatus"],
                    "publish_at": v["status"].get("publishAt"),
                    "duration": v["contentDetails"].get("duration"),
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                    "url": f"https://youtu.be/{v['id']}",
                })
        return out

    # ---------- analytics ----------
    def _report(self, metrics: str, dimensions: Optional[str] = None,
                days: int = 28, filters: Optional[str] = None,
                sort: Optional[str] = None, max_results: Optional[int] = None) -> list[dict[str, Any]]:
        end = date.today() - timedelta(days=2)  # Analytics data lags ~2 days
        start = end - timedelta(days=days - 1)
        kwargs: dict[str, Any] = dict(
            ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
            metrics=metrics,
        )
        if dimensions:
            kwargs["dimensions"] = dimensions
        if filters:
            kwargs["filters"] = filters
        if sort:
            kwargs["sort"] = sort
        if max_results:
            kwargs["maxResults"] = max_results
        resp = self.analytics_api().reports().query(**kwargs).execute()
        headers = [h["name"] for h in resp.get("columnHeaders", [])]
        return [dict(zip(headers, row)) for row in resp.get("rows", [])]

    def analytics_overview(self, days: int = 28) -> dict[str, Any]:
        metrics = ("views,estimatedMinutesWatched,averageViewDuration,"
                   "averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares")
        totals = self._report(metrics, days=days)
        daily = self._report(metrics, dimensions="day", days=days, sort="day")
        return {"days": days, "totals": totals[0] if totals else {}, "daily": daily,
                "note": "Analytics lags about 2 days; totals exclude the last 2 days."}

    def top_videos(self, days: int = 28, limit: int = 15) -> list[dict[str, Any]]:
        rows = self._report(
            "views,estimatedMinutesWatched,averageViewPercentage,subscribersGained",
            dimensions="video", days=days, sort="-views", max_results=limit,
        )
        details = {v["video_id"]: v for v in self.video_details([r["video"] for r in rows])}
        for row in rows:
            row.update({k: details.get(row["video"], {}).get(k) for k in ("title", "url", "published_at")})
        return rows

    def traffic_sources(self, days: int = 28) -> list[dict[str, Any]]:
        return self._report("views,estimatedMinutesWatched",
                            dimensions="insightTrafficSourceType", days=days, sort="-views")

    # ---------- trending research ----------
    def trending_search(self, query: str, max_results: int = 15,
                        published_after_hours: int = 72) -> list[dict[str, Any]]:
        after = (datetime.now(timezone.utc) - timedelta(hours=published_after_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        resp = self.data().search().list(
            part="snippet", q=query, type="video", order="viewCount",
            maxResults=max_results, publishedAfter=after, regionCode="IN",
            relevanceLanguage="hi",
        ).execute()
        ids = [i["id"]["videoId"] for i in resp.get("items", [])]
        details = {v["video_id"]: v for v in self.video_details(ids)}
        now = datetime.now(timezone.utc)
        out = []
        for item in resp.get("items", []):
            vid = item["id"]["videoId"]
            d = details.get(vid, {})
            published = datetime.fromisoformat(item["snippet"]["publishedAt"].replace("Z", "+00:00"))
            age_h = max((now - published).total_seconds() / 3600, 0.5)
            views = int(d.get("views", 0))
            out.append({
                "video_id": vid,
                "title": item["snippet"]["title"],
                "channel": item["snippet"]["channelTitle"],
                "published_at": item["snippet"]["publishedAt"],
                "age_hours": round(age_h, 1),
                "views": views,
                "views_per_hour": round(views / age_h, 1),
                "url": f"https://youtu.be/{vid}",
            })
        out.sort(key=lambda r: -r["views_per_hour"])
        return out

    # ---------- upload / schedule / update ----------
    def upload(self, file_path: str, meta: VideoMetadata,
               publish_at: Optional[datetime] = None) -> dict[str, Any]:
        from googleapiclient.http import MediaFileUpload

        status: dict[str, Any] = {
            "privacyStatus": "private" if publish_at else meta.privacy,
            "selfDeclaredMadeForKids": meta.made_for_kids,
        }
        if publish_at:
            if publish_at <= datetime.now(timezone.utc):
                raise ValueError("publish_at must be in the future; use immediate public upload instead.")
            status["publishAt"] = publish_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        body = {
            "snippet": {
                "title": meta.title,
                "description": meta.description,
                "tags": meta.tags,
                "categoryId": meta.category_id,
                "defaultLanguage": meta.language,
            },
            "status": status,
        }
        media = MediaFileUpload(file_path, chunksize=8 * 1024 * 1024, resumable=True)
        request = self.data().videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        retries = 0
        while response is None:
            try:
                _status, response = request.next_chunk()
            except Exception:
                retries += 1
                if retries > 5:
                    raise
                time.sleep(min(2 ** retries, 30))
        video_id = response["id"]
        if meta.thumbnail_path and Path(meta.thumbnail_path).exists():
            self.set_thumbnail(video_id, meta.thumbnail_path)
        return {"video_id": video_id, "url": f"https://youtu.be/{video_id}",
                "privacy": status["privacyStatus"], "publish_at": status.get("publishAt")}

    def update_metadata(self, video_id: str, title: Optional[str] = None,
                        description: Optional[str] = None,
                        tags: Optional[list[str]] = None) -> dict[str, Any]:
        current = self.data().videos().list(part="snippet", id=video_id).execute()["items"][0]
        snippet = current["snippet"]
        if title is not None:
            snippet["title"] = title
        if description is not None:
            snippet["description"] = description
        if tags is not None:
            snippet["tags"] = tags
        snippet.setdefault("categoryId", "17")
        self.data().videos().update(part="snippet", body={"id": video_id, "snippet": snippet}).execute()
        return {"video_id": video_id, "updated": True}

    def set_privacy_or_schedule(self, video_id: str, privacy: str,
                                publish_at: Optional[datetime] = None) -> dict[str, Any]:
        status: dict[str, Any] = {"privacyStatus": privacy}
        if publish_at:
            status["privacyStatus"] = "private"
            status["publishAt"] = publish_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.data().videos().update(part="status", body={"id": video_id, "status": status}).execute()
        return {"video_id": video_id, **status}

    def set_thumbnail(self, video_id: str, image_path: str) -> dict[str, Any]:
        from googleapiclient.http import MediaFileUpload

        self.data().thumbnails().set(
            videoId=video_id, media_body=MediaFileUpload(image_path)
        ).execute()
        return {"video_id": video_id, "thumbnail": "set"}

    # ---------- comments / playlists ----------
    def list_comments(self, video_id: str, max_results: int = 20) -> list[dict[str, Any]]:
        resp = self.data().commentThreads().list(
            part="snippet", videoId=video_id, maxResults=max_results, order="time"
        ).execute()
        out = []
        for item in resp.get("items", []):
            c = item["snippet"]["topLevelComment"]
            out.append({
                "comment_id": c["id"],
                "author": c["snippet"]["authorDisplayName"],
                "text": c["snippet"]["textDisplay"],
                "likes": c["snippet"].get("likeCount", 0),
                "published_at": c["snippet"]["publishedAt"],
            })
        return out

    def reply_comment(self, parent_id: str, text: str) -> dict[str, Any]:
        resp = self.data().comments().insert(
            part="snippet", body={"snippet": {"parentId": parent_id, "textOriginal": text}}
        ).execute()
        return {"comment_id": resp["id"], "replied_to": parent_id}

    def post_comment(self, video_id: str, text: str) -> dict[str, Any]:
        """Post a top-level comment. Note: the API cannot pin it; pinning is
        a one-tap Studio action. The text is returned ready to pin."""
        channel_id = self.channel_status()["channel_id"]
        resp = self.data().commentThreads().insert(
            part="snippet",
            body={"snippet": {"channelId": channel_id, "videoId": video_id,
                              "topLevelComment": {"snippet": {"textOriginal": text}}}},
        ).execute()
        return {"comment_id": resp["snippet"]["topLevelComment"]["id"],
                "pin_note": "Pin manually in YouTube Studio (API has no pin endpoint)."}

    def add_to_playlist(self, playlist_id: str, video_id: str) -> dict[str, Any]:
        self.data().playlistItems().insert(
            part="snippet",
            body={"snippet": {"playlistId": playlist_id,
                              "resourceId": {"kind": "youtube#video", "videoId": video_id}}},
        ).execute()
        return {"playlist_id": playlist_id, "video_id": video_id, "added": True}

# --- appended feature methods (bound below) ---
def _channel_branding(self) -> dict[str, Any]:
    resp = self.data().channels().list(
        part="snippet,brandingSettings,statistics", mine=True).execute()
    item = resp["items"][0]
    return {"channel_id": item["id"], "title": item["snippet"]["title"],
            "description": item["snippet"].get("description", ""),
            "custom_url": item["snippet"].get("customUrl", ""),
            "country": item["snippet"].get("country", ""),
            "branding": item.get("brandingSettings", {}),
            "statistics": item.get("statistics", {})}

def _update_channel_bio(self, description: str = "", keywords: str = "",
                        country: str = "IN", default_language: str = "hi",
                        trailer_video_id: str = "") -> dict[str, Any]:
    current = self.channel_branding()
    branding = current["branding"] or {}
    channel = branding.get("channel", {})
    if description:
        channel["description"] = description
    if keywords:
        channel["keywords"] = keywords
    channel["country"] = country
    channel["defaultLanguage"] = default_language
    branding["channel"] = channel
    if trailer_video_id:
        branding.setdefault("watch", {})["textColor"] = branding.get("watch", {}).get("textColor", "#FFFFFF")
        channel["unsubscribedTrailer"] = trailer_video_id
    self.data().channels().update(
        part="brandingSettings",
        body={"id": current["channel_id"], "brandingSettings": branding}).execute()
    return {"channel_id": current["channel_id"], "bio_updated": True,
            "description": channel.get("description", "")}

def _upload_captions(self, video_id: str, caption_file: str,
                     language: str = "hi", name: str = "Hindi") -> dict[str, Any]:
    from googleapiclient.http import MediaFileUpload
    resp = self.data().captions().insert(
        part="snippet",
        body={"snippet": {"videoId": video_id, "language": language,
                          "name": name, "isDraft": False}},
        media_body=MediaFileUpload(caption_file)).execute()
    return {"video_id": video_id, "caption_id": resp["id"], "language": language}

def _processing_status(self, video_id: str) -> dict[str, Any]:
    resp = self.data().videos().list(
        part="processingDetails,status,contentDetails", id=video_id).execute()
    item = resp["items"][0]
    proc = item.get("processingDetails", {})
    return {"video_id": video_id,
            "processing_status": proc.get("processingStatus", "unknown"),
            "upload_status": item.get("status", {}).get("uploadStatus", ""),
            "privacy": item.get("status", {}).get("privacyStatus", ""),
            "definition": item.get("contentDetails", {}).get("definition", ""),
            "duration": item.get("contentDetails", {}).get("duration", ""),
            "hd_ready": proc.get("processingStatus") == "succeeded"
                        and item.get("contentDetails", {}).get("definition") == "hd"}

def _wait_processing(self, video_id: str, timeout_seconds: int = 900,
                     poll_seconds: int = 20) -> dict[str, Any]:
    waited = 0
    while True:
        status = self.processing_status(video_id)
        if status["processing_status"] in ("succeeded", "failed", "terminated"):
            return status
        if waited >= timeout_seconds:
            return {**status, "timed_out": True}
        time.sleep(poll_seconds)
        waited += poll_seconds

def _moderate_comment(self, comment_id: str, status: str = "heldForReview",
                      ban_author: bool = False) -> dict[str, Any]:
    self.data().comments().setModerationStatus(
        id=comment_id, moderationStatus=status,
        banAuthor=ban_author).execute()
    return {"comment_id": comment_id, "moderation_status": status}

YouTubeClient.channel_branding = _channel_branding
YouTubeClient.update_channel_bio = _update_channel_bio
YouTubeClient.upload_captions = _upload_captions
YouTubeClient.processing_status = _processing_status
YouTubeClient.wait_processing = _wait_processing
YouTubeClient.moderate_comment = _moderate_comment
